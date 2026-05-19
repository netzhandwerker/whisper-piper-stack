# whisper-piper-stack

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](#)
[![Local-first](https://img.shields.io/badge/runs-on--device-green.svg)](#)

**On-device speech-to-text + LLM + text-to-speech.** No cloud STT. No cloud TTS. The LLM call is the only thing that leaves your machine (and you can swap that for a local model too).

Components:

```
   Microphone ──▶ Whisper.cpp ──▶ LLM ──▶ Piper TTS ──▶ Speaker
                  (STT, C++)              (German etc.)
```

Built as the local layer of [Robert](#), a privacy-first AI voice companion for elderly users. The cloud LLM call is pseudonymized via [pii-redaction-layer](https://github.com/netzhandwerker/pii-redaction-layer) and routed through [multi-llm-router](https://github.com/netzhandwerker/multi-llm-router) — see the architecture diagram below.

## Why local STT and TTS

For voice applications targeting elderly users, schools, or anywhere data residency matters:

- **STT to OpenAI Whisper API** = every spoken word ships to the US
- **TTS via ElevenLabs / Google Cloud** = every generated audio sample logged with your account
- **Whisper.cpp + Piper** = audio never leaves the device

Same quality (Whisper is the same model). Latency is similar or better for small inputs (no round-trip). Cost: zero per request.

## Quickstart

```bash
git clone https://github.com/netzhandwerker/whisper-piper-stack.git
cd whisper-piper-stack
./scripts/install.sh   # downloads models, builds whisper.cpp
python -m stack.demo
```

The demo records 5 seconds from your default mic, transcribes, calls Claude, speaks the reply.

## Architecture

```
                              ┌─────────────────────┐
                              │   audio in (mic)    │
                              └──────────┬──────────┘
                                         │ 16kHz mono WAV
                                         ▼
                              ┌─────────────────────┐
                              │   whisper.cpp       │
                              │   (small or base)   │
                              └──────────┬──────────┘
                                         │ transcript
                                         ▼
                              ┌─────────────────────┐
                              │   PII redaction     │ ← pii-redaction-layer
                              │   (pseudonymize)    │
                              └──────────┬──────────┘
                                         │ redacted text
                                         ▼
                              ┌─────────────────────┐
                              │   LLM call          │ ← multi-llm-router
                              │  (cloud or local)   │   (Bedrock EU preferred)
                              └──────────┬──────────┘
                                         │ reply with tokens
                                         ▼
                              ┌─────────────────────┐
                              │   restore tokens    │
                              └──────────┬──────────┘
                                         │ plain reply
                                         ▼
                              ┌─────────────────────┐
                              │   Piper TTS         │
                              │   (de_DE voice)     │
                              └──────────┬──────────┘
                                         │ 22kHz mono WAV
                                         ▼
                              ┌─────────────────────┐
                              │   audio out (speaker)│
                              └─────────────────────┘
```

The three middle stages (redaction → LLM → restore) are optional. For fully offline mode, point at a local LLM (llama.cpp, ollama, etc.) and skip the redaction.

## Component sizes (May 2026)

| Component | Disk | RAM at idle | RAM at inference |
|---|---|---|---|
| whisper.cpp + base model | ~150 MB | ~50 MB | ~500 MB |
| whisper.cpp + small model | ~500 MB | ~150 MB | ~1.5 GB |
| Piper + de_DE voice (medium) | ~70 MB | ~30 MB | ~150 MB |
| Total typical (base + medium) | ~220 MB | ~80 MB | ~700 MB |

Runs comfortably on a Raspberry Pi 5 with 8 GB RAM. Real-time factor on RPi 5: ~0.4x for base, ~1.2x for small.

## Configuration

`stack/config.yaml`:

```yaml
audio:
  sample_rate: 16000
  channels: 1
  device: default

whisper:
  model: ./models/ggml-base.bin     # or ggml-small.bin
  language: auto                    # or de, en, fr...
  threads: 4

llm:
  provider: bedrock                 # bedrock | anthropic | openai | local
  model: eu.anthropic.claude-sonnet-4-20250514-v1:0
  system_prompt: |
    You are a friendly assistant. Keep replies under 20 words.
    Be conversational. Don't list bullet points.

redaction:
  enabled: true
  locale: de_DE

piper:
  voice: ./voices/de_DE-thorsten-medium.onnx
  speaker: 0
  length_scale: 1.0
```

## Examples

- [`examples/cli.py`](examples/cli.py) — record from mic, full pipeline, play through speaker
- [`examples/wav_in_wav_out.py`](examples/wav_in_wav_out.py) — file-based, useful for testing without microphone
- [`examples/streaming.py`](examples/streaming.py) — chunked STT for longer recordings

## What this is not

- **Not a full voice agent.** No turn-taking, no wake-word, no interruption handling. Add those on top.
- **Not a phone integration.** For SIP voice agents, see [vapi-byo-sip-watchdog](https://github.com/netzhandwerker/vapi-byo-sip-watchdog).
- **Not a wake-word detector.** Use [porcupine](https://picovoice.ai) or [openwakeword](https://github.com/dscripka/openWakeWord) in front.

## What this is

A reference for assembling **local STT + cloud LLM + local TTS** the way it actually works in production — including the pseudonymization layer that keeps personal data out of the cloud call.

## Hardware tested

| Device | Whisper model | LLM | Piper voice | Acceptable? |
|---|---|---|---|---|
| Apple M2 MacBook | small | Claude Sonnet | medium | yes |
| Raspberry Pi 5 (8 GB) | base | Claude Sonnet | medium | yes, ~2-3s end-to-end |
| Intel NUC (16 GB) | small | local Llama 3.1 | medium | yes (fully offline) |
| Raspberry Pi 4 (4 GB) | tiny.en | Claude Haiku | low | borderline, ~5-6s |

## License

MIT. Whisper.cpp is MIT (ggerganov/whisper.cpp). Piper is MIT (rhasspy/piper). Voice models have their own licenses — see Piper voices README.

## Author

Built by [Daniel Wesseling](https://github.com/danielwesseling) at [Die Netzhandwerker](https://netzhandwerker.de). Part of the Robert architecture (privacy-first AI voice companion, prototype 2026).
