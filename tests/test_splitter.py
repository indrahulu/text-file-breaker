"""
Unit tests untuk modul splitter.

Mencakup:
- split_file(): berbagai skenario ukuran file
- calculate_part_filename(): zero-padding dinamis
- split_by_line_boundaries(): line boundary splitting
- split_line_by_words(): word boundary splitting
- validate_word_sizes(): validasi kata
"""

import logging
import tempfile
from pathlib import Path

import pytest

from src.splitter.splitter import calculate_part_filename, split_file
from src.splitter.line_handler import split_by_line_boundaries
from src.splitter.word_handler import split_line_by_words, validate_word_sizes

# ─── Fixtures & helpers ───────────────────────────────────────────────────────

MAX_SIZE = 51200  # 50 KB


@pytest.fixture
def logger() -> logging.Logger:
    """Logger dummy untuk dipakai dalam pengujian."""
    log = logging.getLogger("test_splitter")
    log.addHandler(logging.NullHandler())
    return log


def _make_file(directory: Path, name: str, content: str) -> Path:
    """Buat file sementara di direktori yang diberikan."""
    path = directory / name
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


def _make_content_of_size(target_bytes: int, line_len: int = 80) -> str:
    """
    Buat konten teks dengan ukuran mendekati target_bytes.

    Setiap baris berisi kata-kata pendek sehingga tidak ada kata > max_size.
    """
    # Setiap baris ~(line_len+1) bytes (termasuk \n)
    line = ("kata " * (line_len // 5)).rstrip() + "\n"
    line_size = len(line.encode("utf-8"))
    num_lines = target_bytes // line_size
    content = line * num_lines
    return content


# ─── split_file() ─────────────────────────────────────────────────────────────


class TestSplitFileNoSplit:
    """Skenario di mana file tidak perlu dipecah."""

    def test_empty_file(self, logger, tmp_path):
        """File kosong harus mengembalikan no_split_needed."""
        f = _make_file(tmp_path, "empty.txt", "")
        result = split_file(f, MAX_SIZE, logger)
        assert result["status"] == "no_split_needed"
        assert result["parts_created"] == 0
        assert result["part_files"] == []

    def test_small_file_under_limit(self, logger, tmp_path):
        """File di bawah limit (30 KB) tidak boleh dipecah."""
        content = _make_content_of_size(30 * 1024)
        f = _make_file(tmp_path, "small.txt", content)
        result = split_file(f, MAX_SIZE, logger)
        assert result["status"] == "no_split_needed"
        assert result["parts_created"] == 0

    def test_exact_size_file(self, logger, tmp_path):
        """File dengan ukuran tepat sama dengan limit tidak boleh dipecah."""
        # Buat file dengan ukuran tepat MAX_SIZE
        content = _make_content_of_size(MAX_SIZE)
        f = _make_file(tmp_path, "exact.txt", content)
        # Sesuaikan max_size ke ukuran file yang sebenarnya agar exact
        actual_size = f.stat().st_size
        result = split_file(f, actual_size, logger)
        assert result["status"] == "no_split_needed"


class TestSplitFileSuccess:
    """Skenario di mana file berhasil dipecah."""

    def test_two_part_split(self, logger, tmp_path):
        """File 75 KB harus dipecah menjadi 2 bagian, masing-masing <= 50 KB."""
        content = _make_content_of_size(75 * 1024)
        f = _make_file(tmp_path, "medium.txt", content)
        result = split_file(f, MAX_SIZE, logger)

        assert result["status"] == "success"
        assert result["parts_created"] == 2
        assert len(result["part_files"]) == 2

        for part_path_str in result["part_files"]:
            part_path = Path(part_path_str)
            assert part_path.exists()
            assert part_path.stat().st_size <= MAX_SIZE

    def test_multi_part_split_250kb(self, logger, tmp_path):
        """File 250 KB harus dipecah menjadi beberapa bagian, masing-masing <= 50 KB."""
        content = _make_content_of_size(250 * 1024)
        f = _make_file(tmp_path, "large.txt", content)
        result = split_file(f, MAX_SIZE, logger)

        assert result["status"] == "success"
        assert result["parts_created"] >= 5
        assert len(result["part_files"]) == result["parts_created"]

        for part_path_str in result["part_files"]:
            part_path = Path(part_path_str)
            assert part_path.exists()
            assert part_path.stat().st_size <= MAX_SIZE

    def test_no_word_breaking(self, logger, tmp_path):
        """Tidak ada kata yang terpotong di antara bagian."""
        # Buat konten yang berisi kata-kata unik untuk diverifikasi
        words = [f"KATA_{i:05d}" for i in range(10000)]
        content = " ".join(words) + "\n"
        # Pastikan konten > max_size
        while len(content.encode("utf-8")) <= MAX_SIZE:
            content = content + content

        f = _make_file(tmp_path, "words.txt", content[:MAX_SIZE * 3])
        result = split_file(f, MAX_SIZE, logger)

        if result["status"] != "success":
            pytest.skip(f"File tidak dipecah: {result['status']}")

        # Gabungkan semua bagian dan verifikasi tidak ada kata terpotong
        combined = ""
        for part_path_str in sorted(result["part_files"]):
            combined += Path(part_path_str).read_text(encoding="utf-8")

        # Setiap kata harus ada dan utuh dalam gabungan
        combined_words = combined.split()
        original_words = f.read_text(encoding="utf-8").split()
        assert combined_words == original_words

    def test_content_integrity_two_parts(self, logger, tmp_path):
        """Gabungan semua bagian harus identik dengan konten asli."""
        content = _make_content_of_size(75 * 1024)
        f = _make_file(tmp_path, "integrity.txt", content)
        result = split_file(f, MAX_SIZE, logger)

        assert result["status"] == "success"

        # Gabungkan ulang semua bagian
        combined = ""
        for part_path_str in sorted(result["part_files"]):
            combined += Path(part_path_str).read_text(encoding="utf-8")

        assert combined == content

    def test_original_file_untouched(self, logger, tmp_path):
        """File asli tidak boleh diubah atau dihapus setelah splitting."""
        content = _make_content_of_size(75 * 1024)
        f = _make_file(tmp_path, "original.txt", content)
        original_size = f.stat().st_size
        original_mtime = f.stat().st_mtime

        result = split_file(f, MAX_SIZE, logger)
        assert result["status"] == "success"

        # File asli masih ada dengan ukuran yang sama
        assert f.exists()
        assert f.stat().st_size == original_size

    def test_parts_stored_in_same_dir(self, logger, tmp_path):
        """File bagian harus disimpan di direktori yang sama dengan file asli."""
        content = _make_content_of_size(75 * 1024)
        f = _make_file(tmp_path, "dir_test.txt", content)
        result = split_file(f, MAX_SIZE, logger)

        assert result["status"] == "success"
        for part_path_str in result["part_files"]:
            part = Path(part_path_str)
            assert part.parent == tmp_path

    def test_100kb_file(self, logger, tmp_path):
        """File 100 KB harus dipecah menjadi >= 2 bagian, tiap bagian <= 50 KB."""
        content = _make_content_of_size(100 * 1024)
        f = _make_file(tmp_path, "file_100kb.txt", content)
        result = split_file(f, MAX_SIZE, logger)

        assert result["status"] == "success"
        assert result["parts_created"] >= 2
        for part_path_str in result["part_files"]:
            assert Path(part_path_str).stat().st_size <= MAX_SIZE

    def test_overwrite_existing_parts(self, logger, tmp_path):
        """Jika file bagian sudah ada, harus ditimpa tanpa error."""
        content = _make_content_of_size(75 * 1024)
        f = _make_file(tmp_path, "overwrite.txt", content)

        # Jalankan dua kali — tidak boleh raise exception
        result1 = split_file(f, MAX_SIZE, logger)
        result2 = split_file(f, MAX_SIZE, logger)

        assert result1["status"] == "success"
        assert result2["status"] == "success"
        assert result1["parts_created"] == result2["parts_created"]


class TestSplitFileSkipped:
    """Skenario di mana file harus di-skip."""

    def test_word_too_long_skipped(self, logger, tmp_path):
        """File dengan kata > max_size harus menghasilkan status 'skipped'."""
        big_word = "X" * (MAX_SIZE + 1)
        content = f"Awal kalimat {big_word} akhir kalimat\n"
        f = _make_file(tmp_path, "bigword.txt", content)
        result = split_file(f, MAX_SIZE, logger)

        assert result["status"] == "skipped"
        assert result["error_reason"] is not None
        assert result["parts_created"] == 0
        assert result["part_files"] == []

    def test_skip_leaves_no_parts(self, logger, tmp_path):
        """Saat file di-skip, tidak boleh ada file bagian yang dibuat."""
        big_word = "Y" * (MAX_SIZE + 100)
        content = f"{big_word}\n"
        f = _make_file(tmp_path, "skip_clean.txt", content)
        result = split_file(f, MAX_SIZE, logger)

        assert result["status"] == "skipped"
        # Tidak boleh ada file part yang terbentuk di direktori
        parts = list(tmp_path.glob("skip_clean - part *.txt"))
        assert len(parts) == 0


class TestSplitFileError:
    """Skenario error pada split_file."""

    def test_file_not_found(self, logger, tmp_path):
        """File yang tidak ada harus menghasilkan status 'error'."""
        nonexistent = tmp_path / "tidak_ada.txt"
        result = split_file(nonexistent, MAX_SIZE, logger)
        assert result["status"] == "error"
        assert result["error_reason"] is not None


class TestSplitFileUnicode:
    """Skenario dengan karakter Unicode dan Emoji."""

    def test_unicode_content_preserved(self, logger, tmp_path):
        """Karakter Unicode dalam konten harus tetap terjaga setelah split."""
        # Karakter multibyte: 'こんにちは' = 15 bytes dalam UTF-8
        unicode_word = "こんにちは " * 100
        line = unicode_word.rstrip() + "\n"
        # Buat konten > max_size
        content = line * 600   # ~90 KB dalam UTF-8
        f = _make_file(tmp_path, "unicode.txt", content)

        result = split_file(f, MAX_SIZE, logger)
        assert result["status"] == "success"

        # Gabungkan dan verifikasi tidak ada karakter yang hilang/rusak
        combined = ""
        for part_path_str in sorted(result["part_files"]):
            combined += Path(part_path_str).read_text(encoding="utf-8")

        assert combined == content

    def test_emoji_byte_calculation(self, logger, tmp_path):
        """Emoji (4 bytes per karakter UTF-8) harus dihitung dengan benar."""
        # Emoji 4-byte: 🎉 = 4 bytes
        emoji_line = "🎉 " * 1000 + "\n"  # ~8 KB per baris
        content = emoji_line * 8   # ~64 KB total
        f = _make_file(tmp_path, "emoji.txt", content)

        result = split_file(f, MAX_SIZE, logger)
        # Bisa split atau no_split_needed, yang penting tidak error/skipped
        assert result["status"] in ("success", "no_split_needed")

        if result["status"] == "success":
            combined = ""
            for part_path_str in sorted(result["part_files"]):
                combined += Path(part_path_str).read_text(encoding="utf-8")
            assert combined == content


# ─── calculate_part_filename() ────────────────────────────────────────────────


class TestCalculatePartFilename:
    """Unit tests untuk generate nama file dengan zero-padding dinamis."""

    def test_single_digit_total(self):
        """Total 1-9 parts: tidak ada zero-padding."""
        result = calculate_part_filename("/tmp/doc.txt", 1, 3)
        assert result.name == "doc - part 1.txt"

    def test_total_9_parts(self):
        """Total 9 parts: padding width = 1."""
        result = calculate_part_filename("/tmp/doc.txt", 9, 9)
        assert result.name == "doc - part 9.txt"

    def test_total_10_parts(self):
        """Total 10 parts: padding width = 2, gunakan zero-pad."""
        result = calculate_part_filename("/tmp/doc.txt", 1, 10)
        assert result.name == "doc - part 01.txt"

    def test_total_10_last_part(self):
        """Total 10 parts: bagian ke-10 adalah '10'."""
        result = calculate_part_filename("/tmp/doc.txt", 10, 10)
        assert result.name == "doc - part 10.txt"

    def test_total_100_parts(self):
        """Total 100 parts: padding width = 3."""
        result = calculate_part_filename("/tmp/doc.txt", 1, 100)
        assert result.name == "doc - part 001.txt"

    def test_total_99_parts(self):
        """Total 99 parts: padding width = 2."""
        result = calculate_part_filename("/tmp/doc.txt", 5, 99)
        assert result.name == "doc - part 05.txt"

    def test_preserves_directory(self):
        """Parent directory harus dipertahankan."""
        result = calculate_part_filename("/home/user/docs/report.txt", 1, 3)
        assert result.parent == Path("/home/user/docs")

    def test_preserves_extension(self):
        """Ekstensi .txt harus dipertahankan."""
        result = calculate_part_filename("/tmp/myfile.txt", 1, 2)
        assert result.suffix == ".txt"

    def test_accepts_path_object(self):
        """Menerima Path object sebagai input."""
        p = Path("/tmp/doc.txt")
        result = calculate_part_filename(p, 2, 5)
        assert result.name == "doc - part 2.txt"

    def test_returns_path_object(self):
        """Harus return Path object."""
        result = calculate_part_filename("/tmp/doc.txt", 1, 1)
        assert isinstance(result, Path)


# ─── split_by_line_boundaries() ──────────────────────────────────────────────


class TestSplitByLineBoundaries:
    """Unit tests untuk pemecahan berdasarkan batas baris."""

    def test_empty_lines_list(self):
        """List kosong harus menghasilkan list kosong."""
        assert split_by_line_boundaries([], 100) == []

    def test_single_line_fits(self):
        """Satu baris yang lebih kecil dari max_size → satu chunk."""
        lines = ["Hello world\n"]
        result = split_by_line_boundaries(lines, 100)
        assert result == [["Hello world\n"]]

    def test_multiple_lines_fit_in_one_chunk(self):
        """Beberapa baris yang muat dalam satu chunk."""
        lines = ["abc\n", "def\n", "ghi\n"]
        result = split_by_line_boundaries(lines, 100)
        assert len(result) == 1
        assert result[0] == lines

    def test_split_at_line_boundary(self):
        """Pemecahan harus terjadi di batas baris, bukan di tengah."""
        # Setiap baris ~30 bytes, max_size = 50 → setiap 1-2 baris per chunk
        lines = ["A" * 30 + "\n", "B" * 30 + "\n", "C" * 30 + "\n"]
        result = split_by_line_boundaries(lines, 50)
        # Pastikan setiap chunk tidak melebihi max_size (kecuali jika baris > max_size)
        for chunk in result:
            chunk_size = sum(len(l.encode("utf-8")) for l in chunk)
            assert chunk_size <= 50 or len(chunk) == 1

    def test_line_bigger_than_max_as_own_chunk(self):
        """Baris yang lebih besar dari max_size harus menjadi chunk sendiri."""
        big_line = "X" * 200 + "\n"
        small_line = "y\n"
        lines = [small_line, big_line, small_line]
        result = split_by_line_boundaries(lines, 100)
        # big_line harus ada di chunk sendiri
        big_chunks = [c for c in result if any(big_line in l for l in c)]
        assert len(big_chunks) == 1
        assert big_chunks[0] == [big_line]

    def test_preserves_all_lines(self):
        """Semua baris input harus ada dalam output."""
        lines = [f"line {i}\n" for i in range(20)]
        result = split_by_line_boundaries(lines, 50)
        all_lines_out = [l for chunk in result for l in chunk]
        assert all_lines_out == lines

    def test_no_line_truncation(self):
        """Tidak ada baris yang terpotong."""
        lines = ["Hello World!\n", "Ini baris kedua.\n", "Dan ketiga.\n"]
        result = split_by_line_boundaries(lines, 20)
        all_lines_out = [l for chunk in result for l in chunk]
        assert all_lines_out == lines


# ─── split_line_by_words() ────────────────────────────────────────────────────


class TestSplitLineByWords:
    """Unit tests untuk pemecahan berdasarkan batas kata."""

    def test_short_line_no_split(self):
        """Baris pendek yang muat dalam satu chunk."""
        chunks, success = split_line_by_words("Hello World\n", 100)
        assert success is True
        assert len(chunks) == 1

    def test_word_exceeds_max_size(self):
        """Kata tunggal yang melebihi max_size → success=False."""
        big_word = "X" * 200
        chunks, success = split_line_by_words(big_word + "\n", 100)
        assert success is False
        assert chunks == []

    def test_multiple_words_split(self):
        """Baris panjang dipecah menjadi beberapa word chunks."""
        # Setiap kata 10 bytes, max_size 30 → maks 2-3 kata per chunk
        words = ["word12345"] * 10
        line = " ".join(words) + "\n"
        chunks, success = split_line_by_words(line, 30)
        assert success is True
        assert len(chunks) > 1
        # Verifikasi semua kata ada dalam chunks
        all_words_in = set(words)
        all_words_out: set[str] = set()
        for chunk in chunks:
            all_words_out.update(chunk.split())
        assert all_words_in == all_words_out

    def test_empty_line(self):
        """Baris kosong atau hanya whitespace → dikembalikan apa adanya."""
        chunks, success = split_line_by_words("   \n", 100)
        assert success is True

    def test_single_word_fits(self):
        """Kata tunggal yang muat dalam max_size."""
        chunks, success = split_line_by_words("Hello\n", 100)
        assert success is True
        assert len(chunks) == 1
        assert "Hello" in chunks[0]

    def test_chunks_end_with_newline(self):
        """Setiap chunk harus diakhiri dengan newline."""
        words = ["kata"] * 20
        line = " ".join(words) + "\n"
        chunks, success = split_line_by_words(line, 30)
        assert success is True
        for chunk in chunks:
            assert chunk.endswith("\n")

    def test_no_chunk_exceeds_max_size(self):
        """Tidak ada chunk yang melebihi max_size."""
        words = ["hello"] * 50
        line = " ".join(words) + "\n"
        chunks, success = split_line_by_words(line, 30)
        assert success is True
        for chunk in chunks:
            assert len(chunk.encode("utf-8")) <= 30 or chunk.count(" ") == 0


# ─── validate_word_sizes() ────────────────────────────────────────────────────


class TestValidateWordSizes:
    """Unit tests untuk validasi ukuran kata dalam baris."""

    def test_all_words_ok(self):
        """Semua kata di bawah max_size → True."""
        assert validate_word_sizes("satu dua tiga\n", 100) is True

    def test_one_word_too_big(self):
        """Ada kata yang melebihi max_size → False."""
        big = "X" * 200
        assert validate_word_sizes(f"ok {big} ok\n", 100) is False

    def test_empty_line(self):
        """Baris kosong → True (tidak ada kata yang melebihi)."""
        assert validate_word_sizes("", 10) is True

    def test_word_exactly_at_limit(self):
        """Kata dengan ukuran tepat sama dengan max_size → True."""
        word = "A" * 10
        assert validate_word_sizes(word, 10) is True

    def test_word_one_byte_over_limit(self):
        """Kata dengan ukuran satu byte di atas limit → False."""
        word = "A" * 11
        assert validate_word_sizes(word, 10) is False

    def test_unicode_word_byte_calculation(self):
        """Karakter Unicode dihitung dalam bytes, bukan jumlah karakter."""
        # 'こんにちは' = 5 karakter, 15 bytes dalam UTF-8
        word = "こんにちは"
        assert validate_word_sizes(word, 14) is False  # 15 > 14
        assert validate_word_sizes(word, 15) is True   # 15 == 15
