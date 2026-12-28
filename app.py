"""Web UI for farmprice-oracle (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8006
    python app.py --port 8080

Everything runs locally; all prices are DEMO DATA — illustrative
prices, not live market prices.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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

ENTRIES = load_prices()
CROPS = list_crops(ENTRIES)
MARKETS = list_markets(ENTRIES)

PAGE_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>farmprice-oracle</title>
<style>
body {{ font-family: sans-serif; max-width: 760px; margin: 2em auto; padding: 0 1em; }}
.banner {{ background: #fff3cd; border: 1px solid #d9a400; padding: 0.8em; font-weight: bold; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
input, select {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
th, td {{ border: 1px solid #ccc; padding: 0.5em; text-align: left; }}
th {{ background: #eee; }}
h2 {{ margin-top: 1.5em; }}
</style></head>
<body>
<h1>farmprice-oracle</h1>
<p class="banner">{demo}</p>
<p>Produce prices across major Nigerian markets. Pick a crop or a
market below, or work out the middleman gap between farmgate and
market price.</p>

<h2>Prices by crop (cheapest first)</h2>
<form method="post" action="/">
  <label>Crop
    <select name="crop">{crop_options}</select></label>
  <button type="submit" name="action" value="crop">Show prices</button>
</form>

<h2>Prices by market</h2>
<form method="post" action="/">
  <label>Market
    <select name="market">{market_options}</select></label>
  <button type="submit" name="action" value="market">Show prices</button>
</form>

<h2>Best price for a crop</h2>
<form method="post" action="/">
  <label>Crop
    <select name="best_crop">{crop_options}</select></label>
  <button type="submit" name="action" value="best">Find best price</button>
</form>

<h2>Middleman gap</h2>
<form method="post" action="/">
  <label>Crop
    <select name="gap_crop">{crop_options}</select></label>
  <label>Farmgate price in naira (leave blank to use the recorded one)
    <input name="farmgate_price" value="{farmgate}"></label>
  <button type="submit" name="action" value="gap">Calculate gap</button>
</form>
{result}
</body></html>
"""


def _options(values: list[str], selected: str = "") -> str:
    return "".join(
        f'<option value="{html.escape(v)}"'
        + (" selected" if v == selected else "")
        + f">{html.escape(v)}</option>"
        for v in values
    )


def _fmt(n: float) -> str:
    return f"₦{n:,.0f}"


def _price_table(entries) -> str:
    rows = "".join(
        "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>"
        .format(
            html.escape(e.crop),
            html.escape(e.market),
            html.escape(e.town_state),
            html.escape(f"{_fmt(e.price_ngn)} / {e.unit}"),
            html.escape(e.date_recorded),
        )
        for e in entries
    )
    return (
        "<table><tr><th>Crop</th><th>Market</th><th>Town / State</th>"
        "<th>Price</th><th>Date recorded</th></tr>"
        f"{rows}</table>"
        f"<p><i>{html.escape(DEMO_NOTICE)}</i></p>"
    )


def _render_result(action: str, fields: dict) -> str:
    if action == "crop":
        rows = query_by_crop(ENTRIES, fields.get("crop", ""))
        if not rows:
            return "<hr><p>No prices recorded for that crop.</p>"
        return (
            f"<hr><h2>{html.escape(rows[0].crop)} prices, cheapest first</h2>"
            + _price_table(rows)
        )
    if action == "market":
        rows = query_by_market(ENTRIES, fields.get("market", ""))
        if not rows:
            return "<hr><p>No prices recorded for that market.</p>"
        return (
            f"<hr><h2>Prices at {html.escape(rows[0].market)}</h2>"
            + _price_table(rows)
        )
    if action == "best":
        entry = best_price(ENTRIES, fields.get("best_crop", ""))
        if entry is None:
            return "<hr><p>No prices recorded for that crop.</p>"
        return (
            "<hr><h2>Best price</h2>"
            f"<p>{html.escape(entry.crop)}: <b>{html.escape(_fmt(entry.price_ngn))}"
            f" / {html.escape(entry.unit)}</b> at "
            f"{html.escape(entry.market)} ({html.escape(entry.town_state)})</p>"
            f"<p><i>{html.escape(DEMO_NOTICE)}</i></p>"
        )
    if action == "gap":
        raw = fields.get("farmgate_price", "")
        farmgate = None
        if raw:
            try:
                farmgate = float(raw)
            except ValueError:
                return "<hr><p>Farmgate price must be a number.</p>"
        try:
            gap = middleman_gap(ENTRIES, fields.get("gap_crop", ""),
                                farmgate_price=farmgate)
        except ValueError as exc:
            return f"<hr><p>{html.escape(str(exc))}</p>"
        if gap is None:
            return "<hr><p>No prices recorded for that crop.</p>"
        return (
            "<hr><h2>Middleman gap</h2>"
            f"<p>{html.escape(gap.crop)} ({html.escape(gap.unit)}) at "
            f"{html.escape(gap.market)}</p>"
            f"<table><tr><th>Farmgate</th><th>Market</th><th>Gap</th>"
            f"<th>Gap %</th></tr><tr><td>{html.escape(_fmt(gap.farmgate_price_ngn))}"
            f"</td><td>{html.escape(_fmt(gap.market_price_ngn))}</td>"
            f"<td>{html.escape(_fmt(gap.gap_ngn))}</td>"
            f"<td>{gap.gap_percent:.1f}% over farmgate</td></tr></table>"
            f"<p><i>{html.escape(DEMO_NOTICE)}</i></p>"
        )
    return ""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _page(self, result: str = "", selected_crop: str = "",
              selected_market: str = "", farmgate: str = "") -> str:
        return PAGE_HTML.format(
            demo=html.escape(DEMO_NOTICE),
            crop_options=_options(CROPS, selected_crop),
            market_options=_options(MARKETS, selected_market),
            farmgate=html.escape(farmgate),
            result=result,
        )

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        self._send(self._page())

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length", 0))
        fields = urllib.parse.parse_qs(
            self.rfile.read(length).decode("utf-8", "replace"))

        def get(name: str) -> str:
            return fields.get(name, [""])[0].strip()

        action = get("action")
        result = _render_result(action, {
            "crop": get("crop"),
            "market": get("market"),
            "best_crop": get("best_crop"),
            "gap_crop": get("gap_crop"),
            "farmgate_price": get("farmgate_price"),
        })
        self._send(self._page(
            result=result,
            selected_crop=get("crop") or get("best_crop") or get("gap_crop"),
            selected_market=get("market"),
            farmgate=get("farmgate_price"),
        ))


def main() -> None:
    parser = argparse.ArgumentParser(description="farmprice-oracle web UI")
    parser.add_argument("--port", type=int, default=8006)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
