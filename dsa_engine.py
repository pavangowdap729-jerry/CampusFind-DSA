"""
CampusFind DSA Engine — All core data structures & algorithms from scratch:
  F1: ItemLinkedList (Singly Linked List)
  F2: linear_search & ChainedHashTable (Separate Chaining)
  F3: bubble_sort & insertion_sort (with comparison/swap/shift counters)
  F4: Rule-based item matching via category ChainedHashTable
  F5: ClaimQueue (FIFO Queue using linked nodes)
  F6: UndoStack (LIFO Stack using linked nodes)
"""

from __future__ import annotations
import time
from datetime import datetime
from typing import Any, List, Optional, Tuple


class ListNode:
    def __init__(self, data: dict):
        self.data: dict = data
        self.next: Optional[ListNode] = None


class ItemLinkedList:
    def __init__(self):
        self.head: Optional[ListNode] = None
        self.tail: Optional[ListNode] = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def is_empty(self) -> bool:
        return self.head is None

    def append(self, item: dict) -> None:
        node = ListNode(item)
        if self.head is None:
            self.head = node
            self.tail = node
        else:
            assert self.tail is not None
            self.tail.next = node
            self.tail = node
        self._size += 1

    def find_by_id(self, item_id: str) -> Optional[dict]:
        current = self.head
        while current is not None:
            if current.data.get("id") == item_id:
                return current.data
            current = current.next
        return None

    def update(self, item_id: str, updates: dict) -> Optional[dict]:
        current = self.head
        while current is not None:
            if current.data.get("id") == item_id:
                for key, value in updates.items():
                    if key != "id":
                        current.data[key] = value
                return current.data
            current = current.next
        return None

    def delete(self, item_id: str) -> Optional[dict]:
        prev: Optional[ListNode] = None
        current = self.head
        while current is not None:
            if current.data.get("id") == item_id:
                if prev is None:
                    self.head = current.next
                else:
                    prev.next = current.next
                if current is self.tail:
                    self.tail = prev
                self._size -= 1
                return current.data
            prev = current
            current = current.next
        return None

    def to_list(self) -> List[dict]:
        result: List[dict] = []
        current = self.head
        while current is not None:
            result.append(dict(current.data))
            current = current.next
        return result


class HashNode:
    def __init__(self, key: str, value: Any):
        self.key: str = key
        self.value: Any = value
        self.next: Optional[HashNode] = None


class ChainedHashTable:
    def __init__(self, capacity: int = 32):
        self.capacity: int = max(8, capacity)
        self.buckets: List[Optional[HashNode]] = [None] * self.capacity
        self.size: int = 0
        self.collisions: int = 0

    def _normalize(self, key: str) -> str:
        return " ".join(str(key).strip().lower().split())

    def _hash(self, key: str) -> int:
        norm = self._normalize(key)
        h = 0
        for ch in norm:
            h = (h * 31 + ord(ch)) % self.capacity
        return h

    def set(self, key: str, value: Any) -> None:
        norm = self._normalize(key)
        idx = self._hash(norm)
        node = self.buckets[idx]
        if node is None:
            self.buckets[idx] = HashNode(norm, value)
            self.size += 1
            return
        current = node
        while True:
            if current.key == norm:
                current.value = value
                return
            if current.next is None:
                break
            current = current.next
        current.next = HashNode(norm, value)
        self.size += 1
        self.collisions += 1

    def append_to_bucket_list(self, key: str, value: Any) -> None:
        norm = self._normalize(key)
        idx = self._hash(norm)
        node = self.buckets[idx]
        if node is None:
            self.buckets[idx] = HashNode(norm, [value])
            self.size += 1
            return
        current = node
        while True:
            if current.key == norm:
                if not any(v.get("id") == value.get("id") for v in current.value if isinstance(v, dict)):
                    current.value.append(value)
                return
            if current.next is None:
                break
            current = current.next
        current.next = HashNode(norm, [value])
        self.size += 1
        self.collisions += 1

    def remove_from_bucket_list(self, key: str, item_id: str) -> bool:
        norm = self._normalize(key)
        idx = self._hash(norm)
        current = self.buckets[idx]
        while current is not None:
            if current.key == norm and isinstance(current.value, list):
                before = len(current.value)
                current.value = [v for v in current.value if not (isinstance(v, dict) and v.get("id") == item_id)]
                return len(current.value) < before
            current = current.next
        return False

    def get(self, key: str) -> Tuple[Optional[Any], int]:
        norm = self._normalize(key)
        idx = self._hash(norm)
        comparisons = 0
        current = self.buckets[idx]
        while current is not None:
            comparisons += 1
            if current.key == norm:
                return current.value, comparisons
            current = current.next
        return None, comparisons

    def delete(self, key: str) -> bool:
        norm = self._normalize(key)
        idx = self._hash(norm)
        prev: Optional[HashNode] = None
        current = self.buckets[idx]
        while current is not None:
            if current.key == norm:
                if prev is None:
                    self.buckets[idx] = current.next
                else:
                    prev.next = current.next
                self.size -= 1
                return True
            prev = current
            current = current.next
        return False

    def load_factor(self) -> float:
        return round(self.size / self.capacity, 3)

    def stats(self) -> dict:
        max_chain = 0
        non_empty = 0
        for head in self.buckets:
            length = 0
            cur = head
            while cur is not None:
                length += 1
                cur = cur.next
            if length > 0:
                non_empty += 1
            if length > max_chain:
                max_chain = length
        return {
            "capacity": self.capacity, "unique_keys": self.size,
            "non_empty_buckets": non_empty, "collisions": self.collisions,
            "max_chain_length": max_chain, "load_factor": self.load_factor(),
        }


class QueueNode:
    def __init__(self, claim: dict):
        self.claim: dict = claim
        self.next: Optional[QueueNode] = None


class ClaimQueue:
    def __init__(self):
        self.front: Optional[QueueNode] = None
        self.rear: Optional[QueueNode] = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def is_empty(self) -> bool:
        return self.front is None

    def enqueue(self, claim: dict) -> None:
        node = QueueNode(claim)
        if self.rear is None:
            self.front = node
            self.rear = node
        else:
            self.rear.next = node
            self.rear = node
        self._size += 1

    def dequeue(self) -> Optional[dict]:
        if self.front is None:
            return None
        claim = self.front.claim
        self.front = self.front.next
        if self.front is None:
            self.rear = None
        self._size -= 1
        return claim

    def peek(self) -> Optional[dict]:
        return dict(self.front.claim) if self.front is not None else None

    def to_list(self) -> List[dict]:
        items: List[dict] = []
        current = self.front
        while current is not None:
            items.append(dict(current.claim))
            current = current.next
        return items


class StackNode:
    def __init__(self, record: dict):
        self.record: dict = record
        self.next: Optional[StackNode] = None


class UndoStack:
    def __init__(self):
        self.top: Optional[StackNode] = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def is_empty(self) -> bool:
        return self.top is None

    def push(self, record: dict) -> None:
        node = StackNode(record)
        node.next = self.top
        self.top = node
        self._size += 1

    def pop(self) -> Optional[dict]:
        if self.top is None:
            return None
        record = self.top.record
        self.top = self.top.next
        self._size -= 1
        return record

    def peek(self) -> Optional[dict]:
        return dict(self.top.record) if self.top is not None else None

    def to_list(self) -> List[dict]:
        items: List[dict] = []
        current = self.top
        while current is not None:
            items.append(dict(current.record))
            current = current.next
        return items


def linear_search(items: List[dict], query: str, field: str = "name") -> dict:
    norm_q = " ".join(str(query).strip().lower().split())
    start = time.perf_counter()
    matches: List[dict] = []
    comparisons = 0
    for item in items:
        comparisons += 1
        target = " ".join(str(item.get(field, "")).strip().lower().split())
        if norm_q and norm_q in target:
            matches.append(item)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return {
        "algorithm": "Linear Search", "field": field, "query": query,
        "input_size": len(items), "comparisons": comparisons,
        "elapsed_ms": round(elapsed_ms, 5), "matches": matches,
    }


def _sort_key(item: dict, key_name: str) -> str:
    if key_name == "date":
        return str(item.get("date", "")).strip()
    return " ".join(str(item.get("name", "")).strip().lower().split())


def bubble_sort(items: List[dict], key_name: str = "name", reverse: bool = False) -> dict:
    arr = [dict(x) for x in items]
    n = len(arr)
    comparisons = 0
    swaps = 0
    start = time.perf_counter()
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            comparisons += 1
            left = _sort_key(arr[j], key_name)
            right = _sort_key(arr[j + 1], key_name)
            out_of_order = (left < right) if reverse else (left > right)
            if out_of_order:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swaps += 1
                swapped = True
        if not swapped:
            break
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return {
        "algorithm": "Bubble Sort", "sort_by": key_name, "reverse": reverse,
        "input_size": n, "comparisons": comparisons, "swaps": swaps,
        "elapsed_ms": round(elapsed_ms, 5), "items": arr,
    }


def insertion_sort(items: List[dict], key_name: str = "name", reverse: bool = False) -> dict:
    arr = [dict(x) for x in items]
    n = len(arr)
    comparisons = 0
    shifts = 0
    start = time.perf_counter()
    for i in range(1, n):
        current = arr[i]
        current_key = _sort_key(current, key_name)
        j = i - 1
        while j >= 0:
            comparisons += 1
            other_key = _sort_key(arr[j], key_name)
            should_shift = (other_key < current_key) if reverse else (other_key > current_key)
            if should_shift:
                arr[j + 1] = arr[j]
                shifts += 1
                j -= 1
            else:
                break
        arr[j + 1] = current
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return {
        "algorithm": "Insertion Sort", "sort_by": key_name, "reverse": reverse,
        "input_size": n, "comparisons": comparisons, "shifts": shifts,
        "elapsed_ms": round(elapsed_ms, 5), "items": arr,
    }


def _tokenize(text: str) -> set:
    cleaned = "".join(ch.lower() if ch.isalnum() or ch.isspace() else " " for ch in str(text))
    stop = {"the", "a", "an", "of", "in", "on", "at", "with", "and", "or", "near", "my", "found", "lost"}
    return {w for w in cleaned.split() if len(w) > 1 and w not in stop}


def _date_diff_days(date_a: str, date_b: str) -> Optional[int]:
    try:
        da = datetime.strptime(str(date_a)[:10], "%Y-%m-%d")
        db = datetime.strptime(str(date_b)[:10], "%Y-%m-%d")
        return abs((da - db).days)
    except ValueError:
        return None


def find_potential_matches(lost_item: dict, found_by_category: ChainedHashTable) -> dict:
    start = time.perf_counter()
    category = lost_item.get("category", "")
    candidates, hash_comparisons = found_by_category.get(category)
    candidates = candidates or []
    lost_tokens = _tokenize(lost_item.get("name", "")) | _tokenize(lost_item.get("description", ""))
    lost_loc_tokens = _tokenize(lost_item.get("location", ""))
    lost_name_norm = " ".join(str(lost_item.get("name", "")).strip().lower().split())
    suggestions: List[dict] = []
    rule_comparisons = 0
    for cand in candidates:
        if cand.get("status") == "Returned":
            continue
        rule_comparisons += 1
        reasons: List[str] = [f"Same category ({category})"]
        score = 20
        cand_name_norm = " ".join(str(cand.get("name", "")).strip().lower().split())
        cand_tokens = _tokenize(cand.get("name", "")) | _tokenize(cand.get("description", ""))
        cand_loc_tokens = _tokenize(cand.get("location", ""))
        if lost_name_norm and lost_name_norm == cand_name_norm:
            score += 45
            reasons.append("Exact item name match")
        else:
            overlap = sorted(lost_tokens & cand_tokens)
            if overlap:
                score += min(35, len(overlap) * 12)
                reasons.append(f"Shared keywords: {', '.join(overlap[:4])}")
        loc_overlap = sorted(lost_loc_tokens & cand_loc_tokens)
        if loc_overlap:
            score += 20
            reasons.append(f"Nearby/same location: {', '.join(loc_overlap[:3])}")
        diff = _date_diff_days(lost_item.get("date", ""), cand.get("date", ""))
        if diff is not None:
            if diff <= 3:
                score += 15
                reasons.append(f"Reported within {diff} day(s)")
            elif diff <= 7:
                score += 8
                reasons.append(f"Reported within {diff} day(s)")
        if len(reasons) >= 2:
            suggestions.append({
                "candidate": dict(cand), "score": min(score, 100),
                "reasons": reasons,
                "disclaimer": "Automated suggestion only — not proof of ownership.",
            })
    for i in range(1, len(suggestions)):
        cur = suggestions[i]
        j = i - 1
        while j >= 0 and suggestions[j]["score"] < cur["score"]:
            suggestions[j + 1] = suggestions[j]
            j -= 1
        suggestions[j + 1] = cur
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return {
        "lost_item_id": lost_item.get("id"), "category": category,
        "candidates_checked": len(candidates), "hash_comparisons": hash_comparisons,
        "rule_comparisons": rule_comparisons, "elapsed_ms": round(elapsed_ms, 5),
        "suggestions": suggestions,
    }


class CampusFindEngine:
    def __init__(self, hash_capacity: int = 32):
        self.items = ItemLinkedList()
        self.id_index = ChainedHashTable(capacity=hash_capacity)
        self.name_index = ChainedHashTable(capacity=hash_capacity)
        self.found_category_index = ChainedHashTable(capacity=16)
        self.claim_queue = ClaimQueue()
        self.undo_stack = UndoStack()

    def load_from_records(self, items: List[dict], pending_claims: List[dict], deleted_stack: List[dict]) -> None:
        self.items = ItemLinkedList()
        self.id_index = ChainedHashTable(capacity=max(32, len(items)))
        self.name_index = ChainedHashTable(capacity=max(32, len(items)))
        self.found_category_index = ChainedHashTable(capacity=16)
        self.claim_queue = ClaimQueue()
        self.undo_stack = UndoStack()
        for item in items:
            self.index_item(item)
        for claim in pending_claims:
            self.claim_queue.enqueue(claim)
        for rec in deleted_stack:
            self.undo_stack.push(rec)

    def index_item(self, item: dict) -> None:
        self.items.append(item)
        self.id_index.set(item["id"], item)
        self.name_index.append_to_bucket_list(item["name"], item)
        if item.get("report_type") == "found":
            self.found_category_index.append_to_bucket_list(item["category"], item)

    def update_item(self, item_id: str, updates: dict) -> Optional[dict]:
        old = self.items.find_by_id(item_id)
        if old is None:
            return None
        old_name, old_cat, old_type = old["name"], old["category"], old["report_type"]
        self.name_index.remove_from_bucket_list(old_name, item_id)
        if old_type == "found":
            self.found_category_index.remove_from_bucket_list(old_cat, item_id)
        updated = self.items.update(item_id, updates)
        assert updated is not None
        self.id_index.set(item_id, updated)
        self.name_index.append_to_bucket_list(updated["name"], updated)
        if updated.get("report_type") == "found":
            self.found_category_index.append_to_bucket_list(updated["category"], updated)
        return updated

    def delete_item(self, item_id: str) -> Optional[dict]:
        removed = self.items.delete(item_id)
        if removed is None:
            return None
        self.id_index.delete(item_id)
        self.name_index.remove_from_bucket_list(removed["name"], item_id)
        if removed.get("report_type") == "found":
            self.found_category_index.remove_from_bucket_list(removed["category"], item_id)
        self.undo_stack.push(dict(removed))
        return removed

    def undo_last_delete(self) -> Optional[dict]:
        restored = self.undo_stack.pop()
        if restored is None:
            return None
        self.index_item(restored)
        return restored

    def hash_lookup_by_id(self, item_id: str) -> dict:
        start = time.perf_counter()
        result, comparisons = self.id_index.get(item_id)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return {
            "algorithm": "Hash Table Lookup (ID)", "key": item_id,
            "found": result is not None, "comparisons": comparisons,
            "elapsed_ms": round(elapsed_ms, 5), "result": result,
            "table_stats": self.id_index.stats(),
        }

    def hash_lookup_by_name(self, name: str) -> dict:
        start = time.perf_counter()
        results, comparisons = self.name_index.get(name)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return {
            "algorithm": "Hash Table Lookup (Exact Normalized Name)", "key": name,
            "found": bool(results), "comparisons": comparisons,
            "elapsed_ms": round(elapsed_ms, 5), "matches": results or [],
            "table_stats": self.name_index.stats(),
        }

    def match_lost_item(self, lost_item_id: str) -> Optional[dict]:
        item = self.id_index.get(lost_item_id)[0]
        if item is None:
            return None
        return find_potential_matches(item, self.found_category_index)
