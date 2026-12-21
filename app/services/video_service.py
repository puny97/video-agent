from uuid import uuid4

from app.schemas.video import VideoCreateRequest
from main import run_pipeline

video_jobs = {}


def create_video_job(request: VideoCreateRequest):
    video_id = str(uuid4())

    video_jobs[video_id] = {
        "video_id": video_id,
        "status": "queued",
        "result": None,
        "error": None,
    }

    return video_id


def process_video(video_id: str, request: VideoCreateRequest):
    video_jobs[video_id]["status"] = "processing"

    try:
        result = run_pipeline(source=request.source, language=request.language)

        result.pop("rag_chain", None)

        video_jobs[video_id]["result"] = result
        video_jobs[video_id]["status"] = "completed"

    except (OSError, RuntimeError, ValueError, TypeError, KeyError) as error:
        video_jobs[video_id]["status"] = "failed"
        video_jobs[video_id]["error"] = f"Video processing failed: {error}"
