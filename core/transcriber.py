import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME") or "gpt-transcribe"

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def transcribe_chunk_openai(chunk_path: str, language: str = "en") -> str:
    """
    Transcribes a single chunk using OPENAI
    """
    with open(chunk_path, "rb") as audio_file:
        transcription = client.audio.transcriptions.create(
            model=MODEL_NAME,
            file=audio_file,
            languages=[language],
        )

    return transcription.text


def transcribe_all(chunks: list, language: str = "en") -> str:
    """
    Transcribe all chunks and return the combined transcription"""

    full_transcription = ""

    for i, chunk in enumerate(chunks):
        print(f"Transcribing chunk {i + 1}/{len(chunks)}...")
        text = transcribe_chunk_openai(chunk, language)
        if not text.strip():
            raise RuntimeError(
                f"Transcription returned no text for chunk {i + 1}/{len(chunks)}. "
                "Confirm that the audio contains intelligible speech."
            )

        full_transcription += text + " "
        print(f"Chunk {i + 1} transcription: {text}")

    print("Transcription complete.")

    return full_transcription.strip()
