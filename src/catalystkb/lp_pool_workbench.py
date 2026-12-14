"""Read-only, local query workbench for frozen literature-pool snapshots."""

from catalystkb import lp_pool_snapshot
from catalystkb.scopus_csv import normalize_doi


class PoolWorkbench:
    """Expose frozen pool versions without mutating the registry or accessing a network."""

    def __init__(self, registry):
        self.registry = registry

    def versions(self):
        return lp_pool_snapshot.versions(self.registry)

    def overview(self, version='1.0'):
        manifest = lp_pool_snapshot.manifest(self.registry, version)
        statistics = lp_pool_snapshot.statistics(self.registry, version)
        return {
            'visibility': 'local_read_only',
            'version': version,
            'manifest': manifest,
            'statistics': statistics,
        }

    def query(
        self, version='1.0', *, doi=None, title=None, year=None, document_type=None,
        original_status=None, effective_status=None, k2_only=False, k3_only=False,
        unresolved=False, review_only=False, limit=50, offset=0,
    ):
        if limit < 1 or limit > 500:
            raise ValueError('limit must be between 1 and 500')
        if offset < 0:
            raise ValueError('offset must be non-negative')
        if doi is not None:
            doi = normalize_doi(doi)
            if doi is None:
                raise ValueError('DOI must be non-empty')
        # The snapshot API limits candidate filters to included members. Query its
        # immutable rows, then apply display filters without touching source records.
        # When both candidate flags are set the snapshot API applies their intersection.
        rows = lp_pool_snapshot.members(
            self.registry, version, view='unresolved' if unresolved else 'all',
            k2_only=k2_only, k3_only=k3_only, doi=doi,
        )
        needle = title.casefold() if title else None
        filtered = []
        for row in rows:
            if year is not None and row.get('year') != year:
                continue
            if document_type and row.get('document_type') != document_type:
                continue
            if original_status and row.get('original_status') != original_status:
                continue
            if effective_status and row.get('effective_status') != effective_status:
                continue
            if needle and needle not in (row.get('title') or '').casefold():
                continue
            if review_only and not row.get('reviewed', bool(row.get('review'))):
                continue
            # Avoid returning source abstracts or arbitrary receipt payloads in a
            # list query. DOI queries retain evidence and source references.
            item = {key: row.get(key) for key in (
                'doi', 'fingerprint', 'title', 'year', 'document_type',
                'original_status', 'effective_status', 'k2', 'k3', 'included',
                'unresolved', 'reviewed',
            ) if key in row}
            if doi:
                for key in ('sources', 'evidence', 'review', 'production_decision',
                            'reasons', 'blockers', 'candidate_fingerprints'):
                    if key in row:
                        item[key] = row[key]
            item['extension_anchor'] = {'version': version, 'doi': row['doi']}
            filtered.append(item)
        total = len(filtered)
        return {
            'visibility': 'local_read_only', 'version': version,
            'filters': {
                'doi': doi, 'title': title, 'year': year, 'document_type': document_type,
                'original_status': original_status, 'effective_status': effective_status,
                'k2_only': k2_only, 'k3_only': k3_only,
                'unresolved': unresolved, 'review_only': review_only,
            },
            'total': total, 'limit': limit, 'offset': offset,
            'results': filtered[offset:offset + limit],
        }
