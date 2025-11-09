from config.chroma_config import chroma_client, collection

# Delete the entire collection
chroma_client.delete_collection(name="store_insights")
print(f"Deleted ChromaDB collection store_insights successfully.")
