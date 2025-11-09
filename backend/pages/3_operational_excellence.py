# pages/3_operational_excellence.py
import streamlit as st
from fr_config.connection import get_engine, fetch_df
from calculations.combine_metrics import build_category_payload
import os
import pandas as pd

def app():
    st.header("Operational Excellence")
    engine = get_engine()
    store_col = os.getenv("STORE_COL", "Store")
    txn_table = os.getenv("TXN_TABLE", "dbo.customer_transactions")
    stores_df = fetch_df(engine, f"SELECT DISTINCT {store_col} AS Store FROM {txn_table} ORDER BY {store_col}")
    all_stores = stores_df["Store"].tolist() if stores_df is not None and not stores_df.empty else []
    sel_store = st.sidebar.selectbox("Store (single selection)", options=["ALL"] + all_stores, index=0)
    sel_stores = None if sel_store == "ALL" else [sel_store]

    payload = build_category_payload(engine, sel_stores)
    cat = payload["categories"].get("Operational Excellence", {})
    print(payload)
    for mname, meta in cat.items():
        if mname == "Employee Performance Rating distribution":
            st.subheader(mname)
            records = meta["value"]
            if records:
                df = pd.DataFrame.from_records(records)
                st.dataframe(df, use_container_width=True)
            else:
                st.write("No distribution data available.")
        else:
            st.metric(mname, value=meta["value"] or "N/A", delta="")
