# CampusFind — DSA-Based Campus Lost & Found Management System

**Chanakya University, Bangalore — School of Engineering**  
V Semester, B.Tech. (2026–27) | Summative Assessment: Mini-Project | Data Structures and Algorithms  
**Live URL:** _[Add your Render URL here after deployment]_

## Overview
CampusFind centralizes campus lost and found reporting into a single web application powered by **custom, from-scratch data structures and algorithms** implemented in Python (`dsa_engine.py`), paired with a Flask REST API, SQLite persistence, and a mobile-friendly HTML/CSS/JS frontend.

## Functional Modules & DSA Mapping
| Module | Feature | Custom Data Structure / Algorithm | Time Complexity (Avg / Worst) |
|---|---|---|---|
| **F1** | Report, view, edit & delete items | **Singly Linked List** (`ItemLinkedList`) | Append `O(1)`, Find/Update/Delete `O(n)` |
| **F2** | Search by name, category, ID, or normalized name | **Linear Search** & **Chained Hash Table** (`ChainedHashTable`) | Linear `O(n)`, Hash `O(1 + α)` / `O(n)` |
| **F3** | Sort by item name or date & compare | **Bubble Sort** (early-exit) & **Insertion Sort** | `O(n²)` avg/worst, `O(n)` best |
| **F4** | Potential match suggestions | **Category Chained Hash Table** + rule scoring | Lookup `O(1 + α)`, rule scan `O(c)` |
| **F5** | Claim submission & private verification | **FIFO Queue** (`ClaimQueue`, linked nodes) | Enqueue/Dequeue/Peek `O(1)` |
| **F6** | Undo recently deleted records | **LIFO Stack** (`UndoStack`, linked nodes) | Push/Pop/Peek `O(1)` |
| **F7** | Empirical vs theoretical comparison | **Benchmark Suite** (`n = 50, 100, 500`) | Verifies `O(1)`, `O(n)`, `O(n²)` growth |

## Privacy & Demo Security
- Uses **60 synthetic, non-personal campus records** (no real names, phone numbers, or emails).
- Claim verification notes are **hidden from the public view** until a reviewer signs in with the `REVIEWER_PIN` environment variable (configured on Render — **do not commit secrets**).
- Match suggestions explicitly state they are *automated suggestions only, not proof of ownership*.

## Local Setup
```bash
git clone <your-repo-url>
cd CampusFind
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export REVIEWER_PIN="your-private-pin"
python3 app.py
```
Open `http://127.0.0.1:5000`.

## Running Tests & Benchmarks
```bash
python3 -m unittest tests/test_campusfind.py -v
python3 benchmarks.py
```

## Deploying Live on Render (Works from Phone Browser!)
1. Create a new public repository on GitHub (e.g., `CampusFind-DSA`) and upload all files from this folder.
2. Go to [render.com](https://render.com) → Sign in with GitHub → **New +** → **Blueprint** (or **Web Service**).
3. Select your `CampusFind-DSA` repository. Render reads `render.yaml` automatically:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
4. Set a private `REVIEWER_PIN` in Render → **Environment Variables**.
5. Copy the generated `https://campusfind-dsa.onrender.com` URL and paste it at the top of this `README.md`.

## Repository Structure
- `dsa_engine.py` — All core data structures & algorithms written from scratch
- `database.py` — SQLite persistence layer for items, claims, and undo stack
- `seed_data.py` — 60 synthetic records (with duplicates & no-match cases) + benchmark generator
- `benchmarks.py` — Performance comparison script for `n = 50, 100, 500`
- `app.py` — Flask web server & REST APIs
- `templates/index.html`, `static/style.css`, `static/app.js` — Responsive UI
- `tests/test_campusfind.py` — Automated unit tests for F1–F7
- `render.yaml`, `Procfile`, `requirements.txt` — Deployment configs
