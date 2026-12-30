"""
Synthetic dataset generator for CampusFind (60 campus records + 3 anonymized claims).
"""

from __future__ import annotations
import random
from datetime import datetime, timedelta
from typing import List, Tuple

CATEGORIES = [
    "Electronics", "ID & Cards", "Books & Notes", "Water Bottles",
    "Keys", "Bags & Pouches", "Accessories", "Clothing",
]

LOCATIONS = [
    "Central Library", "Engineering Block A", "Engineering Block B", "Innovation Lab",
    "Main Cafeteria", "Auditorium Foyer", "Sports Complex", "Admin Reception",
    "Computer Lab 2", "Seminar Hall 1", "Hostel Courtyard", "Bus Bay Gate 1",
]

BASE_ITEMS: List[Tuple[str, str, str, str, str, str]] = [
    ("Black HP Laptop Charger", "Electronics", "65W pin charger with velcro strap", "Computer Lab 2", "2026-12-10", "lost"),
    ("Black HP Laptop Charger", "Electronics", "65W HP adapter left near socket 4", "Computer Lab 2", "2026-12-11", "found"),
    ("Blue Milton Water Bottle", "Water Bottles", "750ml steel flask with small dent", "Central Library", "2026-12-12", "lost"),
    ("Blue Milton Water Bottle", "Water Bottles", "Steel flask found under reading desk", "Central Library", "2026-12-12", "found"),
    ("Student ID Card Holder", "ID & Cards", "Transparent lanyard sleeve with blue strap", "Main Cafeteria", "2026-12-09", "lost"),
    ("Student ID Card Holder", "ID & Cards", "Blue lanyard sleeve turned in at counter", "Main Cafeteria", "2026-12-09", "found"),
    ("CLRS Algorithms Textbook", "Books & Notes", "Hardcover edition with sticky notes", "Engineering Block A", "2026-12-08", "lost"),
    ("CLRS Algorithms Textbook", "Books & Notes", "Introduction to Algorithms with tabs", "Engineering Block A", "2026-12-10", "found"),
    ("Silver Bike Key", "Keys", "Key on leather loop with red tag", "Bus Bay Gate 1", "2026-12-14", "lost"),
    ("Silver Bike Key", "Keys", "Metal bike key found near parking pillar", "Bus Bay Gate 1", "2026-12-14", "found"),
    ("Wireless Earbuds Case", "Electronics", "Matte white charging case, empty", "Auditorium Foyer", "2026-12-05", "lost"),
    ("Wireless Earbuds Case", "Electronics", "White TWS case with scratch on lid", "Sports Complex", "2026-12-06", "found"),
    ("Wireless Earbuds Case", "Electronics", "Black silicone sleeve on earbuds case", "Main Cafeteria", "2026-12-15", "found"),
    ("Casio Scientific Calculator", "Electronics", "fx-991EX classwiz model", "Engineering Block B", "2026-12-07", "lost"),
    ("Casio Scientific Calculator", "Electronics", "Black scientific calculator found on bench", "Engineering Block B", "2026-12-08", "found"),
    ("Casio Scientific Calculator", "Electronics", "fx-991CW with faded sticker", "Seminar Hall 1", "2026-12-13", "found"),
    ("Spiral DSA Notebook", "Books & Notes", "Blue cover ruled notebook, trees chapter", "Central Library", "2026-12-04", "lost"),
    ("Spiral DSA Notebook", "Books & Notes", "Green spiral notebook with graph diagrams", "Innovation Lab", "2026-12-06", "found"),
    ("USB-C Flash Drive 64GB", "Electronics", "Silver metallic body, keychain hole", "Computer Lab 2", "2026-12-16", "found"),
    ("USB-C Flash Drive 64GB", "Electronics", "Black plastic cap missing", "Innovation Lab", "2026-12-17", "lost"),
    ("Maroon Woollen Scarf", "Clothing", "Knitted winter scarf with fringe", "Hostel Courtyard", "2026-12-01", "lost"),
    ("Brass Compass Tool", "Accessories", "Drafting compass inside tin box", "Engineering Block A", "2026-12-02", "lost"),
    ("Grey Laptop Sleeve 15-inch", "Bags & Pouches", "Padded fabric sleeve with front zip", "Seminar Hall 1", "2026-12-03", "found"),
    ("Cello Gripper Pen Pouch", "Bags & Pouches", "Transparent mesh zipper pouch", "Engineering Block A", "2026-12-04", "found"),
    ("Black Leather Wallet", "Accessories", "Folded wallet, no cash, bus pass inside", "Admin Reception", "2026-12-05", "found"),
    ("Matte Black Steel Flask", "Water Bottles", "1L insulated bottle with handle cap", "Sports Complex", "2026-12-06", "lost"),
    ("Red Umbrella Foldable", "Accessories", "Compact three-fold umbrella", "Bus Bay Gate 1", "2026-12-07", "found"),
    ("Green Hostel Room Key", "Keys", "Small key with yellow plastic fob", "Hostel Courtyard", "2026-12-08", "found"),
    ("Navy Blue Hoodie", "Clothing", "Medium zip-up cotton hoodie", "Sports Complex", "2026-12-09", "found"),
    ("Digital Logic Lab Manual", "Books & Notes", "Printed manual with circuit sketches", "Engineering Block B", "2026-12-10", "found"),
    ("HDMI to Type-C Adapter", "Electronics", "Short grey dongle adapter", "Seminar Hall 1", "2026-12-11", "lost"),
    ("Library Access Card", "ID & Cards", "Temporary barcode card, damaged edge", "Central Library", "2026-12-12", "found"),
    ("Clear Reading Glasses", "Accessories", "Rectangular acetate frame in brown case", "Auditorium Foyer", "2026-12-13", "found"),
    ("Denim Baseball Cap", "Clothing", "Faded blue cap with curved brim", "Sports Complex", "2026-12-14", "lost"),
    ("Copper Water Bottle", "Water Bottles", "Traditional hammered 900ml bottle", "Main Cafeteria", "2026-12-15", "found"),
    ("Black Backpack Rain Cover", "Bags & Pouches", "Elastic nylon waterproof cover", "Bus Bay Gate 1", "2026-12-16", "found"),
    ("Arduino Uno Starter Kit", "Electronics", "Small box with board and jumper wires", "Innovation Lab", "2026-12-17", "found"),
    ("Operating Systems Notes", "Books & Notes", "Bound photocopy pages with highlights", "Central Library", "2026-12-18", "lost"),
    ("Locker Padlock Key", "Keys", "Tiny brass key with ring", "Sports Complex", "2026-12-18", "lost"),
    ("Metro Transit Smart Card", "ID & Cards", "Standard city metro card, scuffed", "Bus Bay Gate 1", "2026-12-19", "found"),
    ("Beige Tote Bag", "Bags & Pouches", "Canvas bag with geometric print", "Auditorium Foyer", "2026-12-19", "lost"),
    ("Analogue Wrist Watch", "Accessories", "Round dial with brown faux-leather strap", "Admin Reception", "2026-12-20", "found"),
    ("Power Bank 10000mAh", "Electronics", "Slim charcoal battery pack", "Main Cafeteria", "2026-12-20", "lost"),
    ("Pink Silicone Water Bottle", "Water Bottles", "Collapsible sports bottle", "Sports Complex", "2026-12-21", "found"),
    ("Microcontroller Reference Book", "Books & Notes", "Paperback 8051 guide", "Engineering Block B", "2026-12-21", "found"),
    ("Black Drawstring Gym Bag", "Bags & Pouches", "Lightweight polyester sack", "Sports Complex", "2026-12-22", "lost"),
    ("Grey Fleece Jacket", "Clothing", "Large pullover with front pocket", "Auditorium Foyer", "2026-12-22", "found"),
    ("Wireless Mouse Receiver", "Electronics", "Tiny USB 2.4GHz nano dongle", "Computer Lab 2", "2026-12-23", "found"),
    ("Lab Coat Size L", "Clothing", "White cotton coat with initials inked out", "Innovation Lab", "2026-12-23", "found"),
    ("Set of Two Cabinet Keys", "Keys", "Keys joined by thin wire loop", "Admin Reception", "2026-12-24", "found"),
    ("Plastic Exam Clipboard", "Accessories", "Transparent A4 board with steel clip", "Engineering Block A", "2026-12-24", "lost"),
    ("Yellow Sticky Notes Pack", "Books & Notes", "Opened pad inside small sleeve", "Central Library", "2026-12-25", "found"),
    ("Steel Lunchbox 3-Tier", "Water Bottles", "Insulated tiffin carrier in cloth bag", "Main Cafeteria", "2026-12-25", "lost"),
    ("Graphing Ruler Set", "Books & Notes", "Metal scale, protractor, and divider", "Engineering Block A", "2026-12-26", "found"),
    ("Parking Entry Token", "ID & Cards", "White PVC visitor token", "Bus Bay Gate 1", "2026-12-26", "found"),
    ("Bluetooth Presenter Remote", "Electronics", "Black slide clicker with red laser", "Seminar Hall 1", "2026-12-27", "found"),
    ("Black Hair Clip Set", "Accessories", "Three matte claw clips in pouch", "Hostel Courtyard", "2026-12-27", "found"),
    ("Orange Sports Bottle", "Water Bottles", "Plastic squeeze bottle 600ml", "Sports Complex", "2026-12-28", "lost"),
    ("Small Coin Purse", "Bags & Pouches", "Navy fabric zip coin pouch", "Main Cafeteria", "2026-12-28", "found"),
    ("Ethernet Patch Cable 2m", "Electronics", "Blue CAT6 cable coiled with tie", "Computer Lab 2", "2026-12-28", "found"),
]


def get_seed_items() -> List[dict]:
    items = []
    for idx, (name, category, desc, loc, dt, rtype) in enumerate(BASE_ITEMS, start=1):
        items.append({
            "id": f"CF-{idx:04d}", "name": name, "category": category,
            "description": desc, "location": loc, "date": dt,
            "report_type": rtype, "status": "Active",
        })
    return items


def get_seed_claims() -> List[dict]:
    return [
        {"claim_id": "CLM-1001", "item_id": "CF-0002", "claimant_label": "Student A (Batch 2024)",
         "verification_note": "Has small ink dot near the DC pin end.",
         "submitted_at": "2026-12-11T14:20:00", "status": "Pending", "reviewer_note": ""},
        {"claim_id": "CLM-1002", "item_id": "CF-0004", "claimant_label": "Student B (Batch 2025)",
         "verification_note": "Small dent near the base logo, cap sticker removed.",
         "submitted_at": "2026-12-12T16:05:00", "status": "Pending", "reviewer_note": ""},
        {"claim_id": "CLM-1003", "item_id": "CF-0010", "claimant_label": "Student C (Batch 2023)",
         "verification_note": "Red tag stamped with number 47.",
         "submitted_at": "2026-12-14T18:10:00", "status": "Pending", "reviewer_note": ""},
    ]


def generate_benchmark_items(n: int, seed: int = 42) -> List[dict]:
    rng = random.Random(seed)
    base_date = datetime(2026, 9, 1)
    adjectives = ["Black", "Blue", "Grey", "Silver", "Red", "Green", "Matte", "Compact", "Slim", "Canvas"]
    nouns = [
        "Charger", "Water Bottle", "Notebook", "Calculator", "ID Sleeve",
        "Keychain", "Earbuds Case", "Flash Drive", "Pencil Pouch", "Textbook",
        "Glasses Case", "Umbrella", "Jacket", "Adapter", "Power Bank",
    ]
    items = []
    for i in range(1, n + 1):
        name = f"{rng.choice(adjectives)} {rng.choice(nouns)}"
        cat = rng.choice(CATEGORIES)
        loc = rng.choice(LOCATIONS)
        dt = (base_date + timedelta(days=rng.randint(0, 118))).strftime("%Y-%m-%d")
        rtype = "found" if i % 2 == 0 else "lost"
        items.append({
            "id": f"BM-{i:04d}", "name": name, "category": cat,
            "description": f"Synthetic benchmark record #{i} in {cat}",
            "location": loc, "date": dt, "report_type": rtype, "status": "Active",
        })
    return items
