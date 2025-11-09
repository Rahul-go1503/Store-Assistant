from handle_visuals.chroma_config import collection
from config.OpenAIClient import client, deployment, emb_deployment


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


def ask_store_bot(query):
    """Chatbot function: retrieve + reason"""
    docs = retrieve_context(query)
    context_text = "\n\n".join(docs)

    prompt = f"""
    You are a store insights assistant.
    Use the below insights to answer user queries clearly and concisely.

    --- CONTEXT ---
    {context_text}
    --- END CONTEXT ---

    Question: {query}
    Provide an answer using only the above data. If unsure, say you don’t have enough information.
    """

    response = client.chat.completions.create(
        model=deployment,
        messages=[{"role": "system", "content": prompt}]
    )

    return response.choices[0].message.content


# ====== TEST IT ======
user_query = "How clean is Store1 overall?"
answer = ask_store_bot(user_query)
print("🤖", answer)
