# from store_audit.chromaDb import analyze_and_store, ask_audit_question, embed_text, ask_audit_question

from store_audit.analyze_visual import build_detailed_prompt, analyze_store_image

from store_audit.chroma_config import collection

from generate_visual_insights import generate_image_insights
from utils.paths import IMAGE_FOLDER
# image_path = r"C:\Users\rahul_goyal\Documents\Projects\Hackathon25\sample_data\Images\Store 1\Store1-01-12-2024.png"
# print(analyze_and_store(image_path))
# print(analyze_store_image(image_path))



# print(build_detailed_prompt(config_path= r"backend\store_audit\parameters.json"))


# print(len(embed_text(['hello','kese ho'])))
# query = "Which store looks the cleanest overall?"

# ask_audit_question("What is the cleanliness score of Store 1?")
# ask_audit_question(query)
# print("Number of embeddings stored:", collection.count())

generate_image_insights(image_folder=IMAGE_FOLDER)
