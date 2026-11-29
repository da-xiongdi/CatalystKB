"""Synthetic offline CLI."""
import argparse
import json
import sys

from pydantic import ValidationError

from catalystkb.offline import run, validate_package, validate_preview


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
    args = parser.parse_args(argv)
    try:
        if args.command == 'offline-run':
            run(args.output, args.fixture, args.ir)
        elif args.command == 'validate':
            validate_package(args.package)
        else:
            validate_preview(args.output)
    except ValidationError as exc:
        errors = exc.errors(include_context=False, include_input=False, include_url=False)
        _report_error(args.command, 'schema_validation', errors)
        return 1
    except (OSError, ValueError, RuntimeError) as exc:
        _report_error(args.command, type(exc).__name__, str(exc))
        return 1
    except KeyboardInterrupt:
        _report_error(args.command, 'interrupted', 'offline command interrupted')
        return 130
    return 0


def _report_error(command, code, detail):
    error = {'command': command, 'code': code, 'detail': detail}
    print(json.dumps(error, ensure_ascii=True), file=sys.stderr)


if __name__ == '__main__':
    raise SystemExit(main())
