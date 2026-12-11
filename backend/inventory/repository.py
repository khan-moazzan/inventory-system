import sqlite3
from contextlib import closing

from .locations import Item, Placement


class Conflict(Exception):
    pass


class Inventory:
    def __init__(self, path):
        self.path = path
        with closing(self.connect()) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    startInches REAL NOT NULL,
                    lengthInches REAL NOT NULL,
                    start INTEGER NOT NULL,
                    stop INTEGER NOT NULL CHECK (stop > start AND start >= 0)
                )
            """)

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def items(self):
        with closing(self.connect()) as db:
            return [dict(row) for row in db.execute("SELECT * FROM items ORDER BY start")]

    def check(self, db, placement: Placement, itemId=None):
        if itemId is not None and not db.execute(
            "SELECT 1 FROM items WHERE id = ?", (itemId,)
        ).fetchone():
            raise Conflict("This item no longer exists.")

        match = db.execute(
            """SELECT name FROM items WHERE id IS NOT ? AND (
                (start < ? AND stop > ?) OR
                (startInches < ? AND round(startInches + lengthInches, 3) > ?)
            )""",
            (itemId, placement.stop, placement.start,
             float(placement.startInches + placement.lengthInches), float(placement.startInches)),
        ).fetchone()
        if match:
            raise Conflict(f"This location overlaps {match['name']}.")

    def checkPreview(self, placement, itemId):
        with closing(self.connect()) as db:
            self.check(db, placement, itemId)

    def save(self, item: Item, itemId=None):
        values = (item.name, float(item.startInches), float(item.lengthInches),
                  item.start, item.stop)
        with closing(self.connect()) as db, db:
            # Reserve the write before checking so two admins cannot claim the same LEDs.
            db.execute("BEGIN IMMEDIATE")
            self.check(db, item, itemId)
            if itemId is None:
                itemId = db.execute(
                    "INSERT INTO items (name, startInches, lengthInches, start, stop) "
                    "VALUES (?, ?, ?, ?, ?)", values
                ).lastrowid
            else:
                db.execute(
                    "UPDATE items SET name=?, startInches=?, lengthInches=?, start=?, stop=? "
                    "WHERE id=?", (*values, itemId)
                )
            return dict(db.execute("SELECT * FROM items WHERE id=?", (itemId,)).fetchone())

    def delete(self, itemId):
        with closing(self.connect()) as db, db:
            if not db.execute("DELETE FROM items WHERE id=?", (itemId,)).rowcount:
                raise Conflict("This item no longer exists.")
