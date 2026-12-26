
import os
import httpx


GROQ_API_URL = "https://api.groq.com/openai/v1/audio/transcriptions"


def transcribe_audio(audio_file):

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is not configured."
        )

    with open(audio_file, "rb") as audio:

        response = httpx.post(
            GROQ_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}"
            },
            data={
                "model": "whisper-large-v3-turbo",
                "language": "en",
                "response_format": "json"
            },
            files={
                "file": (
                    os.path.basename(audio_file),
                    audio
                )
            },
            timeout=120.0
        )

    response.raise_for_status()

    result = response.json()

    return result.get("text", "").strip()
