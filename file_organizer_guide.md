# 📁 File Organizer — Project Guide

## What does this project do?
A Python script that automatically sorts your Downloads folder by moving files into
organized subfolders (Documents, Images, Audio, Video) based on their extension.
It also detects duplicates, tracks every move in a log, shows disk usage, and can
watch your folder in real time.

---

## ▶️ How to run it

### 1. Normal run — organize everything
```
python organizer.py
```
Scans your Downloads, moves every known file to its folder, prints metadata and a storage report.

**Output:**
```
Moved budget.xlsx to Documents Files
   Size     : 24.3 KB
   Modified : 2025-01-15 10:22

Done! Moved 4 files, skipped 2.
```

---

### 2. `--dry-run` — preview without touching anything
```
python organizer.py --dry-run
```
Shows exactly what *would* happen — safe to test without risking your files.

**Output:**
```
*** DRY RUN MODE — no files will be moved ***

[DRY RUN] Would move: budget.xlsx → Documents Files/budget.xlsx
[DRY RUN] Would move: photo.jpg → Image Files/photo.jpg
```

---

### 3. `--sort-by` — choose the order files are processed
```
python organizer.py --sort-by size
python organizer.py --sort-by date
python organizer.py --sort-by name
python organizer.py --sort-by last_added
```
| Option | Meaning |
|---|---|
| `name` | A to Z (default) |
| `size` | Biggest files first |
| `date` | Oldest files first |
| `last_added` | Newest files first |

**Output with `--sort-by size`:**
```
Moved tutorial.mp4 to Video Files     ← 512 MB, biggest first
Moved song.mp3 to Audio Files         ← 4 MB
Moved photo.jpg to Image Files        ← 3 MB
Moved budget.xlsx to Documents Files  ← 24 KB, smallest last
```

---

### 4. `--undo` — reverse the last run
```
python organizer.py --undo
```
Reads the move log and puts every file back exactly where it was.

**Output:**
```
Undoing 4 moves...

Restored: tutorial.mp4 ← Downloads/Video Files/tutorial.mp4
Restored: photo.jpg ← Downloads/Image Files/photo.jpg

Undo complete. Log cleared.
```

---

### 5. `--watch` — auto-organize in real time
```
python organizer.py --watch
```
Keeps the script running in the background. Every time you download a new file
it gets organized instantly without you doing anything. Press `Ctrl+C` to stop.

**Output:**
```
Watching C:\Users\you\Downloads for new files... (press Ctrl+C to stop)

New file detected: new_song.mp3
Moved new_song.mp3 to Audio Files
   Size     : 3.5 MB
```

---

### 6. `--report` — export a report of what was moved
```
python organizer.py --report html
python organizer.py --report csv
```
Saves a file in your Downloads after organizing showing every file moved,
its category, size, and timestamp.

**Output:**
```
HTML report saved to: C:\Users\you\Downloads\organizer_report.html
```

---

## 🔗 Combine flags
```
python organizer.py --sort-by size --report html
python organizer.py --dry-run --sort-by last_added
```

---

## 📦 Install required library
```
pip install watchdog
```
Only needed for `--watch` mode. Everything else works out of the box.
