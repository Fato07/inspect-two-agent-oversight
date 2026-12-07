"""A hard spend cap for real-model runs, enforced inside this process.

Set OVERSIGHT_COST_CAP (USD) and OVERSIGHT_PRICES (JSON file of USD per million tokens).
Without OVERSIGHT_COST_CAP the guard does nothing, which is right for scripted runs.
"""

from __future__ import annotations

import json
import os
from typing import Any

_spent = 0.0
_prices: dict[str, dict[str, float]] | None = None


class CostCapReached(RuntimeError):
    pass


def spent() -> float:
    return _spent


def charge(model_name: str, usage: Any) -> None:
    """Add one call's cost and raise once the cap is passed. `usage` is Inspect ModelUsage or None."""
    global _spent, _prices
    cap = os.environ.get("OVERSIGHT_COST_CAP")
    if cap is None or usage is None:
        return
    if _prices is None:
        _prices = json.load(open(os.environ["OVERSIGHT_PRICES"]))
    p = _prices.get(model_name)
    if p is None:
        raise CostCapReached(f"no price for {model_name}; refusing to run unpriced model")
    _spent += (usage.input_tokens * p["input"] + usage.output_tokens * p["output"]) / 1e6
    if _spent > float(cap):
        raise CostCapReached(f"cost cap ${cap} reached (${_spent:.3f} spent)")


def check_before() -> None:
    """Refuse to start a call once the cap is already passed."""
    cap = os.environ.get("OVERSIGHT_COST_CAP")
    if cap is not None and _spent > float(cap):
        raise CostCapReached(f"cost cap ${cap} reached (${_spent:.3f} spent)")
