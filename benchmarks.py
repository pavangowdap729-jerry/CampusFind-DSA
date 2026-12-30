"""
Performance Benchmarking Script (F7)
Runs Linear Search, Hash Table Lookup, Bubble Sort, and Insertion Sort
on deterministic synthetic datasets of size n = 50, 100, and 500.
Saves results to docs/benchmark_results.json and prints a summary table.
"""

from __future__ import annotations
import json
import os
import statistics
import time
from typing import Dict, List

from dsa_engine import ChainedHashTable, bubble_sort, insertion_sort, linear_search
from seed_data import generate_benchmark_items

SIZES = [50, 100, 500]
REPEATS = 5


def run_benchmarks(sizes: List[int] = SIZES, repeats: int = REPEATS) -> dict:
    results: Dict[str, List[dict]] = {
        "linear_search_hit": [],
        "linear_search_miss": [],
        "hash_lookup_hit": [],
        "hash_lookup_miss": [],
        "bubble_sort_name": [],
        "insertion_sort_name": [],
        "bubble_sort_date": [],
        "insertion_sort_date": [],
        "hash_table_stats": [],
    }

    for n in sizes:
        items = generate_benchmark_items(n, seed=42)
        ht = ChainedHashTable(capacity=max(32, n))
        for item in items:
            ht.set(item["id"], item)
        target_id = items[n // 2]["id"]
        target_name = items[n // 2]["name"]
        miss_name = "nonexistent quantum umbrella"
        miss_id = "BM-9999"

        ht_stat = ht.stats()
        ht_stat["input_size"] = n
        results["hash_table_stats"].append(ht_stat)

        lin_hit_times = []
        lin_hit_comps = 0
        for _ in range(repeats):
            res = linear_search(items, target_name, field="name")
            lin_hit_times.append(res["elapsed_ms"])
            lin_hit_comps = res["comparisons"]
        results["linear_search_hit"].append({
            "input_size": n, "comparisons": lin_hit_comps,
            "elapsed_ms": round(statistics.mean(lin_hit_times), 5),
            "time_complexity": "O(n)", "space_complexity": "O(k)",
        })

        lin_miss_times = []
        lin_miss_comps = 0
        for _ in range(repeats):
            res = linear_search(items, miss_name, field="name")
            lin_miss_times.append(res["elapsed_ms"])
            lin_miss_comps = res["comparisons"]
        results["linear_search_miss"].append({
            "input_size": n, "comparisons": lin_miss_comps,
            "elapsed_ms": round(statistics.mean(lin_miss_times), 5),
            "time_complexity": "O(n)", "space_complexity": "O(1)",
        })

        start = time.perf_counter()
        ht_hit_comps = 0
        for _ in range(50):
            _, ht_hit_comps = ht.get(target_id)
        ht_hit_ms = ((time.perf_counter() - start) * 1000.0) / 50.0
        results["hash_lookup_hit"].append({
            "input_size": n, "comparisons": ht_hit_comps,
            "elapsed_ms": round(ht_hit_ms, 5),
            "time_complexity": "O(1) avg / O(n) worst", "space_complexity": "O(n + m)",
        })

        start = time.perf_counter()
        ht_miss_comps = 0
        for _ in range(50):
            _, ht_miss_comps = ht.get(miss_id)
        ht_miss_ms = ((time.perf_counter() - start) * 1000.0) / 50.0
        results["hash_lookup_miss"].append({
            "input_size": n, "comparisons": ht_miss_comps,
            "elapsed_ms": round(ht_miss_ms, 5),
            "time_complexity": "O(1) avg / O(n) worst", "space_complexity": "O(n + m)",
        })

        for key in ("name", "date"):
            b_times = []
            b_comps = b_swaps = 0
            for _ in range(repeats):
                res = bubble_sort(items, key_name=key)
                b_times.append(res["elapsed_ms"])
                b_comps = res["comparisons"]
                b_swaps = res["swaps"]
            results[f"bubble_sort_{key}"].append({
                "input_size": n, "comparisons": b_comps, "swaps": b_swaps,
                "elapsed_ms": round(statistics.mean(b_times), 4),
                "time_complexity": "O(n^2) avg/worst, O(n) best", "space_complexity": "O(n) copy / O(1) aux",
            })

            i_times = []
            i_comps = i_shifts = 0
            for _ in range(repeats):
                res = insertion_sort(items, key_name=key)
                i_times.append(res["elapsed_ms"])
                i_comps = res["comparisons"]
                i_shifts = res["shifts"]
            results[f"insertion_sort_{key}"].append({
                "input_size": n, "comparisons": i_comps, "shifts": i_shifts,
                "elapsed_ms": round(statistics.mean(i_times), 4),
                "time_complexity": "O(n^2) avg/worst, O(n) best", "space_complexity": "O(n) copy / O(1) aux",
            })

    return {"sizes": sizes, "repeats": repeats, "results": results}


def main() -> None:
    payload = run_benchmarks()
    out_dir = os.path.join(os.path.dirname(__file__), "docs")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "benchmark_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"Saved JSON results to {out_path}")


if __name__ == "__main__":
    main()
