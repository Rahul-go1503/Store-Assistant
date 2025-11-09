# calculations/chroma_insights.py
import os
import datetime
from typing import Optional, Dict, Any, List
from config.chroma_config import chroma_client, collection
from config.OpenAIClient import client
# try to import chromadb - handle gracefully if not installed
try:
    import chromadb
    from chromadb.utils import embedding_functions
except Exception as e:
    chromadb = None

def _get_chroma_client():
    return client

def get_query_embedding(query,client,emb_deployment="embedding_model"):
    """Generate embedding for the user query"""
    response = client.embeddings.create(
        model=emb_deployment,
        input=query
    )
    return response.data[0].embedding

def retrieve_context(query, top_k=3):
    """Retrieve the most relevant stored insights from Chroma"""
    query_emb = get_query_embedding(query,client=_get_chroma_client())
    results = collection.query(
        query_embeddings=[query_emb],
        n_results=top_k
    )
    return results
def build_retrieval_prompt(store: Optional[str], metric: str, source: Optional[str]) -> str:
    """
    Converts a metric query into a natural language search query for ChromaDB.
    Helps the embedding model retrieve contextually relevant vectors.
    """

    metric_expansions = {
        "Queue Length (Avg / P95)": "queue length, waiting time, checkout time, or delay at billing counter",
        "Customer Sentiment": "customer satisfaction, happiness, or feedback sentiment",
        "Cleanliness Compliance": "cleanliness, hygiene, store maintenance, or tidiness",
        "Staff behaviour": "staff behavior, helpfulness, friendliness, or attitude",
        "Product Availability (Out-of-Stock Rate)": "product availability, out of stock, missing items, or empty shelves",
        "Wait Time": "waiting time, delay, queue, or speed of service",
        "Price Perception": "price fairness, expensive, cheap, value for money",
        "Parking Availability": "parking space, ease of parking, or difficulty finding parking",
        "Product Misplacement": "wrongly placed items, misplaced products, or disorganized shelves",
        "Product Grouping": "product arrangement, grouping, or store layout",
        "Area Congestion": "crowd, congestion, crowded store, or narrow aisles",
        "Staff Availability": "number of staff, assistance available, or shortage of staff",
    }

    metric_desc = metric_expansions.get(metric, metric)
    store_phrase = f"for {store}" if store else "across all stores"
    src_phrase = f"based on {source} data" if source else ""

    return (
        f"Find recent {src_phrase} {store_phrase} mentioning {metric_desc}."
        f" Focus on real customer feedback or observations."
    )

def fetch_latest_insight(store: Optional[str], metric: str, source: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Retrieve the most relevant insight from `store_insights` using embeddings.
    Falls back to latest date if multiple close matches are found.
    """
    try:
        query = build_retrieval_prompt(store, metric, source)
        print(query)
        results = retrieve_context(query, top_k=5)
        print(results)
    except Exception as e:
        print(f" Retrieval failed: {e}")
        return None

    if not results or "metadatas" not in results or not results["metadatas"]:
        return None

    metadatas = results["metadatas"][0]
    ids = results["ids"][0] if "ids" in results else [None] * len(metadatas)
    documents = results["documents"][0] if "documents" in results else [None] * len(metadatas)

    latest = None
    latest_date = None
    for md, doc_id, doc in zip(metadatas, ids, documents):
        try:
            d = md.get("date") or md.get("timestamp") or doc or None
            if isinstance(d, str):
                parsed = datetime.datetime.fromisoformat(d)
            elif isinstance(d, (int, float)):
                parsed = datetime.datetime.fromtimestamp(d)
            else:
                parsed = None
        except Exception:
            parsed = None

        parsed = parsed or datetime.datetime(1970, 1, 1)
        if (latest_date is None) or (parsed > latest_date):
            latest_date = parsed
            latest = md.copy()
            latest["_id"] = doc_id

    return latest

def fetch_metric_value(store: Optional[str], metric: str, allowed_sources: List[str]) -> Dict[str, Any]:
    """
    Return a dict with:
      {'value': <value or None>, 'source': <source used or None>, 'date': <date or None>}
    It will prefer allowed_sources in order.
    """
    for src in allowed_sources:
        rec = fetch_latest_insight(store, metric, source=src)
        if rec and "value" in rec:
            return {"value": rec["value"], "source": rec.get("source", src), "date": rec.get("date")}
    return {"value": None, "source": None, "date": None}
