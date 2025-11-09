import os
from handle_visuals.chromaDb import analyze_and_store
from handle_visuals.analyze_store_image import analyze_store_image
from handle_reviews.analyze_reviews import read_and_analyze_reviews

# ===== CONFIG =====
IMAGE_FOLDER = r".\backend\sample_data\Images"
UNSUPPORTED_EXTENSIONS = {".avif"}


def generate_image_insights():
    """
    Analyzes all store images inside IMAGE_FOLDER and generates insights.
    Skips unsupported image formats.
    """
    if not os.path.exists(IMAGE_FOLDER):
        print(f"Image folder not found: {IMAGE_FOLDER}")
        return

    for folder_name in os.listdir(IMAGE_FOLDER):
        folder_path = os.path.join(IMAGE_FOLDER, folder_name)

        if not os.path.isdir(folder_path):
            continue

        for file_name in os.listdir(folder_path):
            file_path = os.path.join(folder_path, file_name)
            ext = os.path.splitext(file_name)[1].lower()

            # Skip unsupported formats
            if ext in UNSUPPORTED_EXTENSIONS:
                print(f"Skipping unsupported file: {file_name}")
                continue

            print(f"Analyzing {file_name} in {folder_name}...")
            try:
                analysis = analyze_store_image(file_path)
                print(f"Completed analysis for: {file_name}\n")
            except Exception as e:
                print(f"Error analyzing {file_name}: {e}")


def generate_review_insights():
    """
    Reads and analyzes all reviews stored in the configured reviews folder.
    """
    try:
        read_and_analyze_reviews()
        print("Completed review insights generation.")
    except Exception as e:
        print(f"Error during review analysis: {e}")


if __name__ == "__main__":
    print("=== Generating Store Insights ===\n")

    # Run image insights
    generate_image_insights()

    # Run review insights
    generate_review_insights()

    print("\n=== All insights generated successfully ===")
