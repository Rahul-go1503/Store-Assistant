# pages/5_insights_agent.py
import streamlit as st
import os
from fr_config.connection import get_engine, fetch_df
from calculations.combine_metrics import build_category_payload
import openai

def _init_openai():
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    key = os.getenv("AZURE_OPENAI_API_KEY")
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", None)
    if not endpoint or not key or not deployment:
        raise RuntimeError("Set AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_KEY and AZURE_OPENAI_DEPLOYMENT env vars.")
    openai.api_type = os.getenv("OPENAI_API_TYPE")
    openai.api_base = endpoint
    openai.api_version = os.getenv("AZURE_OPENAI_API_VERSION")
    openai.api_key = key
    return deployment

def app():
    st.header("Insights Agent — Ask for a store-level explanation")
    st.write("Ask the LLM about KPIs for the selected store and it will use the latest metric values to compose an explanation.")

    engine = get_engine()
    store_col = os.getenv("STORE_COL", "Store")
    txn_table = os.getenv("TXN_TABLE", "dbo.customer_transactions")
    stores_df = fetch_df(engine, f"SELECT DISTINCT {store_col} AS Store FROM {txn_table} ORDER BY {store_col}")
    all_stores = stores_df["Store"].tolist() if stores_df is not None and not stores_df.empty else []
    sel_store = st.selectbox("Store", options=["ALL"] + all_stores, index=0)
    sel_stores = None if sel_store == "ALL" else [sel_store]

    payload = build_category_payload(engine, sel_stores)
    prompt_store = sel_store if sel_store != "ALL" else "the portfolio"

    user_q = st.text_area("Ask a question (e.g. Why did Total Sales drop this month?)", value="", height=120)
    if st.button("Get Insight"):
        try:
            deployment = _init_openai()
            # Build context snippet with top metrics
            context_lines = []
            for cat, metrics in payload["categories"].items():
                context_lines.append(f"=== {cat} ===")
                for mname, meta in metrics.items():
                    context_lines.append(f"{mname}: {meta.get('value')} (source={meta.get('source')})")
            context = "\n".join(context_lines)
            system = f"You are a helpful retail analyst. Use the context below for answering user questions. Context for {prompt_store}:\n\n{context}\n\nAnswer in concise bullets and, if appropriate, suggest next steps."
            # call azure openai chat completion
            resp = openai.ChatCompletion.create(
                engine=deployment,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_q}
                ],
                max_tokens=512,
                temperature=0.0,
            )
            out = resp.choices[0].message.content
            st.markdown("**Insight**")
            st.write(out)
        except Exception as e:
            st.error(f"Insight generation failed: {e}")
