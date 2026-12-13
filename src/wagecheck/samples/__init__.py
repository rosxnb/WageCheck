"""Prepared documents with saved model answers. They show the product without an API key.

Only the model's raw answer is saved. The quote checks and the engine still run every time.
"""

import json
from functools import cache
from importlib.resources import files
from typing import Any

from pydantic import BaseModel

from wagecheck.extraction.extract import Extraction, build_extraction


class Sample(BaseModel):
    id: str
    title: str
    shows: str


@cache
def _saved() -> dict[str, dict[str, Any]]:
    text = files("wagecheck.samples").joinpath("samples.json").read_text(encoding="utf-8")
    return {sample["id"]: sample for sample in json.loads(text)}


def load_samples() -> list[Sample]:
    return [Sample.model_validate(sample) for sample in _saved().values()]


def sample_extraction(sample_id: str) -> tuple[str, Extraction] | None:
    sample = _saved().get(sample_id)
    if sample is None:
        return None
    return sample["text"], build_extraction(sample["text"], sample["answer"], sample["model"])
