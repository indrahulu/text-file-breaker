"""
Verifikasi EXIT CRITERIA - Phase 5: Testing & Polish
=====================================================
Jalankan dari root project:
    python verify/phase5.py

Kriteria (dari IMPLEMENTATION_PLAN.md):
 [5a] Semua unit tests pass: python -m pytest tests/ -v
 [5b] Test dengan file 10KB, 60KB, 100KB, 250KB — hasil splitting akurat
 [5c] Recombine manual (concatenate parts) -> match original
 [5d] File original tidak berubah setelah processing
 [5e] Tidak ada .txt yang lolos tanpa diproses di folder scan
"""

import subprocess
import sys
import tempfile
from pathlib import Path

# Pastikan root project ada di sys.path
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from src.app import determine_input_files, process_files
from src.logger import get_logger
from src.splitter.splitter import split_file

# ─── Helper ───────────────────────────────────────────────────────────────────

PASS = "PASS"
FAIL = "FAIL"
_results: list[tuple[str, str]] = []
PYTHON = sys.executable
MAX_SIZE = 51200  # 50 KB


def check(label: str, condition: bool, detail: str = "") -> None:
    status = PASS if condition else FAIL
    suffix = f" — {detail}" if detail else ""
    print(f"  [{status}] {label}{suffix}")
    _results.append((label, status))


def _make_file_of_size(directory: Path, name: str, target_bytes: int) -> Path:
    """Buat file teks dengan ukuran mendekati target_bytes."""
    line = ("kata " * 16).rstrip() + "\n"   # ~81 bytes
    line_size = len(line.encode("utf-8"))
    num_lines = max(1, target_bytes // line_size)
    content = line * num_lines
    path = directory / name
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


def _make_skip_file(directory: Path, name: str = "skip_bigword.txt") -> Path:
    """Buat file yang akan di-skip karena kata tunggal melebihi MAX_SIZE."""
    big_word = "X" * (MAX_SIZE + 1)
    path = directory / name
    path.write_text(big_word + "\n", encoding="utf-8", newline="\n")
    return path


def _run_pytest(extra_args: list[str] = None) -> subprocess.CompletedProcess:
    """Jalankan pytest terhadap folder tests/ dan kembalikan hasilnya."""
    cmd = [PYTHON, "-m", "pytest", "tests/", "-v", "--tb=short"]
    if extra_args:
        cmd.extend(extra_args)
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )


print("=" * 60)
print("EXIT CRITERIA PHASE 5: Testing & Polish")
print("=" * 60)

# ─── [5a] Semua unit tests pass ───────────────────────────────────────────────

print("\n--- [5a] python -m pytest tests/ -v ---")

proc = _run_pytest()
passed = proc.returncode == 0

# Cari baris ringkasan di output — "N passed" atau "N failed"
summary_line = ""
for line in (proc.stdout + proc.stderr).splitlines():
    if "passed" in line or "failed" in line or "error" in line:
        if "=====" in line or "-----" in line:
            summary_line = line.strip()

if not summary_line:
    # Fallback: cari baris terakhir yang relevan
    for line in reversed((proc.stdout + proc.stderr).splitlines()):
        if line.strip():
            summary_line = line.strip()
            break

print(f"  (ringkasan pytest: {summary_line})")
check(
    "semua tests pass (exit code 0)",
    passed,
    f"exit code={proc.returncode}",
)

# Hitung jumlah passed/failed dari output
import re

match_passed = re.search(r"(\d+) passed", proc.stdout + proc.stderr)
match_failed = re.search(r"(\d+) failed", proc.stdout + proc.stderr)
match_error = re.search(r"(\d+) error", proc.stdout + proc.stderr)

num_passed = int(match_passed.group(1)) if match_passed else 0
num_failed = int(match_failed.group(1)) if match_failed else 0
num_error = int(match_error.group(1)) if match_error else 0

check(
    "tidak ada test yang FAILED",
    num_failed == 0,
    f"failed={num_failed}",
)
check(
    "tidak ada test ERROR",
    num_error == 0,
    f"error={num_error}",
)
check(
    "minimal 100 tests ditemukan (coverage memadai)",
    num_passed >= 100,
    f"passed={num_passed}",
)

# ─── [5b] Splitting akurat untuk berbagai ukuran file ─────────────────────────

print("\n--- [5b] Splitting akurat: 10KB, 60KB, 100KB, 250KB ---")

logger = get_logger("quiet")

sizes_kb = [10, 60, 100, 250]

with tempfile.TemporaryDirectory() as tmp_str:
    tmp = Path(tmp_str)

    for kb in sizes_kb:
        name = f"test_{kb}kb.txt"
        f = _make_file_of_size(tmp, name, kb * 1024)
        actual_size = f.stat().st_size
        print(f"  ({name}: {actual_size:,} bytes)")

        result = split_file(f, MAX_SIZE, logger)

        if actual_size <= MAX_SIZE:
            # File kecil → tidak perlu dipecah
            check(
                f"{kb}KB: status no_split_needed",
                result["status"] == "no_split_needed",
                result["status"],
            )
        else:
            # File besar → harus dipecah
            check(
                f"{kb}KB: status success",
                result["status"] == "success",
                result["status"],
            )
            check(
                f"{kb}KB: parts_created >= 2",
                result["parts_created"] >= 2,
                f"{result['parts_created']} bagian",
            )

            # Verifikasi semua bagian <= MAX_SIZE
            all_under_limit = all(
                Path(p).stat().st_size <= MAX_SIZE
                for p in result["part_files"]
            )
            check(
                f"{kb}KB: semua bagian <= {MAX_SIZE // 1024}KB",
                all_under_limit,
                "ok" if all_under_limit else "ada yang melebihi limit",
            )

            # ─── [5c] Recombine manual: gabungan parts == original ─────────
            combined = ""
            for part_path_str in sorted(result["part_files"]):
                combined += Path(part_path_str).read_text(encoding="utf-8")

            original_content = f.read_text(encoding="utf-8")
            check(
                f"{kb}KB: recombine parts == original (byte-by-byte)",
                combined == original_content,
                f"combined={len(combined.encode('utf-8'))}B "
                f"vs original={len(original_content.encode('utf-8'))}B",
            )

            # Verifikasi tidak ada kata yang terpotong
            original_words = original_content.split()
            combined_words = combined.split()
            check(
                f"{kb}KB: tidak ada kata terpotong",
                original_words == combined_words,
                f"original={len(original_words)} kata, "
                f"combined={len(combined_words)} kata",
            )

# ─── [5c] Recombine dengan file Unicode ───────────────────────────────────────

print("\n--- [5c] Recombine: file dengan karakter Unicode ---")

with tempfile.TemporaryDirectory() as tmp_str:
    tmp = Path(tmp_str)

    # Buat file ~75KB dengan campuran konten ASCII dan Unicode
    unicode_line = "Halo こんにちは 🎉 привет\n"
    ascii_line = "Normal ASCII line untuk padding file size.\n"
    # Campurkan agar file tetap splittable
    content_parts = []
    target = 75 * 1024
    total = 0
    i = 0
    while total < target:
        line = unicode_line if i % 3 == 0 else ascii_line
        content_parts.append(line)
        total += len(line.encode("utf-8"))
        i += 1
    content = "".join(content_parts)

    f = tmp / "unicode_75kb.txt"
    f.write_text(content, encoding="utf-8", newline="\n")

    result = split_file(f, MAX_SIZE, logger)
    check(
        "Unicode file: status success",
        result["status"] == "success",
        result["status"],
    )

    if result["status"] == "success":
        combined = ""
        for part_path_str in sorted(result["part_files"]):
            combined += Path(part_path_str).read_text(encoding="utf-8")

        check(
            "Unicode file: recombine identik dengan original",
            combined == content,
            f"ok" if combined == content else "konten berbeda!",
        )
        check(
            "Unicode file: karakter Unicode tidak rusak",
            "こんにちは" in combined and "🎉" in combined,
            "ok" if ("こんにちは" in combined and "🎉" in combined) else "karakter hilang!",
        )

# ─── [5d] File original tidak berubah ─────────────────────────────────────────

print("\n--- [5d] File original tidak berubah setelah processing ---")

with tempfile.TemporaryDirectory() as tmp_str:
    tmp = Path(tmp_str)

    # Test untuk tiga ukuran berbeda
    for kb in [60, 100]:
        f = _make_file_of_size(tmp, f"original_{kb}kb.txt", kb * 1024)
        original_size = f.stat().st_size
        original_content = f.read_text(encoding="utf-8")

        result = split_file(f, MAX_SIZE, logger)

        check(
            f"{kb}KB original: file masih ada",
            f.exists(),
            "ok",
        )
        check(
            f"{kb}KB original: ukuran tidak berubah",
            f.stat().st_size == original_size,
            f"{f.stat().st_size} vs {original_size}",
        )
        check(
            f"{kb}KB original: konten tidak berubah",
            f.read_text(encoding="utf-8") == original_content,
            "ok" if f.read_text(encoding="utf-8") == original_content else "konten berubah!",
        )

    # File yang di-skip juga tidak boleh berubah
    f_skip = _make_skip_file(tmp)
    skip_size = f_skip.stat().st_size
    result_skip = split_file(f_skip, MAX_SIZE, logger)

    check(
        "Skip file: file asli masih ada",
        f_skip.exists(),
        "ok",
    )
    check(
        "Skip file: ukuran tidak berubah",
        f_skip.stat().st_size == skip_size,
        f"{f_skip.stat().st_size} vs {skip_size}",
    )

# ─── [5e] Folder scan: tidak ada .txt yang terlewat ──────────────────────────

print("\n--- [5e] Folder scan: semua .txt diproses, tidak ada yang terlewat ---")

with tempfile.TemporaryDirectory() as tmp_str:
    tmp = Path(tmp_str)

    # Buat beberapa file .txt di root dan subfolder
    expected_files = set()
    for name in ["alpha.txt", "beta.txt", "gamma.txt"]:
        f = _make_file_of_size(tmp, name, 5 * 1024)
        expected_files.add(f.resolve())

    # File non-.txt — tidak boleh ikut diproses
    (tmp / "data.csv").write_text("a,b,c\n", encoding="utf-8")
    (tmp / "readme.md").write_text("# Docs\n", encoding="utf-8")

    # Subfolder untuk tes non-recursive
    sub = tmp / "sub"
    sub.mkdir()
    f_nested = _make_file_of_size(sub, "nested.txt", 5 * 1024)

    # Non-recursive scan — hanya root, tidak termasuk sub/
    found_non_rec = set(determine_input_files("folder", [str(tmp)], logger, recursive=False))
    check(
        "non-recursive: semua file root ditemukan",
        expected_files.issubset(found_non_rec),
        f"expected {len(expected_files)}, found {len(found_non_rec)}",
    )
    check(
        "non-recursive: file di subfolder tidak ikut",
        f_nested.resolve() not in found_non_rec,
        "ok" if f_nested.resolve() not in found_non_rec else "file subfolder ikut!",
    )
    check(
        "non-recursive: file .csv tidak ikut",
        not any(p.suffix == ".csv" for p in found_non_rec),
        "ok",
    )

    # Recursive scan — semua .txt termasuk subfolder
    found_rec = set(determine_input_files("folder", [str(tmp)], logger, recursive=True))
    check(
        "recursive: semua file root ditemukan",
        expected_files.issubset(found_rec),
        f"found {len(found_rec)}",
    )
    check(
        "recursive: file di subfolder ikut",
        f_nested.resolve() in found_rec,
        "ok" if f_nested.resolve() in found_rec else "file subfolder terlewat!",
    )
    check(
        "recursive: file .md tidak ikut",
        not any(p.suffix == ".md" for p in found_rec),
        "ok",
    )

    # Proses file dan verifikasi semua masuk dalam result
    result = process_files(list(found_non_rec), MAX_SIZE, logger)
    processed_files = {Path(d["file"]).resolve() for d in result["details"]}
    check(
        "process_files: semua file root ada di details",
        expected_files.issubset(processed_files),
        f"processed={len(processed_files)}, expected={len(expected_files)}",
    )
    check(
        "process_files: total == jumlah file yang diberikan",
        result["total"] == len(found_non_rec),
        f"total={result['total']}, given={len(found_non_rec)}",
    )

# ─── Ringkasan ────────────────────────────────────────────────────────────────

total_checks = len(_results)
passed_count = sum(1 for _, s in _results if s == PASS)
failed_count = sum(1 for _, s in _results if s == FAIL)

print()
print("=" * 60)
print(f"HASIL PHASE 5: {passed_count}/{total_checks} PASS  |  {failed_count} FAIL")
if failed_count == 0:
    print("Semua exit criteria Phase 5 LULUS.")
else:
    print("PERINGATAN: Ada exit criteria yang GAGAL:")
    for label, status in _results:
        if status == FAIL:
            print(f"  - {label}")
print("=" * 60)
sys.exit(0 if failed_count == 0 else 1)
