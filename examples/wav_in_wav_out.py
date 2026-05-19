"""File-based pipeline — transcribe an input WAV, produce an output WAV with the reply.

Useful for testing without a microphone or speaker.
"""
import asyncio
import os
import subprocess
import sys
from pathlib import Path

import anthropic


async def main():
    if len(sys.argv) < 3:
        print("Usage: python wav_in_wav_out.py input.wav output.wav")
        sys.exit(1)

    input_wav, output_wav = sys.argv[1], sys.argv[2]

    # Transcribe
    txt = Path(input_wav + ".txt")
    subprocess.run([
        "./whisper.cpp/main",
        "-m", "./models/ggml-base.bin",
        "-f", input_wav,
        "-nt", "-otxt",
    ], check=True, capture_output=True)
    transcript = txt.read_text().strip()
    txt.unlink(missing_ok=True)
    print(f"Transcript: {transcript}")

    # Claude
    client = anthropic.AsyncAnthropic()
    r = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=200,
        system="Reply naturally in one or two short sentences.",
        messages=[{"role": "user", "content": transcript}],
    )
    reply = r.content[0].text
    print(f"Reply: {reply}")

    # TTS
    subprocess.run([
        "piper",
        "--model", "./voices/de_DE-thorsten-medium.onnx",
        "--output_file", output_wav,
    ], input=reply, text=True, check=True)
    print(f"Wrote {output_wav}")


if __name__ == "__main__":
    asyncio.run(main())
