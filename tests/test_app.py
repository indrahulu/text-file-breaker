"""
Integration & unit tests untuk modul orkestrasi aplikasi (app.py).

Mencakup:
- determine_input_files(): penentuan file dari mode input
- process_files(): orkestrasi splitting
- calculate_exit_code(): logika exit code
- main() via subprocess: end-to-end exit code verification
"""

import logging
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from src.app import calculate_exit_code, determine_input_files, process_files
from src.logger import get_logger

# ─── Fixtures & helpers ────────────────────────────────────────────────────────

ROOT = Path(__file__).parent.parent
MAIN_PY = str(ROOT / "main.py")
PYTHON = sys.executable
MAX_SIZE = 51200  # 50 KB


@pytest.fixture
def logger() -> logging.Logger:
    """Logger dummy (NullHandler) untuk dipakai dalam pengujian."""
    log = logging.getLogger("test_app")
    log.addHandler(logging.NullHandler())
    return log


def _make_file(directory: Path, name: str, content: str) -> Path:
    """Buat file di direktori yang diberikan."""
    path = directory / name
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


def _make_60kb_file(directory: Path, name: str = "big.txt") -> Path:
    """Buat file ~60KB berisi baris-baris pendek."""
    line = "kata " * 16 + "\n"   # ~81 bytes per baris
    content = line * 750         # ~60 KB
    return _make_file(directory, name, content)


def _make_small_file(directory: Path, name: str = "small.txt") -> Path:
    """Buat file kecil yang tidak perlu dipecah."""
    return _make_file(directory, name, "Baris pendek.\nTidak perlu dipecah.\n")


def _make_skip_file(directory: Path, name: str = "skip.txt") -> Path:
    """Buat file yang akan di-skip karena kata > max_size."""
    big_word = "X" * (MAX_SIZE + 1)
    return _make_file(directory, name, big_word + "\n")


def run_main(*args: str, stdin_text: str = "") -> subprocess.CompletedProcess:
    """Jalankan main.py sebagai subprocess."""
    cmd = [PYTHON, MAIN_PY, *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(ROOT),
        input=stdin_text,
    )


# ─── determine_input_files() ─────────────────────────────────────────────────


class TestDetermineInputFiles:
    """Unit tests untuk penentuan daftar file input."""

    def test_files_mode_valid_paths(self, logger, tmp_path):
        """Mode 'files' dengan path file yang valid."""
        f1 = _make_small_file(tmp_path, "a.txt")
        f2 = _make_small_file(tmp_path, "b.txt")
        result = determine_input_files("files", [str(f1), str(f2)], logger)
        assert len(result) == 2
        names = [p.name for p in result]
        assert "a.txt" in names
        assert "b.txt" in names

    def test_files_mode_nonexistent_path(self, logger, tmp_path):
        """Mode 'files' dengan path tidak ada → list kosong."""
        result = determine_input_files(
            "files", [str(tmp_path / "tidak_ada.txt")], logger
        )
        assert result == []

    def test_files_mode_non_txt_skipped(self, logger, tmp_path):
        """File non-.txt di-skip."""
        csv = tmp_path / "data.csv"
        csv.write_text("a,b,c\n", encoding="utf-8")
        result = determine_input_files("files", [str(csv)], logger)
        assert result == []

    def test_folder_mode_finds_txt_files(self, logger, tmp_path):
        """Mode 'folder' menemukan semua .txt di folder."""
        _make_small_file(tmp_path, "a.txt")
        _make_small_file(tmp_path, "b.txt")
        result = determine_input_files("folder", [str(tmp_path)], logger)
        assert len(result) == 2

    def test_folder_mode_nonexistent_folder(self, logger, tmp_path):
        """Mode 'folder' dengan folder tidak ada → list kosong."""
        result = determine_input_files(
            "folder", [str(tmp_path / "tidak_ada")], logger
        )
        assert result == []

    def test_folder_mode_recursive(self, logger, tmp_path):
        """Mode 'folder' rekursif menemukan file di subfolder."""
        _make_small_file(tmp_path, "root.txt")
        sub = tmp_path / "sub"
        sub.mkdir()
        _make_small_file(sub, "nested.txt")

        result = determine_input_files("folder", [str(tmp_path)], logger, recursive=True)
        names = [p.name for p in result]
        assert "root.txt" in names
        assert "nested.txt" in names

    def test_folder_mode_non_recursive(self, logger, tmp_path):
        """Mode 'folder' non-rekursif tidak mengambil file dari subfolder."""
        _make_small_file(tmp_path, "root.txt")
        sub = tmp_path / "sub"
        sub.mkdir()
        _make_small_file(sub, "nested.txt")

        result = determine_input_files("folder", [str(tmp_path)], logger, recursive=False)
        names = [p.name for p in result]
        assert "root.txt" in names
        assert "nested.txt" not in names

    def test_returns_sorted_paths(self, logger, tmp_path):
        """Hasil harus diurutkan secara alfabetis."""
        for name in ["z.txt", "a.txt", "m.txt"]:
            _make_small_file(tmp_path, name)
        result = determine_input_files("files", [
            str(tmp_path / "z.txt"),
            str(tmp_path / "a.txt"),
            str(tmp_path / "m.txt"),
        ], logger)
        names = [p.name for p in result]
        assert names == sorted(names, key=str.lower)

    def test_no_duplicates(self, logger, tmp_path):
        """File yang sama tidak boleh muncul dua kali."""
        f = _make_small_file(tmp_path, "file.txt")
        result = determine_input_files("files", [str(f), str(f)], logger)
        assert len(result) == 1

    def test_unknown_input_mode_returns_empty(self, logger, tmp_path):
        """Mode input tidak dikenal → kembalikan list kosong."""
        result = determine_input_files("unknown_mode", [], logger)
        assert result == []


# ─── process_files() ─────────────────────────────────────────────────────────


class TestProcessFiles:
    """Integration tests untuk orkestrasi splitting semua file."""

    def test_all_success(self, logger, tmp_path):
        """Semua file berhasil dipecah: counter success benar."""
        f1 = _make_60kb_file(tmp_path, "big1.txt")
        f2 = _make_60kb_file(tmp_path, "big2.txt")

        result = process_files([f1, f2], MAX_SIZE, logger)

        assert result["total"] == 2
        assert result["success"] + result["no_split_needed"] == 2
        assert result["error"] == 0
        assert result["skipped"] == 0

    def test_no_split_needed(self, logger, tmp_path):
        """File kecil: no_split_needed dihitung benar."""
        f = _make_small_file(tmp_path)
        result = process_files([f], MAX_SIZE, logger)

        assert result["total"] == 1
        assert result["no_split_needed"] == 1
        assert result["success"] == 0
        assert result["error"] == 0

    def test_skipped_file(self, logger, tmp_path):
        """File dengan kata > max_size: skipped dihitung benar."""
        f = _make_skip_file(tmp_path)
        result = process_files([f], MAX_SIZE, logger)

        assert result["total"] == 1
        assert result["skipped"] == 1
        assert result["success"] == 0

    def test_partial_success(self, logger, tmp_path):
        """Campuran sukses dan skip: counter masing-masing benar."""
        f_big = _make_60kb_file(tmp_path, "big.txt")
        f_skip = _make_skip_file(tmp_path, "skip.txt")

        result = process_files([f_big, f_skip], MAX_SIZE, logger)

        assert result["total"] == 2
        assert result["success"] == 1
        assert result["skipped"] == 1

    def test_error_file(self, logger, tmp_path):
        """File yang tidak ada → error dihitung benar."""
        nonexistent = tmp_path / "tidak_ada.txt"
        result = process_files([nonexistent], MAX_SIZE, logger)

        assert result["total"] == 1
        assert result["error"] == 1

    def test_details_list_length_matches_total(self, logger, tmp_path):
        """Panjang details list harus sama dengan total file."""
        files = [_make_small_file(tmp_path, f"f{i}.txt") for i in range(5)]
        result = process_files(files, MAX_SIZE, logger)
        assert len(result["details"]) == result["total"]

    def test_details_contain_file_path(self, logger, tmp_path):
        """Setiap detail harus mengandung key 'file'."""
        f = _make_small_file(tmp_path)
        result = process_files([f], MAX_SIZE, logger)
        assert all("file" in d for d in result["details"])

    def test_empty_file_list(self, logger):
        """List file kosong → total=0."""
        result = process_files([], MAX_SIZE, logger)
        assert result["total"] == 0

    def test_original_files_untouched(self, logger, tmp_path):
        """File asli tidak boleh berubah setelah splitting."""
        f = _make_60kb_file(tmp_path)
        original_size = f.stat().st_size
        process_files([f], MAX_SIZE, logger)
        assert f.exists()
        assert f.stat().st_size == original_size


# ─── calculate_exit_code() ───────────────────────────────────────────────────


class TestCalculateExitCode:
    """Unit tests untuk logika exit code."""

    def test_all_success_returns_0(self):
        """Semua file sukses → exit code 0."""
        result = {
            "total": 3, "success": 2, "no_split_needed": 1,
            "skipped": 0, "error": 0, "details": []
        }
        assert calculate_exit_code(result) == 0

    def test_all_no_split_needed_returns_0(self):
        """Semua file no_split_needed → exit code 0."""
        result = {
            "total": 3, "success": 0, "no_split_needed": 3,
            "skipped": 0, "error": 0, "details": []
        }
        assert calculate_exit_code(result) == 0

    def test_partial_skip_returns_1(self):
        """Ada sukses dan skip → exit code 1."""
        result = {
            "total": 3, "success": 2, "no_split_needed": 0,
            "skipped": 1, "error": 0, "details": []
        }
        assert calculate_exit_code(result) == 1

    def test_partial_error_returns_1(self):
        """Ada sukses dan error → exit code 1."""
        result = {
            "total": 3, "success": 2, "no_split_needed": 0,
            "skipped": 0, "error": 1, "details": []
        }
        assert calculate_exit_code(result) == 1

    def test_all_skipped_returns_2(self):
        """Semua file di-skip → exit code 2."""
        result = {
            "total": 2, "success": 0, "no_split_needed": 0,
            "skipped": 2, "error": 0, "details": []
        }
        assert calculate_exit_code(result) == 2

    def test_all_error_returns_2(self):
        """Semua file error → exit code 2."""
        result = {
            "total": 2, "success": 0, "no_split_needed": 0,
            "skipped": 0, "error": 2, "details": []
        }
        assert calculate_exit_code(result) == 2

    def test_empty_total_returns_2(self):
        """Total=0 → exit code 2 (tidak ada file yang diproses)."""
        result = {
            "total": 0, "success": 0, "no_split_needed": 0,
            "skipped": 0, "error": 0, "details": []
        }
        assert calculate_exit_code(result) == 2


# ─── main() exit codes via subprocess ────────────────────────────────────────


class TestMainExitCodes:
    """Integration tests untuk exit code dari main() via subprocess."""

    def test_exit_code_0_all_success(self, tmp_path):
        """Semua file berhasil → exit code 0."""
        f = _make_60kb_file(tmp_path)
        proc = run_main(str(f), f"--max-size={MAX_SIZE}")
        assert proc.returncode == 0

    def test_exit_code_0_no_split_needed(self, tmp_path):
        """File kecil (tidak perlu dipecah) → exit code 0."""
        f = _make_small_file(tmp_path)
        proc = run_main(str(f))
        assert proc.returncode == 0

    def test_exit_code_1_partial_success(self, tmp_path):
        """Ada file sukses dan ada yang skip → exit code 1."""
        f_big = _make_60kb_file(tmp_path, "big.txt")
        f_skip = _make_skip_file(tmp_path, "skip.txt")
        proc = run_main(str(f_big), str(f_skip), f"--max-size={MAX_SIZE}")
        assert proc.returncode == 1

    def test_exit_code_2_config_error(self):
        """Config error (--max-size tidak valid) → exit code 2."""
        proc = run_main("--max-size=abc")
        assert proc.returncode == 2

    def test_exit_code_2_no_files_found(self, tmp_path):
        """Folder kosong → tidak ada file → exit code 2."""
        empty_dir = tmp_path / "kosong"
        empty_dir.mkdir()
        proc = run_main("--folder", str(empty_dir))
        assert proc.returncode == 2

    def test_exit_code_2_nonexistent_folder(self, tmp_path):
        """Folder tidak ada → exit code 2."""
        proc = run_main("--folder", str(tmp_path / "tidak_ada"))
        assert proc.returncode == 2

    def test_no_traceback_on_success(self, tmp_path):
        """Tidak ada Python traceback dalam output normal."""
        f = _make_small_file(tmp_path)
        proc = run_main(str(f))
        combined = proc.stdout + proc.stderr
        assert "Traceback (most recent call last)" not in combined

    def test_no_traceback_on_skip(self, tmp_path):
        """Tidak ada Python traceback saat file di-skip."""
        f = _make_skip_file(tmp_path)
        proc = run_main(str(f), f"--max-size={MAX_SIZE}")
        combined = proc.stdout + proc.stderr
        assert "Traceback (most recent call last)" not in combined

    def test_summary_in_output(self, tmp_path):
        """Output harus selalu mengandung ringkasan (summary)."""
        f = _make_small_file(tmp_path)
        proc = run_main(str(f))
        combined = proc.stdout + proc.stderr
        assert "summary" in combined.lower() or "ringkasan" in combined.lower()

    def test_verbose_mode_produces_more_output(self, tmp_path):
        """Mode verbose menghasilkan lebih banyak output daripada quiet."""
        f = _make_60kb_file(tmp_path)
        proc_quiet = run_main(str(f), "--log-level=quiet")
        proc_verbose = run_main(str(f), "--log-level=verbose")
        len_quiet = len(proc_quiet.stdout + proc_quiet.stderr)
        len_verbose = len(proc_verbose.stdout + proc_verbose.stderr)
        assert len_verbose > len_quiet

    def test_folder_mode_processes_all_txt(self, tmp_path):
        """Mode --folder memproses semua .txt dalam folder."""
        _make_small_file(tmp_path, "a.txt")
        _make_small_file(tmp_path, "b.txt")
        _make_small_file(tmp_path, "c.txt")
        proc = run_main("--folder", str(tmp_path), "--log-level=normal")
        combined = proc.stdout + proc.stderr
        for fname in ("a.txt", "b.txt", "c.txt"):
            assert fname in combined
