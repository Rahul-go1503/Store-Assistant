
import base64,re
from mimetypes import guess_type
from config.OpenAIClient import client, emb_deployment

def encode_image(image_path):
    # Guess the MIME type
    mime_type, _ = guess_type(image_path)
    if mime_type is None:
        mime_type = 'application/octet-stream' 

    with open(image_path, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode("utf-8")
        
    return f"data:{mime_type};base64,{encoded_string}"

def embed_text(texts):
    """Generate embeddings using Azure OpenAI"""
    response = client.embeddings.create(
        model=emb_deployment,
        input=texts
    )
    return [d.embedding for d in response.data]


def extract_date_from_filename(filename: str):
    """Extracts date (dd-mm-yyyy) from filename like Store1-01-12-2024.png"""
    match = re.search(r"(\d{2}-\d{2}-\d{4})", filename)
    if match:
        return match.group(1)
    return "31-12-9999"
