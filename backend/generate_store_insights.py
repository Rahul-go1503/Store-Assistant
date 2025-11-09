import os
from handle_visuals.analyze_visual import analyze_store_image, analyze_store_video
from handle_reviews.analyze_reviews import read_and_analyze_reviews
from utils.paths import VIDEO_FOLDER, IMAGE_FOLDER
# ===== CONFIG =====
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


def generate_review_insights():
    """
    Reads and analyzes all reviews stored in the configured reviews folder.
    """
    try:
        read_and_analyze_reviews()
        print("Completed review insights generation.")
    except Exception as e:
        print(f"Error during review analysis: {e}")

def generate_video_insights(video_folder):
    for file_name in os.listdir(video_folder):
        file_path = os.path.join(video_folder, file_name)

        print(f"Analyzing {file_name} ...")
        analysis = analyze_store_video(file_path)
        print(f"Done: {file_name}\n")


def generate_store_insights_from_all_sources():
    print("=== Generating Store Insights ===\n")

    # Run image insights
    generate_image_insights(IMAGE_FOLDER)

    # # Run video insights
    generate_video_insights(VIDEO_FOLDER)

    # Run review insights
    generate_review_insights()


    print("\n=== All insights generated successfully ===")