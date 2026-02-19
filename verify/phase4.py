"""
Verifikasi EXIT CRITERIA - Phase 4: Interface & Orchestration
=============================================================
Jalankan dari root project:
    python verify/phase4.py

Kriteria (dari IMPLEMENTATION_PLAN.md):
 [4a] python main.py file.txt --max-size=51200 --log-level=verbose
      berjalan end-to-end tanpa error
 [4b] python main.py --folder=./testdir memproses semua .txt di folder
 [4c] python main.py (tanpa args) masuk interactive mode dan
      menghasilkan config yang valid
 [4d] Exit code 0 saat semua sukses
      Exit code 1 saat ada skip (partial success)
      Exit code 2 saat config error / tidak ada file
"""

import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

# Pastikan root project ada di sys.path
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from src.app import calculate_exit_code, determine_input_files, process_files
from src.cli import prompt_for_config, prompt_for_input_method
from src.config import load_config
from src.logger import get_logger

# ─── Helper ───────────────────────────────────────────────────────────────────

PASS = "PASS"
FAIL = "FAIL"
_results: list[tuple[str, str]] = []

MAIN_PY = str(ROOT / "main.py")
MAX_SIZE = 51200  # 50 KB
PYTHON = sys.executable


def check(label: str, condition: bool, detail: str = "") -> None:
    status = PASS if condition else FAIL
    suffix = f" — {detail}" if detail else ""
    print(f"  [{status}] {label}{suffix}")
    _results.append((label, status))


def run_main(*args: str, stdin_text: str = "") -> "subprocess.CompletedProcess[str]":
    """Jalankan main.py sebagai subprocess dan kembalikan CompletedProcess."""
    cmd = [PYTHON, MAIN_PY, *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(ROOT),
        input=stdin_text,
    )


def _make_60kb_file(directory: Path, name: str = "test_60kb.txt") -> Path:
    """Buat file .txt ~60KB berisi baris-baris pendek dengan kata bermakna."""
    word = "kata " * 10           # ~50 chars
    content = (word.strip() + "\n") * 1200   # ~60 KB
    path = directory / name
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


def _make_skip_file(directory: Path, name: str = "skip_bigword.txt") -> Path:
    """Buat file .txt yang akan di-skip: satu kata melebihi MAX_SIZE."""
    big_word = "X" * 60000        # 60KB, satu token tanpa spasi
    path = directory / name
    path.write_text(big_word + "\n", encoding="utf-8", newline="\n")
    return path


def _make_small_file(directory: Path, name: str = "small.txt") -> Path:
    """Buat file .txt kecil yang tidak perlu dipecah."""
    path = directory / name
    path.write_text("Baris pendek.\nTidak perlu dipecah.\n", encoding="utf-8")
    return path


print("=" * 60)
print("EXIT CRITERIA PHASE 4: Interface & Orchestration")
print("=" * 60)

# ─── [4a] End-to-end: single file + --max-size + --log-level ─────────────────

print("\n--- [4a] main.py file.txt --max-size=51200 --log-level=verbose ---")

with tempfile.TemporaryDirectory() as tmp_str:
    tmp = Path(tmp_str)
    f60 = _make_60kb_file(tmp)
    print(f"  (file uji: {f60.name}, {f60.stat().st_size:,} bytes)")

    proc = run_main(
        str(f60),
        "--max-size=51200",
        "--log-level=verbose",
    )

    check(
        "exit code == 0",
        proc.returncode == 0,
        f"exit code={proc.returncode}",
    )
    check(
        "tidak ada Python traceback di output",
        "Traceback (most recent call last)" not in proc.stdout + proc.stderr,
        "traceback ditemukan!" if "Traceback" in proc.stdout + proc.stderr else "ok",
    )

    output = proc.stdout + proc.stderr
    check(
        "output menyebut 'bagian' atau 'part'",
        "bagian" in output.lower() or "part" in output.lower(),
        repr(output[:120]),
    )
    check(
        "output menyebut Summary",
        "summary" in output.lower(),
        repr(output[:120]),
    )

    # Verifikasi file part terbuat
    parts = sorted(tmp.glob("test_60kb - part *.txt"))
    check(
        "file part terbuat (>= 2)",
        len(parts) >= 2,
        f"ditemukan {len(parts)} part",
    )
    if parts:
        all_under_limit = all(p.stat().st_size <= MAX_SIZE for p in parts)
        check(
            "semua part <= 50KB",
            all_under_limit,
            "ok" if all_under_limit else ", ".join(
                f"{p.name}={p.stat().st_size}" for p in parts
            ),
        )

# ─── [4b] Folder mode: memproses semua .txt ──────────────────────────────────

print("\n--- [4b] main.py --folder=<dir> memproses semua .txt ---")

with tempfile.TemporaryDirectory() as tmp_str:
    tmp = Path(tmp_str)
    f_big = _make_60kb_file(tmp, "big_a.txt")
    f_big2 = _make_60kb_file(tmp, "big_b.txt")
    f_small = _make_small_file(tmp, "kecil.txt")

    print(f"  (folder berisi {len(list(tmp.glob('*.txt')))} file .txt)")

    proc = run_main("--folder", str(tmp), "--log-level=normal")

    check(
        "exit code == 0",
        proc.returncode == 0,
        f"exit code={proc.returncode}",
    )

    output = proc.stdout + proc.stderr

    # Pastikan semua file .txt disebutkan dalam output
    for fname in ("big_a.txt", "big_b.txt", "kecil.txt"):
        check(
            f"'{fname}' diproses (muncul di output)",
            fname in output,
            repr(output[:200]) if fname not in output else "ok",
        )

    check(
        "output menyebut Summary",
        "summary" in output.lower(),
        repr(output[:120]),
    )

# ─── [4c] Interactive mode: tanpa args → masuk interactive, config valid ──────

print("\n--- [4c] main.py (tanpa args) -> interactive mode ---")

with tempfile.TemporaryDirectory() as tmp_str:
    tmp = Path(tmp_str)
    f60 = _make_60kb_file(tmp, "interaktif.txt")

    # Simulasi urutan input interaktif:
    #   - Pilih metode input: 1 (single/multiple files)
    #   - Path file: path ke f60
    #   - max_size: 51200
    #   - log_level: normal
    stdin_lines = [
        "1",               # pilih metode: files
        str(f60),          # path file
        "51200",           # max_size
        "normal",          # log_level
    ]
    stdin_text = "\n".join(stdin_lines) + "\n"

    proc = run_main(stdin_text=stdin_text)

    check(
        "exit code bukan 2 (tidak crash di interactive mode)",
        proc.returncode != 2,
        f"exit code={proc.returncode}, stderr={proc.stderr.strip()!r}",
    )
    output = proc.stdout + proc.stderr
    check(
        "output menyebut 'Interaktif' atau prompt input",
        any(kw in output.lower() for kw in ("interaktif", "pilih", "path", "ukuran")),
        repr(output[:200]),
    )

# [4c] Unit-level: test prompt_for_config dan prompt_for_input_method via mock

print("\n  (unit-level: mock input() untuk prompt_for_config)")

with patch("builtins.input", side_effect=["102400", "verbose"]):
    cfg = prompt_for_config()
check(
    "prompt_for_config() max_size == 102400",
    cfg["max_size"] == 102400,
    str(cfg.get("max_size")),
)
check(
    "prompt_for_config() log_level == 'verbose'",
    cfg["log_level"] == "verbose",
    str(cfg.get("log_level")),
)

print("\n  (unit-level: mock input() untuk prompt_for_input_method -> files)")

with tempfile.TemporaryDirectory() as tmp_str:
    tmp_path = Path(tmp_str)
    some_txt = tmp_path / "data.txt"
    some_txt.write_text("hello\n", encoding="utf-8")

    with patch("builtins.input", side_effect=["1", str(some_txt)]):
        mode, paths = prompt_for_input_method()

    check(
        "prompt_for_input_method() -> mode == 'files'",
        mode == "files",
        f"got {mode!r}",
    )
    check(
        "prompt_for_input_method() -> paths tidak kosong",
        len(paths) > 0,
        str(paths),
    )

print("\n  (unit-level: mock input() untuk prompt_for_input_method -> folder)")

with tempfile.TemporaryDirectory() as tmp_str:
    with patch("builtins.input", side_effect=["2", tmp_str]):
        mode, paths = prompt_for_input_method()

    check(
        "prompt_for_input_method() -> mode == 'folder'",
        mode == "folder",
        f"got {mode!r}",
    )
    check(
        "prompt_for_input_method() -> paths[0] == folder input",
        Path(paths[0]) == Path(tmp_str),
        str(paths),
    )

# ─── [4d] Exit codes: 0 sukses, 1 partial, 2 config error / no files ─────────

print("\n--- [4d] Exit codes ---")

# Exit code 0: semua berhasil
print("\n  Exit code 0: semua file berhasil diproses")
with tempfile.TemporaryDirectory() as tmp_str:
    tmp = Path(tmp_str)
    _make_60kb_file(tmp, "sukses.txt")
    proc = run_main("--folder", str(tmp))
    check(
        "exit code == 0 (semua sukses)",
        proc.returncode == 0,
        f"exit code={proc.returncode}",
    )

# Exit code 0: file kecil (no_split_needed) dianggap sukses
print("\n  Exit code 0: file kecil (no_split_needed)")
with tempfile.TemporaryDirectory() as tmp_str:
    tmp = Path(tmp_str)
    _make_small_file(tmp, "kecil.txt")
    proc = run_main("--folder", str(tmp))
    check(
        "exit code == 0 (no_split_needed juga sukses)",
        proc.returncode == 0,
        f"exit code={proc.returncode}",
    )

# Exit code 1: partial success — ada success dan ada skip
print("\n  Exit code 1: partial success (ada skip + ada success)")
with tempfile.TemporaryDirectory() as tmp_str:
    tmp = Path(tmp_str)
    _make_60kb_file(tmp, "ok_file.txt")
    _make_skip_file(tmp, "skip_file.txt")
    proc = run_main("--folder", str(tmp))
    check(
        "exit code == 1 (partial success)",
        proc.returncode == 1,
        f"exit code={proc.returncode}",
    )
    output = proc.stdout + proc.stderr
    check(
        "output menyebut 'skip' atau 'SKIP'",
        "skip" in output.lower(),
        repr(output[:200]),
    )

# Exit code 2: config error (--max-size negatif)
print("\n  Exit code 2: config error (--max-size negatif)")
proc = run_main("somefile.txt", "--max-size=-1")
check(
    "exit code == 2 (config error)",
    proc.returncode == 2,
    f"exit code={proc.returncode}",
)

# Exit code 2: folder tidak ada / tidak ada file ditemukan
print("\n  Exit code 2: folder tidak ditemukan")
proc = run_main("--folder", "/nonexistent_path_xyz_abc_123")
check(
    "exit code == 2 (tidak ada file)",
    proc.returncode == 2,
    f"exit code={proc.returncode}",
)

# Exit code 2: semua file gagal (misal: hanya file skip, tidak ada yang sukses)
print("\n  Exit code 2: semua file di-skip (tidak ada yang sukses)")
with tempfile.TemporaryDirectory() as tmp_str:
    tmp = Path(tmp_str)
    _make_skip_file(tmp, "skip1.txt")
    _make_skip_file(tmp, "skip2.txt")
    proc = run_main("--folder", str(tmp))
    check(
        "exit code == 2 (semua skip = critical failure)",
        proc.returncode == 2,
        f"exit code={proc.returncode}",
    )

# ─── [4d] Unit-level: calculate_exit_code() ──────────────────────────────────

print("\n  (unit-level: calculate_exit_code())")

_exit_cases: list[tuple[dict, int, str]] = [
    (
        {"total": 5, "success": 5, "no_split_needed": 0, "skipped": 0, "error": 0},
        0,
        "all success -> 0",
    ),
    (
        {"total": 3, "success": 0, "no_split_needed": 3, "skipped": 0, "error": 0},
        0,
        "all no_split_needed -> 0",
    ),
    (
        {"total": 4, "success": 2, "no_split_needed": 1, "skipped": 1, "error": 0},
        1,
        "partial skip -> 1",
    ),
    (
        {"total": 4, "success": 1, "no_split_needed": 0, "skipped": 0, "error": 3},
        1,
        "partial error -> 1",
    ),
    (
        {"total": 3, "success": 0, "no_split_needed": 0, "skipped": 3, "error": 0},
        2,
        "all skipped -> 2",
    ),
    (
        {"total": 2, "success": 0, "no_split_needed": 0, "skipped": 0, "error": 2},
        2,
        "all error -> 2",
    ),
    (
        {"total": 0, "success": 0, "no_split_needed": 0, "skipped": 0, "error": 0},
        2,
        "no files (total=0) -> 2",
    ),
]

for result_dict, expected_code, desc in _exit_cases:
    got = calculate_exit_code(result_dict)
    check(
        f"calculate_exit_code: {desc}",
        got == expected_code,
        f"got={got}, expected={expected_code}",
    )

# ─── Ringkasan ────────────────────────────────────────────────────────────────

total_checks = len(_results)
passed = sum(1 for _, s in _results if s == PASS)
failed = sum(1 for _, s in _results if s == FAIL)

print()
print("=" * 60)
print(f"HASIL PHASE 4: {passed}/{total_checks} PASS  |  {failed} FAIL")
if failed == 0:
    print("Semua exit criteria Phase 4 LULUS.")
else:
    print("PERINGATAN: Ada exit criteria yang GAGAL:")
    for label, status in _results:
        if status == FAIL:
            print(f"  - {label}")
print("=" * 60)
sys.exit(0 if failed == 0 else 1)
