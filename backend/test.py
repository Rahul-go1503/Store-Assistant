from utils.prompts import build_video_prompt
from utils.paths import VIDEO_PARAMETER_PATH

from handle_visuals.analyze_visual import analyze_store_video

# print(build_video_prompt(VIDEO_PARAMETER_PATH))

print(analyze_store_video(video_path="backend/sample_data/Output_videos/Store1-03-04-2024.mp4"))
