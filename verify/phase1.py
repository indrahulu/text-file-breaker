"""
Verifikasi EXIT CRITERIA - Phase 1: Foundation
===============================================
Jalankan dari root project:
    python verify/phase1.py

Kriteria (dari IMPLEMENTATION_PLAN.md):
 [1a] load_config() — precedence CLI > ENV > default
 [1b] ConfigError raised untuk input invalid
      (--max-size bukan angka, negatif, nol; --log-level tidak valid; ENV invalid)
 [1c] Logger output sesuai level: quiet hanya error, normal ada info, verbose semua
"""

import io
import logging
import os
import sys
from pathlib import Path
from unittest.mock import patch

# Pastikan root project ada di sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import load_config
from src.exceptions import ConfigError
from src.logger import get_logger, log_error, log_info, log_verbose

# ─── Helper ───────────────────────────────────────────────────────────────────

PASS = "PASS"
FAIL = "FAIL"
_results: list[tuple[str, str]] = []


def check(label: str, condition: bool, detail: str = "") -> None:
    status = PASS if condition else FAIL
    suffix = f" — {detail}" if detail else ""
    print(f"  [{status}] {label}{suffix}")
    _results.append((label, status))


def _clean_env(extra: dict | None = None) -> dict:
    """Kembalikan environ tanpa MAX_FILE_SIZE / LOG_LEVEL, opsional tambah extra."""
    cleaned = {k: v for k, v in os.environ.items()
               if k not in ("MAX_FILE_SIZE", "LOG_LEVEL")}
    if extra:
        cleaned.update(extra)
    return cleaned


def _capture(level: str, actions) -> str:
    """Jalankan actions() dan kembalikan output log sebagai string."""
    get_logger(level)
    root = logging.getLogger("text_file_breaker")
    buf = io.StringIO()
    h = logging.StreamHandler(buf)
    h.setLevel(logging.DEBUG)
    root.addHandler(h)
    try:
        actions()
    finally:
        root.removeHandler(h)
    return buf.getvalue()


# ─── [1a] Precedence: CLI > ENV > default ────────────────────────────────────

print("=" * 60)
print("EXIT CRITERIA PHASE 1: Foundation")
print("=" * 60)
print("\n--- [1a] load_config() precedence: CLI > ENV > default ---")

with patch.dict(os.environ, _clean_env(), clear=True):
    cfg = load_config(argv=[])
check("default max_size == 51200", cfg["max_size"] == 51200, str(cfg["max_size"]))
check("default log_level == 'normal'", cfg["log_level"] == "normal", cfg["log_level"])
check("default input_mode == 'interactive'", cfg["input_mode"] == "interactive", cfg["input_mode"])

with patch.dict(os.environ, _clean_env({"MAX_FILE_SIZE": "102400", "LOG_LEVEL": "verbose"}), clear=True):
    cfg_env = load_config(argv=[])
check("ENV MAX_FILE_SIZE=102400 overrides default", cfg_env["max_size"] == 102400, str(cfg_env["max_size"]))
check("ENV LOG_LEVEL=verbose overrides default", cfg_env["log_level"] == "verbose", cfg_env["log_level"])

with patch.dict(os.environ, _clean_env({"MAX_FILE_SIZE": "102400", "LOG_LEVEL": "verbose"}), clear=True):
    cfg_cli = load_config(argv=["--max-size=25600", "--log-level=quiet"])
check("CLI --max-size=25600 overrides ENV 102400", cfg_cli["max_size"] == 25600, str(cfg_cli["max_size"]))
check("CLI --log-level=quiet overrides ENV verbose", cfg_cli["log_level"] == "quiet", cfg_cli["log_level"])

cfg_files = load_config(argv=["file1.txt", "file2.txt"])
check("positional args -> input_mode='files'", cfg_files["input_mode"] == "files", cfg_files["input_mode"])
check("input_paths berisi 2 file", len(cfg_files["input_paths"]) == 2, str(cfg_files["input_paths"]))

cfg_folder = load_config(argv=["--folder=/tmp/test"])
check("--folder -> input_mode='folder'", cfg_folder["input_mode"] == "folder", cfg_folder["input_mode"])

cfg_inter = load_config(argv=["--interactive"])
check("--interactive -> input_mode='interactive'", cfg_inter["input_mode"] == "interactive", cfg_inter["input_mode"])

# ─── [1b] ConfigError untuk input invalid ────────────────────────────────────

print("\n--- [1b] ConfigError untuk input invalid ---")

_invalid_cli_cases = [
    ("--max-size=abc",        "--max-size=abc raises ConfigError"),
    ("--max-size=-100",       "--max-size=-100 raises ConfigError"),
    ("--max-size=0",          "--max-size=0 raises ConfigError"),
    ("--log-level=debug",     "--log-level=debug raises ConfigError"),
]
for arg, label in _invalid_cli_cases:
    try:
        load_config(argv=[arg])
        check(label, False, "tidak raise exception")
    except ConfigError as e:
        check(label, True, str(e)[:70])
    except SystemExit:
        check(label, False, "argparse SystemExit, bukan ConfigError")

try:
    with patch.dict(os.environ, _clean_env({"MAX_FILE_SIZE": "notanumber"}), clear=True):
        load_config(argv=[])
    check("ENV MAX_FILE_SIZE=notanumber raises ConfigError", False, "tidak raise exception")
except ConfigError as e:
    check("ENV MAX_FILE_SIZE=notanumber raises ConfigError", True, str(e)[:70])

# ─── [1c] Logger output sesuai level ─────────────────────────────────────────

print("\n--- [1c] Logger output sesuai level ---")

out_quiet = _capture("quiet", lambda: (log_error("pesan error"), log_info("pesan info"), log_verbose("pesan verbose")))
check("quiet: error tampil",          "pesan error"   in out_quiet)
check("quiet: info tidak tampil",     "pesan info"    not in out_quiet)
check("quiet: verbose tidak tampil",  "pesan verbose" not in out_quiet)

out_normal = _capture("normal", lambda: (log_error("pesan error"), log_info("pesan info"), log_verbose("pesan verbose")))
check("normal: error tampil",         "pesan error"   in out_normal)
check("normal: info tampil",          "pesan info"    in out_normal)
check("normal: verbose tidak tampil", "pesan verbose" not in out_normal)

out_verbose = _capture("verbose", lambda: (log_error("pesan error"), log_info("pesan info"), log_verbose("pesan verbose")))
check("verbose: error tampil",        "pesan error"   in out_verbose)
check("verbose: info tampil",         "pesan info"    in out_verbose)
check("verbose: verbose tampil",      "pesan verbose" in out_verbose)

# ─── Ringkasan ────────────────────────────────────────────────────────────────

total  = len(_results)
passed = sum(1 for _, s in _results if s == PASS)
failed = sum(1 for _, s in _results if s == FAIL)
print()
print("=" * 60)
print(f"HASIL PHASE 1: {passed}/{total} PASS  |  {failed} FAIL")
if failed == 0:
    print("Semua exit criteria Phase 1 LULUS.")
else:
    print("PERINGATAN: Ada exit criteria yang GAGAL:")
    for label, status in _results:
        if status == FAIL:
            print(f"  - {label}")
print("=" * 60)
sys.exit(0 if failed == 0 else 1)
