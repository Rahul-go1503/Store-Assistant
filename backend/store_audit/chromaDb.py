import json
import re
import os
from store_audit.chroma_config import collection, store_collection
from config.OpenAIClient import client, emb_deployment
from store_audit.analyze_store_image import analyze_store_image

def embed_text(texts):
    """Generate embeddings using Azure OpenAI"""
    response = client.embeddings.create(
        model=emb_deployment,
        input=texts
    )
    return [d.embedding for d in response.data]


def store_audit_result(store_id, date, scorecard_json):
    """
    Store structured audit result into vector DB.
    Each metric is stored as a separate record.
    """
    try:
        data = json.loads(scorecard_json)
        scorecard = data["scorecard"]
        overall_recommendation = data.get("overall_recommendation", "")

        for metric_data in scorecard:
            metric = metric_data["metric"]
            score = metric_data["score"]
            justification = metric_data["justification"]

            text_doc = f"""
            Store: ({store_id})
            Date: {date}
            Metric: {metric}
            Score: {score}
            Justification: {justification}
            Recommendation: {overall_recommendation}
            """

            # collection.add(
            #     documents=[text_doc],
            #     ids=[f"{store_id}_{metric}_{date}"],
            #     metadatas=[{
            #         "store_id": store_id,
            #         "date": date,
            #         "metric": metric,
            #         "score": score,
            #         "justification": justification
            #     }],
            #     embeddings=embed_text([text_doc])
            # )
        print(f"✅ Stored results for ({store_id})")

    except Exception as e:
        print("❌ Error storing audit result:", e)

def analyze_and_store(image_path):
    # Run the analysis (your existing code)
    result = analyze_store_image(image_path)  # returns JSON string
    filename = os.path.basename(image_path)
    store_id = filename.split('-')[0] 
    match = re.search(r"\d{2}-\d{2}-\d{4}", filename)
    if match:
        date = match.group()
    else:
        date = '31-12-9999'
    # Store the result in vector DB
    store_audit_result(store_id, date, result)

    print("\n🧾 Final Scorecard:\n", result)
    return result


def query_store_audit(question, top_k=5):
    """Query vector DB with a natural language question"""
    query_emb = embed_text([question])[0]
    print(collection)
    results = collection.query(
        query_embeddings=[query_emb],
        n_results=top_k
    )
    return results


# def ask_audit_question(question):
#     results = query_store_audit(question)
#     print("\n🔍 Query:", question)
#     print("Top Matches:\n")
#     for doc, meta in zip(results['documents'][0], results['metadatas'][0]):
#         print(f"({meta['store_id']}) | {meta['metric']} = {meta['score']}")
#         print(f"Justification: {meta['justification']}")
#         print("-" * 50)
#     return results

def ask_audit_question(question):
    results = query_store_audit(question)
    print(results)
    print("\n🔍 Query:", question)
    print("Top Matches:\n")
    # for doc, meta in zip(results['documents'][0], results['metadatas'][0]):
    #     print(f"({meta['store_id']}) | {meta['metric']} = {meta['score']}")
    #     print(f"Justification: {meta['justification']}")
    #     print("-" * 50)
    # display results
    for i, doc in enumerate(results["documents"][0]):
        print(f"\nResult {i+1}:")
        print(f"Document: {doc}")
        print(f"Score: {results['distances'][0][i]}")
    return results