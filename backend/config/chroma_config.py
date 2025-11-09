
import os
import numpy as np
# Fix NumPy 2.0 float issue
if not hasattr(np, "float_"):
    np.float_ = np.float64

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions



# 👇 Path to persist Chroma DB
persist_directory = "./backend/chroma_store"
os.makedirs(persist_directory, exist_ok=True)

# 👇 Initialize Chroma client with persistent storage
chroma_client = chromadb.Client(
    Settings(
        persist_directory=persist_directory,
        is_persistent=True
    )
)
# 👇 Create or get a collection
collection = chroma_client.get_or_create_collection(
    name="store_insights"
)

store_collection = chroma_client.get_or_create_collection(
    name="store_insights"
)