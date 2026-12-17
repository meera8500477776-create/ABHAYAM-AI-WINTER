"""Phase 2.4 migration, retention, backup and concurrency tests."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

from backend.phase2.db import Database, InputError, MAX_HISTORY
from backend.phase2.migrations import CURRENT_VERSION, DEFAULT_RETENTION_DAYS, MigrationError
from backend.phase2.maintenance import backup, restore, BackupError


def alert(score=0.9, source="simulation"):
    return {"event": "doorbell", "score": score, "source": source}


def make_legacy(path):
    """An unversioned database matching what Phase 2.1–2.3 created."""
    conn = sqlite3.connect(path)
    conn.executescript("""
      CREATE TABLE alerts (
        id TEXT PRIMARY KEY, event TEXT NOT NULL, score REAL NOT NULL,
        source TEXT NOT NULL, created_at INTEGER NOT NULL,
        acknowledged INTEGER NOT NULL DEFAULT 0
      );
      CREATE INDEX alerts_recent ON alerts(created_at DESC,id DESC);
      CREATE TABLE settings (
        key TEXT PRIMARY KEY, value INTEGER NOT NULL CHECK(value IN(0,1))
      );
      INSERT INTO settings(key,value) VALUES('high_contrast',1);
      INSERT INTO settings(key,value) VALUES('large_text',0);
      INSERT INTO settings(key,value) VALUES('vibration',0);
    """)
    uid=str(uuid.uuid4())
    conn.execute("INSERT INTO alerts VALUES(?,?,?,?,?,?)",
                 (uid,"car_horn",0.82,"simulation",int(time.time()),1))
    conn.commit()
    conn.close()
    return uid


def test_new_db_schema_version_and_default(tmp_path):
    db=Database(tmp_path/"new.sqlite3")
    assert db.get_retention_days()==DEFAULT_RETENTION_DAYS
    with db._connect() as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0]==CURRENT_VERSION


def test_legacy_upgrade_preserves_alerts_settings_and_acknowledgements(tmp_path):
    path=tmp_path/"legacy.sqlite3"
    uid=make_legacy(path)
    db=Database(path)
    found=db.alerts()
    assert len(found)==1
    assert found[0]["id"]==uid
    assert found[0]["acknowledged"] is True
    assert db.settings()["high_contrast"] is True
    assert db.get_retention_days()==30


def test_migrations_idempotent(tmp_path):
    path=tmp_path/"stable.sqlite3"
    db=Database(path)
    ident=db.add_alert(alert())["id"]
    for _ in range(4):
        same=Database(path)
        assert same.get_retention_days()==30
        assert same.alerts()[0]["id"]==ident


def test_future_schema_is_refused_without_downgrade(tmp_path):
    path=tmp_path/"future.sqlite3"
    with sqlite3.connect(path) as conn:
        conn.execute("PRAGMA user_version=999")
    with pytest.raises(MigrationError):
        Database(path)
    with sqlite3.connect(path) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0]==999


def test_partial_legacy_schema_is_refused(tmp_path):
    path=tmp_path/"partial.sqlite3"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE alerts(id TEXT)")
    with pytest.raises(MigrationError):
        Database(path)


@pytest.mark.parametrize("invalid",[0,-1,366,1.5,None,True,"30",float("nan")])
def test_retention_rejects_invalid_input(tmp_path,invalid):
    db=Database(tmp_path/"test.sqlite3")
    with pytest.raises(InputError):
        db.set_retention_days(invalid)


def test_retention_setting_survives_restart(tmp_path):
    path=tmp_path/"policy.sqlite3"
    db=Database(path)
    assert db.set_retention_days(7)==7
    assert Database(path).get_retention_days()==7


def test_expired_alerts_deleted_and_preferences_preserved(tmp_path):
    db=Database(tmp_path/"expire.sqlite3")
    keep=db.add_alert(alert())["id"]
    old=db.add_alert(alert())["id"]
    now=int(time.time())
    with db._connect() as conn:
        conn.execute("UPDATE alerts SET created_at=? WHERE id=?", (now-32*86400,old))
    db.save_settings({"high_contrast":True,"large_text":False,"vibration":False})
    assert db.cleanup(now=now)==1
    assert [item["id"] for item in db.alerts()]==[keep]
    assert db.settings()["high_contrast"] is True


def test_retention_boundary_is_inclusive(tmp_path):
    db=Database(tmp_path/"boundary.sqlite3")
    item=db.add_alert(alert())["id"]
    now=int(time.time())
    with db._connect() as conn:
        conn.execute("UPDATE alerts SET created_at=? WHERE id=?", (now-30*86400,item))
    assert db.cleanup(now=now)==0
    assert db.alerts()[0]["id"]==item


def test_shorter_retention_prunes_immediately(tmp_path):
    db=Database(tmp_path/"short.sqlite3")
    target=db.add_alert(alert())["id"]
    with db._connect() as conn:
        conn.execute("UPDATE alerts SET created_at=? WHERE id=?", (int(time.time())-5*86400,target))
    db.set_retention_days(2)
    assert db.alerts()==[]


def test_cleanup_bad_time_rejected(tmp_path):
    db=Database(tmp_path/"db.sqlite3")
    for bad in [-1,1.2,True,None]:
        if bad is None:
            continue
        with pytest.raises(InputError):
            db.cleanup(now=bad)


def test_backup_and_restore_round_trip(tmp_path):
    path=tmp_path/"source.sqlite3"
    db=Database(path)
    created=db.add_alert(alert(source="local_model"))
    db.save_settings({"high_contrast":True,"large_text":False,"vibration":True})
    db.set_retention_days(12)
    dest=backup(path,tmp_path/"backup.sqlite3")
    recovered=restore(dest,tmp_path/"restored.sqlite3")
    other=Database(recovered)
    assert other.alerts()[0]["id"]==created["id"]
    assert other.settings()["high_contrast"] is True
    assert other.settings()["vibration"] is True
    assert other.get_retention_days()==12


def test_backup_cannot_overwrite_existing_target(tmp_path):
    path=tmp_path/"source.sqlite3"
    Database(path)
    destination=tmp_path/"existing.sqlite3"
    destination.write_text("KEEP THIS")
    with pytest.raises(BackupError):
        backup(path,destination)
    assert destination.read_text()=="KEEP THIS"


def test_restore_never_overwrites_database(tmp_path):
    source=tmp_path/"source.sqlite3"
    Database(source)
    copy=backup(source,tmp_path/"copy.sqlite3")
    existing=tmp_path/"already.sqlite3"
    existing.write_text("DO NOT REPLACE")
    with pytest.raises(BackupError):
        restore(copy,existing)
    assert existing.read_text()=="DO NOT REPLACE"


def test_corrupt_restore_does_not_create_destination(tmp_path):
    bad=tmp_path/"corrupt.sqlite3"
    bad.write_bytes(b"NOT A SQLITE DATABASE")
    output=tmp_path/"restored.sqlite3"
    with pytest.raises(BackupError):
        restore(bad,output)
    assert not output.exists()


def test_restore_legacy_backup_upgrades_copy_not_original(tmp_path):
    legacy=tmp_path/"legacy.sqlite3"
    uid=make_legacy(legacy)
    restored=restore(legacy,tmp_path/"upgraded.sqlite3")
    assert Database(restored).alerts()[0]["id"]==uid
    with sqlite3.connect(legacy) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0]==0


def test_existing_backup_not_modified_by_restore(tmp_path):
    source=tmp_path/"original.sqlite3"
    Database(source)
    path=backup(source,tmp_path/"backup.sqlite3")
    before=path.read_bytes()
    restore(path,tmp_path/"another.sqlite3")
    assert path.read_bytes()==before


def test_backup_missing_source_rejected(tmp_path):
    with pytest.raises(BackupError):
        backup(tmp_path/"not-here.sqlite3",tmp_path/"target.sqlite3")


def test_concurrent_alert_writes_never_corrupt_db(tmp_path):
    db=Database(tmp_path/"multi.sqlite3")
    def write(i):
        return db.add_alert(alert(score=(i%90+10)/100))["id"]
    with ThreadPoolExecutor(max_workers=8) as pool:
        ids=list(pool.map(write,range(65)))
    assert len(ids)==len(set(ids))==65
    assert len(db.alerts(limit=100))==65
    with db._connect() as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0]=="ok"


def test_bounded_retention_even_after_many_inserts(tmp_path):
    db=Database(tmp_path/"bounded.sqlite3")
    for _ in range(MAX_HISTORY+5):
        db.add_alert(alert())
    with db._connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]==MAX_HISTORY
