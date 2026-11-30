"""Read-only adapter for the Zotero desktop Local API."""
from __future__ import annotations

import http.client
import json
import re
from pathlib import Path, PureWindowsPath
from urllib.parse import urlsplit
from urllib.request import url2pathname

from catalystkb.literature import SourceAttachment, SourceItem, SourceSnapshot

_KEY = re.compile(r"^[A-Z0-9]{8}$")


class ZoteroError(RuntimeError):
    """A sanitized Local API failure (never contains response content)."""


class ZoteroClient:
    def __init__(self, port: int = 23119, group_id: int | None = None, *,
                 recursive: bool = False, expected_server: str | None = None):
        if not isinstance(port, int) or not 1 <= port <= 65535:
            raise ValueError("Invalid local port")
        if group_id is not None and (not isinstance(group_id, int) or group_id <= 0):
            raise ValueError("Invalid group ID")
        self.port = port
        self.prefix = f"groups/{group_id}" if group_id is not None else "users/0"
        self.recursive = recursive
        self.expected_server = expected_server
        self.server_id: str | None = None
        self.library_version: str | None = None

    def _get(self, endpoint: str, *, allow_missing: bool = False):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Zotero-API-Version": "3"}
        if self.server_id:
            headers["Zotero-Server-ID"] = self.server_id
        try:
            connection.request("GET", "/api/" + endpoint, headers=headers)
            response = connection.getresponse()
            status = response.status
            response_headers = response.headers
            body = response.read()
        except (OSError, http.client.HTTPException):
            raise ZoteroError("Local Zotero API unavailable") from None
        finally:
            connection.close()
        current_id = response_headers.get("Zotero-Server-ID")
        if self.server_id and current_id != self.server_id:
            raise ZoteroError("Local Zotero database identity changed")
        if status == 404 and allow_missing:
            return None, response_headers
        if status != 200:
            raise ZoteroError(f"Local Zotero API returned HTTP {status}")
        return body, response_headers

    def check(self) -> dict:
        _, headers = self._get("")
        return {"api_version": headers.get("Zotero-API-Version"),
                "schema_version": headers.get("Zotero-Schema-Version"),
                "server_id_available": bool(headers.get("Zotero-Server-ID"))}

    def _json(self, endpoint: str):
        body, headers = self._get(endpoint)
        try:
            return json.loads(body), headers
        except (ValueError, UnicodeDecodeError, TypeError):
            raise ZoteroError("Invalid Local API JSON response") from None

    def _list(self, endpoint: str, query: str = ""):
        result = []
        start = 0
        while True:
            page, headers = self._json(f"{endpoint}?start={start}&limit=100{query}")
            self._check_version(headers)
            if not isinstance(page, list):
                raise ZoteroError("Invalid Local API list response")
            result.extend(page)
            try:
                total = int(headers["Total-Results"])
            except (KeyError, ValueError, TypeError):
                raise ZoteroError("Missing Local API pagination total") from None
            if len(result) >= total:
                if len(result) != total:
                    raise ZoteroError("Inconsistent Local API pagination")
                return result
            if not page:
                raise ZoteroError("Incomplete Local API pagination")
            start += len(page)

    def _check_version(self, headers):
        version = headers.get("Last-Modified-Version")
        if version is None or not version.isdecimal():
            raise ZoteroError("Missing or invalid Local API library version")
        if self.library_version is not None and version != self.library_version:
            raise ZoteroError("Local Zotero library changed during scan")
        self.library_version = version

    @staticmethod
    def _key(value: str) -> str:
        if not isinstance(value, str) or not _KEY.fullmatch(value):
            raise ZoteroError("Invalid Zotero object key")
        return value

    def _attachment(self, obj: dict) -> SourceAttachment:
        data = obj.get("data", {})
        key = self._key(obj.get("key", data.get("key")))
        filename = data.get("filename") or ""
        content_type = data.get("contentType") or ""
        path = None
        reason = None
        if data.get("linkMode") == "linked_url":
            reason = "linked_url"
        else:
            body, _ = self._get(f"{self.prefix}/items/{key}/file/view/url", allow_missing=True)
            if body is None:
                reason = "file_unavailable"
            else:
                try:
                    url = urlsplit(body.decode("utf-8").strip())
                    if url.scheme != "file" or url.netloc not in ("", "localhost") or url.query or url.fragment:
                        raise ValueError
                    path = Path(url2pathname(url.path))
                    windows_path = PureWindowsPath(str(path))
                    if (not path.is_absolute() or str(path).startswith(('//', '\\\\'))
                            or windows_path.drive.startswith('\\\\')):
                        raise ValueError
                except (ValueError, UnicodeError, OSError):
                    raise ZoteroError("Invalid local attachment URL") from None
        return SourceAttachment(key=key, filename=filename, content_type=content_type,
                                path=path, unavailable_reason=reason, metadata=data)

    def _start_scan(self):
        self.server_id = None
        self.library_version = None
        _, headers = self._get("")
        server_id = headers.get("Zotero-Server-ID")
        if not server_id or not re.fullmatch(r"[A-Za-z0-9._-]+", server_id):
            raise ZoteroError("Zotero 10 or later with server identity is required for scanning")
        if self.expected_server is not None and server_id != self.expected_server:
            raise ZoteroError("Opened Zotero database does not match the configured source")
        self.server_id = server_id

    def discover_personal_collection(self, name: str) -> tuple[str, str]:
        """Explicit one-time lookup. Retain only the exact personal collection match."""
        if self.prefix != "users/0" or not name.strip():
            raise ZoteroError("Personal collection discovery requires an exact name")
        self._start_scan()
        matches = []
        for obj in self._list("users/0/collections"):
            if isinstance(obj, dict) and isinstance(obj.get("data"), dict) and obj["data"].get("name") == name:
                matches.append(self._key(obj.get("key")))
        if len(matches) != 1:
            raise ZoteroError("Exact personal collection name must identify one collection")
        return self.server_id, matches[0]

    def _collections(self, root: str):
        seen = {root}
        queue = [root]
        for parent in queue:
            for obj in self._list(f"{self.prefix}/collections/{parent}/collections"):
                if (not isinstance(obj, dict) or not isinstance(obj.get("data"), dict)
                        or obj["data"].get("parentCollection") != parent):
                    raise ZoteroError("Invalid Local API subcollection response")
                key = self._key(obj.get("key"))
                if key in seen:
                    raise ZoteroError("Duplicate Local API subcollection")
                queue.append(key)
                seen.add(key)
        return queue

    def scan(self, collection: str) -> SourceSnapshot:
        collection = self._key(collection)
        self._start_scan()
        self._json(f"{self.prefix}/collections/{collection}")
        members_endpoint = f"{self.prefix}/collections/{collection}/items/top"
        collections = self._collections(collection) if self.recursive else [collection]
        unique = {}
        for key in collections:
            for obj in self._list(f"{self.prefix}/collections/{key}/items/top", "&itemType=-note"):
                if not isinstance(obj, dict):
                    raise ZoteroError("Invalid Local API item response")
                item_key = self._key(obj.get("key"))
                if item_key in unique and unique[item_key] != obj:
                    raise ZoteroError("Inconsistent item across Zotero collections")
                unique[item_key] = obj
        items = []
        for obj in unique.values():
            if not isinstance(obj, dict) or not isinstance(obj.get("data"), dict):
                raise ZoteroError("Invalid Local API item response")
            data = obj.get("data", {})
            key = self._key(obj.get("key", data.get("key")))
            if data.get("key", key) != key or not isinstance(data.get("itemType"), str):
                raise ZoteroError("Invalid Local API top-level item")
            if data['itemType'] in ('note', 'annotation'):
                continue
            if data.get("itemType") == "attachment":
                if data.get("parentItem") in unique:
                    continue  # Zotero can also include a parent's attachments in /items/top.
                attachments = (self._attachment(obj),)
            else:
                children = self._list(f"{self.prefix}/items/{key}/children", "&itemType=attachment")
                for child in children:
                    if (not isinstance(child, dict) or not isinstance(child.get("data"), dict)
                            or child['data'].get('parentItem') != key
                            or child['data'].get('key', child.get('key')) != child.get('key')
                            or not isinstance(child['data'].get('itemType'), str)):
                        raise ZoteroError("Invalid Local API child item")
                attachments = tuple(self._attachment(child) for child in children
                                    if child.get("data", {}).get("itemType") == "attachment")
            metadata = {field: value for field, value in data.items() if field not in ('collections', 'note')}
            items.append(SourceItem(key=key, metadata=metadata, attachments=attachments))
        _, headers = self._get(f"{members_endpoint}?start=0&limit=1&itemType=-note")
        self._check_version(headers)
        scope = f"{collection}/recursive" if self.recursive else collection
        return SourceSnapshot(provider="zotero", library=f"{self.server_id}/{self.prefix}",
                              scope=scope, items=tuple(items), library_version=int(self.library_version))
