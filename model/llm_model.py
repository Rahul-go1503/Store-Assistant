# here we will define a fucntion to call the llm 
from langchain_openai import ChatOpenAI
import os
from dotenv import load_dotenv
from openai import OpenAI
load_dotenv()

key = os.getenv("OPENAI_API_KEY")
def llm_object():

    llm = ChatOpenAI(api_key=key,model="gpt-4o-mini", temperature=0)
    return llm

def llm_chat_completion_client():
    client = OpenAI(api_key=key)
    return client
