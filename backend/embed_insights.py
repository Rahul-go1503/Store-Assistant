import os
import json
import re
from handle_visuals.chromaDb import embed_text
from config.chroma_config import collection

# ====== CONFIG ======
IMAGES_INSIGHTS_FILE_PATH = r"backend\data\analyzed_images\store_insights.json"
CHROMA_COLLECTION = "store_insights"
REVIEWS_INSIGHTS_FOLDER_PATH = r"backend\data\analyzed_reviews"


def extract_date_from_filename(filename: str):
    """Extracts date (dd-mm-yyyy) from filename like Store1-01-12-2024.png"""
    match = re.search(r"(\d{2}-\d{2}-\d{4})", filename)
    if match:
        return match.group(1)
    return "Unknown"


def get_existing_ids():
    """Fetch existing IDs in the Chroma collection to avoid re-embedding duplicates."""
    try:
        existing_data = collection.get()
        return set(existing_data.get("ids", []))
    except Exception:
        return set()


def load_image_insights_to_embedding():
    """Loads analyzed image insights from JSON and stores embeddings in ChromaDB."""
    if not os.path.exists(IMAGES_INSIGHTS_FILE_PATH):
        print(f" File not found: {IMAGES_INSIGHTS_FILE_PATH}")
        return

    with open(IMAGES_INSIGHTS_FILE_PATH, "r", encoding="utf-8") as f:
        images_insights_data = json.load(f)

    existing_ids = get_existing_ids()
    documents, metadatas, ids = [], [], []

    for store, store_data in images_insights_data.items():
        for image in store_data.get("images", []):
            image_name = image.get("image_name", "unknown.png")
            date = extract_date_from_filename(image_name)
            insights = image.get("insights", {})

            record_id = f"{store}_{image_name}".replace(" ", "_")
            if record_id in existing_ids:
                continue  # Skip duplicates already stored

            # If insights is a string, parse it into JSON
            if isinstance(insights, str):
                try:
                    insights = json.loads(insights.replace("'", "\""))
                except Exception:
                    print(f"[ERROR] Could not parse insights for {store} ({image_name})")
                    continue

            text = (
                f"Store: {store}\n"
                f"Date: {date}\n"
                f"Cleanliness Score: {insights.get('cleanliness')}\n"
                f"Empty Shelves Percentage: {insights.get('empty_shelves_percentage')}\n"
                f"Queue Length: {insights.get('queue_length')}\n"
                f"Comments: {insights.get('remarks')}"
            )

            documents.append(text)
            metadatas.append({
                "store": store,
                "source": "image",
                "date": date
            })
            ids.append(record_id)

    if not documents:
        print(" No valid or new image insights found to embed.")
        return

    embeddings = embed_text(documents)
    collection.add(documents=documents, embeddings=embeddings, metadatas=metadatas, ids=ids)

    print(f" Successfully embedded {len(documents)} new image insights into ChromaDB collection '{CHROMA_COLLECTION}'")


def load_reviews_insights_to_embedding():
    """Loads analyzed review insights from folder and stores embeddings in ChromaDB."""
    if not os.path.exists(REVIEWS_INSIGHTS_FOLDER_PATH):
        print(f" Folder not found: {REVIEWS_INSIGHTS_FOLDER_PATH}")
        return

    existing_ids = get_existing_ids()
    documents, metadatas, ids = [], [], []
    review_files = [f for f in os.listdir(REVIEWS_INSIGHTS_FOLDER_PATH) if f.endswith(".json")]

    if not review_files:
        print(" No review JSON files found.")
        return

    for file_name in review_files:
        file_path = os.path.join(REVIEWS_INSIGHTS_FOLDER_PATH, file_name)

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                review_data = json.load(f)
        except Exception as e:
            print(f"[ERROR] Reading {file_name}: {e}")
            continue

        store = review_data.get("store_id", "Unknown")
        review_id = review_data.get("review_id", file_name.replace(".json", ""))
        iso_date = review_data.get("iso_date", "Unknown")
        analysis = review_data.get("analysis", {})

        record_id = f"{store}_{review_id}".replace(" ", "_")
        if record_id in existing_ids:
            continue  # Skip duplicates already stored

        # Parse if analysis is a stringified JSON
        if isinstance(analysis, str):
            try:
                analysis = json.loads(analysis.replace("'", "\""))
            except Exception:
                print(f"[ERROR] Could not parse analysis for {store} ({file_name})")
                continue

        text = (
            f"Store: {store}\n"
            f"Date: {iso_date}\n"
            f"Cleanliness Score: {analysis.get('cleanliness')}\n"
            f"Empty Shelves Percentage: {analysis.get('empty_shelves_percentage')}\n"
            f"Queue Length: {analysis.get('queue_length')}\n"
            f"Remarks: {analysis.get('remarks')}"
        )

        documents.append(text)
        metadatas.append({
            "store": store,
            "date": iso_date,
            "source": "review"
        })
        ids.append(record_id)

    if not documents:
        print(" No valid or new review insights found to embed.")
        return

    embeddings = embed_text(documents)
    collection.add(documents=documents, embeddings=embeddings, metadatas=metadatas, ids=ids)

    print(f" Successfully embedded {len(documents)} new review insights into ChromaDB collection '{CHROMA_COLLECTION}'")


if __name__ == "__main__":
    load_image_insights_to_embedding()
    load_reviews_insights_to_embedding()
