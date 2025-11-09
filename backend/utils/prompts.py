import json

def build_image_prompt(config_path: str) -> str:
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


def build_video_prompt(config_path: str) -> str:
    import json

    with open(config_path, "r") as f:
        config = json.load(f)

    context = config.get("context", "You are an intelligent video analysis assistant.")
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

    # Build schema + example separately
    schema_lines = "\n".join([f'  "{p["name"]}": "<value>"' for p in parameters])
    example_lines = "\n".join([f'  "{p["name"]}": "example_value"' for p in parameters])

    # Build the prompt
    prompt = f"""{context}

    Your task is to carefully analyze a **store surveillance video** and evaluate it on the following parameters.
    Each parameter is described below so you understand what to observe throughout the video duration.

    {param_desc_block}

    ---

    ### Instructions:
    1. Treat the video as a **real-time store walkthrough or CCTV recording**.
    2. Observe visual aspects over time — not just single frames. Consider:
        - Changes in **cleanliness** (e.g., floor litter, spills, organization).
        - Variations in **stock levels** (e.g., shelves becoming emptier).
        - **Customer traffic and queue dynamics** (e.g., how queues form or dissolve).
        - **Lighting or activity patterns** that indicate operational consistency.
    3. Aggregate your understanding across the entire video:
        - Focus on **dominant trends** rather than isolated moments.
        - Consider **temporal consistency** — does the condition stay stable or fluctuate?
    4. For each parameter, provide a **single representative score or value** summarizing the full video.
    5. Be **objective, factual, and consistent** — do not speculate beyond what is visible.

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

    Ensure your response is valid JSON, contains no explanations or commentary, 
    and summarizes the entire video (not individual frames).
    """
    return prompt.strip()
