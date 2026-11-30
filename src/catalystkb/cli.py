"""CatalystKB command line entry points."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys
import tempfile

from pydantic import ValidationError

from catalystkb.offline import run, validate_package, validate_preview
from catalystkb.literature import IntakeApproval, LiteratureRegistry, LocalFileSource, preview_snapshot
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


def _configured_source(path):
    if path.is_symlink():
        raise ValueError('configuration must be a project-owned file')
    data = json.loads(path.read_bytes())
    if (not isinstance(data, dict) or not isinstance(data.get('server_id'), str)
            or not isinstance(data.get('collection'), str) or not isinstance(data.get('recursive'), bool)):
        raise ValueError('invalid default literature source configuration')
    return data


def _literature(args):
    command = args.literature_command
    if command == 'check':
        return ZoteroClient().check()
    private = Path.cwd() / '.catalystkb'
    if private.is_symlink() or private.is_junction():
        raise ValueError('literature state directory must be project-owned')
    registry = LiteratureRegistry(private / 'literature')
    config = private / 'zotero.json'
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
    if command in ('inputs', 'history'):
        if not any((args.provider, args.library, args.scope)):
            default = _configured_source(config)
            args.provider = 'zotero'
            args.library = default['server_id'] + '/users/0'
            args.scope = default['collection'] + ('/recursive' if default['recursive'] else '')
        elif not all((args.provider, args.library, args.scope)):
            raise ValueError('provide provider, library and scope together')
    if command == 'inputs':
        return registry.parser_inputs(args.provider, args.library, args.scope, args.revision)
    if command == 'history':
        return registry.history(args.provider, args.library, args.scope)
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
    args = parser.parse_args(argv)
    try:
        if args.command == 'offline-run':
            run(args.output, args.fixture, args.ir)
        elif args.command == 'validate':
            validate_package(args.package)
        elif args.command == 'literature':
            print(json.dumps(_literature(args), ensure_ascii=True))
        else:
            validate_preview(args.output)
    except ValidationError as exc:
        errors = exc.errors(include_context=False, include_input=False, include_url=False)
        if args.command == 'literature':
            errors = [{'type': error['type']} for error in errors]
        _report_error(args.command, 'schema_validation', errors)
        return 1
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        detail = str(exc)
        if args.command == 'literature' and isinstance(exc, (OSError, sqlite3.Error)):
            detail = 'local filesystem or registry operation failed'
        _report_error(args.command, type(exc).__name__, detail)
        return 1
    except KeyboardInterrupt:
        detail = 'literature command interrupted' if args.command == 'literature' else 'offline command interrupted'
        _report_error(args.command, 'interrupted', detail)
        return 130
    return 0


def _report_error(command, code, detail):
    error = {'command': command, 'code': code, 'detail': detail}
    print(json.dumps(error, ensure_ascii=True), file=sys.stderr)


if __name__ == '__main__':
    raise SystemExit(main())
