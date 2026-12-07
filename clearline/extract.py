"""Ask the model what a memo says. It returns claims, never a match.

LLM_MODE: replay (default, cache only), record (call and save), live (call, do not save).
Any failure returns no claim, so the line goes to a human.
"""

import json
import os
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel

from clearline.cache import Cache, CachedAnswer, cache_key
from clearline.models import BankTxn, Claim
from config import PROMPT_VERSION, ROOT

Mode = Literal["replay", "record", "live"]
CACHE_DIR = ROOT / ".cache" / "llm"
PROMPT_PATH = ROOT / "prompts" / f"{PROMPT_VERSION}.md"
TIMEOUT_SECONDS = 10


class Extraction(BaseModel):
    claim: Claim | None
    model_id: str | None
    input_tokens: int = 0
    cached: bool = False
    error: str | None = None


class Stats(BaseModel):
    api_calls: int = 0
    cache_hits: int = 0
    failures: int = 0
    answers: int = 0
    input_tokens: int = 0

    @property
    def average_input_tokens(self) -> float:
        return self.input_tokens / self.answers if self.answers else 0.0


def build_payload(txn: BankTxn, customer_names: list[str]) -> dict:
    """Everything the model is allowed to see. No ids, balances, invoices or amounts."""
    return {"memo": txn.memo, "payer_name": txn.payer_name, "customer_names": customer_names}


class Extractor:
    def __init__(
        self, mode: Mode = "replay", model_id: str | None = None,
        cache_dir: Path = CACHE_DIR, client: Any = None,
    ) -> None:
        if mode not in ("replay", "record", "live"):
            raise ValueError(f"LLM_MODE must be replay, record or live, not {mode!r}")
        self.mode = mode
        self.cache = Cache(cache_dir)
        self.model_id = model_id or (self.cache.recorded_model() if mode == "replay" else None)
        self.prompt = PROMPT_PATH.read_text()
        self.stats = Stats()
        self._client = client

    @classmethod
    def from_env(cls) -> "Extractor":
        return cls(mode=os.environ.get("LLM_MODE", "replay"),
                   model_id=os.environ.get("GEMINI_MODEL_ID") or None)

    def extract(self, txn: BankTxn, customer_names: list[str]) -> Extraction:
        payload = build_payload(txn, customer_names)
        if not self.model_id:
            return self._failed("GEMINI_MODEL_ID is not set and nothing is recorded")
        key = cache_key(self.model_id, PROMPT_VERSION, self.prompt, payload)
        if self.mode == "replay":
            hit = self.cache.get(key)
            if hit is None:
                return self._failed("no recorded answer for this input")
            self.stats.cache_hits += 1
            return self._answered(hit.claim, hit.input_tokens, cached=True)
        try:
            claim, tokens = self._call(payload)
        except Exception as error:  # fail closed: any problem means a human looks
            return self._failed(f"{type(error).__name__}: {self._redact(str(error))[:300]}")
        if self.mode == "record":
            self.cache.put(key, CachedAnswer(
                model_id=self.model_id, prompt_version=PROMPT_VERSION, payload=payload,
                claim=claim, input_tokens=tokens))
        return self._answered(claim, tokens, cached=False)

    def _call(self, payload: dict) -> tuple[Claim, int]:
        if self._client is None:
            from google import genai
            from google.genai import types

            self._client = genai.Client(http_options=types.HttpOptions(
                retry_options=types.HttpRetryOptions(attempts=2)))  # reads GEMINI_API_KEY
        self.stats.api_calls += 1
        interaction = self._client.interactions.create(
            model=self.model_id,
            system_instruction=self.prompt,
            input=json.dumps(payload),
            response_format={"type": "text", "mime_type": "application/json",
                             "schema": Claim.model_json_schema()},
            generation_config={"temperature": 0, "thinking_level": "low",
                               "max_output_tokens": 1024},
            store=False,
            timeout=TIMEOUT_SECONDS,
        )
        claim = Claim.model_validate_json(interaction.output_text)
        return claim, interaction.usage.total_input_tokens or 0

    def _answered(self, claim: Claim, tokens: int, cached: bool) -> Extraction:
        self.stats.answers += 1
        self.stats.input_tokens += tokens
        return Extraction(claim=claim, model_id=self.model_id, input_tokens=tokens, cached=cached)

    def _failed(self, why: str) -> Extraction:
        self.stats.failures += 1
        return Extraction(claim=None, model_id=self.model_id, error=why)

    @staticmethod
    def _redact(message: str) -> str:
        """Error text ends up in the decision record, so keys must never be in it."""
        for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
            if secret := os.environ.get(name):
                message = message.replace(secret, "<redacted>")
        return message
