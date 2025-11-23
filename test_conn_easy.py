import os, oracledb

USER = os.environ.get("ADB_USER","ADMIN")
PWD  = os.environ.get("ADB_PASS","YourAdminPasswordHere")
WLT  = os.path.expanduser(os.environ.get("ADB_CFG","~/wallet"))

# from your tnsnames.ora (service_name=..._demo2o25_tp.adb.oraclecloud.com)
SERVICE = "gd8f43e419a0d0f_demo2o25_tp.adb.oraclecloud.com"
HOST    = "adb.af-johannesburg-1.oraclecloud.com"

# Easy Connect Plus string for THIN mode with wallet
DSN = (
  f"tcps://{HOST}:1522/{SERVICE}"
  f"?wallet_location={WLT}"
  f"&retry_count=20&retry_delay=3"
  f"&ssl_server_dn_match=true"
)

print("Using DSN:", DSN)
conn = oracledb.connect(user=USER, password=PWD, dsn=DSN)
with conn.cursor() as cur:
    cur.execute("select sys_context('USERENV','SERVICE_NAME') from dual")
    print("Connected to:", cur.fetchone()[0])
