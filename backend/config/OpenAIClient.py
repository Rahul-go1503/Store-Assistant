import os
from openai import AzureOpenAI
from dotenv import load_dotenv
load_dotenv()

# Get credentials from .env
api_key = os.getenv("AZURE_OPENAI_API_KEY")
endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")
api_version = os.getenv('AZURE_OPENAI_API_VERSION')
emb_deployment = os.getenv("AZURE_OPENAI_EMB_DEPLOYMENT")

client = AzureOpenAI(
        api_version=api_version,
        azure_endpoint=endpoint,
        api_key=api_key
    )
