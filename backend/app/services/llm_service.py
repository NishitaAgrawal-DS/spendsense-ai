
import requests

OLLAMA_API_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"


def generate_response(prompt: str) -> str:
    """
    Generate a response using the locally running Ollama model.
    """

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False
    }

    try:
        response = requests.post(
            OLLAMA_API_URL,
            json=payload,
            timeout=120
        )

        response.raise_for_status()

        result = response.json()

        return result["response"].strip()

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Unable to communicate with Ollama: {exc}"
        ) from exc
