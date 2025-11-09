# pages/2_customer_experience.py
import streamlit as st
from fr_config.connection import get_engine, fetch_df
from calculations.combine_metrics import build_category_payload
import os

def app():
    st.header("Customer Experience & Sentiment")
    st.write("Customer-facing KPIs — reviews and image-derived signals included when available.")

    engine = get_engine()
    store_col = os.getenv("STORE_COL", "Store")
    txn_table = os.getenv("TXN_TABLE", "dbo.customer_transactions")
    stores_df = fetch_df(engine, f"SELECT DISTINCT {store_col} AS Store FROM {txn_table} ORDER BY {store_col}")
    all_stores = stores_df["Store"].tolist() if stores_df is not None and not stores_df.empty else []
    sel_store = st.sidebar.selectbox("Store (single selection)", options=["ALL"] + all_stores, index=0)
    sel_stores = None if sel_store == "ALL" else [sel_store]

    payload = build_category_payload(engine, sel_stores)
    cat = payload["categories"].get("Customer Experience & Sentiment", {})
    print(payload)
    for mname, meta in cat.items():
        st.subheader(mname)
        v = meta["value"]
        src = meta["source"] or "N/A"
        date = meta.get("date", "N/A")
        if v is None:
            st.write(f"Value: N/A  — source: {src}")
        else:
            st.write(f"Value: **{v}**  — source: `{src}`  — timestamp: {date}")
        st.markdown("---")
