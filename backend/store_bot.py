import os
from config.chroma_config import collection
from config.OpenAIClient import client, deployment, emb_deployment


def get_query_embedding(query):
    """Generate embedding for the user query"""
    response = client.embeddings.create(
        model=emb_deployment,
        input=query
    )
    return response.data[0].embedding


def retrieve_context(query, top_k=3):
    """Retrieve most relevant stored insights from Chroma"""
    query_emb = get_query_embedding(query)
    results = collection.query(
        query_embeddings=[query_emb],
        n_results=top_k
    )
    return results["documents"][0]


def analyze_multimodal_input(input_data):
    """
    Handle image(s), video(s), or text input.
    input_data can be:
        - str (text query)
        - list of image paths or URLs
        - single image path/URL
        - list of video paths/URLs
        - single video path/URL
    """

    # Case 1: Text input
    if isinstance(input_data, str) and not os.path.exists(input_data):
        return {"type": "text", "content": input_data}

    # Case 2: File(s) input
    def file_to_input_object(path):
        ext = os.path.splitext(path)[1].lower()
        if ext in [".jpg", ".jpeg", ".png", ".webp"]:
            return {"type": "input_image", "image_url": f"file://{path}"}
        elif ext in [".mp4", ".mov", ".avi", ".mkv"]:
            return {"type": "input_video", "video_url": f"file://{path}"}
        else:
            raise ValueError(f"Unsupported file type: {ext}")

    if isinstance(input_data, list):
        files = [file_to_input_object(f) for f in input_data]
    else:
        files = [file_to_input_object(input_data)]

    return {"type": "file", "content": files}


def ask_store_bot(user_input):
    """Main bot function: handles text, image(s), or video(s)"""
    parsed_input = analyze_multimodal_input(user_input)

    # For text — retrieve context from Chroma
    if parsed_input["type"] == "text":
        docs = retrieve_context(parsed_input["content"])
        context_text = "\n\n".join(docs)
        system_prompt = f"""
        You are a store insights assistant.
        Use the below insights to answer user queries clearly and concisely.

        --- CONTEXT ---
        {context_text}
        --- END CONTEXT ---

        Question: {parsed_input['content']}
        Provide an answer using only the above data. If unsure, say you don’t have enough information.
        """
        messages = [{"role": "system", "content": system_prompt}]

    # For images/videos — use multimodal reasoning
    else:
        system_prompt = (
            "You are a store insights assistant. Analyze the provided image(s) or video(s) "
            "and describe insights such as cleanliness, shelf status, or queue length."
        )
        messages = [{"role": "user", "content": [{"type": "input_text", "text": system_prompt}] + parsed_input["content"]}]

    # Query the model
    response = client.chat.completions.create(
        model=deployment,
        messages=messages
    )

    return response.choices[0].message.content


# ====== TESTS ======
if __name__ == "__main__":
    # Text input example
    print("🤖", ask_store_bot("How clean is Store1 overall?"))

    # Single image input example
    # print("🤖", ask_store_bot("backend/sample_data/images/store1.jpg"))

    # Multiple images input example
    # print("🤖", ask_store_bot(["store1_img1.png", "store1_img2.png"]))

    # Video input example
    # print("🤖", ask_store_bot("backend/sample_data/videos/store1.mp4"))
