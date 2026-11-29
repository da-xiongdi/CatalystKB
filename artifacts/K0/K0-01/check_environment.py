import sys, sqlite3, platform
import pydantic, pytest
print('executable:', sys.executable)
print('python:', sys.version)
print('platform:', platform.platform(), platform.machine())
print('sqlite:', sqlite3.sqlite_version, 'pydantic:', pydantic.__version__, 'pytest:', pytest.__version__)
c = sqlite3.connect(':memory:')
c.execute('PRAGMA foreign_keys=ON')
assert c.execute('PRAGMA foreign_keys').fetchone()[0] == 1
c.execute('CREATE TABLE parent (id INTEGER PRIMARY KEY)')
c.execute('CREATE TABLE child (pid INTEGER REFERENCES parent(id))')
try:
    c.execute('INSERT INTO child VALUES (99)')
except sqlite3.IntegrityError:
    c.rollback()
else:
    raise AssertionError('foreign key not enforced')
c.execute('INSERT INTO parent VALUES (1)')
c.commit()
c.execute('INSERT INTO child VALUES (1)')
c.rollback()
assert c.execute('SELECT count(*) FROM child').fetchone()[0] == 0
assert c.execute('SELECT count(*) FROM parent').fetchone()[0] == 1
print('foreign key rejection and transaction rollback: PASS')
