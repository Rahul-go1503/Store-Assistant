# pages/5_insights_agent.py
import streamlit as st
import os
from config.db_connection import get_engine, fetch_df
from calculations.combine_metrics import build_category_payload
import openai
import tempfile
from config.OpenAIClient import deployment
from utils.store_bot import ask_store_bot

# def _init_openai():
#     endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
#     key = os.getenv("AZURE_OPENAI_API_KEY")
#     deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", None)
#     if not endpoint or not key or not deployment:
#         raise RuntimeError("Set AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_KEY and AZURE_OPENAI_DEPLOYMENT env vars.")
#     openai.api_type = os.getenv("OPENAI_API_TYPE")
#     openai.api_base = endpoint
#     openai.api_version = os.getenv("AZURE_OPENAI_API_VERSION")
#     openai.api_key = key
#     return deployment


def app():
    st.header("Insights Agent — Ask for a store-level explanation")
    st.write("Upload store images or videos and ask the LLM to generate insights.")

    # --- Initialize session state ---
    if "messages" not in st.session_state:
        st.session_state.messages = []  # history

    if "input_text" not in st.session_state:
        st.session_state.input_text = ""

    engine = get_engine()
    store_col = os.getenv("STORE_COL", "Store")
    txn_table = os.getenv("TXN_TABLE", "dbo.customer_transactions")
    stores_df = fetch_df(engine, f"SELECT DISTINCT {store_col} AS Store FROM {txn_table} ORDER BY {store_col}")
    all_stores = stores_df["Store"].tolist() if stores_df is not None and not stores_df.empty else []
    sel_store = st.selectbox("Store", options=["ALL"] + all_stores, index=0)
    sel_stores = None if sel_store == "ALL" else [sel_store]


    payload = build_category_payload(engine, sel_stores)
    prompt_store = sel_store if sel_store != "ALL" else "Consider All stores, and give overall analysis"
    # --- Display chat history ---
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if "media" in msg:
                for m in msg["media"]:
                    if m["type"] == "image":
                        st.image(m["path"], width=300)
                    elif m["type"] == "video":
                        st.video(m["path"])
            st.markdown(msg["content"])

    # --- Input area ---
    st.session_state.input_text = st.text_area(
        "Ask a question",
        value=st.session_state.input_text,
        height=120,
        key="input_area"
    )

    image_files = st.file_uploader("Upload store images", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
    video_files = st.file_uploader("Upload store videos", type=["mp4", "mov", "avi"], accept_multiple_files=True)

    # --- Submit button ---
    if st.button("Get Insight"):
        user_text = st.session_state.input_text.strip()
        if not user_text and not image_files and not video_files:
            st.warning("Please enter a question or upload media.")
        else:
            media_inputs = []
            temp_paths = []

            # Save images
            if image_files:
                for img in image_files:
                    temp_path = os.path.join(tempfile.gettempdir(), img.name)
                    with open(temp_path, "wb") as f:
                        f.write(img.getbuffer())
                    temp_paths.append(temp_path)
                    media_inputs.append({"type": "image", "path": temp_path})

            # Save videos
            if video_files:
                for vid in video_files:
                    temp_path = os.path.join(tempfile.gettempdir(), vid.name)
                    with open(temp_path, "wb") as f:
                        f.write(vid.getbuffer())
                    temp_paths.append(temp_path)
                    media_inputs.append({"type": "video", "path": temp_path})

            # Append user message to history
            st.session_state.messages.append({
                "role": "user",
                "content": user_text or "[Media uploaded]",
                "media": media_inputs
            })

            # --- Prepare KPI context ---
            context_lines = []
            for cat, metrics in payload["categories"].items():
                context_lines.append(f"=== {cat} ===")
                for mname, meta in metrics.items():
                    context_lines.append(f"{mname}: {meta.get('value')} (source={meta.get('source')})")
            context = "\n".join(context_lines)
            
            # Clear input box
            st.session_state.input_text = ""
            additional_query = (
                f"You are a helpful retail analyst. Use the context below for answering user questions.\n"
                f"Context for {prompt_store}:\n\n{context}\n\n"
                f"Answer in concise bullets and, if appropriate, suggest next steps."
            )
            # Call LLM / bot
            out = ask_store_bot(user_text,additional_query=additional_query, media=media_inputs)

            # Append assistant response
            st.session_state.messages.append({
                "role": "assistant",
                "content": out,
                "media": []
            })

            # Streamlit will automatically re-run and display updated chat history
