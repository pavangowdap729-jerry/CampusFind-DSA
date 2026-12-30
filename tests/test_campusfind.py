"""
Automated Unit & Integration Tests for CampusFind (F1–F7)
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from benchmarks import run_benchmarks
from dsa_engine import (
    CampusFindEngine, ChainedHashTable, ClaimQueue, ItemLinkedList,
    UndoStack, bubble_sort, insertion_sort, linear_search,
)
from seed_data import get_seed_claims, get_seed_items


class TestCampusFindDSA(unittest.TestCase):
    def setUp(self):
        self.items = get_seed_items()
        self.claims = get_seed_claims()
        self.engine = CampusFindEngine(hash_capacity=32)
        self.engine.load_from_records(self.items, self.claims, [])

    def test_f1_linked_list_crud(self):
        ll = ItemLinkedList()
        self.assertTrue(ll.is_empty())
        self.assertIsNone(ll.delete("MISSING"))
        sample = dict(self.items[0])
        ll.append(sample)
        self.assertEqual(len(ll), 1)
        self.assertEqual(ll.find_by_id("CF-0001")["name"], sample["name"])
        ll.update("CF-0001", {"location": "Admin Reception", "status": "Active"})
        self.assertEqual(ll.find_by_id("CF-0001")["location"], "Admin Reception")
        self.assertIsNotNone(ll.delete("CF-0001"))
        self.assertTrue(ll.is_empty())

    def test_f1_seed_count_at_least_50(self):
        self.assertGreaterEqual(len(self.engine.items), 50)

    def test_f2_linear_search_duplicates_and_miss(self):
        dup = linear_search(self.items, "Wireless Earbuds Case", field="name")
        self.assertGreaterEqual(len(dup["matches"]), 3)
        self.assertEqual(dup["comparisons"], len(self.items))
        miss = linear_search(self.items, "Quantum Hoverboard", field="name")
        self.assertEqual(len(miss["matches"]), 0)
        self.assertEqual(miss["comparisons"], len(self.items))
        cat = linear_search(self.items, "Water Bottles", field="category")
        self.assertGreaterEqual(len(cat["matches"]), 4)

    def test_f2_hash_table_collisions_and_missing(self):
        ht = ChainedHashTable(capacity=8)
        for item in self.items[:25]:
            ht.set(item["id"], item)
        self.assertGreater(ht.collisions, 0)
        found, comps = ht.get("CF-0012")
        self.assertIsNotNone(found)
        self.assertEqual(found["id"], "CF-0012")
        self.assertGreaterEqual(comps, 1)
        missing, _ = ht.get("CF-9999")
        self.assertIsNone(missing)

    def test_f2_normalized_name_lookup_with_duplicates(self):
        res = self.engine.hash_lookup_by_name("  wireless   EARBUDS case ")
        self.assertTrue(res["found"])
        self.assertGreaterEqual(len(res["matches"]), 3)

    def test_f3_sorting_consistency_name_and_date(self):
        for key in ("name", "date"):
            b = bubble_sort(self.items, key_name=key)
            ins = insertion_sort(self.items, key_name=key)
            self.assertEqual(
                [x[key].lower() for x in b["items"]],
                sorted([x[key].lower() for x in self.items]),
            )
            self.assertEqual(
                [x[key].lower() for x in ins["items"]],
                [x[key].lower() for x in b["items"]],
            )

    def test_f4_matching_positive_and_no_match(self):
        match_res = self.engine.match_lost_item("CF-0001")
        self.assertIsNotNone(match_res)
        self.assertGreaterEqual(len(match_res["suggestions"]), 1)
        top = match_res["suggestions"][0]
        self.assertEqual(top["candidate"]["id"], "CF-0002")
        self.assertIn("not proof of ownership", top["disclaimer"].lower())
        no_match = self.engine.match_lost_item("CF-0021")
        self.assertEqual(len(no_match["suggestions"]), 0)

    def test_f5_claim_queue_fifo_and_empty(self):
        q = ClaimQueue()
        self.assertTrue(q.is_empty())
        self.assertIsNone(q.dequeue())
        self.assertIsNone(q.peek())
        for c in self.claims:
            q.enqueue(c)
        self.assertEqual(len(q), 3)
        self.assertEqual(q.dequeue()["claim_id"], "CLM-1001")
        self.assertEqual(q.dequeue()["claim_id"], "CLM-1002")
        self.assertEqual(q.dequeue()["claim_id"], "CLM-1003")
        self.assertIsNone(q.dequeue())

    def test_f6_undo_stack_lifo_and_index_restore(self):
        empty_stack = UndoStack()
        self.assertTrue(empty_stack.is_empty())
        self.assertIsNone(empty_stack.pop())
        initial_count = len(self.engine.items)
        self.engine.delete_item("CF-0001")
        self.engine.delete_item("CF-0002")
        self.assertEqual(len(self.engine.items), initial_count - 2)
        self.assertFalse(self.engine.hash_lookup_by_id("CF-0002")["found"])
        restored1 = self.engine.undo_last_delete()
        self.assertEqual(restored1["id"], "CF-0002")
        self.assertTrue(self.engine.hash_lookup_by_id("CF-0002")["found"])
        cands, _ = self.engine.found_category_index.get("Electronics")
        self.assertTrue(any(c["id"] == "CF-0002" for c in cands))
        restored2 = self.engine.undo_last_delete()
        self.assertEqual(restored2["id"], "CF-0001")
        self.assertEqual(len(self.engine.items), initial_count)

    def test_f7_benchmark_sizes(self):
        data = run_benchmarks(sizes=[50, 100, 500], repeats=1)
        self.assertEqual(data["sizes"], [50, 100, 500])
        self.assertEqual(len(data["results"]["bubble_sort_name"]), 3)
        lin = data["results"]["linear_search_miss"]
        self.assertEqual(lin[0]["comparisons"], 50)
        self.assertEqual(lin[1]["comparisons"], 100)
        self.assertEqual(lin[2]["comparisons"], 500)


if __name__ == "__main__":
    unittest.main(verbosity=2)
