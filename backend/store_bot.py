from config.chroma_config import collection
from config.OpenAIClient import client, deployment, emb_deployment
from handle_visuals.analyze_visual import analyze_store_image, analyze_store_video
 
def get_query_embedding(query):
    """Generate embedding for the user query"""
    response = client.embeddings.create(
        model=emb_deployment,
        input=query
    )
    return response.data[0].embedding
 
 
def retrieve_context(query, top_k=3):
    """Retrieve the most relevant stored insights from Chroma"""
    query_emb = get_query_embedding(query)
    results = collection.query(
        query_embeddings=[query_emb],
        n_results=top_k
    )
    return results["documents"][0]
 
 
def ask_store_bot(query,additional_query = "", media=None):
    """
    Chatbot function: retrieve + reason with optional media inputs (images/videos).
    """
 
    # --- 1. Retrieve text context from stored insights ---
    docs = retrieve_context(query)
    context_text = "\n\n".join(docs)
 
    # --- 2️. Analyze media (if any) ---
    media_insights = []
    if media:
        for m in media:
            try:
                if m["type"] == "image":
                    insight = analyze_store_image(m["path"])
                elif m["type"] == "video":
                    insight = analyze_store_video(m["path"])
                else:
                    continue
 
                # Optional: pretty-format JSON as a compact one-line string
                if isinstance(insight, dict):
                    insight_str = ", ".join([f"{k}: {v}" for k, v in insight.items()])
                else:
                    insight_str = str(insight)
 
                media_insights.append(f"Media Insight ({m['type']}): {insight_str}")
 
            except Exception as e:
                media_insights.append(f"[Error analyzing {m['type']}: {e}]")
 
    media_context = "\n".join(media_insights) if media_insights else "No media insights provided."
 
    # --- 3️⃣ Build the prompt for LLM ---
    prompt = f"""
    You are a **Store Insights Assistant**.
    Your task is to answer questions about store performance using the following data:
    1. Text-based insights retrieved from the database.
    2. Automatically analyzed insights from images/videos (if provided).
 
    --- additional_query
    {additional_query}
 
    --- CONTEXT FROM DATABASE ---
    {context_text}
 
    --- MEDIA INSIGHTS ---
    {media_context}
 
    --- USER QUESTION ---
    {query}
 
    Provide a clear, concise, and data-grounded answer.
    Use bullet points where suitable, and if needed, mention both store metrics and observed visual insights.
    If information is insufficient, say you don't have enough data.
    """
 
    # --- 4️⃣ Query the LLM ---
    response = client.chat.completions.create(
        model=deployment,
        messages=[
            {"role": "system", "content": "You are a helpful store insights analyst."},
            {"role": "user", "content": prompt},
        ],
    )
 
    # --- 5️⃣ Return the assistant's answer ---
    return response.choices[0].message.content
 
 
 
# ====== TEST IT ======
# user_query = "How clean is Store1 overall?"
# answer = ask_store_bot(user_query)
# print("🤖", answer)