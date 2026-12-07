"""Record and replay model answers, so a run is repeatable and works offline."""

import hashlib
import json
from pathlib import Path

from pydantic import BaseModel

from clearline.models import Claim


class CachedAnswer(BaseModel):
    model_id: str
    prompt_version: str
    payload: dict
    claim: Claim
    input_tokens: int


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def cache_key(model_id: str, prompt_version: str, prompt: str, payload: dict) -> str:
    """Changes if the model, the prompt text or any input changes."""
    parts = [model_id, prompt_version, prompt, canonical(payload)]
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


class Cache:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def get(self, key: str) -> CachedAnswer | None:
        path = self.directory / f"{key}.json"
        return CachedAnswer.model_validate_json(path.read_text()) if path.exists() else None

    def put(self, key: str, answer: CachedAnswer) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / f"{key}.json").write_text(answer.model_dump_json(indent=2) + "\n")
        (self.directory / "model.txt").write_text(answer.model_id + "\n")

    def recorded_model(self) -> str | None:
        """The model the answers came from, so replay works with no environment set."""
        path = self.directory / "model.txt"
        return path.read_text().strip() if path.exists() else None
