import json
import chromadb
from config.OpenAIClient import emb_deployment
from store_audit.chromaDb import embed_text
from store_audit.chroma_config import collection

# ====== CONFIG ======
JSON_PATH = r"backend\data\store_insights.json"   # path to your JSON
CHROMA_COLLECTION = "store_insights"        # collection name
# EMBED_MODEL = emb_deployment            # embedding model

# ====== INITIALIZE ======
# model = emb_deployment
# client = chromadb.Client()
# collection = client.get_or_create_collection(name=CHROMA_COLLECTION)

# ====== LOAD INSIGHTS JSON ======
with open(JSON_PATH, "r") as f:
    insights_data = json.load(f)

# ====== PREPARE DOCUMENTS ======
documents = []
metadatas = []
ids = []


for store, store_data in insights_data.items():
    for image in store_data.get("images", []):
        insights = image["insights"]
        image_name = image["image_name"]


        # ✅ Fix: parse if it's a string
        if isinstance(insights, str):
            try:
                insights = json.loads(insights.replace("'", "\""))
            except Exception:
                print(f"⚠️ Could not parse insights for {store} {image['image_name']}")
                continue
        # Convert the structured insights into text for semantic embedding
        text = (
            f"Store: {store}\n"
            f"Image: {image_name}\n"
            f"Cleanliness Score: {insights.get('cleanliness')}\n"
            f"Empty Shelves Score: {insights.get('empty_shelves_percentage')}\n"
            f"Queue Length Score: {insights.get('queue_length')}\n"
            f"Comments: {insights.get('remarks')}"
        )

        documents.append(text)
        metadatas.append({
            "store": store,
            "image_name": image_name
        })
        ids.append(f"{store}_{image_name}")

# ====== CREATE EMBEDDINGS ======
# def embed_text(texts):
#     """Generate embeddings using Azure OpenAI"""
#     print(emb_deployment)
#     response = client.embeddings.create(
#         model= 'embedding_model',
#         input=texts
#     )
#     return [d.embedding for d in response.data]

embeddings = embed_text(documents)
# print(embeddings)
# # ====== ADD TO CHROMADB ======
collection.add(
    documents=documents,
    embeddings=embeddings,
    metadatas=metadatas,
    ids=ids
)

print(f"✅ Successfully embedded {len(documents)} image insights into ChromaDB collection '{CHROMA_COLLECTION}'")
