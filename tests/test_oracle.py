"""Tests for farmprice-oracle."""

import unittest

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


class TestLoading(unittest.TestCase):
    def test_dataset_covers_at_least_8_crops_and_6_markets(self):
        self.assertGreaterEqual(len(list_crops(ENTRIES)), 8)
        self.assertGreaterEqual(len(list_markets(ENTRIES)), 6)

    def test_every_entry_has_a_unit_and_a_date(self):
        for entry in ENTRIES:
            self.assertTrue(entry.unit)
            self.assertTrue(entry.date_recorded)
            self.assertGreater(entry.price_ngn, 0)

    def test_demo_notice_is_present(self):
        self.assertIn("DEMO DATA", DEMO_NOTICE)
        self.assertIn("not live", DEMO_NOTICE.lower())


class TestQueryByCrop(unittest.TestCase):
    def test_returns_prices_sorted_cheapest_first(self):
        rows = query_by_crop(ENTRIES, "rice")
        self.assertGreaterEqual(len(rows), 2)
        prices = [e.price_ngn for e in rows]
        self.assertEqual(prices, sorted(prices))

    def test_lookup_is_case_insensitive(self):
        lower = query_by_crop(ENTRIES, "tomatoes")
        upper = query_by_crop(ENTRIES, "TOMATOES")
        mixed = query_by_crop(ENTRIES, "ToMaToEs")
        self.assertEqual(lower, upper)
        self.assertEqual(lower, mixed)

    def test_unknown_crop_returns_empty_list(self):
        self.assertEqual(query_by_crop(ENTRIES, "pineapple"), [])

    def test_empty_crop_returns_empty_list(self):
        self.assertEqual(query_by_crop(ENTRIES, ""), [])


class TestQueryByMarket(unittest.TestCase):
    def test_returns_all_crops_at_the_market(self):
        rows = query_by_market(ENTRIES, "Mile 12 Market")
        crops = {e.crop for e in rows}
        self.assertIn("Rice", crops)
        self.assertIn("Tomatoes", crops)
        self.assertGreaterEqual(len(rows), 3)

    def test_unknown_market_returns_empty_list(self):
        self.assertEqual(query_by_market(ENTRIES, "Nowhere Market"), [])


class TestBestPrice(unittest.TestCase):
    def test_best_price_is_the_cheapest_entry(self):
        best = best_price(ENTRIES, "rice")
        self.assertIsNotNone(best)
        self.assertEqual(best.market, "Dawanau Market")
        self.assertEqual(best.price_ngn, 89000)

    def test_best_price_unknown_crop_is_none(self):
        self.assertIsNone(best_price(ENTRIES, "pineapple"))


class TestMiddlemanGap(unittest.TestCase):
    def test_gap_math_and_percent(self):
        # Tomatoes: cheapest market Dawanau ₦18,000, farmgate ₦12,000.
        gap = middleman_gap(ENTRIES, "tomatoes")
        self.assertIsNotNone(gap)
        self.assertEqual(gap.market, "Dawanau Market")
        self.assertEqual(gap.gap_ngn, 6000)
        self.assertAlmostEqual(gap.gap_percent, 50.0)

    def test_gap_with_explicit_farmgate_price(self):
        gap = middleman_gap(ENTRIES, "rice", farmgate_price=80000)
        self.assertIsNotNone(gap)
        # Cheapest rice is Dawanau at ₦89,000.
        self.assertEqual(gap.gap_ngn, 9000)
        self.assertAlmostEqual(gap.gap_percent, 11.2, places=1)

    def test_gap_for_a_named_market(self):
        gap = middleman_gap(ENTRIES, "rice", market="Wuse Market")
        self.assertIsNotNone(gap)
        self.assertEqual(gap.market, "Wuse Market")
        self.assertEqual(gap.market_price_ngn, 102000)
        self.assertEqual(gap.gap_ngn, 30000)

    def test_gap_unknown_crop_is_none(self):
        self.assertIsNone(middleman_gap(ENTRIES, "pineapple"))

    def test_gap_unknown_market_is_none(self):
        self.assertIsNone(
            middleman_gap(ENTRIES, "rice", market="Nowhere Market"))

    def test_gap_rejects_zero_or_negative_farmgate(self):
        with self.assertRaises(ValueError):
            middleman_gap(ENTRIES, "rice", farmgate_price=0)
        with self.assertRaises(ValueError):
            middleman_gap(ENTRIES, "rice", farmgate_price=-5000)


class TestListings(unittest.TestCase):
    def test_lists_are_sorted_and_unique(self):
        crops = list_crops(ENTRIES)
        markets = list_markets(ENTRIES)
        self.assertEqual(crops, sorted(set(crops)))
        self.assertEqual(markets, sorted(set(markets)))
        self.assertIn("Yam", crops)
        self.assertIn("Keffi Market", markets)


if __name__ == "__main__":
    unittest.main()
