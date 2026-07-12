import json
import os

from dotenv import load_dotenv
from openai import AsyncOpenAI

from agents import OpenAIChatCompletionsModel

load_dotenv()

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")

MODEL_NAME = os.environ.get("OPENROUTER_MODEL", "anthropic/claude-sonnet-4.6")

_client = None


def get_raw_client():
    global _client
    if _client is None:
        if not OPENROUTER_API_KEY:
            raise RuntimeError("OPENROUTER_API_KEY is not set in your environment.")
        _client = AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY,
            default_headers={
                "HTTP-Referer": os.environ.get("OPENROUTER_SITE_URL", "http://localhost"),
                "X-Title": os.environ.get("OPENROUTER_SITE_NAME", "Interview Prep Coach"),
            },
        )
    return _client


_model = None


def get_model():
    global _model
    if _model is None:
        _model = OpenAIChatCompletionsModel(model=MODEL_NAME, openai_client=get_raw_client())
    return _model


async def generate_json(system_prompt: str, user_prompt: str) -> dict:
    client = get_raw_client()
    response = await client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": system_prompt
                + "\n\nRespond with ONLY a valid JSON object. No markdown fences, no preamble.",
            },
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.4,
    )
    raw = (response.choices[0].message.content or "").strip()
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"error": "Failed to parse model output as JSON.", "raw": raw}