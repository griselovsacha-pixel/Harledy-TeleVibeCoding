import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from sqlite_snapshot import copy_new


class Snapshot(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.src, self.snap, self.restored = [Path(folder.name)/s for s in ("live","backup","restore")]

    def test_wal_restore(self):
        db = sqlite3.connect(self.src)
        self.addCleanup(db.close)
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY)")
        db.execute("INSERT INTO orders VALUES (71)")
        db.commit()
        copy_new(self.src,self.snap,["orders"])
        copy_new(self.snap,self.restored,["orders"])
        check = sqlite3.connect(self.restored)
        self.addCleanup(check.close)
        self.assertEqual(check.execute("SELECT id FROM orders").fetchall(),[(71,)])
        with self.assertRaises(FileExistsError):
            copy_new(self.src,self.snap,["orders"])

    def test_wrong_source(self):
        with self.assertRaises(FileNotFoundError):
            copy_new(self.src,self.snap,["orders"])
        self.assertFalse(self.src.exists())
        db = sqlite3.connect(self.src)
        db.execute("CREATE TABLE orders(id INTEGER)")
        db.close()
        for name in ("orders","customers"):
            with self.assertRaises(ValueError):
                copy_new(self.src,self.snap,[name])
        self.assertFalse(self.snap.exists())
