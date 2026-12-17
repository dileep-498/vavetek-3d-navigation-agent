
import requests


class OllamaProvider:

    def __init__(
        self,
        model="qwen2.5:1.5b",
        base_url="http://localhost:11434"
    ):
        self.model = model
        self.base_url = base_url

    def generate(self, prompt, system=None):

        url = f"{self.base_url}/api/generate"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False
        }

        if system:
            payload["system"] = system

        try:
            response = requests.post(
                url,
                json=payload,
                timeout=(10, 600)
            )

            response.raise_for_status()

            result = response.json()

            return result["response"]

        except requests.exceptions.ConnectionError:
            raise RuntimeError("Cannot connect to Ollama.")

        except requests.exceptions.Timeout:
            raise RuntimeError("Ollama response timed out.")

        except requests.exceptions.RequestException as error:
            raise RuntimeError(f"Ollama API error: {error}")
