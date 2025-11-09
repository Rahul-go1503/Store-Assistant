import json
from flask import Flask, request # type: ignore
from flask_cors import CORS # type: ignore
from src import *
from generate_store_insights import generate_store_insights_from_all_sources
from handle_reviews import get_store_reviews
import embed_insights
#Initiate Flask Server
# app = Flask(__name__)
# CORS(app)


# with open("config.json", "r") as fread:
#     config = json.load(fread)


# @app.route('/query', methods=["POST"])
# def perform_query():
#     return json.dumps(
#         {
#             "result": get_llm_response(config,request.get_json()["query"])
#         }
#     )





if __name__=="__main__":
    
    # scraping web reviews -> commented since one time load
    # get_store_reviews()

    # analyzing data from all sources and generating store insights from all sources -> created the store_insights.json
    generate_store_insights_from_all_sources()

    # feed this to chroma_db
    embed_insights()

    



