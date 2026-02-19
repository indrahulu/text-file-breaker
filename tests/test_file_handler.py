"""
Unit tests untuk modul file operations.

Mencakup:
- reader.py: read_text_file(), get_file_size_bytes()
- writer.py: write_text_file(), write_file_atomic()
- lister.py: list_txt_files(), validate_file_path()
"""

import os
import tempfile
from pathlib import Path

import pytest

from src.file_ops.reader import get_file_size_bytes, read_text_file
from src.file_ops.writer import write_file_atomic, write_text_file
from src.file_ops.lister import list_txt_files, validate_file_path
from src.exceptions import FileOperationError

# ─── read_text_file() ─────────────────────────────────────────────────────────


class TestReadTextFile:
    """Unit tests untuk pembacaan file teks."""

    def test_read_basic_utf8(self, tmp_path):
        """Baca file UTF-8 biasa."""
        f = tmp_path / "basic.txt"
        f.write_text("Halo dunia!\n", encoding="utf-8")
        content = read_text_file(f)
        assert content == "Halo dunia!\n"

    def test_read_utf8_with_bom(self, tmp_path):
        """File dengan BOM (utf-8-sig) harus di-strip BOM-nya."""
        f = tmp_path / "bom.txt"
        # Tulis dengan BOM
        f.write_bytes(b"\xef\xbb\xbfHalo BOM!\n")
        content = read_text_file(f)
        # BOM tidak boleh ada di hasil
        assert content == "Halo BOM!\n"
        assert not content.startswith("\ufeff")

    def test_read_multiline(self, tmp_path):
        """Baca file multiline."""
        lines = "baris 1\nbaris 2\nbaris 3\n"
        f = tmp_path / "multi.txt"
        f.write_text(lines, encoding="utf-8")
        content = read_text_file(f)
        assert content == lines

    def test_read_unicode_characters(self, tmp_path):
        """Baca file dengan karakter Unicode (emoji, CJK, dll.)."""
        content = "こんにちは 🎉 Привет\n"
        f = tmp_path / "unicode.txt"
        f.write_text(content, encoding="utf-8")
        assert read_text_file(f) == content

    def test_read_empty_file(self, tmp_path):
        """Baca file kosong harus return string kosong."""
        f = tmp_path / "empty.txt"
        f.write_text("", encoding="utf-8")
        assert read_text_file(f) == ""

    def test_file_not_found_raises(self, tmp_path):
        """File yang tidak ada harus raise FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            read_text_file(tmp_path / "tidak_ada.txt")

    def test_accepts_string_path(self, tmp_path):
        """Menerima string path (bukan hanya Path object)."""
        f = tmp_path / "string_path.txt"
        f.write_text("test\n", encoding="utf-8")
        content = read_text_file(str(f))
        assert content == "test\n"

    def test_read_preserves_line_endings(self, tmp_path):
        """Konten yang dibaca harus mempertahankan struktur baris."""
        content = "baris pertama\nbaris kedua\nbaris ketiga"
        f = tmp_path / "endings.txt"
        f.write_text(content, encoding="utf-8")
        result = read_text_file(f)
        # Python universal newline mungkin normalize, tapi konten harus sama
        assert result.split("\n") == content.split("\n")


# ─── get_file_size_bytes() ────────────────────────────────────────────────────


class TestGetFileSizeBytes:
    """Unit tests untuk kalkulasi ukuran file."""

    def test_ascii_file_size(self, tmp_path):
        """Ukuran file ASCII (1 byte per karakter)."""
        content = "A" * 100
        f = tmp_path / "ascii.txt"
        f.write_text(content, encoding="utf-8", newline="\n")
        size = get_file_size_bytes(f)
        assert size == 100

    def test_empty_file_size(self, tmp_path):
        """File kosong berukuran 0 bytes."""
        f = tmp_path / "empty.txt"
        f.write_text("", encoding="utf-8")
        assert get_file_size_bytes(f) == 0

    def test_unicode_multibyte_size(self, tmp_path):
        """Karakter Unicode multi-byte dihitung secara akurat."""
        # 'こ' = 3 bytes dalam UTF-8
        content = "こんにちは"  # 5 karakter = 15 bytes
        f = tmp_path / "unicode.txt"
        f.write_bytes(content.encode("utf-8"))
        size = get_file_size_bytes(f)
        assert size == 15

    def test_file_not_found_raises(self, tmp_path):
        """File yang tidak ada harus raise FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            get_file_size_bytes(tmp_path / "tidak_ada.txt")

    def test_size_matches_stat(self, tmp_path):
        """Ukuran harus sesuai dengan stat().st_size."""
        content = "test content untuk ukuran\n"
        f = tmp_path / "stat_test.txt"
        f.write_text(content, encoding="utf-8", newline="\n")
        assert get_file_size_bytes(f) == f.stat().st_size


# ─── write_text_file() & write_file_atomic() ──────────────────────────────────


class TestWriteTextFile:
    """Unit tests untuk penulisan file teks."""

    def test_write_basic_content(self, tmp_path):
        """Tulis konten dasar ke file baru."""
        f = tmp_path / "output.txt"
        write_text_file(f, "Halo dunia!\n")
        assert f.read_text(encoding="utf-8") == "Halo dunia!\n"

    def test_write_unicode_content(self, tmp_path):
        """Tulis konten dengan karakter Unicode."""
        content = "こんにちは 🎉 Привет\n"
        f = tmp_path / "unicode.txt"
        write_text_file(f, content)
        assert f.read_text(encoding="utf-8") == content

    def test_write_creates_directory(self, tmp_path):
        """Direktori tujuan dibuat jika belum ada."""
        f = tmp_path / "subdir" / "nested" / "file.txt"
        write_text_file(f, "content\n")
        assert f.exists()
        assert f.read_text(encoding="utf-8") == "content\n"

    def test_write_overwrite_existing(self, tmp_path):
        """File yang sudah ada akan ditimpa."""
        f = tmp_path / "overwrite.txt"
        f.write_text("original\n", encoding="utf-8")
        write_text_file(f, "baru\n")
        assert f.read_text(encoding="utf-8") == "baru\n"

    def test_write_atomic_no_corruption(self, tmp_path):
        """Atomic write harus menghasilkan file yang tidak corrupt."""
        content = "konten penting\n" * 100
        f = tmp_path / "atomic.txt"
        write_file_atomic(f, content)
        assert f.exists()
        assert f.read_text(encoding="utf-8") == content

    def test_write_atomic_no_temp_files_left(self, tmp_path):
        """Setelah atomic write berhasil, tidak boleh ada file .tmp sisa."""
        f = tmp_path / "clean.txt"
        write_file_atomic(f, "content\n")
        tmp_files = list(tmp_path.glob("*.tmp"))
        assert len(tmp_files) == 0

    def test_write_non_atomic(self, tmp_path):
        """Penulisan non-atomic juga harus bekerja dengan benar."""
        f = tmp_path / "non_atomic.txt"
        write_text_file(f, "data\n", atomic=False)
        assert f.read_text(encoding="utf-8") == "data\n"

    def test_roundtrip_read_write(self, tmp_path):
        """Baca lalu tulis ulang harus menghasilkan file yang sama."""
        original = "Baris 1\nBaris 2\nBaris 3 dengan unicode: こんにちは\n"
        f_in = tmp_path / "input.txt"
        f_in.write_text(original, encoding="utf-8")

        # Baca
        from src.file_ops.reader import read_text_file
        content = read_text_file(f_in)

        # Tulis ke file baru
        f_out = tmp_path / "output.txt"
        write_text_file(f_out, content)

        # Bandingkan
        assert f_out.read_text(encoding="utf-8") == original

    def test_accepts_string_path(self, tmp_path):
        """Menerima string path selain Path object."""
        f = tmp_path / "string.txt"
        write_text_file(str(f), "test\n")
        assert f.exists()


# ─── list_txt_files() ─────────────────────────────────────────────────────────


class TestListTxtFiles:
    """Unit tests untuk listing file .txt."""

    def _setup_folder(self, root: Path) -> dict:
        """Buat struktur folder uji coba dan kembalikan info path."""
        # File di root
        (root / "a.txt").write_text("a\n", encoding="utf-8")
        (root / "b.txt").write_text("b\n", encoding="utf-8")
        (root / "c.csv").write_text("c\n", encoding="utf-8")   # bukan .txt

        # Subfolder
        sub = root / "sub"
        sub.mkdir()
        (sub / "d.txt").write_text("d\n", encoding="utf-8")
        (sub / "e.txt").write_text("e\n", encoding="utf-8")

        return {"root": root, "sub": sub}

    def test_single_file_input(self, tmp_path):
        """Input file tunggal yang valid."""
        f = tmp_path / "file.txt"
        f.write_text("hello\n", encoding="utf-8")
        result = list_txt_files([f])
        assert len(result) == 1
        assert result[0] == f.resolve()

    def test_multiple_file_inputs(self, tmp_path):
        """Input beberapa file sekaligus."""
        files = []
        for i in range(3):
            f = tmp_path / f"file{i}.txt"
            f.write_text(f"content {i}\n", encoding="utf-8")
            files.append(f)
        result = list_txt_files(files)
        assert len(result) == 3

    def test_folder_scan_non_recursive(self, tmp_path):
        """Scan folder non-rekursif hanya mengambil file di root folder."""
        info = self._setup_folder(tmp_path)
        result = list_txt_files([tmp_path], recursive=False)
        names = [p.name for p in result]
        assert "a.txt" in names
        assert "b.txt" in names
        assert "d.txt" not in names   # dalam subfolder, tidak diambil
        assert "e.txt" not in names

    def test_folder_scan_recursive(self, tmp_path):
        """Scan folder rekursif mengambil semua .txt termasuk subfolder."""
        info = self._setup_folder(tmp_path)
        result = list_txt_files([tmp_path], recursive=True)
        names = [p.name for p in result]
        assert "a.txt" in names
        assert "b.txt" in names
        assert "d.txt" in names
        assert "e.txt" in names

    def test_skip_non_txt_files(self, tmp_path):
        """File non-.txt (misal .csv) tidak dimasukkan ke hasil."""
        info = self._setup_folder(tmp_path)
        result = list_txt_files([tmp_path], recursive=True)
        names = [p.name for p in result]
        assert "c.csv" not in names

    def test_non_existent_path_skipped(self, tmp_path):
        """Path yang tidak ada di-skip tanpa raise exception."""
        nonexistent = tmp_path / "tidak_ada"
        result = list_txt_files([nonexistent])
        assert result == []

    def test_result_sorted_alphabetically(self, tmp_path):
        """Hasil harus di-sort secara alfabetis."""
        for name in ["z.txt", "a.txt", "m.txt"]:
            (tmp_path / name).write_text("x\n", encoding="utf-8")
        result = list_txt_files([tmp_path])
        names = [p.name for p in result]
        assert names == sorted(names, key=str.lower)

    def test_no_duplicates(self, tmp_path):
        """Tidak ada duplikat meskipun path yang sama diberikan beberapa kali."""
        f = tmp_path / "file.txt"
        f.write_text("hello\n", encoding="utf-8")
        result = list_txt_files([f, f, f])
        assert len(result) == 1

    def test_empty_folder(self, tmp_path):
        """Folder kosong menghasilkan list kosong."""
        result = list_txt_files([tmp_path])
        assert result == []

    def test_returns_absolute_paths(self, tmp_path):
        """Semua path dalam hasil harus absolut."""
        f = tmp_path / "rel.txt"
        f.write_text("test\n", encoding="utf-8")
        result = list_txt_files([f])
        assert all(p.is_absolute() for p in result)

    def test_mixed_file_and_folder_input(self, tmp_path):
        """Gabungan input file dan folder."""
        info = self._setup_folder(tmp_path)
        sub_file = info["sub"] / "d.txt"
        # Input: folder root + file dari subfolder
        result = list_txt_files([tmp_path, sub_file], recursive=False)
        names = [p.name for p in result]
        # File dari root & subfolder harus ada (non-recursive hanya root folder,
        # tapi sub_file diberikan langsung sebagai file input)
        assert "a.txt" in names
        assert "d.txt" in names


# ─── validate_file_path() ─────────────────────────────────────────────────────


class TestValidateFilePath:
    """Unit tests untuk validasi path file."""

    def test_valid_readable_file(self, tmp_path):
        """File yang ada dan dapat dibaca → True."""
        f = tmp_path / "valid.txt"
        f.write_text("content\n", encoding="utf-8")
        assert validate_file_path(f) is True

    def test_nonexistent_file(self, tmp_path):
        """File yang tidak ada → False."""
        assert validate_file_path(tmp_path / "tidak_ada.txt") is False

    def test_directory_path(self, tmp_path):
        """Path ke direktori bukan file → False."""
        assert validate_file_path(tmp_path) is False

    def test_accepts_string_path(self, tmp_path):
        """Menerima string path."""
        f = tmp_path / "str.txt"
        f.write_text("x\n", encoding="utf-8")
        assert validate_file_path(str(f)) is True
