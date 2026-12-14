"""CatalystKB command line entry points."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from uuid import UUID

from pydantic import ValidationError

from catalystkb.offline import run, validate_package, validate_preview
from catalystkb.literature import IntakeApproval, LiteratureRegistry, LocalFileSource, preview_snapshot
from catalystkb.prototype_responses import Pilot, PilotError, STEPS, public_result
from catalystkb.zotero import ZoteroClient


def _literature_commands(sub):
    literature = sub.add_parser('literature')
    commands = literature.add_subparsers(dest='literature_command', required=True)
    commands.add_parser('check', help='Check the Zotero API root without reading the library')
    configure = commands.add_parser('configure', help='Save the exact personal Zotero collection as the local default')
    configure.add_argument('--personal-collection-name', required=True)
    configure.add_argument('--recursive', action='store_true')
    for name in ('scan', 'sync'):
        command = commands.add_parser(name)
        source = command.add_mutually_exclusive_group()
        source.add_argument('--collection', help='Exact Zotero Collection key')
        source.add_argument('--local-manifest', type=Path)
        command.add_argument('--group', type=int, help='Zotero group ID')
        command.add_argument('--recursive', action='store_true', help='Include descendants of an explicit Collection')
        command.add_argument('--scope', help='Scope defined in a local file manifest')
        command.add_argument('--details', action='store_true', help='Emit private identifiers and attachment paths')
        if name == 'scan':
            command.add_argument('--hash-attachment', action='append', default=[], metavar='KEY')
        else:
            command.add_argument('--approval', type=Path, required=True)
            command.add_argument('--apply', action='store_true', help='Write the local registry (default is preview)')
    for name in ('inputs', 'history'):
        command = commands.add_parser(name)
        command.add_argument('--provider', choices=('zotero', 'local'))
        command.add_argument('--library')
        command.add_argument('--scope')
        if name == 'inputs':
            command.add_argument('--revision', help='Replay a specific approved Asset revision')
    scopus = commands.add_parser('scopus-intake', help='Preview or register a frozen local Scopus export')
    scopus.add_argument('csv', type=Path)
    scopus.add_argument('--sha256', required=True)
    scopus.add_argument('--provenance', type=Path, required=True)
    scopus.add_argument('--expect-k1-sha256')
    scopus.add_argument('--apply', action='store_true')
    batch = commands.add_parser('scopus-batch', help='Read a batch receipt or a single original row')
    batch.add_argument('sha256')
    batch.add_argument('--row', type=int)
    doi = commands.add_parser('scopus-doi', help='Resolve a candidate DOI and its source records')
    doi.add_argument('doi')
    doi.add_argument('--batch', help='Limit lookup to a particular batch SHA-256')
    doi.add_argument('--details', action='store_true', help='Include locally held original field values')
    freeze = commands.add_parser('pool-freeze', help='Preview or apply a verified local literature pool snapshot')
    freeze.add_argument('receipt', type=Path)
    freeze.add_argument('--sha256', required=True, help='Expected SHA-256 of the LP-05 closeout receipt')
    freeze.add_argument('--version', default='1.0')
    freeze.add_argument('--apply', action='store_true', help='Install in the existing local registry')
    commands.add_parser('pool-versions', help='List frozen literature pool versions')
    overview = commands.add_parser('pool-overview', help='Read a frozen pool version and its statistics')
    overview.add_argument('--version', default='1.0')
    query = commands.add_parser('pool-query', help='Query locally held records from a frozen pool version')
    query.add_argument('--version', default='1.0')
    query.add_argument('--doi')
    query.add_argument('--title', help='Case-insensitive title substring')
    query.add_argument('--year', type=int)
    query.add_argument('--document-type', choices=('Article', 'Review'))
    statuses = ('include', 'exclude', 'uncertain', 'failed', 'registry_pending')
    query.add_argument('--original-status', choices=statuses)
    query.add_argument('--effective-status', choices=statuses)
    query.add_argument('--k2', action='store_true', help='Require K2 candidate status')
    query.add_argument('--k3', action='store_true', help='Require K3 candidate status')
    query.add_argument('--unresolved', action='store_true', help='Require an unresolved document')
    query.add_argument('--reviewed', action='store_true', help='Require a linked human review')
    query.add_argument('--limit', type=int, default=50)
    query.add_argument('--offset', type=int, default=0)


def _configured_source(path):
    if path.is_symlink():
        raise ValueError('configuration must be a project-owned file')
    data = json.loads(path.read_bytes())
    if (not isinstance(data, dict) or not isinstance(data.get('server_id'), str)
            or not isinstance(data.get('collection'), str) or not isinstance(data.get('recursive'), bool)):
        raise ValueError('invalid default literature source configuration')
    return data


def _registry_scope(args, config):
    scope = (args.provider, args.library, args.scope)
    if all(scope):
        return scope
    if any(scope):
        raise ValueError('provide provider, library and scope together')
    default = _configured_source(config)
    return (
        'zotero', default['server_id'] + '/users/0',
        default['collection'] + ('/recursive' if default['recursive'] else ''),
    )


def _literature(args):
    command = args.literature_command
    if command == 'check':
        return ZoteroClient().check()
    private = Path.cwd() / '.catalystkb'
    if private.is_symlink() or private.is_junction():
        raise ValueError('literature state directory must be project-owned')
    registry = LiteratureRegistry(private / 'literature')
    config = private / 'zotero.json'
    if command == 'pool-freeze':
        from catalystkb.lp_pool_snapshot import freeze

        return freeze(registry, args.receipt, version=args.version, expected_sha256=args.sha256, apply=args.apply)
    if command.startswith('pool-'):
        from catalystkb.lp_pool_workbench import PoolWorkbench

        workbench = PoolWorkbench(registry)
        if command == 'pool-versions':
            return workbench.versions()
        if command == 'pool-overview':
            return workbench.overview(args.version)
        return workbench.query(
            args.version, doi=args.doi, title=args.title, year=args.year, document_type=args.document_type,
            original_status=args.original_status, effective_status=args.effective_status,
            k2_only=args.k2, k3_only=args.k3, unresolved=args.unresolved, review_only=args.reviewed,
            limit=args.limit, offset=args.offset,
        )
    if command.startswith('scopus-'):
        from catalystkb.literature_pool import BatchProvenance, ScopusIntake

        intake = ScopusIntake(registry)
        if command == 'scopus-intake':
            return intake.register(
                args.csv, expected_sha256=args.sha256,
                provenance=BatchProvenance.model_validate_json(args.provenance.read_bytes()),
                apply=args.apply, expected_k1_sha256=args.expect_k1_sha256,
            )
        if command == 'scopus-batch':
            return intake.batch(args.sha256, row_number=args.row)
        return intake.doi(args.doi, batch=args.batch, details=args.details)
    if command == 'configure':
        server, collection = ZoteroClient().discover_personal_collection(args.personal_collection_name)
        private.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=private, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(json.dumps({'server_id': server, 'collection': collection, 'recursive': args.recursive}).encode())
        try:
            temporary.replace(config)
        finally:
            temporary.unlink(missing_ok=True)
        return {'provider': 'zotero', 'configured': True, 'recursive': args.recursive}
    if command == 'inputs':
        return registry.parser_inputs(*_registry_scope(args, config), args.revision)
    if command == 'history':
        return registry.history(*_registry_scope(args, config))
    if args.collection:
        if args.scope:
            raise ValueError('--scope is only used with a local manifest')
        adapter, scope = ZoteroClient(group_id=args.group, recursive=args.recursive), args.collection
    elif args.local_manifest:
        if not args.scope or args.group is not None or args.recursive:
            raise ValueError('a local manifest requires --scope')
        adapter, scope = LocalFileSource(args.local_manifest), args.scope
    else:
        if args.scope or args.group is not None or args.recursive:
            raise ValueError('scope options require an explicit source')
        default = _configured_source(config)
        adapter = ZoteroClient(recursive=default['recursive'], expected_server=default['server_id'])
        scope = default['collection']
    if command == 'scan':
        if args.hash_attachment and not args.details:
            raise ValueError('--hash-attachment requires --details')
        result = preview_snapshot(adapter.scan(scope), hash_attachments=frozenset(args.hash_attachment))
        if args.details:
            return result
        states = {}
        for item in result['items']:
            for attachment in item['attachments']:
                state = attachment['state']
                states[state] = states.get(state, 0) + 1
        return {'provider': result['provider'], 'items': len(result['items']), 'attachment_states': states}
    approval = IntakeApproval.model_validate_json(args.approval.read_bytes())
    result = registry.sync(adapter.scan(scope), approval, preview=not args.apply)
    if not args.details:
        result.pop('entries')
        result['duplicate_groups'] = len(result.pop('duplicates'))
    return result


def _document_commands(sub):
    command = sub.add_parser('document', help='Build or read the private K1 Document IR')
    commands = command.add_subparsers(dest='document_command', required=True)
    build = commands.add_parser('build', help='Convert the approved K1-02 cohort using verified parser outputs')
    build.add_argument('--native-run')
    build.add_argument('--docling-run')
    for name in ('inspect', 'replay', 'read', 'evidence', 'image'):
        action = commands.add_parser(name)
        action.add_argument('run', help='Document IR run ID')
        if name == 'replay':
            action.add_argument('second_run')
        if name in ('read', 'evidence', 'image'):
            action.add_argument('asset', help='K1 asset alias')
        if name in ('evidence', 'image'):
            action.add_argument('block', help='Stable block ID')
        if name == 'read':
            action.add_argument('--page', type=int)
            action.add_argument('--kind')
        if name == 'evidence':
            action.add_argument('--cell', nargs=2, type=int, metavar=('ROW', 'COLUMN'))
        if name == 'image':
            action.add_argument('--fragment', type=int, default=0)
            action.add_argument('--output', type=Path, required=True)


def _document(args):
    from catalystkb.document_ir import DEFAULT_RUNS, DocumentReader, build_batch, compare_replay

    root = Path.cwd()
    private = root / '.catalystkb'
    if private.is_symlink() or private.is_junction():
        raise ValueError('local state directory must be project-owned')
    action = args.document_command
    registry = LiteratureRegistry(private / 'literature')
    if action == 'build':
        args.provider = args.library = args.scope = None
        scope = _registry_scope(args, private / 'zotero.json')
        runs = {'native': args.native_run, 'docling': args.docling_run}
        batch = build_batch(root, registry, scope, {
            engine: run or DEFAULT_RUNS[engine] for engine, run in runs.items()
        })
        return {key: batch[key] for key in ('run_id', 'asset_count', 'ready')}, (
            batch['ready'] != batch['asset_count']
        )
    reader = DocumentReader(root, args.run)
    if action == 'inspect':
        return reader.manifest, not reader.complete
    if action == 'replay':
        second = DocumentReader(root, args.second_run)
        result = compare_replay(reader, second)
        return result, not (reader.complete and second.complete and
                            all(entry['within_tolerance'] for entry in result.values()))
    if action == 'read':
        return reader.context(args.asset, page=args.page, kind=args.kind), False
    if action == 'evidence':
        return reader.evidence(args.asset, args.block, cell=args.cell), False
    from catalystkb.document_ir import materialize_image

    args.provider = args.library = args.scope = None
    scope = _registry_scope(args, private / 'zotero.json')
    return materialize_image(reader, registry, scope, args.asset, args.block, args.fragment, args.output), False


def _release_commands(sub):
    release = sub.add_parser("release", help="Build and inspect the K5 local research snapshot")
    actions = release.add_subparsers(dest="release_command", required=True)
    actions.add_parser("build", help="Build the approved immutable local package")
    candidate = actions.add_parser("candidate", help="Build or validate the M4 local admission candidate")
    candidate.add_argument("action", choices=("build", "validate"))
    candidate.add_argument("package", type=Path)
    formal = actions.add_parser("formal-build", help="Freeze the approved same-account M4 query admission")
    formal.add_argument("destination", type=Path)
    validate = actions.add_parser("validate", help="Replay a K5 local or historical K0 package")
    validate.add_argument("package", type=Path)
    query = actions.add_parser("query", help="Filter a validated local snapshot using exact source values")
    query.add_argument("package", type=Path)
    query.add_argument("--channel", choices=("K2", "K3"), required=True)
    query.add_argument("--family", choices=("A01", "A03"))
    query.add_argument("--source-key")
    query.add_argument("--metric")
    query.add_argument("--role", choices=("measured", "predicted", "characterization"))
    query.add_argument("--subject")
    query.add_argument("--conditions-json", help="Exact condition map (K2) or condition list (K3)")
    resolve = actions.add_parser("resolve", help="Recheck and return a restricted evidence locator")
    resolve.add_argument("package", type=Path)
    resolve.add_argument("evidence_id", type=UUID)
    lifecycle = actions.add_parser("lifecycle", help="Apply or replay the local synthetic release history")
    lifecycle.add_argument("--catalog", required=True)
    lifecycle_actions = lifecycle.add_subparsers(dest="lifecycle_action", required=True)
    lifecycle_actions.add_parser("apply").add_argument("delta", type=Path)
    lifecycle_replay = lifecycle_actions.add_parser("replay")
    lifecycle_replay.add_argument("--release-id", type=UUID)
    lifecycle_replay.add_argument("--expected-manifest-sha256")


def _release(args):
    from catalystkb.offline import decode
    from catalystkb.release_local import build, query, replay, resolve

    root = Path.cwd()
    if args.release_command == "formal-build":
        from catalystkb.release_formal import build as build_formal

        return build_formal(root, args.destination)
    if args.release_command == "candidate":
        from catalystkb import release_candidate

        operation = release_candidate.build if args.action == "build" else release_candidate.validate
        return operation(root, args.package)
    if args.release_command == "lifecycle":
        from catalystkb import release_lifecycle

        if args.lifecycle_action == "apply":
            return release_lifecycle.apply(root, args.catalog, args.delta)
        return release_lifecycle.replay(root, args.catalog, args.release_id,
                                        expected_manifest_sha256=args.expected_manifest_sha256)
    if args.release_command == "build":
        return build(root)
    if args.release_command == "validate":
        return replay(root, args.package)[0]
    if args.release_command == "resolve":
        return resolve(root, args.package, args.evidence_id)
    conditions = decode(args.conditions_json) if args.conditions_json is not None else None
    if args.conditions_json is not None and not isinstance(conditions, dict if args.channel == "K2" else list):
        raise ValueError("conditions JSON has the wrong shape for this channel")
    if (args.channel == "K2" and args.subject) or (args.channel == "K3" and (args.metric or args.role)):
        raise ValueError("query filter belongs to a different research channel")
    return query(root, args.package, args.channel, family=args.family, source_key=args.source_key,
                 metric=args.metric, role=args.role, subject=args.subject, conditions=conditions)


def main(argv=None):
    parser = argparse.ArgumentParser(prog='catalystkb')
    sub = parser.add_subparsers(dest='command', required=True)
    execute = sub.add_parser('offline-run')
    execute.add_argument('--output', required=True)
    execute.add_argument('--fixture', default='tests/offline/fixtures')
    execute.add_argument('--ir', default=None)
    preview = sub.add_parser('validate-preview')
    preview.add_argument('output')
    validate = sub.add_parser('validate')
    validate.add_argument('package')
    _literature_commands(sub)
    _document_commands(sub)
    _release_commands(sub)
    prototype = sub.add_parser('prototype-run', help='Run the private K2/K3 mock probe on A04/A02')
    prototype.add_argument('run', help='Document IR run ID')
    prototype.add_argument('--case', choices=('baseline', 'challenge'), default='baseline')
    prototype.add_argument('--previous', help='Failed attempt ID for a correction run')
    responses = sub.add_parser('prototype-responses', help='Run the private six-request K2/K3 pilot')
    actions = responses.add_subparsers(dest='action', required=True)
    freeze = actions.add_parser('freeze')
    freeze.add_argument('run', help='Document IR run ID')
    send = actions.add_parser('send')
    send.add_argument('step', choices=STEPS)
    send.add_argument('--target', choices=('k2', 'k3'), help='Affected channel for the shared correction slot')
    actions.add_parser('report', help='Replay saved requests and responses locally')
    args = parser.parse_args(argv)
    try:
        if args.command == 'offline-run':
            run(args.output, args.fixture, args.ir)
        elif args.command == 'validate':
            validate_package(args.package)
        elif args.command == 'literature':
            print(json.dumps(_literature(args), ensure_ascii=True))
        elif args.command == 'document':
            result, failed = _document(args)
            print(json.dumps(result, ensure_ascii=True))
            return int(failed)
        elif args.command == "release":
            print(json.dumps(_release(args), ensure_ascii=True))
        elif args.command == 'prototype-run':
            from catalystkb.prototype import run as run_prototype

            try:
                result = run_prototype(Path.cwd(), args.run, args.case, args.previous)
            except (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError) as exc:
                _report_error(args.command, type(exc).__name__, 'local prototype preflight or state operation failed')
                return 1
            print(json.dumps(result, ensure_ascii=True))
            return 2 if result['failed'] else 0
        elif args.command == 'prototype-responses':
            try:
                pilot = Pilot(Path.cwd())
                if args.action == 'freeze':
                    result = pilot.freeze(args.run)
                elif args.action == 'send':
                    result = public_result(pilot.send(args.step, args.target))
                else:
                    result = pilot.report()
            except (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError) as exc:
                detail = str(exc) if isinstance(exc, PilotError) else 'private pilot state or filesystem operation failed'
                _report_error(args.command, type(exc).__name__, detail)
                return 1
            print(json.dumps(result, ensure_ascii=True))
            return 2 if result.get('failed') else 0
        else:
            validate_preview(args.output)
    except ValidationError as exc:
        errors = exc.errors(include_context=False, include_input=False, include_url=False)
        if args.command in ('literature', 'document', 'release'):
            errors = [{'type': error['type']} for error in errors]
        _report_error(args.command, 'schema_validation', errors)
        return 1
    except (OSError, ValueError, RuntimeError, sqlite3.Error, KeyError) as exc:
        detail = str(exc)
        if args.command == 'literature' and isinstance(exc, (OSError, sqlite3.Error)):
            detail = 'local filesystem or registry operation failed'
        if args.command == 'document' and isinstance(exc, (OSError, sqlite3.Error, KeyError)):
            detail = 'local Document IR input or registry operation failed'
        if args.command == "release" and isinstance(exc, (OSError, sqlite3.Error, KeyError)):
            detail = "local release input or registry operation failed"
        _report_error(args.command, type(exc).__name__, detail)
        return 1
    except KeyboardInterrupt:
        detail = {'literature': 'literature command interrupted',
                  'prototype-responses': 'pilot command interrupted'}.get(args.command, 'offline command interrupted')
        _report_error(args.command, 'interrupted', detail)
        return 130
    return 0


def _report_error(command, code, detail):
    error = {'command': command, 'code': code, 'detail': detail}
    print(json.dumps(error, ensure_ascii=True), file=sys.stderr)


if __name__ == '__main__':
    raise SystemExit(main())
