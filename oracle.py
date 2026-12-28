"""farmprice-oracle — core price-query engine.

A queryable dataset of produce prices across major Nigerian markets.
Every price in the dataset is DEMO DATA — illustrative prices, not
live market prices. The market names are real Nigerian markets; the
prices are invented for demonstration and must never be presented as
real, current prices.

Features:
    - query prices by crop (cheapest first)
    - query prices by market
    - best-price lookup for a crop
    - "middleman gap": farmgate price vs market price, in naira and
      percent (the markup over the farmgate price)

All lookups are case-insensitive and run locally on the bundled data.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DEMO_NOTICE = (
    "DEMO DATA — illustrative prices, not live market prices"
)

DEFAULT_DATA_PATH = Path(__file__).parent / "data" / "prices.json"


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class PriceEntry:
    """One recorded price for a crop at a market."""

    crop: str
    market: str
    town_state: str
    price_ngn: float
    unit: str
    farmgate_price_ngn: float | None = None
    date_recorded: str = ""


@dataclass
class MiddlemanGap:
    """Farmgate vs market price for one crop at one market."""

    crop: str
    market: str
    unit: str
    farmgate_price_ngn: float
    market_price_ngn: float
    gap_ngn: float
    gap_percent: float  # gap as a percentage of the farmgate price


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


def load_prices(path: str | Path = DEFAULT_DATA_PATH) -> list[PriceEntry]:
    """Load all price entries from the JSON data file."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return [
        PriceEntry(
            crop=str(item["crop"]),
            market=str(item["market"]),
            town_state=str(item["town_state"]),
            price_ngn=float(item["price_ngn"]),
            unit=str(item["unit"]),
            farmgate_price_ngn=(
                float(item["farmgate_price_ngn"])
                if item.get("farmgate_price_ngn") is not None
                else None
            ),
            date_recorded=str(item.get("date_recorded", "")),
        )
        for item in raw["entries"]
    ]


# ---------------------------------------------------------------------------
# Lookups
# ---------------------------------------------------------------------------


def _norm(text: str) -> str:
    return str(text or "").strip().lower()


def list_crops(entries: list[PriceEntry]) -> list[str]:
    """All crops in the dataset, alphabetically, each listed once."""
    return sorted({entry.crop for entry in entries})


def list_markets(entries: list[PriceEntry]) -> list[str]:
    """All markets in the dataset, alphabetically, each listed once."""
    return sorted({entry.market for entry in entries})


def query_by_crop(
    entries: list[PriceEntry], crop: str
) -> list[PriceEntry]:
    """All markets selling ``crop``, sorted cheapest first.

    Returns an empty list when the crop is not in the dataset.
    """
    wanted = _norm(crop)
    matches = [e for e in entries if _norm(e.crop) == wanted]
    return sorted(matches, key=lambda e: e.price_ngn)


def query_by_market(
    entries: list[PriceEntry], market: str
) -> list[PriceEntry]:
    """All crops sold at ``market``, sorted by crop name.

    Returns an empty list when the market is not in the dataset.
    """
    wanted = _norm(market)
    matches = [e for e in entries if _norm(e.market) == wanted]
    return sorted(matches, key=lambda e: e.crop.lower())


def best_price(
    entries: list[PriceEntry], crop: str
) -> PriceEntry | None:
    """The cheapest recorded price for ``crop``, or None if unknown."""
    matches = query_by_crop(entries, crop)
    return matches[0] if matches else None


def middleman_gap(
    entries: list[PriceEntry],
    crop: str,
    farmgate_price: float | None = None,
    market: str | None = None,
) -> MiddlemanGap | None:
    """Compare the farmgate price with the market price for a crop.

    The market price used is the cheapest recorded price for the crop,
    or the price at ``market`` when one is given. The farmgate price
    defaults to the one recorded with that entry; pass
    ``farmgate_price`` to override it.

    Returns None when the crop (or the requested market) is unknown,
    or when no farmgate price is available. Raises ValueError when the
    farmgate price is zero or negative.
    """
    if market:
        matches = [
            e for e in query_by_crop(entries, crop)
            if _norm(e.market) == _norm(market)
        ]
        entry = matches[0] if matches else None
    else:
        entry = best_price(entries, crop)
    if entry is None:
        return None

    farmgate = (
        float(farmgate_price)
        if farmgate_price is not None
        else entry.farmgate_price_ngn
    )
    if farmgate is None:
        return None
    if farmgate <= 0:
        raise ValueError("Farmgate price must be greater than zero.")

    gap = entry.price_ngn - farmgate
    return MiddlemanGap(
        crop=entry.crop,
        market=entry.market,
        unit=entry.unit,
        farmgate_price_ngn=farmgate,
        market_price_ngn=entry.price_ngn,
        gap_ngn=gap,
        gap_percent=round(gap / farmgate * 100, 1),
    )
