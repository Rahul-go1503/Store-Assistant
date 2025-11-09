# calculations/chroma_insights.py
import os
import datetime
from typing import Optional, Dict, Any, List

# try to import chromadb - handle gracefully if not installed
try:
    import chromadb
    from chromadb.utils import embedding_functions
except Exception as e:
    chromadb = None

def _get_chroma_client():
    """
    Create a Chroma client. If you use a persistent directory, set CHROMA_PERSIST_DIR env var.
    """
    if chromadb is None:
        raise RuntimeError("chromadb is not installed. Install `chromadb` package to query store_insights.")
    persist_dir = os.getenv("CHROMA_PERSIST_DIR", None)
    if persist_dir:
        client = chromadb.Client(chromadb.config.Settings(chroma_db_impl="duckdb+parquet", persist_directory=persist_dir))
    else:
        client = chromadb.Client()
    return client

def fetch_latest_insight(store: Optional[str], metric: str, source: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Query `store_insights` collection for the latest document matching store and metric.
    If store is None, returns latest overall.
    Expects documents with metadata: {'store','metric','value','source','date'}
    Returns the latest metadata dict or None.
    """
    client = _get_chroma_client()
    try:
        coll = client.get_collection("store_insights")
    except Exception:
        # collection might not exist
        return None

    # We'll perform a metadata filter query — scan returned items and pick latest by date
    # chroma's query supports metadata filtering; use minimal search by metadatas
    where = {"metric": metric}
    if store:
        where["store"] = store
    if source:
        where["source"] = source

    try:
        # Use a naive approach: retrieve up to 500 matches with the filter (no embedding search)
        results = coll.query(where=where, n_results=500)
    except TypeError:
        # Older/newer chroma API differences: fallback to get
        results = coll.get(where=where, limit=500)

    # Results structure may vary; try to extract metadatas
    metadatas = results.get("metadatas") if isinstance(results, dict) else results.metadatas
    ids = results.get("ids") if isinstance(results, dict) else results.ids
    documents = results.get("documents") if isinstance(results, dict) else getattr(results, "documents", [None]*len(metadatas or []))

    if not metadatas:
        return None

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

        # if no date, treat as epoch
        parsed = parsed or datetime.datetime(1970,1,1)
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
