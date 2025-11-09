import os
import json
from config.OpenAIClient import client, deployment
from openai import OpenAIError
from datetime import datetime
from handle_visuals.analyze_visual import save_insight

# Paths
from utils.paths import REVIEWS_DIR, PARAMS_PATH, ANALYZED_DIR

from utils.prompts import build_review_prompt
os.makedirs(ANALYZED_DIR, exist_ok=True)

def analyze_customer_review(review: dict, store_id: str, iso_date: datetime):
    """Analyzes a single review using GPT and saves the structured scorecard."""
    prompt = build_review_prompt(PARAMS_PATH)
    review_text = review.get("snippet") or review.get("text") or ""

    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": f"Analyze the following customer review:\n{review_text}"},
    ]

    try:
        response = client.chat.completions.create(
            model=deployment,
            messages=messages,
            max_tokens=500,
        )

        result = response.choices[0].message.content
        # print(f"\n Analysis for {store_id} ({iso_date.date()}):\n{result}\n")

        # safe_date = iso_date.strftime("%Y-%m-%d")
        review_id = review.get("review_id", "unknown")
        # output_path = os.path.join(ANALYZED_DIR, f"{store_id}_{review_id}_{safe_date}_analysis.json")

        # output_data = {
        #     "store_id": store_id,
        #     "review_id": review_id,
        #     "iso_date": iso_date.isoformat(),
        #     "analysis": result,
        # }
        # print(result)
        save_insight(store_id=store_id,date=iso_date.strftime("%Y-%m-%d"), name= review_id,insights=result, data_type="review")
        return result

    except OpenAIError as e:
        print(f" OpenAI API error for {store_id}: {e}")
        return None
    except Exception as e:
        print(f" Unexpected error analyzing {store_id}: {e}")
        return None


def read_and_analyze_reviews():
    """Reads all JSON review files from REVIEWS_DIR and analyzes only 2024 reviews."""
    for file_name in os.listdir(REVIEWS_DIR):
        if not file_name.endswith(".json"):
            continue

        store_name = file_name.replace(".json", "")
        file_path = os.path.join(REVIEWS_DIR, file_name)

        with open(file_path, "r", encoding="utf-8") as f:
            reviews_data = json.load(f)

        count_2024 = 0
        for idx, review in enumerate(reviews_data):
            review.setdefault("review_id", f"{store_name}_{idx + 1}")
            review["store"] = store_name

            iso_date_str = review.get("iso_date")
            if not iso_date_str:
                continue

            try:
                iso_date = datetime.fromisoformat(iso_date_str.replace("Z", "+00:00"))
                if iso_date.year == 2024:
                    analyze_customer_review(review, store_name, iso_date)
                    count_2024 += 1
            except ValueError:
                print(f" Skipping invalid iso_date: {iso_date_str}")

        print(f"\n Done analysis of {count_2024} reviews (2024 only) for '{store_name}'...")



