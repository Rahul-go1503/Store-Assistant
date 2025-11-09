
import os, json, re, cv2
from config.OpenAIClient import client ,deployment
from openai import OpenAIError
from statistics import mean
from utils.functions import encode_image, extract_date_from_filename
from utils.paths import STORE_INSIGHTS_PATH, IMAGE_PARAMETER_PATH, VIDEO_PARAMETER_PATH
from utils.prompts import build_image_prompt, build_video_prompt
from utils.constants import FRAME_RATE

# Read existing insights if available
if os.path.exists(STORE_INSIGHTS_PATH):
    with open(STORE_INSIGHTS_PATH, "r") as f:
        all_insights = json.load(f)
else:
    all_insights = {}

def save_insight(store_id,date, name, insights, data_type="image"):
    """
    Save structured insights (image or video) to the JSON file under the correct store.
    data_type: "image" or "video"
    """
    if data_type not in ["image", "video", "review"]:
        raise ValueError("data_type must be either 'image' or 'video or review'")

    # Load existing store data or initialize
    store_data = all_insights.get(store_id, {"images": [], "videos": [], "reviews": []})

    # Ensure keys exist
    if "images" not in store_data:
        store_data["images"] = []
    if "videos" not in store_data:
        store_data["videos"] = []
    if "reviews" not in store_data:
        store_data["reviews"] = []
    # print(date,insights)
    # Try to parse insights if it's a string
    if isinstance(insights, str):
        try:
            insights = json.loads(insights.replace("'", "\""))
        except Exception:
            print(f"Could not parse insights for {store_id} {name}")

    # Build entry based on type
    entry_key = "image_name" 
    if data_type == "video":
        entry_key = "video_name"
    elif data_type == "review":
        entry_key = "review"

        
    store_data[f"{data_type}s"].append({
        entry_key: name,
        "date": date,
        "insights": insights
    })
    # print(store_data)
    # Update global insights
    all_insights[store_id] = store_data

    # Save to file
    with open(STORE_INSIGHTS_PATH, "w") as f:
        json.dump(all_insights, f, indent=4)

def aggregate_store_scores():
    for store, data in all_insights.items():
        scores = {k: [] for k in data["images"][0]["insights"].keys()}
        for img in data["images"]:
            for k, v in img["insights"].items():
                if isinstance(v, (int, float)):
                    scores[k].append(v)
        data["aggregated"] = {f"average_{k}": round(mean(v), 2) for k, v in scores.items() if v}
    with open(STORE_INSIGHTS_PATH, "w") as f:
        json.dump(all_insights, f, indent=4)

# aggregate_store_scores()



def extract_frames(video_path, frame_rate=FRAME_RATE):
    vidcap = cv2.VideoCapture(video_path)
    filename = os.path.basename(video_path)
    store_id = filename.split('-')[0]
    output_dir = os.path.join("backend","data", "sample_data", "video_frames",store_id, filename)
    os.makedirs(output_dir, exist_ok=True)
    fps = int(vidcap.get(cv2.CAP_PROP_FPS))
    count = 0
    frame_count = 0
    frames = []
    while True:
        success, frame = vidcap.read()
        if not success:
            break

        if count % (fps * frame_rate) == 0:  # every few seconds
            frame_path = os.path.join(output_dir, f"frame_{frame_count:04d}.jpg")
            cv2.imwrite(frame_path, frame)
            frames.append(frame_path)
            frame_count += 1

        count += 1
    vidcap.release()
    # return frames path
    return frames


def analyze_store_image(image_path: str):
    """
    Analyzes a store image using GPT-based vision model and returns a structured scorecard.
    Handles file, API, and response errors gracefully.
    """

    # 1. Validate image path
    if not os.path.exists(image_path):
        print(f" File not found: {image_path}")
        return None

    # 2️. Encode image safely
    try:
        image_url = encode_image(image_path=image_path)
    except Exception as e:
        print(f"⚠️ Failed to encode image {image_path}: {e}")
        return None

    # 3️. Prepare the messages
    messages = [
        {"role": "system", "content": build_image_prompt(config_path= IMAGE_PARAMETER_PATH)},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Analyze the following store image and provide a structured scorecard."},
                {"type": "image_url", "image_url": {"url": image_url}, "detail": "low"},
            ],
        },
    ]

    filename = os.path.basename(image_path)
    store_id = filename.split('-')[0] 
    match = re.search(r"\d{2}-\d{2}-\d{4}", filename)

    if match:
        date = match.group()
    else:
        date = '31-12-9999'
        
    # 4️. Make API call safely
    try:
        response = client.chat.completions.create(
            model=deployment,
            messages=messages,
            max_tokens=500,
        )

        # Validate response structure
        if not response.choices or not hasattr(response.choices[0], "message"):
            print(f"Unexpected response format for {image_path}")
            return None

        result = response.choices[0].message.content
        save_insight(store_id=store_id,date=date, name=filename,insights=result)
        return result

    except OpenAIError as e:
        print(f" OpenAI API error for {image_path}: {e}")
        return None
    except Exception as e:
        print(f" Unexpected error analyzing {image_path}: {e}")
        return None


def analyze_store_video(video_path: str):
    """
    Analyzes a store image using GPT-based vision model and returns a structured scorecard.
    Handles file, API, and response errors gracefully.
    """

    #  Validate image path
    if not os.path.exists(video_path):
        print(f" File not found: {video_path}")
        return None

    frames = extract_frames(video_path=video_path)
    #  Prepare the messages
    messages=[
        {"role": "system", "content": build_video_prompt(config_path= VIDEO_PARAMETER_PATH)},
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": "Analyze the following store video frames and provide a structured scorecard."
                },
                *[
                    {"type": "image_url", "image_url": {"url": encode_image(image_path)}, "detail": "low"}
                    for image_path in frames
                ]
            ]
        }
    ]

    filename = os.path.basename(video_path)
    store_id = filename.split('-')[0] 
    match = re.search(r"\d{2}-\d{2}-\d{4}", filename)

    if match:
        date = match.group()
    else:
        date = '31-12-9999'
        
    # Make API call safely
    try:
        response = client.chat.completions.create(
            model=deployment,
            messages=messages,
            max_tokens=500,
        )

        # Validate response structure
        if not response.choices or not hasattr(response.choices[0], "message"):
            print(f"Unexpected response format for {video_path}")
            return None

        result = response.choices[0].message.content
        save_insight(store_id=store_id,date=date, name=filename,insights=result, data_type='video')
        return result

    except OpenAIError as e:
        print(f"Error: OpenAI API error for {video_path}: {e}")
        return None
    except Exception as e:
        print(f"Error: Unexpected error analyzing {video_path}: {e}")
        return None


