
import base64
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
