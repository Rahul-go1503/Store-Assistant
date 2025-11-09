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
        if "type" in p:
            line += f" (type: {p['type']})"
        if "scale" in p:
            line += f" (scale: {p['scale']})"
        if "category_values" in p:
            line += f" (categories: {', '.join(p['category_values'])})"
        if "benchmark" in p:
            bench = p["benchmark"]
            line += f" — Benchmark: target={bench['target']} ({bench['direction']})"
        param_desc_lines.append(line)
    param_desc_block = "\n".join(param_desc_lines)

    # Build schema lines dynamically from outputs
    schema_lines_list = []
    example_lines_list = []
    for p in parameters:
        outputs = p.get("outputs", {})
        for key, field_name in outputs.items():
            schema_lines_list.append(f'  "{field_name}": "<value>"')
            # Add smarter examples based on type or name
            example_value = "example_value"
            if "score" in key or "pct" in key or "count" in key:
                example_value = 7 if "score" in key else 12 if "count" in key else 10
            elif "category" in key:
                if "category_values" in p:
                    example_value = p["category_values"][0]
                else:
                    example_value = "example_category"
            elif "confidence" in key:
                example_value = 0.85
            elif "alert" in key or "meets_benchmark" in key:
                example_value = True
            elif "text" in key:
                example_value = "example remark"
            example_lines_list.append(f'  "{field_name}": {json.dumps(example_value)}')

    schema_lines = "\n".join(schema_lines_list)
    example_lines = "\n".join(example_lines_list)
    prompt = f"""{context}

    Your task is to carefully analyze a given store image and evaluate it on the following parameters. Identify the area or section of the store shown in the image, and assess it based on these criteria. For each parameter, determine whether the observed value is above or below its benchmark and flag alerts accordingly.
    {param_desc_block}
    Benchmarks and Alert Rules - 
    For each parameter that defines a benchmark:
    1. If direction is "higher_is_better": meets_benchmark = (value >= target); alert = !meets_benchmark.
    2. If direction is "lower_is_better": meets_benchmark = (value <= target); alert = !meets_benchmark.
    3. Equality with the target counts as meeting the benchmark (no alert).
    4. Include a confidence score (0.0–1.0) reflecting visual clarity, occlusions, camera angle, and scene coverage.
    5. Produce a top-level "alerts" array summarizing any triggered alerts with: parameter_name, observed_value, benchmark_target, direction, severity (low|medium|high), and a brief reason.
    Severity guidance:
    High: large deviation (≈ ≥25% relative for lower_is_better, or ≥2 points below a 1–10 target).
    Medium: moderate deviation (≈ 10–25% relative, or ~1 point below target).
    Low: minor deviation (<10% relative, or <1 point below target).
    For categorical-only parameters, trigger alerts only if explicit category rules are provided; otherwise, rely on the numeric benchmark if available.
    
    ### Instructions:
        1. Look at the store image as if you are performing an **in-store audit**.
        2. Pay attention to visual indicators such as:
        - Cleanliness of floors, shelves, and checkout areas.
        - Stock levels and empty shelves.
        - Length of queues or congestion at billing counters.
        - Lighting quality, signage, and overall presentation.
        3. For each parameter, provide a **numerical or categorical value** according to the definition above.
        4. Set the corresponding meets_benchmark flag and alert flag per the rules above. Provide a confidence score. If areas are partially occluded or not fully visible, estimate cautiously and lower confidence.
        5. Be **objective and concise** — your goal is to provide structured, consistent, factual insights.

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

