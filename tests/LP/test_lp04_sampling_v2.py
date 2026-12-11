import pytest
from catalystkb.lp04_sampling_v2 import sample


def test_replay_exclusion_and_ordered_quotas():
    groups = {f'10.1/{i}': {'cues': ['a', 'b'] if i < 5 else ['b']} for i in range(12)}
    result = sample(groups, ['https://doi.org/10.1/0'], 'seed', [('a', 2), ('b', 3)], 4)
    assert result == sample(groups, ['DOI:10.1/0'], 'seed', [('a', 2), ('b', 3)], 4)
    p = {x['doi'] for x in result['sets']['probability']}
    c = {x['doi'] for x in result['sets']['challenge']}
    assert len(p) == 4 and len(c) == 5 and not p & c and '10.1/0' not in p | c
    assert result['shortfalls'] == {'a': 0, 'b': 0}


def test_shortfall_does_not_fill_and_frame_too_small():
    groups = {'10.1/a': {'cues': ['a']}, '10.1/b': {'cues': []}}
    result = sample(groups, [], 'seed', [('a', 4), ('b', 2)], 0)
    assert len(result['sets']['challenge']) == 1
    assert result['shortfalls'] == {'a': 3, 'b': 2}
    with pytest.raises(ValueError, match='insufficient'):
        sample(groups, [], 'seed', [], 3)


def test_duplicate_normalized_doi_and_quota_rejected():
    with pytest.raises(ValueError, match='duplicate normalized'):
        sample({'10.1/A': {'cues': []}, 'doi:10.1/a': {'cues': []}}, [], 's', [], 0)
    with pytest.raises(ValueError, match='duplicate cue'):
        sample({}, [], 's', [('a', 1), ('a', 1)], 0)


def test_cue_iterators_match_lists():
    expected = sample({'10.1/a': {'cues': ['a']}}, [], 'seed', [('a', 1)], 0)
    actual = sample({'10.1/a': {'cues': iter(['a'])}}, [], 'seed', [('a', 1)], 0)
    assert actual == expected


def test_bibliographic_cues_with_synthetic_text():
    from catalystkb.lp04_sampling_v2 import cues_for_text
    examples = {
        'co_coproduction': 'Methanol and CO co-production',
        'co_pathway': 'Methanol via a formate pathway',
        'target_rwgs': 'Methanol via reverse water-gas shift',
        'low_selectivity': 'Methanol with LOW product selectivity',
        'theory': 'DFT study of methanol',
        'staged': 'Two-stage process',
        'mixed_feed': 'CO/CO2 feed',
        'multi_system': 'Comparison of Cu catalysts',
        'copper_role': 'Copper active-site study',
        'nonthermal': 'Photocatalytic process',
    }
    for cue, text in examples.items():
        assert cue in cues_for_text(text, None)
        assert cue in cues_for_text(None, text.upper())
    assert cues_for_text(None, None) == []
    assert 'co_coproduction' not in cues_for_text('Methanol co-production', None)
    assert 'co_pathway' in cues_for_text('Methanol CO intermediate', None)
    assert 'target_rwgs' in cues_for_text('Methanol RWGS', None)
    assert 'low_selectivity' in cues_for_text('Methanol selectivity is zero', None)
    assert 'copper_role' in cues_for_text('Cu promoter', None)
    with pytest.raises(ValueError):
        cues_for_text(123, None)
