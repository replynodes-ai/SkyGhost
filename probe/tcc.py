"""Throwaway CI Mac only: let the app under test see and control this VM."""
import sqlite3, sys, time
client = sys.argv[1]
db = sqlite3.connect("/Library/Application Support/com.apple.TCC/TCC.db")
cols = [r[1] for r in db.execute("pragma table_info(access)")]
print(cols)
base = {"client": client, "client_type": 0, "auth_value": 2, "auth_reason": 4, "auth_version": 1,
        "indirect_object_identifier": "UNUSED", "flags": 0, "last_modified": int(time.time()),
        "indirect_object_identifier_type": 0, "boot_uuid": "UNUSED", "last_reminded": int(time.time())}
for svc in ("kTCCServiceScreenCapture", "kTCCServiceAccessibility", "kTCCServicePostEvent", "kTCCServiceListenEvent"):
    row = {k: v for k, v in dict(base, service=svc).items() if k in cols}
    db.execute(f"insert or replace into access ({','.join(row)}) values ({','.join('?' * len(row))})", list(row.values()))
db.commit()
print(db.execute("select service, client, auth_value from access where client=?", (client,)).fetchall())
