"""
Verifikasi EXIT CRITERIA - Phase 3: Splitting Logic
====================================================
Jalankan dari root project:
    python verify/phase3.py

Kriteria (dari IMPLEMENTATION_PLAN.md):
 [3a] split_file() pada file 60KB -> 2 part, masing-masing <= 50KB
 [3b] Tidak ada kata terpotong di batas antar part
 [3c] Satu line sangat panjang (> max_size): word-split bekerja dengan benar
 [3d] Satu kata > max_size: status = 'skipped'
 [3e] calculate_part_filename untuk total_parts = 1, 9, 10, 99, 100 (zero-padding)
"""

import logging
import re
import sys
import tempfile
from pathlib import Path

# Pastikan root project ada di sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.splitter import calculate_part_filename, split_file

# ─── Helper ───────────────────────────────────────────────────────────────────

PASS = "PASS"
FAIL = "FAIL"
_results: list[tuple[str, str]] = []

logging.basicConfig(level=logging.WARNING)
_logger = logging.getLogger("text_file_breaker")

tmpdir = Path(tempfile.mkdtemp())
MAX_SIZE = 50000  # 50 KB


def check(label: str, condition: bool, detail: str = "") -> None:
    status = PASS if condition else FAIL
    suffix = f" — {detail}" if detail else ""
    print(f"  [{status}] {label}{suffix}")
    _results.append((label, status))


print("=" * 60)
print("EXIT CRITERIA PHASE 3: Splitting Logic")
print("=" * 60)

# ─── [3e] calculate_part_filename zero-padding ───────────────────────────────
# (dijalankan duluan karena tidak butuh I/O)

print("\n--- [3e] calculate_part_filename zero-padding ---")
_padding_cases: dict[int, str] = {
    1:   "document - part 1.txt",
    9:   "document - part 1.txt",
    10:  "document - part 01.txt",
    99:  "document - part 01.txt",
    100: "document - part 001.txt",
}
for total, expected in _padding_cases.items():
    got = calculate_part_filename("/path/document.txt", 1, total).name
    check(f"total_parts={total:3d} -> '{expected}'",
          got == expected,
          f"got '{got}'" if got != expected else "")

# ─── [3a] File 60KB -> 2 part, masing-masing <= 50KB ────────────────────────

print("\n--- [3a] File 60KB -> 2 part, masing-masing <= 50KB ---")
f60 = tmpdir / "test60.txt"
word = "kata " * 10  # ~50 chars
content60 = (word.strip() + "\n") * 1200  # ~60 KB
f60.write_text(content60, encoding="utf-8", newline="\n")
size60 = len(content60.encode("utf-8"))
print(f"  (ukuran file: {size60:,} bytes / {size60/1024:.1f} KB)")

r60 = split_file(f60, MAX_SIZE, _logger)
check("status == 'success'", r60["status"] == "success", r60["status"])
check("parts_created == 2", r60["parts_created"] == 2, str(r60["parts_created"]))
for pf in r60["part_files"]:
    ps = Path(pf).stat().st_size
    check(f"{Path(pf).name} <= 50KB ({ps:,} bytes)", ps <= MAX_SIZE)

# ─── [3b] Tidak ada kata terpotong di batas antar part ───────────────────────

print("\n--- [3b] Tidak ada kata terpotong di batas antar part ---")

# Konten dengan kata unik (word_00001 ... word_06000) dalam banyak baris pendek
unique_words = [f"word_{i:05d}" for i in range(1, 6001)]
lines_u: list[str] = []
chunk_w: list[str] = []
chunk_len = 0
for w in unique_words:
    chunk_w.append(w)
    chunk_len += len(w) + 1
    if chunk_len >= 80:
        lines_u.append(" ".join(chunk_w) + "\n")
        chunk_w, chunk_len = [], 0
if chunk_w:
    lines_u.append(" ".join(chunk_w) + "\n")
content_u = "".join(lines_u)

f_u = tmpdir / "unique_words.txt"
f_u.write_text(content_u, encoding="utf-8", newline="\n")

r_u = split_file(f_u, MAX_SIZE, _logger)
check("status == 'success'", r_u["status"] == "success", r_u["status"])

if r_u["status"] == "success":
    # Kumpulkan kata per part
    words_per_part: list[set[str]] = []
    for pf in r_u["part_files"]:
        txt = Path(pf).read_text(encoding="utf-8")
        wset = set(re.split(r"\s+", txt.strip()))
        wset.discard("")
        words_per_part.append(wset)

    # Tidak ada kata muncul di lebih dari satu part
    seen: dict[str, int] = {}
    no_dup = True
    for idx, wset in enumerate(words_per_part):
        for w in wset:
            if w in seen:
                no_dup = False
                print(f"    DUPLIKAT: '{w}' di part {seen[w]+1} dan part {idx+1}")
            seen[w] = idx
    check("tidak ada kata duplikat antar part", no_dup)

    # Gabungan kata dari semua part == kata di file asli
    orig_words = set(re.split(r"\s+", content_u.strip()))
    orig_words.discard("")
    combined = set().union(*words_per_part)
    missing = orig_words - combined
    extra   = combined - orig_words
    check("tidak ada kata hilang setelah split",
          len(missing) == 0,
          f"{len(missing)} kata hilang" if missing else "")
    check("tidak ada kata tambahan setelah split",
          len(extra) == 0,
          f"{len(extra)} kata ekstra: {list(extra)[:5]}" if extra else "")

    # Kata di batas selalu pola yang valid (word_NNNNN)
    pattern = re.compile(r"^word_\d{5}$")
    boundary_ok = True
    for i in range(len(r_u["part_files"]) - 1):
        t_n  = Path(r_u["part_files"][i]).read_text(encoding="utf-8")
        t_n1 = Path(r_u["part_files"][i + 1]).read_text(encoding="utf-8")
        last  = re.split(r"\s+", t_n.strip())[-1]
        first = re.split(r"\s+", t_n1.strip())[0]
        if not (pattern.match(last) and pattern.match(first)):
            boundary_ok = False
            print(f"    Batas part {i+1}|{i+2}: last='{last}', first='{first}'")
    check("kata di batas antar part selalu utuh", boundary_ok)

# ─── [3c] Satu line sangat panjang -> word-split ─────────────────────────────

print("\n--- [3c] Satu line sangat panjang (>50KB) -> word-split ---")
f_long = tmpdir / "longline.txt"
long_line = ("panjang " * 8000).rstrip() + "\n"  # ~64 KB, satu baris tunggal
f_long.write_text(long_line, encoding="utf-8", newline="\n")
size_long = len(long_line.encode("utf-8"))
print(f"  (ukuran baris: {size_long:,} bytes / {size_long/1024:.1f} KB)")

r_long = split_file(f_long, MAX_SIZE, _logger)
check("status == 'success'", r_long["status"] == "success", r_long["status"])
check("parts_created >= 2", r_long["parts_created"] >= 2, str(r_long["parts_created"]))
all_long = all(Path(pf).stat().st_size <= MAX_SIZE for pf in r_long["part_files"])
check("semua part <= 50KB", all_long)

if r_long["status"] == "success":
    recombined = "".join(Path(pf).read_text(encoding="utf-8") for pf in r_long["part_files"])
    orig_wc = len(long_line.split())
    rec_wc  = len(recombined.split())
    check("jumlah kata setelah recombine sama",
          orig_wc == rec_wc,
          f"original={orig_wc}, recombined={rec_wc}")

# ─── [3d] Satu kata > max_size -> status = 'skipped' ─────────────────────────

print("\n--- [3d] Satu kata > 50KB -> skipped ---")
f_big = tmpdir / "bigword.txt"
big_word = "A" * 60000  # 60 KB, satu kata tanpa spasi
f_big.write_text(big_word + "\n", encoding="utf-8", newline="\n")

r_big = split_file(f_big, MAX_SIZE, _logger)
check("status == 'skipped'", r_big["status"] == "skipped", r_big["status"])
check("error_reason berisi keterangan", bool(r_big["error_reason"]), r_big["error_reason"])
check("parts_created == 0 (tidak ada file dibuat)",
      r_big["parts_created"] == 0,
      str(r_big["parts_created"]))

# ─── Bonus: file kecil dan file kosong ───────────────────────────────────────

print("\n--- Bonus: file kecil dan file kosong ---")
f_small = tmpdir / "small.txt"
f_small.write_text("Ini file kecil\n", encoding="utf-8", newline="\n")
r_small = split_file(f_small, MAX_SIZE, _logger)
check("file kecil (<= 50KB) -> no_split_needed",
      r_small["status"] == "no_split_needed",
      r_small["status"])

f_empty = tmpdir / "empty.txt"
f_empty.write_text("", encoding="utf-8")
r_empty = split_file(f_empty, MAX_SIZE, _logger)
check("file kosong (0 bytes) -> no_split_needed",
      r_empty["status"] == "no_split_needed",
      r_empty["status"])

# ─── Ringkasan ────────────────────────────────────────────────────────────────

total  = len(_results)
passed = sum(1 for _, s in _results if s == PASS)
failed = sum(1 for _, s in _results if s == FAIL)
print()
print("=" * 60)
print(f"HASIL PHASE 3: {passed}/{total} PASS  |  {failed} FAIL")
if failed == 0:
    print("Semua exit criteria Phase 3 LULUS.")
else:
    print("PERINGATAN: Ada exit criteria yang GAGAL:")
    for label, status in _results:
        if status == FAIL:
            print(f"  - {label}")
print("=" * 60)
sys.exit(0 if failed == 0 else 1)
