"""Read-only projection of the narrowly approved, frozen M3 local evidence."""
from hashlib import sha256
import json
from pathlib import Path

from catalystkb.quality_review import decide, revision
from catalystkb.offline import encoded


def _digest(obj):
    return sha256(encoded(obj)).hexdigest()

_BASE = '.catalystkb/m3-structured-query/source-first-20261202/'
_FILES = {
    _BASE + 'selected-source-reference.json': 'c28190e195ec19cddc4b78391cae14cc05f8061827e3cee23c2a60310d68c050',
    _BASE + 'deepseek-comparison/m3-k3-correction-task.json': '844d36af943e6735366fcdaada9c3ccd529a6b0bf9461ef4136504b05a7b315b',
    _BASE + 'deepseek-comparison/m3-k3-correction-review.json': 'b4ad584ebeb2763aaf290452a3e362bb65bd8806d7bfd9591e7b2a8c8f6832f2',
    _BASE + 'deepseek-comparison/k3-extension-A01-reverify-task.json': 'aafffbd50cad557af155f781c5be736b8790eb925d8607cf3593c118630fdd4c',
    _BASE + 'deepseek-comparison/k3-extension-A01-reverify-result.json': 'bb009fe306f0207ced8de199f639b42d374b9bcee58473b0a24b67027dd28321',
    _BASE + 'deepseek-comparison/k3-extension-luna-census.lock.json': '5ac3afa78f49eecff3285597e5510d9d4b4922fad967f6216fc62d0a31a0ecba',
    _BASE + 'deepseek-comparison/luna-k3-census.lock.json': 'e4fd3db5f78a9f30758c97c01246652eecf14751cb836a2dea6976bca6ab81cb',
    _BASE + 'source.json': '7c66fb64f625df40a2b50de2fd8d80402e59853f9e9cd9c1448634e6612e8d96',
    _BASE + 'deepseek-comparison/m3-crosscheck-verification.json': 'cd2aadd3bc0e0ba7593f29dfc755e4f72c0d709743322fb605d5e1bb4e60ff1a',
    _BASE + 'deepseek-comparison/k3-match-result.json': '98c62c40eeb018af0301d8b06a188b388d7452a555db18f3f7c8e598ec94f665',
    _BASE + 'deepseek-comparison/luna-k3-census-verified.json': '0762245e08c9b422ae3c348eee6fd1a0c523b13f38ceebb237d099929f1e53c8',
    _BASE + 'deepseek-comparison/m3-k3-extension-verification.json': 'b492b96bf551449bb4b162d8dc8dfab5d48e568c6290aa8cd53bac10259cfd22',
    _BASE + 'deepseek-comparison/k3-extension-luna-census.json': 'a16dae874dcc1cfb408c0517d9511820588a7deede37cc8ff45108e02358fbed',
    'artifacts/K4/K4-01/cohort.json': 'db0ef9f6edde5401ecf096b001b285af0e0bde009d014677121c8150dbaa05bb',
    '.catalystkb/k4-03/repair-result.json': '01873a82c585e86575bcd8f6fa94fc3a52ad2b3746d4af571655e287c027a2d9',
}


_MEASURE_FIELDS = {
    "value": "/fields/quantity/raw_literal", "metric_and_unit": "/fields/metric",
    "condition_header": "/fields/group", "measured_section": "/fields/role",
    "predicted_section": "/fields/role", "measured_average_note": "/fields/window",
}


def _a01_locator(evidence, field_path):
    return {"page": evidence["page"], "block": evidence["block"],
            "cell": [evidence["physical_row"], evidence["physical_column"]],
            "bbox": evidence["bbox"], "field_path": field_path}


def _measure_locators(row, page):
    if row["family"] == "A01":
        result = [_a01_locator(e, _MEASURE_FIELDS[e["field"]]) for e in row["evidence"]]
        for condition in row["conditions"]:
            key = condition["metric"].replace("~", "~0").replace("/", "~1")
            field_path = f"/fields/conditions/{key}"
            result.extend(_a01_locator(condition[name], field_path)
                          for name in ("evidence", "label_evidence"))
        return result
    cell, = row["evidence"]
    block = cell["block"]
    return [{"page": page, "block": block, "cell": loc, "field_path": path}
            for loc, path in (([cell["row"], cell["col"]], "/fields/quantity/raw_literal"),
                              ([0, cell["col"]], "/fields/metric"),
                              ([cell["row"], 0], "/fields/conditions"))]


def collect(root: Path) -> dict:
    data = {}
    for name, expected in _FILES.items():
        raw = (root / name).read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f'Frozen input changed: {name}')
        data[name] = json.loads(raw)
    get = lambda name: data[_BASE + 'deepseek-comparison/' + name]
    source = data[_BASE + 'source.json']
    cohort = data['artifacts/K4/K4-01/cohort.json']['families']
    sources = {}
    for family, s in source['sources'].items():
        c = cohort[s['doi']]
        asset, = [a for a in c['assets'] if a['alias'] == family]
        if asset['asset_ref']['revision_id'] != s['asset_revision'] or c['source_version_ref']['revision_id'] != s['source_revision']:
            raise ValueError('Source revision mismatch')
        sources[family] = {'doi': s['doi'], 'asset_ref': asset['asset_ref'], 'source_version_ref': c['source_version_ref'], 'asset_sha256': asset['asset_sha256'], 'ir_run': source['ir_run'], 'license': s['license']}
    repair = data['.catalystkb/k4-03/repair-result.json']
    entries = repair['corrected_A01_K2'] + [x for x in repair['historical_replay']['C'] if x['record']['channel'] == 'K2']
    records = []
    for entry in entries:
        r, d = entry['record'], entry['decision']
        if decide(r, d['checks']) != d or d['disposition'] != 'release': raise ValueError('K2 decision replay failed')
        checks = {x['kind']: x['run_sha256'] for x in d['checks']}
        if r['family'] == 'A01':
            fields = {k: r[k] for k in ('metric', 'group', 'quantity', 'window', 'limitations') if k in r}
            fields['role'] = r['method']
            fields['conditions'] = {c['metric']: [c['quantity']['value'], c['quantity']['raw_unit']] for c in r['conditions']}
            fields['condition_quantities'] = {c['metric']: c['quantity'] for c in r['conditions']}
        else:
            s = r['scientific_record']
            fields = {'metric': s['claim'], 'group': s['group'], 'role': 'characterization',
                      'stage': s['stage'], 'conditions': s['conditions'],
                      'quantity': {'raw_literal': s['value'], 'raw_unit': s['unit']},
                      'limitations': r['limitations']}
        records.append({'family': r['family'], 'source_key': r['id'], 'channel': 'K2', 'fields': fields,
                        'locators': _measure_locators(r, source['sources'][r['family']]['k2']['page']),
                        'review_sha256': checks['source_review'], 'deterministic_sha256': checks['deterministic'],
                        'upstream_revision': d['target_revision'], 'authority_kind': 'historical_gate', 'upstream_lineage': {'record': revision(r), 'decision': _digest(d)}})
    cross = get('m3-crosscheck-verification.json')
    matches = {x['id']: x for x in get('k3-match-result.json')['rows']}
    census = {x['id']: x for x in get('luna-k3-census-verified.json')}
    ext = get('m3-k3-extension-verification.json')
    ext_census = {x['id']: x for x in get('k3-extension-luna-census.json')['claims']}
    def add_k3(key, family, item, page, block, span, review, deterministic, revision, authority_kind, lineage):
        fields = {k: item[k] for k in ('subject', 'conditions', 'attribution', 'stance', 'limitations') if k in item}
        fields['claim'] = item['claim_zh']
        records.append({'family': family, 'source_key': key, 'channel': 'K3', 'fields': fields, 'locators': [{'page': page, 'block': block, 'span': span}], 'review_sha256': review, 'deterministic_sha256': deterministic, 'upstream_revision': revision, 'authority_kind': authority_kind, 'upstream_lineage': lineage})
    reference = {r['reference_id']: r for r in data[_BASE + 'selected-source-reference.json']['channels']['K3']['rows']}
    correction_task = get('m3-k3-correction-task.json')
    correction_review = get('m3-k3-correction-review.json')
    if cross['reference_sha256'] != _FILES[_BASE + 'selected-source-reference.json'] or cross['initial_k3_match_sha256'] != _FILES[_BASE + 'deepseek-comparison/k3-match-result.json'] or correction_review['task_sha256'] != cross['correction_task_sha256'] or cross['correction_review_sha256'] != _FILES[_BASE + 'deepseek-comparison/m3-k3-correction-review.json']:
        raise ValueError('Baseline archival bindings differ')
    if get('luna-k3-census.lock.json')['verified_census_sha256'] != _FILES[_BASE + 'deepseek-comparison/luna-k3-census-verified.json']:
        raise ValueError('Baseline census seal differs')
    if get('k3-extension-luna-census.lock.json')['census_sha256'] != _FILES[_BASE + 'deepseek-comparison/k3-extension-luna-census.json']:
        raise ValueError('Extension census seal differs')
    for row in cross['k3_rows']:

        if row['final'] != 'supported': raise ValueError('Unsupported K3 row')
        match = matches[row['id']]
        luna_id, = match['luna_ids']
        item = census[luna_id]
        family = row['id'][:3]
        ref = reference[row['id']]
        if _digest(ref) != row['initial_sha256'] or ref['source']['family'] != family or ref['source']['source_revision'] != sources[family]['source_version_ref']['revision_id'] or item['family'] != family or match['status'] != row['initial']:
            raise ValueError('Baseline reference, inventory, or match differs')
        lineage = {'reference_row': _digest(ref), 'match_row': _digest(match), 'inventory_row': _digest(item)}
        kind = 'matched_inventory'
        if row['corrected_revision']:
            proposal = row['corrected_revision']
            proposed, = [x for x in correction_task['corrected'] if x['id'] == row['id']]
            check, = [x for x in correction_review['checks'] if x['id'] == row['id']]
            digest = _digest({k: v for k, v in proposal.items() if k != 'revision_sha256'})
            if proposal != proposed or digest != proposal['revision_sha256'] or check != row['correction_review'] or check['status'] != 'supported' or check['revision_sha256'] != digest or proposal['family'] != family or proposal['source_id'] != luna_id:
                raise ValueError('Baseline corrected revision is not supported')
            lineage.update({'corrected_revision': digest, 'reverification_check': _digest(check)})
            item = proposal['fields']
            kind = 'reverified_revision'

        anchor = source['sources'][family]['k3']
        add_k3(row['id'], family, item, anchor['page'], anchor['block'], item['char_span'], _FILES[_BASE+'deepseek-comparison/m3-crosscheck-verification.json'], _FILES[_BASE+'deepseek-comparison/k3-match-result.json'], _digest(lineage), kind, lineage)
    candidates = {x['id']: x for x in ext['candidates']}
    revisions = {x['id']: x for x in ext['revisions']}
    reverify_task = get('k3-extension-A01-reverify-task.json')
    reverify = get('k3-extension-A01-reverify-result.json')
    if ext['reverify_sha256']['A01'] != _FILES[_BASE + 'deepseek-comparison/k3-extension-A01-reverify-result.json'] or reverify['task_sha256'] != _FILES[_BASE + 'deepseek-comparison/k3-extension-A01-reverify-task.json'] or reverify_task['corrected'] != ext['revisions']:
        raise ValueError('Extension reverification binding differs')
    checks = {x['id']: x for x in reverify['checks']}
    if set(checks) != set(revisions):
        raise ValueError('Extension reverification coverage differs')
    for unit in ext['units']:

        if unit['status'] != 'new' or unit['id'] not in ext['pairs_after']: raise ValueError('Unsupported K3 extension')
        luna_id, = unit['luna_ids']
        item = ext_census[luna_id] | {"claim_zh": unit["claim_zh"]}
        family = unit['family']
        if item['family'] != family or item['status'] != 'substantive' or ext['pairs_after'][unit['id']] not in unit['deepseek_ids']:
            raise ValueError('Extension inventory or pair differs')
        lineage = {'unit': _digest(unit), 'inventory_row': _digest(item)}
        for ident in unit['deepseek_ids']:
            candidate = candidates[ident]
            if unit['id'] not in candidate['unit_ids'] or candidate['family'] != family:
                raise ValueError('Extension candidate mapping differs')
            lineage['candidate:' + ident] = _digest(candidate)
            if ident in revisions:
                proposal = revisions[ident]
                digest = _digest({k: v for k, v in proposal.items() if k != 'revision_sha256'})
                check = checks[ident]
                if digest != proposal['revision_sha256'] or check['revision_sha256'] != digest or check['status'] != 'supported':
                    raise ValueError('Extension corrected part not supported')
                lineage['revision:' + ident] = digest
                lineage['reverification:' + ident] = _digest(check)
            elif candidate['status'] != 'supported':
                raise ValueError('Extension mapped part not supported')
        page, block = (11, '#/texts/132') if family == 'A01' else (3, '#/texts/49')
        digest = _digest(lineage)
        add_k3(unit['id'], family, item, page, block, unit['char_span'], _FILES[_BASE+'deepseek-comparison/m3-k3-extension-verification.json'], _FILES[_BASE+'deepseek-comparison/k3-extension-luna-census.json'], digest, 'aligned_unit', lineage)
    if len(records) != 51 or sum(r['channel'] == 'K2' for r in records) != 32: raise ValueError('Unexpected projection count')
    return {'sources': sources, 'records': records, 'inputs': dict(_FILES)}

