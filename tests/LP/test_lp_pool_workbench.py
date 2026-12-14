from catalystkb import lp_pool_workbench as workbench_module


class Registry:
    pass


ROWS = [
    {'doi': '10.1/a', 'fingerprint': 'a' * 64, 'title': 'Methanol catalyst', 'year': 2020,
     'document_type': 'Article', 'original_status': 'include', 'effective_status': 'include',
     'k2': True, 'k3': True, 'included': True, 'unresolved': False, 'reviewed': True,
     'sources': [{'batch_sha256': 'b' * 64, 'row_number': 1}], 'evidence': ['p. 2'],
     'abstract': 'private source abstract', 'review': {'status': 'verified'}},
    {'doi': '10.1/b', 'fingerprint': 'c' * 64, 'title': 'Other reaction', 'year': 2019,
     'document_type': 'Review', 'original_status': 'include', 'effective_status': 'exclude',
     'k2': False, 'k3': False, 'included': False, 'unresolved': True, 'reviewed': False,
     'sources': [], 'evidence': [], 'production_decision': None,
     'blockers': ['METADATA_CONFLICT'], 'candidate_fingerprints': ['c' * 64, 'd' * 64]},
]


def bind_snapshot(monkeypatch):
    monkeypatch.setattr(workbench_module.lp_pool_snapshot, 'versions', lambda registry: [{'version': '1.0'}])
    monkeypatch.setattr(workbench_module.lp_pool_snapshot, 'manifest', lambda registry, version: {'version': version})
    monkeypatch.setattr(workbench_module.lp_pool_snapshot, 'statistics', lambda registry, version: {'members': 2})

    def members(registry, version, *, view='all', k2_only=False, k3_only=False, doi=None):
        result = [row for row in ROWS if view == 'all' or row[view]]
        if doi:
            result = [row for row in result if row['doi'].casefold() == doi.casefold()]
        if k2_only:
            result = [row for row in result if row['k2']]
        if k3_only:
            result = [row for row in result if row['k3']]
        return result

    monkeypatch.setattr(workbench_module.lp_pool_snapshot, 'members', members)


def test_workbench_overview_and_version_selection(monkeypatch):
    bind_snapshot(monkeypatch)
    result = workbench_module.PoolWorkbench(Registry()).overview('1.0')
    assert result == {'visibility': 'local_read_only', 'version': '1.0',
                      'manifest': {'version': '1.0'}, 'statistics': {'members': 2}}


def test_query_combines_title_year_type_status_and_candidate_filters(monkeypatch):
    bind_snapshot(monkeypatch)
    result = workbench_module.PoolWorkbench(Registry()).query(
        '1.0', title='METHANOL', year=2020, document_type='Article',
        original_status='include', effective_status='include', k2_only=True,
    )
    assert result['total'] == 1
    assert result['results'][0]['doi'] == '10.1/a'
    assert result['results'][0]['extension_anchor'] == {'version': '1.0', 'doi': '10.1/a'}
    assert 'abstract' not in result['results'][0]
    assert 'sources' not in result['results'][0]


def test_doi_and_unresolved_queries_expose_provenance_without_abstract(monkeypatch):
    bind_snapshot(monkeypatch)
    wb = workbench_module.PoolWorkbench(Registry())
    doi_result = wb.query('1.0', doi='https://doi.org/10.1/A')['results'][0]
    assert doi_result['evidence'] == ['p. 2']
    assert doi_result['sources'][0]['row_number'] == 1
    assert 'abstract' not in doi_result
    reviewed = wb.query('1.0', review_only=True, doi='10.1/a')['results'][0]
    assert reviewed['review'] == {'status': 'verified'}
    unresolved = wb.query('1.0', unresolved=True)['results']
    assert [item['doi'] for item in unresolved] == ['10.1/b']
    conflict = wb.query('1.0', doi='10.1/b', unresolved=True)['results'][0]
    assert conflict['blockers'] == ['METADATA_CONFLICT']
    assert len(conflict['candidate_fingerprints']) == 2


def test_query_pagination_and_invalid_bounds(monkeypatch):
    bind_snapshot(monkeypatch)
    wb = workbench_module.PoolWorkbench(Registry())
    result = wb.query(limit=1, offset=1)
    assert result['total'] == 2
    assert len(result['results']) == 1
    try:
        wb.query(limit=501)
    except ValueError as exc:
        assert 'limit' in str(exc)
    else:
        raise AssertionError('oversized page was accepted')


def test_k2_and_k3_apply_intersection(monkeypatch):
    bind_snapshot(monkeypatch)
    result = workbench_module.PoolWorkbench(Registry()).query(k2_only=True, k3_only=True)
    assert [item['doi'] for item in result['results']] == ['10.1/a']
