import json
import os
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from sarvamai import SarvamAI

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME") or "gpt-transcribe"

openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
sarvam_client = SarvamAI(api_subscription_key=os.getenv("SARVAM_API_KEY"))


def transcribe_chunk_openai(chunk_path: str, language: str = "en") -> str:
    """
    Transcribes a single chunk using OPENAI
    """

    language = "en" if language.lower().strip() == "english" else language

    with open(chunk_path, "rb") as audio_file:
        transcription = openai_client.audio.transcriptions.create(
            model=MODEL_NAME,
            file=audio_file,
            languages=[language],
        )

    return transcription.text


def send_to_sarvam(chunk_path: str, language: str) -> str:
    """
    Transcribes a single chunk using SarvamAI
    """
    with open(chunk_path, "rb") as audio_file:
        transcription = sarvam_client.speech_to_text.transcribe(
            file=audio_file, model="saaras:v4", mode="transcribe"
        )

    return transcription.transcript


def transcribe_sarvam_batch(chunks: list[str], language: str) -> str:

    if not chunks:
        return ""

    if not sarvam_client:
        raise RuntimeError(
            "SarvamAI client is not initialized. Please set the SARVAM_API_KEY environment variable."
        )

    language_config = {
        "hindi": {
            "language_code": "hi-IN",
            "mode": "transcribe",
        },
        "hinglish": {"language_code": "hi-IN", "mode": "codemix"},
    }

    config = language_config[language.lower()]

    all_transcripts = []

    # Maximum 20 audio files per Sarvam batch
    for start in range(0, len(chunks), 20):
        batch_chunks = chunks[start : start + 20]

        print(f"Starting Sarvam batch with {len(batch_chunks)} audio files...")

        job = sarvam_client.speech_to_text_job.create_job(
            model="saaras:v4",
            mode=config["mode"],
            language_code=config["language_code"],
        )

        # Upload all chunks together
        job.upload_files(file_paths=batch_chunks)

        # Start Transcription
        job.start()

        # Wait untill processing completes
        job.wait_until_complete(poll_interval=5, timeout=1800)

        # Check Results
        file_results = job.get_file_results()

        failed = file_results["failed"]

        if failed:
            errors = [
                f"{item['file_name']} : {item['error_message']}" for item in failed
            ]

            raise RuntimeError("Sarvam Tarnscription failed: \n" + "\n".join(errors))

        successful = file_results["successful"]

        if len(successful) != len(batch_chunks):
            raise RuntimeError("Sarvam did not successfully process all the chunks")

        # Download outputs into a temporary directory
        with tempfile.TemporaryDirectory() as temp_dir:
            job.download_outputs(output_dir=temp_dir)

            output_files = list(Path(temp_dir).glob("*.json"))

            # Sarvam's numbered output files follow the
            # uploaded-file order (e.g. 0.json, 1.json, ...).
            output_files.sort(
                key=lambda path: (
                    (0, int(path.stem)) if path.stem.isdigit() else (1, path.name)
                )
            )

            if len(output_files) != len(batch_chunks):
                raise RuntimeError(
                    "Number of downloaded transcripts "
                    "does not match the uploaded chunks."
                )

            for output_file in output_files:
                with open(output_file, "r", encoding="utf-8") as file:
                    result = json.load(file)

                transcript = result.get("transcript", "")

                if not transcript:
                    raise RuntimeError(f"Empty transcript: {output_file.name}")

                all_transcripts.append(transcript)

    print("Sarvam batch completed")

    return " ".join(all_transcripts)


def transcribe_all(chunks: list[str], language: str) -> str:
    """
    Transcribe all chunks and return the combined transcription"""

    language = language.lower().strip()

    if language == "english":
        full_transcription = []

        for i, chunk in enumerate(chunks):
            print(f"Transcribing chunk {i + 1}/{len(chunks)}...")
            transcript = transcribe_chunk_openai(chunk, language)
            if not transcript.strip():
                raise RuntimeError(
                    f"Transcription returned no text for chunk {i + 1}/{len(chunks)}. "
                    "Confirm that the audio contains intelligible speech."
                )

            full_transcription.append(transcript.strip())

        print("Transcription complete.")

        return " ".join(full_transcription)

    elif language in ("hindi", "hinglish"):
        return transcribe_sarvam_batch(chunks, language)

    else:
        raise ValueError(f"Unsupported Lnaguage: {language}")
