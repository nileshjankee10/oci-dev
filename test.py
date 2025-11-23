#!/usr/bin/env python3
# ~/test_conn_with_pass.py
# Quick ADB thin-mode connect using Easy Connect + wallet password provided inline.
# WARNING: This file contains a plaintext password. Use only for testing.

import oracledb
import os, sys

# --- CONFIGURE BELOW ---
ADB_USER      = "ADMIN"
ADB_PASSWORD  = "NewHeights@2025"   # <--- your password (as requested)
WALLET_DIR    = os.path.expanduser("/home/opc/wallet")
HOST          = "adb.af-johannesburg-1.oraclecloud.com"
# choose one of: demo2o25_tp, demo2o25_high, demo2o25_medium, demo2o25_low
SERVICE_NAME  = "gd8f43e419a0d0f_demo2o25_tp.adb.oraclecloud.com"
RETRY_COUNT   = 20
RETRY_DELAY   = 3
# ------------------------

def main():
    # Build Easy Connect Plus DSN for thin mode with wallet parameters
    # The wallet_location parameter points to the directory that contains cwallet.sso or ewallet.p12
    dsn = (
        f"tcps://{HOST}:1522/{SERVICE_NAME}"
        f"?wallet_location={WALLET_DIR}"
        f"&retry_count={RETRY_COUNT}&retry_delay={RETRY_DELAY}"
        f"&ssl_server_dn_match=true"
    )

    print("DSN:", dsn)
    try:
        # Pass wallet_password explicitly to avoid interactive prompt
        conn = oracledb.connect(user=ADB_USER,
                                password=ADB_PASSWORD,
                                dsn=dsn,
                                wallet_password=ADB_PASSWORD)  # using same password you provided
    except Exception as e:
        print("Connection failed:", type(e).__name__, e)
        sys.exit(2)

    try:
        with conn.cursor() as cur:
            cur.execute("select sys_context('USERENV','SERVICE_NAME') from dual")
            svc = cur.fetchone()
            print("Connected to service:", svc[0] if svc else "(no service returned)")
    finally:
        try:
            conn.close()
        except:
            pass

if __name__ == "__main__":
    main()

