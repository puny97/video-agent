from uuid import uuid4

from dotenv import load_dotenv

from app.core.metrics import track_duration
from core.extractor import (
    extract_action_items,
    extract_key_decisions,
    extract_questions,
)
from core.rag_engine import build_rag_chain
from core.summarize import generate_title, summarize
from core.transcriber import transcribe_all
from utils.audio_processor import process_input

load_dotenv()


def run_video_pipeline(
    source: str, video_id: str | None = None, language: str = "english"
) -> dict:
    """
    Execute the complete AI video processing pipeline.

    This function contains the AI workflow only.
    It does not interact with the database or Celery.
    """

    video_id = video_id or str(uuid4())

    print("Starting AI video assistant")

    with track_duration("pipeline.total"):
        with track_duration("audio.extraction"):
            chunks = process_input(source)

        with track_duration("transcription"):
            transcript = transcribe_all(chunks, language)

        print(f"Raw transcription (first 500 characters): {transcript[:500]}")

        with track_duration("title.generation"):
            title = generate_title(transcript)

        with track_duration("summarization"):
            summary = summarize(transcript)

        with track_duration("action_items.extraction"):
            action_items = extract_action_items(transcript)

        with track_duration("decisions.extraction"):
            decisions = extract_key_decisions(transcript)

        with track_duration("questions.extraction"):
            questions = extract_questions(transcript)

        with track_duration("rag.setup"):
            rag_chain = build_rag_chain(
                transcript=transcript,
                video_id=video_id,
            )

        return {
            "title": title,
            "transcript": transcript,
            "summary": summary,
            "action_items": action_items,
            "decisions": decisions,
            "questions": questions,
            "rag_chain": rag_chain,
        }
