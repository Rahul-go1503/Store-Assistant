import os
from store_audit.chromaDb import analyze_and_store
from store_audit.analyze_store_image import analyze_store_image

image_folder = r"C:\Users\rahul_goyal\Documents\Hackathon25\backend\sample_data\Images"

# Extensions GPT-4.1-nano does NOT accept
UNSUPPORTED_EXTENSIONS = {".avif"}

for folder_name in os.listdir(image_folder):
    # if folder_name == 'Store 2':
    #     break

    folder_path = os.path.join(image_folder, folder_name)
    
    for file_name in os.listdir(folder_path):
        file_path = os.path.join(folder_path, file_name)
        ext = os.path.splitext(file_name)[1].lower()

        # Skip unsupported file types
        if ext in UNSUPPORTED_EXTENSIONS:
            print(f"⚠️ Skipping unsupported file: {file_name}")
            continue

        print(f"🔍 Analyzing {file_name} ...")
        # analysis = analyze_and_store(file_path)
        analysis = analyze_store_image(file_path)
        print(f"✅ Done: {file_name}\n")
