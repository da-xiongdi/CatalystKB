"""Offline fixture-only screening runs.

Each attempt is committed before invocation and again with its outcome. A process
crash leaves a counted interrupted attempt; resume marks it interrupted and uses
remaining attempts. A single OS file lock serializes writers, including provider
calls. A completed run is immutable; replay reads only stored JSON. SQLite is a
separate application database, never a migration of the research registry.
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Sequence

from catalystkb import screening
from catalystkb.literature import _json

_APP_ID = 0x434B4253
_STORE_VERSION = 1


def _hash(value):
    return hashlib.sha256(value.encode("utf-8", "surrogatepass")).hexdigest()


class MockProvider:
    """Deterministic fixture response sequences keyed by input SHA-256.

    Exceptions represent transport errors; only this provider is accepted.
    Sequence index is the persistent, one-based attempt number minus one.
    """
    def __init__(self, fixtures, config=None):
        self._fixtures = {k: tuple(v) for k, v in fixtures.items()}
        self._config = _json({} if config is None else config)
        for values in self._fixtures.values():
            if any(not isinstance(v, (str, Exception)) for v in values):
                raise TypeError("fixtures must contain raw strings or exceptions")
        self.calls = 0

    def snapshot(self):
        return {"kind": "mock", "config": json.loads(self._config), "fixtures": {
            k: [{"raw": v} if isinstance(v, str) else
                {"exception": type(v).__name__, "message": str(v)} for v in values]
            for k, values in self._fixtures.items()}}

    def invoke(self, version, attempt):
        self.calls += 1
        values = self._fixtures.get(version.identity.input_sha256, ())
        if attempt > len(values):
            raise RuntimeError("fixture exhausted")
        value = values[attempt - 1]
        if isinstance(value, Exception):
            raise value
        return value


@contextmanager
def _writer_lock(path):
    lock_path = Path(str(path) + ".lock")
    with lock_path.open("a+b") as lock:
        lock.seek(0, 2)
        if lock.tell() == 0:
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            while True:
                try:
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError as exc:
                    if exc.errno not in {errno.EACCES, errno.EAGAIN}:
                        raise
                    time.sleep(0.1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            lock.seek(0)
            if os.name == "nt":
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def _connect(path, create=False):
    path = Path(path)
    if not create and not path.is_file():
        raise FileNotFoundError(path)
    db = sqlite3.connect(path if create else path.resolve().as_uri() + "?mode=ro", uri=not create)
    try:
        app = db.execute("PRAGMA application_id").fetchone()[0]
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if app == _APP_ID and version == _STORE_VERSION:
            return db
        objects = db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
        if not create or app != 0 or version != 0 or objects:
            raise ValueError("not a supported screening run database")
        db.executescript(f"""
            BEGIN IMMEDIATE;
            PRAGMA application_id={_APP_ID};
            PRAGMA user_version={_STORE_VERSION};
            CREATE TABLE runs (run_id TEXT PRIMARY KEY, snapshot TEXT NOT NULL, result TEXT);
            CREATE TABLE versions (run_id TEXT NOT NULL, doi TEXT NOT NULL, input_sha TEXT NOT NULL,
                result TEXT, PRIMARY KEY(run_id, doi, input_sha));
            CREATE TABLE attempts (run_id TEXT NOT NULL, doi TEXT NOT NULL, input_sha TEXT NOT NULL,
                number INTEGER NOT NULL, started REAL NOT NULL, finished REAL, elapsed REAL,
                raw TEXT, raw_sha TEXT, error TEXT, PRIMARY KEY(run_id, doi, input_sha, number));
            COMMIT;
        """)
    except BaseException:
        db.close()
        raise
    return db


def replay_screening(path, run_id):
    with closing(_connect(path)) as db:
        db.execute("BEGIN")
        row = db.execute("SELECT snapshot,result FROM runs WHERE run_id=?", (run_id,)).fetchone()
        if row is None:
            raise KeyError(run_id)
        if _hash(row[0]) != run_id:
            raise ValueError("stored screening snapshot fingerprint mismatch")
        db.row_factory = sqlite3.Row
        attempts = []
        for stored in db.execute(
            """SELECT doi, input_sha AS input_sha256, number, started, finished, elapsed,
                      raw, raw_sha AS raw_sha256, error
               FROM attempts WHERE run_id=? ORDER BY doi, input_sha, number""",
            (run_id,),
        ):
            attempt = dict(stored)
            if attempt["raw"] is not None:
                attempt["raw"] = json.loads(attempt["raw"])
                if _hash(attempt["raw"]) != attempt["raw_sha256"]:
                    raise ValueError("stored screening response fingerprint mismatch")
            attempts.append(attempt)
        return {"run_id": run_id, "status": "complete" if row[1] else "running",
                "snapshot": json.loads(row[0]), "results": json.loads(row[1]) if row[1] else None,
                "attempts": attempts}


def _try_version(db, run_id, version, provider, max_attempts):
    key = (run_id, version.identity.doi, version.identity.input_sha256)
    selected = "WHERE run_id=? AND doi=? AND input_sha=?"
    if db.execute(f"SELECT result FROM versions {selected}", key).fetchone()[0] is not None:
        return
    count = db.execute(f"SELECT COUNT(*) FROM attempts {selected}", key).fetchone()[0]
    for number in range(count + 1, max_attempts + 1):
        db.execute(
            "INSERT INTO attempts(run_id,doi,input_sha,number,started) VALUES (?,?,?,?,?)",
            (*key, number, time.time()),
        )
        db.commit()
        tick = time.monotonic()
        raw = error = result = None
        try:
            raw = provider.invoke(version, number)
        except Exception as exc:
            error = f"provider {type(exc).__name__}: {exc}"
        else:
            try:
                result = _json(screening.judge(version, raw))
            except ValueError as exc:
                error = f"invalid response {type(exc).__name__}: {exc}"
        if error is not None:
            error = error.encode("utf-8", "backslashreplace").decode("utf-8")
        db.execute(
            f"""UPDATE attempts SET finished=?, elapsed=?, raw=?, raw_sha=?, error=?
                {selected} AND number=?""",
            (time.time(), time.monotonic() - tick, _json(raw) if raw is not None else None,
             _hash(raw) if raw is not None else None, error, *key, number),
        )
        if result is not None:
            db.execute(f"UPDATE versions SET result=? {selected}", (result, *key))
        db.commit()
        if result is not None:
            return
    db.execute(
        f"UPDATE versions SET result=? {selected}",
        (_json({"status": "failed", "reasons": ["TECHNICAL_FAILURE"]}), *key),
    )
    db.commit()


def run_screening(path: Path, inputs: Sequence[screening.ScreeningInput], provider: MockProvider, *,
                  max_attempts: int = 2, contract_version: str = screening.CONTRACT_VERSION_V2):
    if type(provider) is not MockProvider:
        raise TypeError("only the offline MockProvider is authorized")
    if type(max_attempts) is not int or max_attempts < 1:
        raise ValueError("max_attempts must be a positive integer")
    if contract_version == screening.CONTRACT_VERSION:
        input_model = screening.ScreeningInput
        prompt, response_model = screening.PROMPT, screening.ScreeningResponse
    elif contract_version == screening.CONTRACT_VERSION_V2:
        input_model = screening.ScreeningInputV2
        prompt, response_model = screening.PROMPT_V2, screening.ScreeningResponseV2
    else:
        raise ValueError("unknown screening contract version")
    inputs = tuple(inputs)
    if any(not isinstance(item, input_model) or item.contract_version != contract_version
           for item in inputs):
        raise ValueError("screening input contract version mismatch")
    # Revalidate nested frozen identities before creating a database or calling a provider.
    inputs = tuple(input_model.model_validate(item.model_dump(mode="python", by_alias=True))
                   for item in inputs)
    inputs = tuple(sorted(inputs, key=lambda item: item.doi))
    dois = [item.doi for item in inputs]
    if len(dois) != len(set(dois)):
        raise ValueError("duplicate DOI")
    implementation = {"runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                      "screening_sha256": hashlib.sha256(Path(screening.__file__).read_bytes()).hexdigest()}
    snapshot = {"inputs": [i.model_dump(mode="json", by_alias=True) for i in inputs],
                "prompt": prompt, "schema": response_model.model_json_schema(),
                "contract_version": contract_version, "implementation": implementation,
                "max_attempts": max_attempts, "provider": provider.snapshot(), "authorization": "offline_fixture_only"}
    if contract_version == screening.CONTRACT_VERSION_V2:
        snapshot.update(protocol_sha256=screening.PROTOCOL_SHA256_V2,
                        input_schema=input_model.model_json_schema(by_alias=True))
    encoded = _json(snapshot)
    run_id = _hash(encoded)
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with _writer_lock(path), closing(_connect(path, create=True)) as db:
        existing = db.execute("SELECT result FROM runs WHERE run_id=?", (run_id,)).fetchone()
        if existing is not None and existing[0] is not None:
            return replay_screening(path, run_id)
        db.execute("INSERT OR IGNORE INTO runs(run_id,snapshot) VALUES (?,?)", (run_id, encoded))
        db.executemany(
            "INSERT OR IGNORE INTO versions(run_id,doi,input_sha) VALUES (?,?,?)",
            ((run_id, item.doi, version.identity.input_sha256)
             for item in inputs for version in item.versions),
        )
        db.execute(
            "UPDATE attempts SET finished=?, error=? WHERE run_id=? AND finished IS NULL",
            (time.time(), "Interrupted: outcome unknown", run_id),
        )
        db.commit()
        for item in inputs:
            for version in item.versions:
                _try_version(db, run_id, version, provider, max_attempts)
        results = []
        for item in inputs:
            mapping = {
                sha: json.loads(result) for sha, result in db.execute(
                    "SELECT input_sha,result FROM versions WHERE run_id=? AND doi=?",
                    (run_id, item.doi),
                )
            }
            results.append(screening.aggregate(item, mapping))
        db.execute("UPDATE runs SET result=? WHERE run_id=? AND result IS NULL", (_json(results), run_id))
        db.commit()
    return replay_screening(path, run_id)

