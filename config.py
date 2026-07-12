from agents import set_default_openai_api, set_default_openai_client, set_tracing_disabled

from llm import get_raw_client


def configure_openrouter() -> None:
    client = get_raw_client()
    set_default_openai_client(client, use_for_tracing=False)
    # OpenRouter speaks the Chat Completions shape, not OpenAI's Responses API.
    set_default_openai_api("chat_completions")
    # We don't have an OpenAI key for the SDK's built-in tracing export.
    set_tracing_disabled(True)