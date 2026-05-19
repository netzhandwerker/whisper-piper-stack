"""Streaming chunked-STT example for longer recordings.

Records 30 seconds in 5-second chunks, transcribes each in the background,
prints transcripts as they arrive.
"""
import asyncio
import sys

from stack.pipeline import Pipeline, PipelineConfig


async def main():
    cfg = PipelineConfig()
    p = Pipeline(cfg, llm_call=lambda x: asyncio.sleep(0))

    chunk_seconds = 5.0
    total_seconds = 30.0
    chunks = int(total_seconds / chunk_seconds)

    print(f"Recording {total_seconds}s in {chunks}x{chunk_seconds}s chunks...")
    for i in range(chunks):
        audio = p._record(chunk_seconds)
        transcript = p._transcribe(audio)
        print(f"[{i+1}/{chunks}] {transcript}")


if __name__ == "__main__":
    asyncio.run(main())
