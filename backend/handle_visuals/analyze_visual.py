
import os, json, re, cv2
from config.OpenAIClient import client ,deployment
from openai import OpenAIError
from statistics import mean
from utils.functions import encode_image
from utils.paths import STORE_INSIGHTS_PATH, IMAGE_PARAMETER_PATH

def build_detailed_prompt(config_path: str) -> str:
    with open(config_path, "r") as f:
        config = json.load(f)

    context = config.get("context", "You are an intelligent image analysis assistant.")
    parameters = config.get("parameters", [])
    response_format = config.get("response_format", "JSON")

    # Build parameter description lines
    param_desc_lines = []
    for p in parameters:
        line = f"- **{p['name']}**: {p['description']}"
        if "scale" in p:
            line += f" (scale: {p['scale']})"
        if "values" in p:
            line += f" (possible values: {', '.join(p['values'])})"
        param_desc_lines.append(line)
    param_desc_block = "\n".join(param_desc_lines)

    # Build the JSON schema and example blocks separately (so we don't need to escape braces)
    schema_lines = "\n".join([f'  "{p["name"]}": "<value>"' for p in parameters])
    example_lines = "\n".join([f'  "{p["name"]}": "example_value"' for p in parameters])

    prompt = f"""{context}

    Your task is to carefully analyze a given store image and evaluate it on the following parameters.
    Each parameter is described below so you understand what to look for visually and how to rate it.

    {param_desc_block}

    ---

    ### Instructions:
    1. Look at the store image as if you are performing an **in-store audit**.
    2. Pay attention to visual indicators such as:
    - Cleanliness of floors, shelves, and checkout areas.
    - Stock levels and empty shelves.
    - Length of queues or congestion at billing counters.
    - Lighting quality, signage, and overall presentation.
    3. For each parameter, provide a **numerical or categorical value** according to the definition above.
    4. Be **objective and concise** — your goal is to provide structured, consistent, factual insights.

    ---

    ### Output Format:
    Return your findings **strictly in {response_format}**, with the following structure:

    {{ 
    {schema_lines}
    }}

    **Example:**
    {{
    {example_lines}
    }}

    ---

    Ensure your response is valid JSON, uses no extra commentary, and follows the specified schema exactly.
    """
    return prompt.strip()


# Read existing insights if available
if os.path.exists(STORE_INSIGHTS_PATH):
    with open(STORE_INSIGHTS_PATH, "r") as f:
        all_insights = json.load(f)
else:
    all_insights = {}

def save_insight(store_id, image_name, insights):
    store_data = all_insights.get(store_id, {"images": []})

    # ✅ Fix: parse if it's a string
    if isinstance(insights, str):
        try:
            insights = json.loads(insights.replace("'", "\""))
        except Exception:
            print(f"⚠️ Could not parse insights for {store_id} {image_name}")

    store_data["images"].append({
        "image_name": image_name,
        "insights": insights
    })
    all_insights[store_id] = store_data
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



def extract_frames(video_path, output_dir, frame_rate=20):
    os.makedirs(output_dir, exist_ok=True)
    vidcap = cv2.VideoCapture(video_path)
    output_dir = r"backend/sample_data/video_frames/"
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

    # 1️⃣ Validate image path
    if not os.path.exists(image_path):
        print(f" File not found: {image_path}")
        return None

    # 2️⃣ Encode image safely
    try:
        image_url = encode_image(image_path=image_path)
    except Exception as e:
        print(f"⚠️ Failed to encode image {image_path}: {e}")
        return None

    # 3️⃣ Prepare the messages
    messages = [
        {"role": "system", "content": build_detailed_prompt(config_path= IMAGE_PARAMETER_PATH)},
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
        
    # 4️⃣ Make API call safely
    try:
        response = client.chat.completions.create(
            model=deployment,
            messages=messages,
            max_tokens=500,
        )

        # Validate response structure
        if not response.choices or not hasattr(response.choices[0], "message"):
            print(f"⚠️ Unexpected response format for {image_path}")
            return None

        result = response.choices[0].message.content
        save_insight(store_id=store_id, image_name=filename,insights=result)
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

    # 1️⃣ Validate image path
    if not os.path.exists(video_path):
        print(f" File not found: {video_path}")
        return None

    # # 2️⃣ Encode image safely
    # try:
    #     image_url = encode_image(image_path=image_path)
    # except Exception as e:
    #     print(f"⚠️ Failed to encode image {image_path}: {e}")
    #     return None
    frames = extract_frames(video_path=video_path)
    # 3️⃣ Prepare the messages
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        "These are frames from a video that I want to upload. Generate a compelling description that I can upload along with the video."
                    )
                },
                *[
                    {"type": "image_url", "image_url": {"url": encode_image(image_path)}, "detail": "low"}
                    for image_path in frames
                ]
            ]
        }
    ],

    filename = os.path.basename(video_path)
    store_id = filename.split('-')[0] 
    match = re.search(r"\d{2}-\d{2}-\d{4}", filename)

    if match:
        date = match.group()
    else:
        date = '31-12-9999'
        
    # 4️⃣ Make API call safely
    try:
        response = client.chat.completions.create(
            model=deployment,
            messages=messages,
            max_tokens=500,
        )

        # Validate response structure
        if not response.choices or not hasattr(response.choices[0], "message"):
            print(f"⚠️ Unexpected response format for {video_path}")
            return None

        result = response.choices[0].message.content
        # save_insight(store_id=store_id, image_name=filename,insights=result)
        return result

    except OpenAIError as e:
        print(f"❌ OpenAI API error for {video_path}: {e}")
        return None
    except Exception as e:
        print(f"⚠️ Unexpected error analyzing {video_path}: {e}")
        return None
