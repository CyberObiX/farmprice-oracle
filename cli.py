"""Command-line interface for farmprice-oracle.

Usage:
    python cli.py --example
    python cli.py --crop tomatoes
    python cli.py --market "Mile 12 Market"
    python cli.py --best rice
    python cli.py --gap tomatoes --farmgate-price 12000
    python cli.py --gap rice --market "Dawanau Market"
    python cli.py --list-crops
    python cli.py --list-markets

All prices are DEMO DATA — illustrative prices, not live market prices.
"""

from __future__ import annotations

import argparse
import json
import sys

from oracle import (
    DEMO_NOTICE,
    best_price,
    list_crops,
    list_markets,
    load_prices,
    middleman_gap,
    query_by_crop,
    query_by_market,
)


def _fmt(n: float) -> str:
    return f"₦{n:,.0f}"


def _print_entries(entries) -> None:
    for entry in entries:
        print(
            f"  {_fmt(entry.price_ngn):>12} / {entry.unit:<12} "
            f"{entry.market} ({entry.town_state})"
        )


def _entry_dict(entry) -> dict:
    return {
        "crop": entry.crop,
        "market": entry.market,
        "town_state": entry.town_state,
        "price_ngn": entry.price_ngn,
        "unit": entry.unit,
        "farmgate_price_ngn": entry.farmgate_price_ngn,
        "date_recorded": entry.date_recorded,
    }


def _print_demo_banner() -> None:
    print(f"\n{DEMO_NOTICE}\n")


def _example(entries) -> dict:
    """The built-in example: tomatoes across markets, best price, gap."""
    crop = "Tomatoes"
    rows = query_by_crop(entries, crop)
    best = best_price(entries, crop)
    gap = middleman_gap(entries, crop)
    print(f"Example: {crop} prices across markets (cheapest first)")
    print("-" * 52)
    _print_entries(rows)
    print(
        f"\nBest price: {_fmt(best.price_ngn)} / {best.unit} "
        f"at {best.market} ({best.town_state})"
    )
    print(
        f"Middleman gap: farmgate {_fmt(gap.farmgate_price_ngn)} -> "
        f"market {_fmt(gap.market_price_ngn)} = "
        f"{_fmt(gap.gap_ngn)} ({gap.gap_percent:.1f}% over farmgate)"
    )
    return {
        "crop": crop,
        "prices": [_entry_dict(e) for e in rows],
        "best_price": _entry_dict(best),
        "middleman_gap": {
            "crop": gap.crop,
            "market": gap.market,
            "unit": gap.unit,
            "farmgate_price_ngn": gap.farmgate_price_ngn,
            "market_price_ngn": gap.market_price_ngn,
            "gap_ngn": gap.gap_ngn,
            "gap_percent": gap.gap_percent,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Query demo produce prices across Nigerian markets."
    )
    parser.add_argument("--crop", help="Show prices for a crop, cheapest first")
    parser.add_argument("--market", help="Show all crops sold at a market")
    parser.add_argument("--best", help="Show the cheapest price for a crop")
    parser.add_argument("--gap", help="Show the middleman gap for a crop")
    parser.add_argument("--farmgate-price", type=float,
                        help="Farmgate price in naira (overrides the "
                        "recorded one) for --gap")
    parser.add_argument("--list-crops", action="store_true",
                        help="List all crops in the dataset")
    parser.add_argument("--list-markets", action="store_true",
                        help="List all markets in the dataset")
    parser.add_argument("--example", action="store_true",
                        help="Run the built-in example query")
    parser.add_argument("--json", action="store_true",
                        help="Print the result as JSON")
    args = parser.parse_args(argv)

    entries = load_prices()

    if not args.json:
        _print_demo_banner()

    result: dict | list | None = None

    if args.example:
        result = _example(entries)
        if args.json:
            print(json.dumps({"demo": DEMO_NOTICE, **result}, indent=2))
        return 0

    if args.list_crops:
        crops = list_crops(entries)
        if args.json:
            print(json.dumps({"demo": DEMO_NOTICE, "crops": crops}, indent=2))
        else:
            print("Crops in the dataset:")
            for crop in crops:
                print(f"  - {crop}")
        return 0

    if args.list_markets:
        markets = list_markets(entries)
        if args.json:
            print(json.dumps({"demo": DEMO_NOTICE, "markets": markets},
                             indent=2))
        else:
            print("Markets in the dataset:")
            for market in markets:
                print(f"  - {market}")
        return 0

    if args.crop:
        rows = query_by_crop(entries, args.crop)
        if not rows:
            print(f"No prices recorded for crop '{args.crop}'.")
            print("Try --list-crops to see the crops in the dataset.")
            return 1
        if args.json:
            print(json.dumps(
                {"demo": DEMO_NOTICE,
                 "prices": [_entry_dict(e) for e in rows]}, indent=2))
        else:
            print(f"{rows[0].crop} prices (cheapest first):")
            _print_entries(rows)
        return 0

    if args.gap:
        try:
            gap = middleman_gap(entries, args.gap,
                                farmgate_price=args.farmgate_price,
                                market=args.market)
        except ValueError as exc:
            print(f"Error: {exc}")
            return 1
        if gap is None:
            print(f"No prices recorded for crop '{args.gap}'.")
            print("Try --list-crops to see the crops in the dataset.")
            return 1
        if args.json:
            print(json.dumps({"demo": DEMO_NOTICE, "middleman_gap": {
                "crop": gap.crop,
                "market": gap.market,
                "unit": gap.unit,
                "farmgate_price_ngn": gap.farmgate_price_ngn,
                "market_price_ngn": gap.market_price_ngn,
                "gap_ngn": gap.gap_ngn,
                "gap_percent": gap.gap_percent,
            }}, indent=2))
        else:
            print(
                f"Middleman gap for {gap.crop} ({gap.unit}) at {gap.market}:"
            )
            print(f"  Farmgate price: {_fmt(gap.farmgate_price_ngn)}")
            print(f"  Market price:   {_fmt(gap.market_price_ngn)}")
            print(f"  Gap:            {_fmt(gap.gap_ngn)} "
                  f"({gap.gap_percent:.1f}% over farmgate)")
        return 0

    if args.market:
        rows = query_by_market(entries, args.market)
        if not rows:
            print(f"No prices recorded for market '{args.market}'.")
            print("Try --list-markets to see the markets in the dataset.")
            return 1
        if args.json:
            print(json.dumps(
                {"demo": DEMO_NOTICE,
                 "prices": [_entry_dict(e) for e in rows]}, indent=2))
        else:
            print(f"Prices at {rows[0].market} ({rows[0].town_state}):")
            for entry in rows:
                print(f"  {entry.crop:<10} {_fmt(entry.price_ngn):>12} "
                      f"/ {entry.unit}")
        return 0

    if args.best:
        entry = best_price(entries, args.best)
        if entry is None:
            print(f"No prices recorded for crop '{args.best}'.")
            print("Try --list-crops to see the crops in the dataset.")
            return 1
        if args.json:
            print(json.dumps({"demo": DEMO_NOTICE,
                              "best_price": _entry_dict(entry)}, indent=2))
        else:
            print(
                f"Best price for {entry.crop}: {_fmt(entry.price_ngn)} / "
                f"{entry.unit} at {entry.market} ({entry.town_state})"
            )
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
