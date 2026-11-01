"""Persistent aggregate reservations. No prompts, audio or session IDs are stored."""
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
from uuid import UUID


class BudgetDenied(ValueError):
    pass


class BudgetLedger:
    def __init__(self, path: Path):
        self.path = path.resolve()

    @staticmethod
    def arm(path: Path, caps: dict[str, int], expires_at: datetime):
        if not caps or any(type(value) is not int or value <= 0 for value in caps.values()) or expires_at.tzinfo is None:
            raise ValueError('invalid_budget_configuration')
        if not set(caps) <= {'groq_audio_seconds','groq_requests','gemini_output_tokens','gemini_requests'}:
            raise ValueError('unknown_budget_unit')
        # Explicit operator action only. Never replace an existing ledger.
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript('CREATE TABLE control (version INTEGER, armed INTEGER, expires_at TEXT); CREATE TABLE limits (unit TEXT PRIMARY KEY, cap INTEGER, used INTEGER); CREATE TABLE reservations (id TEXT PRIMARY KEY, charges TEXT);')
            db.execute('INSERT INTO control VALUES (1,1,?)',(expires_at.astimezone(timezone.utc).isoformat(),))
            db.executemany('INSERT INTO limits VALUES (?, ?, 0)',caps.items())
        return BudgetLedger(path)

    @contextmanager
    def connection(self):
        db = None
        try:
            db = sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,timeout=2)
            db.execute('PRAGMA synchronous=FULL')
            yield db
        except (sqlite3.Error, OSError, TypeError, KeyError, IndexError) as exc:
            raise BudgetDenied('budget_unavailable') from None
        finally:
            if db is not None:
                db.close()

    def reserve(self, reservation_id: str, charges: dict[str,int], now: datetime | None = None) -> bool:
        UUID(reservation_id)
        if not charges or any(type(value) is not int or value <= 0 for value in charges.values()):
            raise BudgetDenied('invalid_charge')
        now = now or datetime.now(timezone.utc)
        encoded = json.dumps(charges,sort_keys=True,separators=(',',':'))
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            version,armed,expires = db.execute('SELECT version,armed,expires_at FROM control').fetchone()
            try:
                expiry = datetime.fromisoformat(expires)
            except (ValueError, TypeError):
                raise BudgetDenied('budget_unavailable') from None
            if now.tzinfo is None or expiry.tzinfo is None:
                raise BudgetDenied('budget_unavailable')
            if version != 1 or armed != 1 or now.astimezone(timezone.utc) >= expiry:
                raise BudgetDenied('budget_disarmed')
            prior = db.execute('SELECT charges FROM reservations WHERE id=?',(reservation_id,)).fetchone()
            if prior:
                if prior[0] != encoded:
                    raise BudgetDenied('reservation_conflict')
                return False
            for unit,amount in charges.items():
                updated = db.execute('UPDATE limits SET used=used+? WHERE unit=? AND used+?<=cap',(amount,unit,amount))
                if updated.rowcount != 1:
                    raise BudgetDenied('budget_exhausted')
            db.execute('INSERT INTO reservations VALUES (?,?)',(reservation_id,encoded))
            db.commit()
            return True

    def available(self, charges: dict[str,int], now: datetime | None = None) -> bool:
        try:
            with self.connection() as db:
                version,armed,expires = db.execute('SELECT version,armed,expires_at FROM control').fetchone()
                expiry = datetime.fromisoformat(expires)
                if version != 1 or armed != 1 or expiry.tzinfo is None or (now or datetime.now(timezone.utc)) >= expiry:
                    return False
                limits = {unit:(cap,used) for unit,cap,used in db.execute('SELECT unit,cap,used FROM limits')}
                return all(unit in limits and limits[unit][0]-limits[unit][1]>=amount for unit,amount in charges.items())
        except (BudgetDenied, ValueError, TypeError):
            return False

    def disarm(self):
        with self.connection() as db:
            db.execute('UPDATE control SET armed=0')
            db.commit()
