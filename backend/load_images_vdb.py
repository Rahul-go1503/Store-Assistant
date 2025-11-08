# Loop through all images in the folder

import os
from store_audit.chromaDb import analyze_and_store

image_folder = r"C:\Users\rahul_goyal\Documents\Hackathon25\backend\sample_data\Images"

for folder_name in os.listdir(image_folder):
    if folder_name == 'Store 2':
        break
    folder_path = os.path.join(image_folder, folder_name)
    for file_name in os.listdir(folder_path):
        image_path = os.path.join(folder_path, file_name)
        print(f"🔍 Analyzing {file_name} ...")
        analysis = analyze_and_store(image_path)
        print(f"✅ Done: {file_name}\n")