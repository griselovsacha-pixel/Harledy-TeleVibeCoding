"""Create a new verified SQLite snapshot or restore to a NEW, isolated file."""
import argparse
from contextlib import closing
import hashlib
import os
from pathlib import Path
import sqlite3


def verify(db, tables):
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("integrity_check failed")
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("foreign_key_check failed")
    found = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for name in tables:
        if name not in found:
            raise ValueError(f"missing table: {name}")
        quoted = '"' + name.replace('"', '""') + '"'
        if not db.execute(f"SELECT 1 FROM {quoted} LIMIT 1").fetchone():
            raise ValueError(f"empty table: {name}")


def copy_new(source, target, tables):
    source = Path(source).resolve(strict=True)
    target = Path(target).absolute()
    if not source.is_file() or not source.stat().st_size or not tables:
        raise ValueError("expected a database and non-empty reference tables")
    if any(os.path.lexists(str(target)+suffix) for suffix in ("-wal","-shm","-journal")):
        raise FileExistsError("target has SQLite sidecars")
    with closing(sqlite3.connect(source.as_uri()+"?mode=ro", uri=True)) as src:
        verify(src, tables)
        os.close(os.open(target, os.O_EXCL | os.O_CREAT | os.O_WRONLY, 0o600))
        with closing(sqlite3.connect(target)) as dst:
            src.backup(dst, pages=256)
            dst.execute("PRAGMA journal_mode=DELETE").fetchone()
        with closing(sqlite3.connect(target.as_uri()+"?mode=ro",uri=True)) as check:
            verify(check,tables)
    with target.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("new_file",type=Path)
    cli.add_argument("--nonempty",nargs="+",required=True)
    args = cli.parse_args()
    print("Verified SHA-256", copy_new(args.source,args.new_file,args.nonempty))
