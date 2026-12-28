# farmprice-oracle

A queryable dataset of produce prices across major Nigerian markets —
ask what a crop costs where, find the cheapest market for it, and see
how much of the price is the gap between the farm gate and the market
stall.

> **DEMO DATA — illustrative prices, not live market prices.** Every
> price in this project is invented for demonstration. The market
> names are real Nigerian markets; the prices are not real, current
> prices and must not be used to buy, sell, or plan real purchases.

## The problem

A farmer in Keffi sells a basket of tomatoes at the farm gate and
later finds the same basket selling for far more in Lagos — but nobody
can say how far more, or where it is cheapest. Traders, farmers and
buyers all work from word of mouth, so the "middleman gap" between
farmgate and market price is invisible.

This tool makes that gap visible on a small, queryable dataset: prices
by crop and by market, a best-price lookup, and a farmgate-vs-market
comparison in naira and percent.

## What it does

| Query | What you get |
| --- | --- |
| Prices by crop | Every market selling that crop, cheapest first |
| Prices by market | Every crop sold at that market |
| Best price | The cheapest recorded price for a crop |
| Middleman gap | Farmgate vs market price, in ₦ and % over farmgate |

The dataset covers 9 crops (rice, maize, yam, cassava, tomatoes,
onions, pepper, beans, garri) across 6 markets (Mile 12 Lagos,
Bodija Ibadan, Dawanau Kano, Ogbete Enugu, Wuse Abuja, Keffi). Each entry states the crop, market, town/state, price, unit
(per 50kg bag, per 100kg bag, per basket, per tuber) and the date
recorded.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/farmprice-oracle.git
cd farmprice-oracle
```

## Run

**Command line — the built-in example:**

```bash
python cli.py --example
```

**Command line — prices for a crop, cheapest first:**

```bash
python cli.py --crop tomatoes
python cli.py --best rice
python cli.py --market "Mile 12 Market"
```

**Command line — middleman gap (uses the recorded farmgate price,
or one you supply):**

```bash
python cli.py --gap tomatoes
python cli.py --gap rice --farmgate-price 80000
python cli.py --gap rice --market "Wuse Market"
```

**Command line — what is in the dataset:**

```bash
python cli.py --list-crops
python cli.py --list-markets
```

Add `--json` to any query to get the result as JSON.

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8006
```

## Example

```bash
$ python cli.py --example

DEMO DATA — illustrative prices, not live market prices

Example: Tomatoes prices across markets (cheapest first)
----------------------------------------------------
     ₦18,000 / per basket   Dawanau Market (Kano, Kano State)
     ₦24,000 / per basket   Mile 12 Market (Lagos, Lagos State)
     ₦26,000 / per basket   Keffi Market (Keffi, Nasarawa State)
     ₦28,000 / per basket   Wuse Market (Abuja, FCT)

Best price: ₦18,000 / per basket at Dawanau Market (Kano, Kano State)
Middleman gap: farmgate ₦12,000 -> market ₦18,000 = ₦6,000 (50.0% over farmgate)
```

```bash
$ python cli.py --gap rice --farmgate-price 80000

DEMO DATA — illustrative prices, not live market prices

Middleman gap for Rice (50kg bag) at Dawanau Market:
  Farmgate price: ₦80,000
  Market price:   ₦89,000
  Gap:            ₦9,000 (11.2% over farmgate)
```

## Project structure

```
farmprice-oracle/
├── oracle.py              # query engine (load, query, best price, gap)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8006)
├── data/
│   └── prices.json        # the demo dataset
└── tests/
    └── test_oracle.py
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## What this cannot do

- **The prices are demo/illustrative, not live.** They are invented
  figures of roughly realistic size for Nigeria in late 2026. Do not
  use them to set a selling price, negotiate a purchase, or plan a
  real trade.
- **Real use needs a price-collection pipeline.** A live oracle would
  need people (or a partner) recording prices at each market on a
  schedule, with dates, units and sources — this project has none of
  that, only a static file.
- **It does not buy or sell produce.** There are no buyers, sellers,
  orders or payments here, and no live feed of any kind.
- **Units differ by crop.** A "bag" of rice is 50kg and a "bag" of
  maize is 100kg; always check the unit on each entry before
  comparing prices across crops.

## License

MIT — see [LICENSE](LICENSE).
