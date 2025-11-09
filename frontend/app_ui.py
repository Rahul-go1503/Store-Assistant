import streamlit as st
import requests
import json
import pandas as pd

# ---------------------------
# CONFIG
# ---------------------------
st.set_page_config(
    page_title="Accordion Hackathon",
    page_icon="https://cdn3.iconfinder.com/data/icons/artificial-intelligence-1-2-1/1024/Artificial_intelligence-10-1024.png",
    layout="wide"
)

url = "http://127.0.0.1:5000/query"
headers = {'Content-Type': 'application/json'}

# ---------------------------
# METRICS MATRIX
# ---------------------------
metrics_source = {
    "Total Sales": ["Structured Data"],
    "Average Transaction Value (ATV)": ["Structured Data"],
    "Units per Transaction (UPT)": ["Structured Data"],
    "Queue Length (Avg / P95)": ["Images/Videos"],
    "Sales per Labor Hour (SPLH)": ["Structured Data"],
    "Product Availability (Out-of-Stock Rate)": ["Images/Videos", "Reviews"],
    "Cleanliness Compliance": ["Images/Videos", "Reviews"],
    "Customer Sentiment": ["Structured Data", "Reviews"],
    "Staff behaviour": ["Reviews"],
    "Wait Time": ["Images/Videos", "Reviews"],
    "Price Perception": ["Reviews"],
    "Parking Availability": ["Reviews"],
    "Product Misplacement": ["Images/Videos"],
    "Product Grouping": ["Images/Videos"],
    "Area Congestion": ["Images/Videos"],
    "Staff Availability": ["Images/Videos", "Reviews"],
}

# ---------------------------
# STORE LIST & DUMMY REVIEW SCORES
# ---------------------------
stores = ["Overall", "Store1", "Store2", "Store3", "Store4", "Store5"]

review_only_metrics = [
    "Product Availability (Out-of-Stock Rate)",
    "Cleanliness Compliance",
    "Customer Sentiment",
    "Staff behaviour",
    "Wait Time",
    "Price Perception",
    "Parking Availability",
    "Staff Availability"
]

# Only review-based metrics get nonzero dummy values
dummy_data = {}
for store in stores:
    dummy_data[store] = {}
    for metric in metrics_source.keys():
        if metric in review_only_metrics:
            dummy_data[store][metric] = {
                "score": int(60 + 20 * (hash(store + metric) % 10) / 10),  # random-ish dummy value 60-80
                "source": metrics_source[metric],
            }
        else:
            dummy_data[store][metric] = {
                "score": 0,
                "source": metrics_source[metric],
            }

# ---------------------------
# SIDEBAR: STORE + WEIGHTAGES
# ---------------------------
st.sidebar.header("🏪 Store & Metric Settings")

selected_store = st.sidebar.selectbox("Select Store", stores, index=0)
st.sidebar.markdown("---")

st.sidebar.subheader("Adjust Metric Weightages")
weights = {}
for metric in metrics_source.keys():
    weights[metric] = st.sidebar.slider(metric, 0.0, 1.0, 0.1, 0.05)
# Normalize weights
total_weight = sum(weights.values()) or 1
weights = {k: v / total_weight for k, v in weights.items()}

# ---------------------------
# SCORECARD
# ---------------------------
st.title(f"Sainsbury’s {selected_store} Scorecard")

metrics = dummy_data[selected_store]

# Create a DataFrame with value, score, source, weight
rows = []
for k, v in metrics.items():
    # If structured metric, show dummy actual value
    if "Structured Data" in v["source"]:
        actual_value = round(1000 + 500 * (hash(selected_store + k) % 10) / 10, 2)  # dummy numeric value
    else:
        actual_value = v["score"]  # for review/video metrics, value = score

    rows.append({
        "Metric": k,
        "Value": actual_value,
        "Score": v["score"],
        "Sources": ", ".join(v["source"]),
        "Weight": weights[k],
        "Weighted Score": v["score"] * weights[k]
    })

df = pd.DataFrame(rows)

overall_score = round(df["Weighted Score"].sum() / 100, 2) * 100
st.metric(label="🧾 Overall Score", value=f"{overall_score:.1f}")

# Highlight review-based metrics visually
def highlight_reviews(row):
    if "Reviews" in row["Sources"]:
        return ["background-color: #e8f6ff"] * len(row)
    else:
        return ["color: #999999"] * len(row)

st.dataframe(df.style.apply(highlight_reviews, axis=1), use_container_width=True)

# Optional bar chart for score
st.bar_chart(df.set_index("Metric")["Score"])

# ---------------------------
# QUERY INTERACTION
# ---------------------------
st.markdown("### 💬 Ask a Question Based on Reviews")

user_query = st.text_area("Enter your question:")

if st.button("Submit Query"):
    with st.spinner("Retrieving insights..."):
        payload = json.dumps({
            "query": f"{user_query} for {selected_store}"
        })
        try:
            response = requests.post(url, headers=headers, data=payload, timeout=30)
            if response.status_code == 200:
                result = response.json().get("result", "No response received.").strip()
                st.text_area(label="🔍 LLM Insight", value=result, height=120)
            else:
                st.error(f"Error {response.status_code}: {response.text}")
        except Exception as e:
            st.error(f"Failed to connect to backend: {e}")

# ---------------------------
# INITIAL PAGE LOAD
# ---------------------------
if "first_load" not in st.session_state:
    st.session_state["first_load"] = True
    # st.experimental_rerun()
