# pages/1_sales_commercial.py
import streamlit as st
from fr_config.connection import get_engine, fetch_df
from calculations.combine_metrics import build_category_payload
from calculations.calcuate_metrics import compute_monthly_kpis
import os,math

def app():
    st.header("Sales & Commercial Performance")
    st.write("Business-impact KPIs. Data comes ONLY from sources marked in the matrix.")

    engine = get_engine()
    # store selector
    store_col = os.getenv("STORE_COL", "Store")
    txn_table = os.getenv("TXN_TABLE", "dbo.customer_transactions")
    stores_df = fetch_df(engine, f"SELECT DISTINCT {store_col} AS Store FROM {txn_table} ORDER BY {store_col}")
    all_stores = stores_df["Store"].tolist() if stores_df is not None and not stores_df.empty else []
    sel_stores = st.sidebar.multiselect("Stores (leave empty for ALL)", options=all_stores, default=[])
    
    kpis = compute_monthly_kpis(engine, sel_stores or None)
    if kpis is None:
        st.warning("No data found to determine the latest month.")
        st.stop()
    
    labels = kpis["labels"]
    cur = kpis["current"]
    prev = kpis["previous"]
    
    # Helper to format numbers and deltas
    def fmt_money(x):
        return "₹{:,.0f}".format(x) if x is not None else "-"
    
    def fmt_float(x, decimals=2):
        return (f"{x:,.{decimals}f}" if x is not None else "-")
    
    def pct_delta(cur_v, prev_v):
        if prev_v in (None, 0) or cur_v is None:
            return None
        try:
            return 100.0 * (float(cur_v) - float(prev_v)) / float(prev_v)
        except Exception:
            return None
    
    # EFFECT KPIs
    st.subheader(f"Effect KPIs - {labels['latest']} (vs {labels['prev']})")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Sales", fmt_money(cur['TotalSales']),
                delta=(f"{pct_delta(cur['TotalSales'], prev['TotalSales']):+.1f}%" if pct_delta(cur['TotalSales'], prev['TotalSales']) is not None else "N/A"))
    with col2:
        st.metric("Average Transaction Value", fmt_money(cur['AverageTransactionValue']),
                delta=(f"{pct_delta(cur['AverageTransactionValue'], prev['AverageTransactionValue']):+.1f}%" if pct_delta(cur['AverageTransactionValue'], prev['AverageTransactionValue']) is not None else "N/A"))
    with col3:
        st.metric("Items per Basket", fmt_float(cur['ItemsPerBasket']),
                delta=(f"{pct_delta(cur['ItemsPerBasket'], prev['ItemsPerBasket']):+.1f}%" if pct_delta(cur['ItemsPerBasket'], prev['ItemsPerBasket']) is not None else "N/A"))
    with col4:
        st.metric("Unique Customer Count", f"{int(cur['UniqueCustomers']):,}",
                delta=(f"{pct_delta(cur['UniqueCustomers'], prev['UniqueCustomers']):+.1f}%" if pct_delta(cur['UniqueCustomers'], prev['UniqueCustomers']) is not None else "N/A"))
    
    col5, col6, col7, col8 = st.columns(4)
    with col5:
        st.metric("New Customer Count", f"{int(cur['NewCustomers']):,}",
                delta=(f"{pct_delta(cur['NewCustomers'], prev['NewCustomers']):+.1f}%" if pct_delta(cur['NewCustomers'], prev['NewCustomers']) is not None else "N/A"))
    with col6:
        st.metric("NLP Sentiment Score of Reviews", fmt_float(cur['SentimentScore'], 3),
                delta=(f"{pct_delta(cur['SentimentScore'], prev['SentimentScore']):+.1f}%" if pct_delta(cur['SentimentScore'], prev['SentimentScore']) is not None else "N/A"))
    with col7:
        st.metric("Sales per Labor Hour", fmt_money(cur['SalesPerLaborHour']),
                delta=(f"{pct_delta(cur['SalesPerLaborHour'], prev['SalesPerLaborHour']):+.1f}%" if pct_delta(cur['SalesPerLaborHour'], prev['SalesPerLaborHour']) is not None else "N/A"))
    with col8:
        st.metric("Transactions per Labor Hour", fmt_float(cur['TransactionsPerLaborHour']),
                delta=(f"{pct_delta(cur['TransactionsPerLaborHour'], prev['TransactionsPerLaborHour']):+.1f}%" if pct_delta(cur['TransactionsPerLaborHour'], prev['TransactionsPerLaborHour']) is not None else "N/A"))
    
    # CAUSE KPIs
    st.subheader(f"Cause KPIs - {labels['latest']} (vs {labels['prev']})")

    # Row 1: Only Labor Coverage metric
    col9 = st.columns(1)[0]
    with col9:
        cov = cur['CoverageIndex']
        cov_prev = prev['CoverageIndex']
        st.metric(
            "Labor Coverage vs Demand Curve (Coverage Index)",
            f"{(cov*100.0):.1f}%" if cov is not None else "-",
            delta=(f"{pct_delta(cov, cov_prev):+.1f}%" if pct_delta(cov, cov_prev) is not None else "N/A")
        )

    # Row 2: Table on a new line
    st.markdown("### Employee Performance Rating distribution (current vs last month)")
    dist = kpis["distribution"].copy()
    if dist is not None and not dist.empty:
        dist["Rating"] = dist["Rating"].fillna("(Unknown)")
        dist = dist.rename(columns={
            "Cnt_Cur": "Current Count",
            "Pct_Cur": "Current %",
            "Cnt_Prev": "Prev Count",
            "Pct_Prev": "Prev %"
        })
        if "Current %" in dist.columns and "Prev %" in dist.columns:
            dist["Δ% vs Prev"] = dist.apply(
                lambda r: (r["Current %"] - r["Prev %"]) if (not math.isnan(r["Prev %"])) else None, axis=1
            )
        st.dataframe(dist, use_container_width=True)
    else:
        st.info("No active employees found in the latest month for the selected stores.")
    
    st.caption("Tip: Use the sidebar to filter by stores; KPIs recalc for the latest month present in the filtered data.")
