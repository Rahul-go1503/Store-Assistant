import streamlit as st
from dotenv import load_dotenv
import os

load_dotenv()
st.set_page_config(page_title="Retail AI - Category KPI Hub", layout="wide")
st.title("Retail AI — Category KPI Hub")


st.sidebar.header("Navigation")
pages = {
    "Sales & Commercial Performance": "pages.1_sales_commercial",
    "Customer Experience & Sentiment": "pages.2_customer_experience",
    "Operational Excellence": "pages.3_operational_excellence",
    "Store Environment": "pages.4_store_environment",
    "Insights Agent": "pages.5_insights_agent"
}
choice = st.sidebar.radio("Choose page", list(pages.keys()))

# dynamic import of pages
page_module = pages[choice]
try:
    module = __import__(page_module, fromlist=["*"])
    module.app()
except Exception as e:
    st.error(f"Failed to load page {choice}: {e}")

