"""Load YAML config and produce a PipelineConfig."""
from __future__ import annotations

from pathlib import Path

import yaml

from stack.pipeline import PipelineConfig


def load(path: str | Path) -> PipelineConfig:
    data = yaml.safe_load(Path(path).read_text())
    whisper = data.get("whisper", {})
    piper = data.get("piper", {})
    audio = data.get("audio", {})

    return PipelineConfig(
        whisper_bin=whisper.get("bin", PipelineConfig.whisper_bin),
        whisper_model=whisper.get("model", PipelineConfig.whisper_model),
        whisper_threads=whisper.get("threads", PipelineConfig.whisper_threads),
        whisper_language=whisper.get("language", PipelineConfig.whisper_language),
        piper_bin=piper.get("bin", PipelineConfig.piper_bin),
        piper_voice=piper.get("voice", PipelineConfig.piper_voice),
        piper_length_scale=piper.get("length_scale", PipelineConfig.piper_length_scale),
        sample_rate=audio.get("sample_rate", PipelineConfig.sample_rate),
    )
