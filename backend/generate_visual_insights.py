import os
from handle_visuals.analyze_visual import analyze_store_image, analyze_store_video
from utils.paths import IMAGE_FOLDER, VIDEO_FOLDER

image_folder = IMAGE_FOLDER

# Extensions GPT-4.1-nano does NOT accept
UNSUPPORTED_EXTENSIONS = {".avif"}


def generate_image_insights(image_folder):
    for folder_name in os.listdir(image_folder):

        folder_path = os.path.join(image_folder, folder_name)
        
        for file_name in os.listdir(folder_path):
            file_path = os.path.join(folder_path, file_name)
            ext = os.path.splitext(file_name)[1].lower()

            # Skip unsupported file types
            if ext in UNSUPPORTED_EXTENSIONS:
                print(f"⚠️ Skipping unsupported file: {file_name}")
                continue

            print(f"🔍 Analyzing {file_name} ...")
            analysis = analyze_store_image(file_path)
            print(f"✅ Done: {file_name}\n")


video_folder = VIDEO_FOLDER

def generate_video_insights(video_folder):
    for file_name in os.listdir(video_folder):
        file_path = os.path.join(video_folder, file_name)

        print(f"Analyzing {file_name} ...")
        analysis = analyze_store_video(file_path)
        print(f"Done: {file_name}\n")

# generate_video_insights(VIDEO_FOLDER)