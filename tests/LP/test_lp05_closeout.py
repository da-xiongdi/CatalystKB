import pytest

import catalystkb.lp05_closeout as closeout


def test_review_is_not_production_decision_and_invalid_labels_are_missing():
    records = [
        {'doi': 'reviewed', 'fingerprint': 'fp0', 'status': 'include', 'source': 'LP-04', 'evidence_path': 'p'},
        {'doi': 'failed', 'fingerprint': 'fp1', 'status': 'failed', 'source': 'LP-05', 'evidence_path': 'p', 'k2': 'not_allowed', 'k3': 'potential'},
        {'doi': 'conflict', 'fingerprints': ['fp2', 'fp3'], 'status': 'registry_pending', 'source': 'LP-02', 'blockers': ['conflict'], 'evidence_path': 'p'},
    ]
    records += [
        {'doi': f'u{i}', 'fingerprint': f'u{i}', 'status': 'uncertain', 'source': 'LP-05', 'evidence_path': 'p'}
        for i in range(29)
    ]
    records += [
        {'doi': f'f{i}', 'fingerprint': f'f{i}', 'status': 'failed', 'source': 'LP-05', 'evidence_path': 'p'}
        for i in range(7)
    ]
    records += [
        {'doi': f'e{i}', 'fingerprint': f'e{i}', 'status': 'exclude', 'source': 'LP-05', 'evidence_path': 'p'}
        for i in range(2136)
    ]
    result = closeout.build(
        {'records': records, 'scope_sha256': 'scope', 'counts': {}},
        {'batch_sha256': 'batch', 'reused': [{'doi': 'reviewed', 'review_workbook_row': 12}]},
        {'versions': [{'doi': 'reviewed', 'fingerprint': 'fp0'}]},
        {'reviews': {'blind': {'doi': 'reviewed', 'reviewed_label': 'irrelevant', 'reason': 'reference'}}},
    )
    by_doi = {r['doi']: r for r in result['records']}
    assert by_doi['reviewed']['effective_status'] == 'include'
    assert by_doi['reviewed']['review']['reviewed_label'] == 'irrelevant'
    assert by_doi['reviewed']['production_decision'] is None
    assert by_doi['failed']['k2'] == by_doi['failed']['k3'] == 'missing'
    assert by_doi['conflict']['fingerprint'] is None
    assert result['deferred'] == {'failed': 8, 'uncertain': 29, 'registry_conflict': 1}



def test_pinned_input_hash_mismatch_normalizes_windows_path(tmp_path, monkeypatch):
    source = tmp_path / 'scope.json'
    source.write_bytes(b'changed')
    monkeypatch.setitem(closeout.PINNED, '.catalystkb/lp05/v3_1_screening_scope.json', '0' * 64)
    with pytest.raises(ValueError, match='pinned input hash mismatch'):
        closeout.verify_pinned_input(r'.catalystkb\lp05\v3_1_screening_scope.json', source)
