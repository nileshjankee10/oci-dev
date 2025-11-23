import os, oracledb

# Thin mode is default; no Instant Client needed.
# Point to the wallet directory with config_dir so the driver finds tnsnames.ora & cwallet.sso
USER = os.environ.get("ADB_USER", "ADMIN")
PWD  = os.environ.get("ADB_PASS", "NewHeights@2025")
DSN  = os.environ.get("ADB_DSN",  "demo2o25_high")   # must match an alias in ~/wallet/tnsnames.ora
CFG  = os.environ.get("ADB_CFG",  os.path.expanduser("~/wallet"))

print("Using config_dir:", CFG)
with oracledb.connect(user=USER, password=PWD, dsn=DSN, config_dir=CFG) as conn:
    with conn.cursor() as cur:
        cur.execute("select sys_context('USERENV','SERVICE_NAME') from dual")
        print("Connected to:", cur.fetchone()[0])
