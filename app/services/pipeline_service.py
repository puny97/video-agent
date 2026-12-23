from dotenv import load_dotenv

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

    print("Starting AI video assistant")

    chunks = process_input(source)

    transcript = transcribe_all(chunks, language)

    print(f"Raw transcription (first 500 characters): {transcript:[500]}")

    title = generate_title(transcript)

    summary = summarize(transcript)

    action_items = extract_action_items(transcript)

    decisions = extract_key_decisions(transcript)

    questions = extract_questions(transcript)

    rag_chain = build_rag_chain(transcript, video_id or "")

    return {
        "title": title,
        "transcript": transcript,
        "summary": summary,
        "action_items": action_items,
        "decisions": decisions,
        "questions": questions,
        "rag_chain": rag_chain,
    }
