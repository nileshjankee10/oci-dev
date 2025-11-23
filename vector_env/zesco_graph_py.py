#!/usr/bin/env python3
import os
import math
from collections import defaultdict, deque

import oracledb
import pandas as pd
import streamlit as st

# ---------------- DB CONNECTION (same style as your other apps) ---------------- #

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

# ---------------- Data fetch helpers ---------------- #

def fetch_sites():
    with get_conn() as conn:
        df = pd.read_sql("SELECT ID, NAME, TYPE, LAT, LNG FROM ZESCO_SITES", conn)
    return df

def fetch_lines():
    with get_conn() as conn:
        df = pd.read_sql("""
            SELECT ID, FROM_SITE_ID, TO_SITE_ID, VOLTAGE_KV, LENGTH_KM
            FROM ZESCO_TRANSMISSION_LINES
        """, conn)
    return df

# ---------------- Basic graph utilities (Python side) ---------------- #

def build_adjacency(lines_df: pd.DataFrame):
    """
    Build an undirected adjacency list from ZESCO_TRANSMISSION_LINES.
    Returns: dict[int, set[int]]
    """
    adj = defaultdict(set)
    for _, r in lines_df.iterrows():
        f = int(r["FROM_SITE_ID"])
        t = int(r["TO_SITE_ID"])
        if f == t:
            continue
        adj[f].add(t)
        adj[t].add(f)
    return adj

def capacity_for_site_type(site_type: str) -> float:
    """
    Very simple, demo-only mapping of site type to nominal capacity (MW).
    """
    stype = (site_type or "").lower()
    if "generation" in stype or "power station" in stype:
        return 800.0
    if "hydro" in stype:
        return 200.0
    if "mining" in stype:
        return 150.0
    if "load centre" in stype or "load center" in stype:
        return 100.0
    if "substation" in stype or "transmission" in stype:
        return 50.0
    return 30.0  # default small site

def compute_degrees(adj):
    """
    Returns a list of (site_id, degree) sorted descending by degree.
    """
    degrees = [(sid, len(neigh)) for sid, neigh in adj.items()]
    degrees.sort(key=lambda x: x[1], reverse=True)
    return degrees

def shortest_path(adj, start_id: int, end_id: int):
    """
    Simple BFS shortest path in hops between two sites.
    Returns list of IDs or None if no path.
    """
    if start_id == end_id:
        return [start_id]
    visited = {start_id}
    parent = {start_id: None}
    q = deque([start_id])

    while q:
        cur = q.popleft()
        for nb in adj.get(cur, []):
            if nb not in visited:
                visited.add(nb)
                parent[nb] = cur
                if nb == end_id:
                    # reconstruct
                    path = [end_id]
                    while parent[path[-1]] is not None:
                        path.append(parent[path[-1]])
                    path.reverse()
                    return path
                q.append(nb)
    return None

def outage_impact(adj, sites_df: pd.DataFrame, start_id: int, max_depth: int = 2):
    """
    BFS from start_id up to max_depth hops, returning a DataFrame of impacted sites
    with estimated capacity and role (FAILED / IMPACTED).
    """
    visited_depth = {start_id: 0}
    q = deque([start_id])

    while q:
        cur = q.popleft()
        depth = visited_depth[cur]
        if depth >= max_depth:
            continue
        for nb in adj.get(cur, []):
            if nb not in visited_depth:
                visited_depth[nb] = depth + 1
                q.append(nb)

    sites_idx = sites_df.set_index("ID")
    rows = []
    total_cap = 0.0

    for sid, depth in visited_depth.items():
        if sid not in sites_idx.index:
            continue
        srow = sites_idx.loc[sid]
        name = srow["NAME"]
        stype = srow["TYPE"]
        cap = capacity_for_site_type(stype)
        role = "FAILED" if depth == 0 else "IMPACTED"
        total_cap += cap
        rows.append({
            "SITE_ID": sid,
            "SITE_NAME": name,
            "SITE_TYPE": stype,
            "ROLE": role,
            "DEPTH_HOPS": depth,
            "EST_CAPACITY_MW": cap,
        })

    df = pd.DataFrame(rows)
    df = df.sort_values(["ROLE", "DEPTH_HOPS", "SITE_NAME"])
    return df, total_cap

# ---------------- Streamlit UI ---------------- #

def main():
    st.set_page_config(page_title="ZESCO Graph Analysis (Python)", layout="wide")
    st.title("⚡ ZESCO Grid – Graph Analysis in Python (Autonomous Data)")

    st.markdown(
        """
        This app uses **ZESCO_SITES** and **ZESCO_TRANSMISSION_LINES** from Oracle Autonomous
        to perform graph analysis *purely in Python*:
        - Critical sites by connectivity (degree)
        - Shortest paths between substations
        - Outage impact (BFS with estimated MW at risk)
        """
    )

    # Load data
    sites_df = fetch_sites()
    lines_df = fetch_lines()

    if sites_df.empty or lines_df.empty:
        st.error("ZESCO_SITES or ZESCO_TRANSMISSION_LINES is empty. Please load dummy data first.")
        return

    adj = build_adjacency(lines_df)

    # Overview
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Sites (vertices)", len(sites_df))
    with c2:
        st.metric("Lines (edges)", len(lines_df))
    with c3:
        st.metric("Graph nodes in adjacency", len(adj))

    st.markdown("---")

    mode = st.radio(
        "Choose analysis",
        ["Overview & Topology",
         "Critical Sites (Degree)",
         "Shortest Path Between Sites",
         "Outage Impact Scenario"],
        index=0,
    )

    # Map site_id -> name and type
    sites_idx = sites_df.set_index("ID")

    # ---- Mode 1: Overview ----
    if mode == "Overview & Topology":
        st.subheader("🧩 Overall Topology")

        degrees = compute_degrees(adj)
        rows = []
        for sid, deg in degrees:
            if sid in sites_idx.index:
                name = sites_idx.loc[sid]["NAME"]
                stype = sites_idx.loc[sid]["TYPE"]
            else:
                name = f"Unknown {sid}"
                stype = None
            rows.append({
                "SITE_ID": sid,
                "SITE_NAME": name,
                "SITE_TYPE": stype,
                "DEGREE": deg,
                "EST_CAPACITY_MW": capacity_for_site_type(stype),
            })
        deg_df = pd.DataFrame(rows)

        st.write("**Top 10 most connected sites (by degree):**")
        st.dataframe(deg_df.head(10), use_container_width=True)

        st.markdown(
            """
            **How to explain this in a demo:**

            - *Each ZESCO site is a vertex; each transmission line is an edge.*
            - *Degree shows how many lines terminate at a site – a proxy for how critical it is.*
            - *This logic can run in Python (like here) or in Autonomous using Graph features.*
            """
        )

    # ---- Mode 2: Critical Sites ----
    elif mode == "Critical Sites (Degree)":
        st.subheader("🏛️ Critical Sites by Connectivity")

        degrees = compute_degrees(adj)
        rows = []
        for sid, deg in degrees:
            if sid in sites_idx.index:
                row = sites_idx.loc[sid]
                name = row["NAME"]
                stype = row["TYPE"]
            else:
                name = f"Unknown {sid}"
                stype = None
            cap = capacity_for_site_type(stype)
            rows.append({
                "SITE_ID": sid,
                "SITE_NAME": name,
                "SITE_TYPE": stype,
                "DEGREE": deg,
                "EST_CAPACITY_MW": cap,
            })

        df = pd.DataFrame(rows).sort_values(["DEGREE", "EST_CAPACITY_MW"], ascending=[False, False])
        st.dataframe(df, use_container_width=True)

        st.markdown(
            """
            These are good candidates for:
            - **Monitoring priorities** (IoT sensors, predictive maintenance)
            - **N-1 contingency planning**
            - **Graph-based vulnerability analysis** (in Autonomous Graph)
            """
        )

    # ---- Mode 3: Shortest Path ----
    elif mode == "Shortest Path Between Sites":
        st.subheader("🧭 Shortest Path in Hops")

        name_list = sites_df.sort_values("NAME")["NAME"].tolist()
        name_to_id = dict(zip(sites_df["NAME"], sites_df["ID"]))

        c1, c2 = st.columns(2)
        with c1:
            start_name = st.selectbox("From site", name_list, key="sp_start")
        with c2:
            end_name = st.selectbox("To site", name_list, key="sp_end")

        if st.button("Compute Shortest Path"):
            start_id = int(name_to_id[start_name])
            end_id = int(name_to_id[end_name])

            path_ids = shortest_path(adj, start_id, end_id)
            if path_ids is None:
                st.error("No path found between these sites in the current graph.")
            else:
                path_names = [sites_idx.loc[sid]["NAME"] if sid in sites_idx.index else f"Unknown {sid}"
                              for sid in path_ids]
                st.success(f"Shortest path length: **{len(path_ids) - 1} hops**")
                st.write(" → ".join(path_names))

                st.markdown(
                    """
                    **Demo narrative:**  
                    This is the minimal number of grid hops between two substations.
                    In Autonomous Graph, the same pattern can be expressed using `GRAPH_TABLE`
                    and visualized in Graph Studio.
                    """
                )

    # ---- Mode 4: Outage Impact ----
    elif mode == "Outage Impact Scenario":
        st.subheader("💥 Outage Impact (BFS)")

        site_names = sites_df.sort_values("NAME")["NAME"].tolist()
        name_to_id = dict(zip(sites_df["NAME"], sites_df["ID"]))

        c1, c2 = st.columns(2)
        with c1:
            fault_site_name = st.selectbox("Failed site", site_names)
        with c2:
            depth = st.slider("Propagation depth (hops)", min_value=1, max_value=4, value=2)

        if st.button("Simulate Outage Impact"):
            start_id = int(name_to_id[fault_site_name])
            impact_df, total_cap = outage_impact(adj, sites_df, start_id, max_depth=depth)

            if impact_df.empty:
                st.info("No impacted sites for this scenario.")
            else:
                st.write(
                    f"Outage at **{fault_site_name}** potentially involves **{len(impact_df)}** sites "
                    f"(FAILED + IMPACTED) with estimated **{total_cap:.1f} MW** at risk."
                )
                st.dataframe(impact_df, use_container_width=True)

                st.markdown(
                    """
                    **How to talk through this:**

                    - *We treat the ZESCO grid as a graph and run a BFS (breadth-first search) from the failed site.*
                    - *Each hop is one transmission step; depth controls how far the failure may propagate.*
                    - *We overlay a rough capacity estimate per site type to quantify MW at risk.*
                    - *Exactly the same logic can be modeled with Oracle Graph in Autonomous and surfaced in Graph Studio or OAC.*
                    """
                )


if __name__ == "__main__":
    main()

