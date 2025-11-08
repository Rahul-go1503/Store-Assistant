
import base64
from mimetypes import guess_type
from config.OpenAIClient import client ,deployment

prompt = '''
You are an expert Retail Operations Analyst. Your task is to perform an objective, data-driven audit of the attached store image(s) based on the following operational metrics, scoring each from 1 (Poor/Critical Issue) to 5 (Excellent/No Issue). Do not generate any descriptive prose outside of the requested JSON fields.

**Metrics and Scoring:**
1. **Store Cleanliness:** (1=Filthy, 5=Spotless)
2. **Empty Shelves:** (1=Severe Stockout, 5=Fully Stocked)
3. **Queue Length:** (1=Long Queue >5 customers, 5=No Queue 0 customers)
4. **Product Misplacement:** (1=Widespread, 5=Perfect)
5. **Product Grouping:** (1=Confusing/Mixed, 5=Logical/Clear)
6. **Product Labeling:** (1=Missing/Unreadable, 5=Clear/Correct)
7. **Area Congestion:** (1=Blocked Aisles/Cluttered, 5=Clear)
8. **Staff Availability:** (1=No Staff Visible/Reachable, 5=Staff Easily Visible/Active)

Analyze the images and generate the Scorecard in the exact JSON format provided below. For the 'justification' field, be specific and limit your description to a maximum of 10 words.

{
  "scorecard": [
    {
      "metric": "Store Cleanliness",
      "score": 0, 
      "justification": "Observation..."
    },
    {
      "metric": "Empty Shelves",
      "score": 0, 
      "justification": "Observation..."
    },
    {
      "metric": "Queue Length",
      "score": 0, 
      "justification": "Observation..."
    },
    {
      "metric": "Product Misplacement",
      "score": 0, 
      "justification": "Observation..."
    },
    {
      "metric": "Product Grouping",
      "score": 0, 
      "justification": "Observation..."
    },
    {
      "metric": "Product Labeling",
      "score": 0, 
      "justification": "Observation..."
    },
    {
      "metric": "Area Congestion",
      "score": 0, 
      "justification": "Observation..."
    },
    {
      "metric": "Staff Availability",
      "score": 0, 
      "justification": "Observation..."
    }
  ],
  "overall_recommendation": "A single sentence summary of the main finding and required action."
}
'''

def encode_image(image_path):
    # Guess the MIME type
    mime_type, _ = guess_type(image_path)
    if mime_type is None:
        mime_type = 'application/octet-stream' 

    with open(image_path, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode("utf-8")
        
    return f"data:{mime_type};base64,{encoded_string}"

def analyze_store_image(image_path: str):
    # Send to LLM for visual analysis
    response = client.chat.completions.create(
        model=deployment,
        messages=[
            {
                "role": "system",
                "content": prompt
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Analyze following store image and provide a structured scorecard."},
                    {"type": "image_url", "image_url": {"url" : encode_image(image_path=image_path)}, "detail" : "low"}
                ]
            }
        ],
        max_tokens=500
    )
    return response.choices[0].message.content


