#!/usr/bin/env python3
import streamlit as st

# ---------- PAGE CONFIG & SIMPLE THEME ---------- #

st.set_page_config(
    page_title="AI + Data Demo – Autonomous, GenAI & ZESCO",
    layout="wide",
    page_icon="⚡",
)

# Small Redwood-ish top bar styling
st.markdown(
    """
    <style>
    .app-header {
        background: linear-gradient(90deg, #801010, #b83232);
        padding: 0.8rem 1.5rem;
        border-radius: 0 0 12px 12px;
        color: white;
        margin-bottom: 1rem;
    }
    .app-header h1 {
        font-size: 1.4rem;
        margin: 0;
        padding: 0;
    }
    .app-header p {
        font-size: 0.9rem;
        opacity: 0.85;
        margin: 0.1rem 0 0 0;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 0.5rem 1rem;
        border-radius: 999px;
        border: 1px solid rgba(128,0,0,0.1);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- DEFAULTS YOU CAN EASILY CHANGE ---------- #

DEFAULT_TITLE = "AI + Data Demo – Oracle Autonomous & GenAI"
DEFAULT_SUBTITLE = "Vectors, Documents, ZESCO Devices, IoT, Spatial & Graph"
DEFAULT_COUNTRY = "Zambia"
DEFAULT_INDUSTRY = "Utility (ZESCO)"

def main():
    # ---- SIDEBAR: demo settings ---- #
    with st.sidebar:
        st.markdown("### ⚙️ Demo Settings")

        title = st.text_input("Header title", DEFAULT_TITLE)
        subtitle = st.text_input("Subtitle", DEFAULT_SUBTITLE)

        country = st.selectbox(
            "Country context",
            ["Zambia", "Mauritius", "Seychelles", "Zimbabwe", "Multi-country"],
            index=["Zambia", "Mauritius", "Seychelles", "Zimbabwe", "Multi-country"].index(DEFAULT_COUNTRY)
        )

        industry = st.selectbox(
            "Industry focus",
            ["Public Sector", "FSI", "Health", "Insurance", "Utility (ZESCO)", "Multi-industry"],
            index=["Public Sector", "FSI", "Health", "Insurance",
                   "Utility (ZESCO)", "Multi-industry"].index(DEFAULT_INDUSTRY)
        )

        st.markdown("---")
        st.markdown("**Modules**")

        module = st.radio(
            "Choose demo module",
            [
                "1️⃣ Vectors & Documents (Multi-industry)",
                "2️⃣ ZESCO Device Registry",
                "3️⃣ ZESCO Device Docs",
                "4️⃣ ZESCO Device Images",
                "5️⃣ ZESCO Spatial + IoT + Graph",
            ],
            index=0,
        )

        st.markdown("---")
        st.caption("Tip: change header text per event (e.g. *ZESCO OT Workshop*, *ZRA Exec Briefing*).")

    # ---- TOP HEADER ---- #
    st.markdown(
        f"""
        <div class="app-header">
          <h1>{title}</h1>
          <p>{subtitle}</p>
          <p>Context: <b>{country}</b> · <b>{industry}</b></p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---- ROUTE TO MODULE ---- #
    if module.startswith("1️⃣"):
        # Generic vector / doc / image RAG demo (vector2.py)
        try:
            import vector2
            # expecting vector2.main() to exist
            if hasattr(vector2, "main"):
                vector2.main()
            else:
                st.error("vector2.py does not define main(). Please wrap your Streamlit code in a main() function.")
        except Exception as e:
            st.error(f"Could not load vector2 module: {e}")

    elif module.startswith("2️⃣"):
        # ZESCO device registry
        try:
            import zesco_devices
            if hasattr(zesco_devices, "run"):
                zesco_devices.run()
            elif hasattr(zesco_devices, "main"):
                zesco_devices.main()
            else:
                st.error("zesco_devices.py does not define run()/main(). Please wrap your Streamlit code in one of them.")
        except Exception as e:
            st.error(f"Could not load zesco_devices module: {e}")

    elif module.startswith("3️⃣"):
        # ZESCO device docs
        try:
            import zesco_devices_docs
            if hasattr(zesco_devices_docs, "run"):
                zesco_devices_docs.run()
            elif hasattr(zesco_devices_docs, "main"):
                zesco_devices_docs.main()
            else:
                st.error("zesco_devices_docs.py does not define run()/main(). Please wrap your Streamlit code in one of them.")
        except Exception as e:
            st.error(f"Could not load zesco_devices_docs module: {e}")

    elif module.startswith("4️⃣"):
        # ZESCO device images
        try:
            import zesco_devices_images
            if hasattr(zesco_devices_images, "run"):
                zesco_devices_images.run()
            elif hasattr(zesco_devices_images, "main"):
                zesco_devices_images.main()
            else:
                st.error("zesco_devices_images.py does not define run()/main(). Please wrap your Streamlit code in one of them.")
        except Exception as e:
            st.error(f"Could not load zesco_devices_images module: {e}")

    elif module.startswith("5️⃣"):
        # ZESCO Spatial + IoT + Graph
        try:
            import zesco_spatial_iot
            if hasattr(zesco_spatial_iot, "run"):
                zesco_spatial_iot.run()
            elif hasattr(zesco_spatial_iot, "main"):
                zesco_spatial_iot.main()
            else:
                st.error("zesco_spatial_iot.py does not define run()/main(). Please wrap your Streamlit code in one of them.")
        except Exception as e:
            st.error(f"Could not load zesco_spatial_iot module: {e}")


if __name__ == "__main__":
    main()

