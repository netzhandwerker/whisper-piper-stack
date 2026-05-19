"""End-to-end demo. Run with: python -m stack.demo

Records 5 seconds, transcribes, calls Claude, speaks reply.
"""
from __future__ import annotations

import asyncio
import os
import sys

from stack.config import load
from stack.pipeline import Pipeline, PipelineConfig


async def claude_call(transcript: str) -> str:
    """Call Anthropic Claude with the transcript."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        return "(set ANTHROPIC_API_KEY to enable LLM)"
    import anthropic
    client = anthropic.AsyncAnthropic()
    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=200,
        system="You are a friendly assistant. Keep replies under 20 words. Be conversational.",
        messages=[{"role": "user", "content": transcript}],
    )
    return response.content[0].text


async def main():
    try:
        config = load("./stack/config.yaml")
    except FileNotFoundError:
        config = PipelineConfig()

    pipeline = Pipeline(config, llm_call=claude_call)

    print("Recording 5 seconds — speak now...")
    result = await pipeline.run_once(duration_seconds=5.0)

    print(f"\nTranscript: {result.get('transcript', '')!r}")
    print(f"Reply:      {result.get('reply', '')!r}")
    print(f"\nTiming:")
    print(f"  record  {result.get('t_record_ms', 0):>5}ms")
    print(f"  STT     {result.get('t_stt_ms', 0):>5}ms")
    print(f"  LLM     {result.get('t_llm_ms', 0):>5}ms")
    print(f"  TTS     {result.get('t_tts_ms', 0):>5}ms")


if __name__ == "__main__":
    asyncio.run(main())
