"""The main pipeline — mic → whisper.cpp → LLM → Piper → speaker."""
from __future__ import annotations

import asyncio
import subprocess
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class PipelineConfig:
    whisper_bin: str = "./whisper.cpp/main"
    whisper_model: str = "./models/ggml-base.bin"
    whisper_threads: int = 4
    whisper_language: str = "auto"

    piper_bin: str = "piper"
    piper_voice: str = "./voices/de_DE-thorsten-medium.onnx"
    piper_length_scale: float = 1.0

    sample_rate: int = 16000
    output_sample_rate: int = 22050


class Pipeline:
    """STT + LLM + TTS pipeline.

    Plug in your own LLM callable. The pipeline records audio, transcribes,
    sends transcript to your LLM, speaks the reply.
    """

    def __init__(self, config: PipelineConfig, llm_call):
        self.config = config
        self.llm_call = llm_call  # async callable: str -> str

    async def run_once(self, duration_seconds: float = 5.0) -> dict:
        """Record, transcribe, call LLM, speak. Returns timing/text info."""
        import time
        out = {}

        t0 = time.time()
        audio = self._record(duration_seconds)
        out["t_record_ms"] = int((time.time() - t0) * 1000)

        t0 = time.time()
        transcript = self._transcribe(audio)
        out["transcript"] = transcript
        out["t_stt_ms"] = int((time.time() - t0) * 1000)

        if not transcript.strip():
            out["reply"] = ""
            return out

        t0 = time.time()
        reply = await self.llm_call(transcript)
        out["reply"] = reply
        out["t_llm_ms"] = int((time.time() - t0) * 1000)

        t0 = time.time()
        self._speak(reply)
        out["t_tts_ms"] = int((time.time() - t0) * 1000)

        return out

    def _record(self, duration: float) -> np.ndarray:
        import sounddevice as sd
        audio = sd.rec(
            int(duration * self.config.sample_rate),
            samplerate=self.config.sample_rate,
            channels=1,
            dtype="int16",
        )
        sd.wait()
        return audio.flatten()

    def _transcribe(self, audio: np.ndarray) -> str:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            with wave.open(tmp, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(self.config.sample_rate)
                wf.writeframes(audio.tobytes())
            wav_path = tmp.name

        cmd = [
            self.config.whisper_bin,
            "-m", self.config.whisper_model,
            "-f", wav_path,
            "-t", str(self.config.whisper_threads),
            "-l", self.config.whisper_language,
            "-nt",  # no timestamps
            "-otxt",  # output to .txt
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            txt_path = wav_path.replace(".wav", ".wav.txt")
            try:
                return Path(txt_path).read_text().strip()
            except FileNotFoundError:
                # fallback: parse from stdout (older whisper.cpp versions)
                return self._parse_whisper_stdout(result.stdout)
        finally:
            Path(wav_path).unlink(missing_ok=True)
            Path(wav_path + ".txt").unlink(missing_ok=True)

    def _parse_whisper_stdout(self, output: str) -> str:
        lines = []
        for line in output.splitlines():
            line = line.strip()
            if line.startswith("[") or line.startswith("whisper_") or not line:
                continue
            lines.append(line)
        return " ".join(lines)

    def _speak(self, text: str) -> None:
        if not text.strip():
            return
        # Pipe text into piper, which writes WAV to stdout, then play via aplay/afplay
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav_path = tmp.name

        try:
            piper_cmd = [
                self.config.piper_bin,
                "--model", self.config.piper_voice,
                "--output_file", wav_path,
                "--length_scale", str(self.config.piper_length_scale),
            ]
            subprocess.run(piper_cmd, input=text, text=True, timeout=30, check=True)

            # Play with whichever audio tool is available
            for player in ["aplay", "afplay", "play"]:
                try:
                    subprocess.run([player, wav_path], capture_output=True, timeout=30, check=True)
                    return
                except (FileNotFoundError, subprocess.CalledProcessError):
                    continue
        finally:
            Path(wav_path).unlink(missing_ok=True)
