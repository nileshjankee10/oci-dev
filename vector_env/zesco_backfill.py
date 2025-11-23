#!/usr/bin/env python3
import os
import math
import random
from datetime import datetime, timedelta

import oracledb
import pandas as pd

# ---------- DB CONNECTION (same as your other apps) ---------- #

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

# ---------- CONFIG: how much history to generate ---------- #

# Number of days of history
DAYS_BACK = 365       # 1 year of data
STEP_HOURS = 1        # resolution per device

# Set to True if you want to wipe previous readings
DO_TRUNCATE = False

# ---------- Helper functions ---------- #

def fetch_devices():
    """Load all devices with their type + site info."""
    with get_conn() as conn:
        df = pd.read_sql("""
            SELECT d.ID, d.DEVICE_NAME, d.DEVICE_TYPE,
                   s.ID AS SITE_ID, s.NAME AS SITE_NAME, s.TYPE AS SITE_TYPE
            FROM ZESCO_DEVICES d
            JOIN ZESCO_SITES s ON d.SITE_ID = s.ID
            ORDER BY d.ID
        """, conn)
    return df

def base_capacity_for_site_type(site_type: str) -> float:
    stype = (site_type or "").lower()
    if "generation" in stype or "power station" in stype:
        return 600.0
    if "hydro" in stype:
        return 200.0
    if "mining" in stype:
        return 150.0
    if "load centre" in stype or "load center" in stype:
        return 120.0
    if "substation" in stype or "transmission" in stype:
        return 80.0
    return 40.0  # default for small sites

def simulate_point(ts: datetime, site_type: str):
    """
    Generate one synthetic reading:
    - load_mw influenced by daily + seasonal + weather
    - temp_c, wind_speed, rain_mm
    - status from load
    """
    # Day / night cycle (peak around 18:00–21:00)
    hour = ts.hour
    daily_factor = 0.6 + 0.4 * math.sin(2 * math.pi * (hour - 18) / 24)

    # Simple yearly seasonality: use day-of-year
    doy = ts.timetuple().tm_yday
    seasonal_factor = 0.7 + 0.3 * math.sin(2 * math.pi * (doy - 200) / 365)

    # Base capacity depends on site type
    base_cap = base_capacity_for_site_type(site_type)

    # Temperature pattern (higher when seasonal_factor high)
    temp_c = 16 + 12 * seasonal_factor + random.uniform(-2, 2)

    # Wind: more variable, but mild correlation to season
    wind_speed = 2 + 4 * abs(math.sin(2 * math.pi * doy / 365)) + random.uniform(-1, 1)
    wind_speed = max(0, wind_speed)

    # Rain: random, but slightly more in part of the year
    rain_chance = 0.3 + 0.4 * max(0, math.sin(2 * math.pi * (doy - 250) / 365))
    rain_mm = 0.0
    if random.random() < rain_chance:
        rain_mm = max(0, random.gauss(5, 7))  # heavy bursts sometimes

    # Load influenced by base, daily pattern, season, and rain (rain slightly reduces load)
    rain_effect = 1.0 - min(rain_mm / 100.0, 0.25)  # up to -25%
    load_mw = base_cap * daily_factor * seasonal_factor * rain_effect
    load_mw *= random.uniform(0.9, 1.1)  # noise

    # Grid parameters
    voltage_kv = 330.0 if base_cap >= 200 else 132.0
    frequency_hz = 50.0 + random.uniform(-0.1, 0.1)

    # Status based on load vs base_cap
    load_ratio = load_mw / (base_cap + 1e-6)
    if load_ratio > 0.9:
        status = "CRITICAL"
    elif load_ratio > 0.75:
        status = "WARNING"
    else:
        status = "OK"

    return {
        "LOAD_MW": max(0.0, load_mw),
        "VOLTAGE_KV": voltage_kv,
        "FREQUENCY_HZ": frequency_hz,
        "TEMP_C": temp_c,
        "WIND_SPEED": wind_speed,
        "RAIN_MM": rain_mm,
        "STATUS": status,
    }

# ---------- Main backfill logic ---------- #

def main():
    devices_df = fetch_devices()
    if devices_df.empty:
        print("No devices found in ZESCO_DEVICES. Please load devices first.")
        return

    print(f"Found {len(devices_df)} devices. Generating history for {DAYS_BACK} days...")

    now = datetime.utcnow()
    start_time = now - timedelta(days=DAYS_BACK)

    with get_conn() as conn:
        cur = conn.cursor()

        if DO_TRUNCATE:
            print("Truncating ZESCO_IOT_READINGS...")
            cur.execute("TRUNCATE TABLE ZESCO_IOT_READINGS")
            conn.commit()

        total_rows = 0
        batch = []
        batch_size = 5000

        current_time = start_time
        while current_time <= now:
            for _, dev in devices_df.iterrows():
                device_id = int(dev["ID"])
                site_type = dev["SITE_TYPE"]

                vals = simulate_point(current_time, site_type)

                batch.append((
                    device_id,
                    current_time,
                    vals["LOAD_MW"],
                    vals["VOLTAGE_KV"],
                    vals["FREQUENCY_HZ"],
                    vals["TEMP_C"],
                    vals["WIND_SPEED"],
                    vals["RAIN_MM"],
                    vals["STATUS"],
                ))

            # Insert batch if big enough
            if len(batch) >= batch_size:
                cur.executemany(
                    """
                    INSERT INTO ZESCO_IOT_READINGS
                      (DEVICE_ID, TS, LOAD_MW, VOLTAGE_KV, FREQUENCY_HZ,
                       TEMP_C, WIND_SPEED, RAIN_MM, STATUS)
                    VALUES
                      (:1, :2, :3, :4, :5, :6, :7, :8, :9)
                    """,
                    batch,
                )
                conn.commit()
                total_rows += len(batch)
                print(f"Inserted {total_rows} rows so far...")
                batch = []

            current_time += timedelta(hours=STEP_HOURS)

        # Final flush
        if batch:
            cur.executemany(
                """
                INSERT INTO ZESCO_IOT_READINGS
                  (DEVICE_ID, TS, LOAD_MW, VOLTAGE_KV, FREQUENCY_HZ,
                   TEMP_C, WIND_SPEED, RAIN_MM, STATUS)
                VALUES
                  (:1, :2, :3, :4, :5, :6, :7, :8, :9)
                """,
                batch,
            )
            conn.commit()
            total_rows += len(batch)

        print(f"Done. Inserted ~{total_rows} rows into ZESCO_IOT_READINGS.")

if __name__ == "__main__":
    main()

