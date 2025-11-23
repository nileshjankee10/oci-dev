#!/usr/bin/env python3
# Clears all feedback data before the event starts
import oracledb, os

# ---- DB Connection ----
ADB_USER      = "ADMIN"
ADB_PASSWORD  = "NewHeights@2025"
WALLET_DIR    = os.path.expanduser("/home/opc/wallet")
HOST          = "adb.af-johannesburg-1.oraclecloud.com"
SERVICE_NAME  = "gd8f43e419a0d0f_demo2o25_tp.adb.oraclecloud.com"

DSN = (
    f"tcps://{HOST}:1522/{SERVICE_NAME}"
    f"?wallet_location={WALLET_DIR}"
    f"&retry_count=20&retry_delay=3&ssl_server_dn_match=true"
)

def get_conn():
    return oracledb.connect(
        user=ADB_USER,
        password=ADB_PASSWORD,
        dsn=DSN,
        wallet_password=ADB_PASSWORD
    )

# ---- Truncate all feedback tables ----
with get_conn() as conn:
    with conn.cursor() as cur:
        print("Clearing all feedback data...\n")
        for tbl in ["EVENT_FEEDBACK_TOPIC_SCORES", "EVENTSENTIMENTANALYSIS", "EVENT_FEEDBACK"]:
            try:
                cur.execute(f"TRUNCATE TABLE {tbl}")
                print(f"✓ Cleared table: {tbl}")
            except oracledb.DatabaseError as e:
                print(f"⚠️ Could not clear {tbl}: {e}")
    conn.commit()

print("\n✅ All done! Tables are now empty and ready for new feedback.")

