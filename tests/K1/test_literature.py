from dataclasses import replace
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest

from catalystkb.contracts import Ref
from catalystkb.literature import (
    AttachmentApproval, IntakeApproval, LiteratureRegistry,
    SourceAttachment, SourceItem, SourceSnapshot, preview_snapshot,
)


def snapshot(path, *, library='example', scope='scope', include=True, duplicate=False):
    attachment = SourceAttachment('a', path.name, 'application/pdf', path)
    if not include:
        return SourceSnapshot('local', library, scope, ())
    items = [SourceItem('article', {'DOI': 'https://doi.org/10.1234/Foo'}, (attachment,))]
    if duplicate:
        items.append(SourceItem('duplicate', {'DOI': '10.1234/foo'},
                                (SourceAttachment('b', path.name, 'application/pdf', path),)))
    return SourceSnapshot('local', library, scope, tuple(items))


def approval(source, *, freeze=False):
    report = preview_snapshot(source, hash_attachments=frozenset(
        a.key for item in source.items for a in item.attachments))
    decisions = {
        item['key']: {
            attachment['key']: AttachmentApproval(
                role='main', license_evidence='synthetic fixture', source_edition='fixture v1',
                use='local parser comparison', custodian='synthetic custodian',
                reviewer='synthetic reviewer', sha256=attachment['sha256'], freeze=freeze,
            )
            for attachment in item['attachments']
        }
        for item in report['items']
    }
    return IntakeApproval(provider=source.provider, library=source.library, scope=source.scope,
                          decision='synthetic authorization', items=decisions)


def assets(result):
    return [entry for entry in result['entries'] if entry['kind'] == 'asset']


def test_preview_apply_repeat_and_partition(tmp_path):
    paper = tmp_path / 'test.pdf'
    paper.write_bytes(b'fixture')
    source = snapshot(paper, duplicate=True)
    decision = approval(source)
    registry = LiteratureRegistry(tmp_path / 'private')
    preview = registry.sync(source, decision, preview=True)
    assert not registry.directory.exists()
    assert preview['changed'] == 4
    result = registry.sync(source, decision)
    assert result['changed'] == 4
    assert {entry['kind'] for entry in result['duplicates']} == {'doi', 'sha256'}
    assert len({Ref.model_validate(asset['ref']).id for asset in assets(result)}) == 2
    assert registry.sync(source, decision)['unchanged'] == 4
    assert len(registry.history('local', 'example', 'scope')) == 4
    another_library = snapshot(paper, library='second')
    with pytest.raises(ValueError, match='scope'):
        registry.sync(another_library, decision)
    another = registry.sync(another_library, approval(another_library))
    assert assets(another)[0]['ref']['id'] != assets(result)[0]['ref']['id']


def test_changes_missing_removal_and_replay(tmp_path):
    paper = tmp_path / 'test.pdf'
    paper.write_bytes(b'version one')
    registry = LiteratureRegistry(tmp_path / 'private')
    source = snapshot(paper)
    decision = approval(source, freeze=True)
    before = assets(registry.sync(source, decision))[0]
    new_bytes = b'version two'
    paper.write_bytes(new_bytes)
    assert assets(registry.sync(source, decision))[0]['state'] == 'hash_needs_approval'
    assert registry.parser_inputs('local', 'example', 'scope') == []
    replay = registry.parser_inputs('local', 'example', 'scope', before['ref']['revision_id'])
    assert Path(replay[0]['path']).read_bytes() == b'version one'
    revised = approval(source)
    after = assets(registry.sync(source, revised))[0]
    assert after['ref']['id'] == before['ref']['id']
    assert after['ref']['revision_id'] != before['ref']['revision_id']
    assert Path(registry.parser_inputs('local', 'example', 'scope')[0]['path']).read_bytes() == new_bytes
    paper.unlink()
    with pytest.raises(ValueError, match='parser input'):
        registry.parser_inputs('local', 'example', 'scope')
    assert assets(registry.sync(source, revised))[0]['state'] == 'file_missing'
    assert assets(registry.sync(snapshot(paper, include=False), revised))[0]['state'] == 'not_in_scope'
    assert len(registry.history('local', 'example', 'scope')) == 7


def test_freeze_failure_rolls_back(tmp_path, monkeypatch):
    paper = tmp_path / 'test.pdf'
    paper.write_bytes(b'fixture')
    source = snapshot(paper, duplicate=True)
    decision = approval(source, freeze=True)
    registry = LiteratureRegistry(tmp_path / 'private')
    original_freeze = registry._freeze
    calls = []

    def fail_second(path, digest):
        calls.append(digest)
        if len(calls) == 2:
            raise OSError('synthetic copy failure')
        return original_freeze(path, digest)

    monkeypatch.setattr(registry, '_freeze', fail_second)
    with pytest.raises(OSError, match='synthetic'):
        registry.sync(source, decision)
    assert list((registry.directory / 'frozen').iterdir()) == []
    with sqlite3.connect(registry.database) as db:
        assert not db.execute('SELECT name FROM sqlite_master').fetchall()
    assert registry.sync(source, decision)['changed'] == 4


def test_local_file_cli_and_ignored_state(tmp_path):
    def cli(*args):
        return subprocess.run([sys.executable, '-m', 'catalystkb.cli', 'literature', *args],
                              cwd=tmp_path, capture_output=True, text=True, check=True)

    paper = tmp_path / 'test.pdf'
    paper.write_bytes(b'fixture')
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps({'library': 'example', 'scope': 'scope', 'items': {
        'article': {'metadata': {'title': 'Fixture'}, 'attachments': {
            'a': {'path': 'test.pdf', 'content_type': 'application/pdf'}}},
    }}), encoding='utf-8')
    flags = ('--local-manifest', str(manifest), '--scope', 'scope')
    scan = json.loads(cli('scan', *flags, '--details', '--hash-attachment', 'a').stdout)
    assert scan['items'][0]['attachments'][0]['path'] == str(paper)
    registration = tmp_path / 'approval.json'
    registration.write_text(approval(snapshot(paper)).model_dump_json(), encoding='utf-8')
    assert json.loads(cli('sync', *flags, '--approval', str(registration)).stdout)['preview']
    assert not (tmp_path / '.catalystkb').exists()
    assert json.loads(cli('sync', *flags, '--approval', str(registration), '--apply').stdout)['changed'] == 2
    output = cli('inputs', '--provider', 'local', '--library', 'example', '--scope', 'scope').stdout
    assert json.loads(output)[0]['path'] == str(paper)


def test_stale_scan_cannot_overwrite_recent_state(tmp_path):
    paper = tmp_path / 'test.pdf'
    paper.write_bytes(b'fixture')
    source = snapshot(paper)
    registry = LiteratureRegistry(tmp_path / 'private')
    decision = approval(source)
    registry.sync(replace(source, library_version=7), decision)
    with pytest.raises(ValueError, match='precedes'):
        registry.sync(replace(source, library_version=6, items=()), decision)
    assert len(registry.parser_inputs('local', 'example', 'scope')) == 1
