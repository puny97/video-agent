from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.schemas.video import VideoCreateRequest, VideoJobResponse, VideoStatusResponse
from app.services.video_service import create_video_job, process_video, video_jobs

router = APIRouter(prefix="/videos", tags=["Videos"])


@router.post("", response_model=VideoJobResponse, status_code=status.HTTP_202_ACCEPTED)
def create_video(request: VideoCreateRequest, background_tasks: BackgroundTasks):

    video_id = create_video_job(request)

    background_tasks.add_task(process_video, video_id, request)

    return {
        "video_id": video_id,
        "status": "queued",
        "message": "Video processing has been started",
    }


@router.get("/{video_id}/status", response_model=VideoStatusResponse)
def get_video_status(video_id: str):
    job = video_jobs.get(video_id)

    if not job:
        raise HTTPException(status_code=404, detail="Video job not found")

    return job
