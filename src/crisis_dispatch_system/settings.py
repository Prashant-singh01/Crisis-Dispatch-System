from __future__ import annotations

import os

from crewai import LLM


def _normalize_ollama_model(model_name: str) -> str:
    normalized = model_name.strip()
    if normalized.startswith("ollama/"):
        normalized = normalized.split("/", 1)[1]
    if normalized == "llama3.1":
        return "llama3.1:latest"
    if normalized == "llama3.2":
        return "llama3.2:3b"
    return normalized or "llama3.1:latest"


def build_ollama_llm() -> LLM:
    crew_model = os.getenv("CREW_LLM_MODEL", "").strip()
    temperature = float(os.getenv("OLLAMA_TEMPERATURE", "0.2"))
    if crew_model:
        llm_kwargs = {
            "model": crew_model,
            "temperature": temperature,
        }
        if crew_model.startswith("ollama/"):
            llm_kwargs["base_url"] = (
                os.getenv("OLLAMA_BASE_URL")
                or os.getenv("API_BASE")
                or "http://localhost:11434"
            )
        return LLM(**llm_kwargs)

    model = _normalize_ollama_model(
        os.getenv("OLLAMA_MODEL") or os.getenv("MODEL") or "llama3.1:latest"
    )
    base_url = (
        os.getenv("OLLAMA_BASE_URL")
        or os.getenv("API_BASE")
        or "http://localhost:11434"
    )
    return LLM(
        model=f"ollama/{model}",
        base_url=base_url,
        temperature=temperature,
    )
