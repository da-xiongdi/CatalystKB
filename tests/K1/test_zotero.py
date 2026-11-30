import json
from email.message import Message
from unittest.mock import patch
import pytest
from catalystkb.zotero import ZoteroClient, ZoteroError


def h(**kwargs):
    result = Message()
    for k, v in kwargs.items(): result[k.replace('_', '-')] = str(v)
    return result


def test_scan_and_local_attachment(tmp_path):
    path = tmp_path / 'paper.pdf'
    path.write_bytes(b'synthetic')
    client = ZoteroClient(group_id=42)
    calls = []
    def get(endpoint, *, allow_missing=False):
        calls.append(endpoint)
        headers = h(Zotero_Server_ID='instance-1', Last_Modified_Version=4)
        if endpoint == '': return b'', headers
        if endpoint.endswith('/collections/ABCD1234'): return b'{}', headers
        if 'items/top?' in endpoint:
            headers['Total-Results'] = '1'
            return json.dumps([{'key': 'ITEM1234', 'data': {'itemType': 'journalArticle'}}]).encode(), headers
        if '/children?' in endpoint:
            headers['Total-Results'] = '2'
            return json.dumps([{'key': 'FILE1234', 'data': {'itemType': 'attachment', 'parentItem': 'ITEM1234', 'filename': 'paper.pdf'}}, {'key': 'LINK1234', 'data': {'itemType': 'attachment', 'parentItem': 'ITEM1234', 'linkMode': 'linked_url'}}]).encode(), headers
        if endpoint.endswith('/FILE1234/file/view/url'): return path.as_uri().encode(), headers
        raise AssertionError(endpoint)
    client._get = get
    result = client.scan('ABCD1234')
    assert result.library == 'instance-1/groups/42'
    assert result.items[0].attachments[0].path == path
    assert result.items[0].attachments[1].unavailable_reason == 'linked_url'
    assert all('ABCD1234' in call for call in calls if '/collections/' in call)


def test_pagination_and_missing_total():
    client = ZoteroClient()
    pages = iter([([1, 2], h(Total_Results=3, Last_Modified_Version=4)),
                  ([3], h(Total_Results=3, Last_Modified_Version=4))])
    client._json = lambda endpoint: next(pages)
    assert client._list('items') == [1, 2, 3]
    client._json = lambda endpoint: ([], h(Last_Modified_Version=4))
    with pytest.raises(ZoteroError, match='pagination'): client._list('items')


def test_missing_identity_and_invalid_key():
    client = ZoteroClient()
    client._get = lambda *args, **kwargs: (b'', h())
    with pytest.raises(ZoteroError, match='server identity'): client.scan('ABCD1234')
    with pytest.raises(ZoteroError, match='key'): client.scan('../items')


def test_refuses_redirect():
    class Response:
        status = 302
        headers = h(Location='https://example.org/private')
        def read(self): return b'secret'
    class Connection:
        def __init__(self, host, port, timeout): assert host == '127.0.0.1'
        def request(self, method, path, headers): assert method == 'GET'
        def getresponse(self): return Response()
        def close(self): pass
    with patch('catalystkb.zotero.http.client.HTTPConnection', Connection):
        with pytest.raises(ZoteroError, match='HTTP 302') as error: ZoteroClient().check()
        assert 'secret' not in str(error.value)


def test_stopped_zotero_is_reported_without_connection_details():
    with patch('catalystkb.zotero.http.client.HTTPConnection') as connection:
        connection.return_value.request.side_effect = ConnectionRefusedError('private error details')
        with pytest.raises(ZoteroError, match='Local Zotero API unavailable') as error:
            ZoteroClient().check()
        assert 'private error details' not in str(error.value)
        connection.return_value.close.assert_called_once()


def test_missing_attachment_and_unsafe_url():
    client = ZoteroClient()
    obj = {'key': 'FILE1234', 'data': {'itemType': 'attachment'}}
    client._get = lambda *args, **kwargs: (None, h())
    assert client._attachment(obj).unavailable_reason == 'file_unavailable'
    client._get = lambda *args, **kwargs: (b'https://example.org/file', h())
    with pytest.raises(ZoteroError, match='attachment URL'): client._attachment(obj)



def test_library_version_change_rejected():
    client = ZoteroClient()
    pages = iter([([1], h(Total_Results=2, Last_Modified_Version=4)), ([2], h(Total_Results=2, Last_Modified_Version=5))])
    client._json = lambda endpoint: next(pages)
    with pytest.raises(ZoteroError, match='changed during scan'): client._list('items')


def test_network_file_url_rejected():
    client = ZoteroClient()
    obj = {'key': 'FILE1234', 'data': {'itemType': 'attachment'}}
    client._get = lambda *args, **kwargs: (b'file://remote/share/paper.pdf', h())
    with pytest.raises(ZoteroError, match='attachment URL'): client._attachment(obj)


def test_recursive_scan_deduplicates_members_and_retains_parent_attachment(tmp_path):
    client = ZoteroClient(recursive=True, expected_server='fixture')
    paper = {'key': 'PAPER123', 'data': {'key': 'PAPER123', 'itemType': 'journalArticle'}}
    attachment = {'key': 'FILE1234', 'data': {'key': 'FILE1234', 'parentItem': 'PAPER123',
                                             'itemType': 'attachment', 'filename': 'paper.pdf'}}
    subcollection = {'key': 'SUBC1234', 'data': {'parentCollection': 'ROOT1234'}}
    routes = {
        '': None,
        'users/0/collections/ROOT1234': {},
        'users/0/collections/ROOT1234/collections': [subcollection],
        'users/0/collections/SUBC1234/collections': [],
        'users/0/collections/ROOT1234/items/top': [paper, attachment],
        'users/0/collections/SUBC1234/items/top': [paper],
        'users/0/items/PAPER123/children': [attachment],
        'users/0/items/FILE1234/file/view/url': (tmp_path / 'test.pdf').as_uri(),
    }
    calls = []

    def get(endpoint, *, allow_missing=False):
        route = endpoint.split('?')[0]
        calls.append(route)
        value = routes[route]
        headers = h(Zotero_Server_ID='fixture', Last_Modified_Version=8,
                    Total_Results=len(value) if isinstance(value, list) else 1)
        return (value.encode() if isinstance(value, str) else json.dumps(value).encode()), headers

    client._get = get
    snapshot = client.scan('ROOT1234')
    assert snapshot.scope == 'ROOT1234/recursive'
    assert snapshot.library_version == 8
    assert [item.key for item in snapshot.items] == ['PAPER123']
    assert [a.key for a in snapshot.items[0].attachments] == ['FILE1234']
    assert calls.count('users/0/items/FILE1234/file/view/url') == 1
    assert 'users/0/collections' not in calls
    client.expected_server = 'other'
    with pytest.raises(ZoteroError, match='configured source'):
        client.scan('ROOT1234')


def test_personal_discovery_matches_exact_name_and_fails_on_ambiguity():
    client = ZoteroClient()
    candidates = [{'key': 'ROOT1234', 'data': {'name': 'CatalystKB'}},
                  {'key': 'OTHR1234', 'data': {'name': 'CatalystKB notes'}}]
    client._get = lambda *args, **kwargs: (b'', h(Zotero_Server_ID='fixture'))
    client._list = lambda endpoint: candidates if endpoint == 'users/0/collections' else pytest.fail(endpoint)
    assert client.discover_personal_collection('CatalystKB') == ('fixture', 'ROOT1234')
    candidates[1]['data']['name'] = 'CatalystKB'
    with pytest.raises(ZoteroError, match='one collection'):
        client.discover_personal_collection('CatalystKB')
