"""Simple CLI loop — record, transcribe, reply, speak, repeat until Ctrl-C."""
import asyncio
import os

from stack.config import load
from stack.pipeline import Pipeline


async def claude_call(transcript: str) -> str:
    if not os.getenv("ANTHROPIC_API_KEY"):
        return f"You said: {transcript}"
    import anthropic
    client = anthropic.AsyncAnthropic()
    r = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=200,
        system="You are a friendly assistant. Keep replies short and natural.",
        messages=[{"role": "user", "content": transcript}],
    )
    return r.content[0].text


async def main():
    try:
        cfg = load("./stack/config.yaml")
    except FileNotFoundError:
        from stack.pipeline import PipelineConfig
        cfg = PipelineConfig()

    p = Pipeline(cfg, llm_call=claude_call)
    print("Press Ctrl-C to exit. Listening for 5s each turn...")
    while True:
        try:
            result = await p.run_once(duration_seconds=5.0)
            print(f">>> {result.get('transcript', '')}")
            print(f"<<< {result.get('reply', '')}")
        except KeyboardInterrupt:
            print("\nBye.")
            return


if __name__ == "__main__":
    asyncio.run(main())
