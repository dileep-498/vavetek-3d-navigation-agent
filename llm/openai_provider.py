import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


class OpenAIProvider:

    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY is missing. "
                "Configure it in your .env file."
            )

        base_url = os.getenv(
            "OPENAI_BASE_URL",
            "https://api.openai.com/v1"
        )

        self.model = os.getenv(
            "OPENAI_MODEL",
            "gpt-4.1-mini"
        )

        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )

    def generate(self, prompt, system=None):

        messages = []

        if system:
            messages.append({
                "role": "system",
                "content": system
            })

        messages.append({
            "role": "user",
            "content": prompt
        })

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages
        )

        content = response.choices[0].message.content

        if not content:
            raise RuntimeError("LLM returned an empty response.")

        return content