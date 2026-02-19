"""
Modul inti pemecah file untuk Text File Breaker.

Bertanggung jawab untuk mengkoordinasikan seluruh proses pemecahan
file teks besar menjadi bagian-bagian lebih kecil dengan mempertahankan
integritas kata dan baris.
"""

import logging
from pathlib import Path
from typing import Union

from src.file_ops.reader import get_file_size_bytes, read_text_file
from src.file_ops.writer import write_text_file
from src.splitter.line_handler import split_by_line_boundaries
from src.splitter.word_handler import split_line_by_words

_LOGGER_NAME = "text_file_breaker"


def split_file(
    filepath: Union[str, Path],
    max_size: int,
    logger: logging.Logger,
) -> dict:
    """
    Pecah satu file teks menjadi beberapa bagian berdasarkan ukuran maksimal.

    Algoritma:
    1. Periksa ukuran file — jika <= max_size, tidak perlu dipecah
    2. Baca konten file
    3. Pecah berdasarkan batas baris (line boundary) terlebih dahulu
    4. Untuk baris yang lebih besar dari max_size, coba pecah per kata
    5. Jika ada kata yang melebihi max_size, skip file
    6. Tulis setiap chunk ke file part dengan atomic write
    7. Kembalikan hasil dengan status dan daftar file yang dibuat

    Args:
        filepath (Union[str, Path]): Path ke file yang akan dipecah
        max_size (int): Ukuran maksimal per bagian dalam bytes
        logger (logging.Logger): Logger instance untuk output progress

    Returns:
        dict: Hasil pemecahan dengan keys:
            - status (str): 'success' | 'no_split_needed' | 'skipped' | 'error'
            - file (str): Path absolut ke file asli
            - original_size (int): Ukuran file asli dalam bytes
            - parts_created (int): Jumlah bagian yang dibuat (0 jika tidak split)
            - part_files (list[str]): Daftar path file bagian yang dibuat
            - error_reason (str | None): Alasan jika status 'skipped' atau 'error'
    """
    file_path = Path(filepath).resolve()

    # Template hasil awal
    result_base = {
        "file": str(file_path),
        "original_size": 0,
        "parts_created": 0,
        "part_files": [],
        "error_reason": None,
    }

    # ── Langkah 1: Periksa ukuran file ──────────────────────────────────────
    try:
        original_size = get_file_size_bytes(file_path)
    except FileNotFoundError:
        return {**result_base, "status": "error", "error_reason": "File tidak ditemukan"}
    except Exception as exc:
        return {**result_base, "status": "error", "error_reason": str(exc)}

    result_base["original_size"] = original_size

    if original_size <= max_size:
        logger.debug(
            "Tidak perlu dipecah: %s (ukuran %s <= %s byte)",
            file_path.name,
            original_size,
            max_size,
        )
        return {**result_base, "status": "no_split_needed"}

    # ── Langkah 2: Baca konten file ──────────────────────────────────────────
    try:
        content = read_text_file(file_path)
    except Exception as exc:
        return {**result_base, "status": "error", "error_reason": str(exc)}

    # ── Langkah 3: Pecah menjadi baris (preserve line endings) ──────────────
    lines = content.splitlines(keepends=True)

    # Tangani file yang tidak diakhiri newline
    if content and not content.endswith("\n") and lines:
        # Baris terakhir sudah benar (tanpa \n), tidak perlu diubah
        pass

    # ── Langkah 4: Split berdasarkan batas baris ─────────────────────────────
    line_chunks = split_by_line_boundaries(lines, max_size)

    # ── Langkah 5: Tangani baris > max_size dengan word boundary ─────────────
    final_chunks = _process_oversized_lines(line_chunks, max_size)

    if final_chunks is None:
        # Ada kata yang melebihi max_size
        return {
            **result_base,
            "status": "skipped",
            "error_reason": "Panjang kata melebihi ukuran maksimal",
        }

    # ── Langkah 6: Tulis setiap chunk ke file part ───────────────────────────
    total_parts = len(final_chunks)
    part_files: list[str] = []

    for part_num, chunk in enumerate(final_chunks, 1):
        part_content = "".join(chunk)
        part_filename = calculate_part_filename(file_path, part_num, total_parts)

        try:
            # Log verbose jika file sudah ada (overwrite)
            if part_filename.exists():
                logger.debug("Menimpa file yang sudah ada: %s", part_filename.name)

            write_text_file(part_filename, part_content, atomic=True)
            part_files.append(str(part_filename))
        except Exception as exc:
            return {
                **result_base,
                "status": "error",
                "error_reason": f"Gagal menulis bagian {part_num}: {exc}",
            }

    logger.debug(
        "Berhasil dipecah: %s -> %d bagian",
        file_path.name,
        total_parts,
    )

    return {
        **result_base,
        "status": "success",
        "parts_created": total_parts,
        "part_files": part_files,
    }


def calculate_part_filename(
    original_path: Union[str, Path],
    part_number: int,
    total_parts: int,
) -> Path:
    """
    Hasilkan nama file bagian dari nama file asli dan nomor bagian.

    Menggunakan zero-padding dinamis berdasarkan jumlah total bagian.
    Contoh:
        total_parts=3   -> "document - part 1.txt"
        total_parts=10  -> "document - part 01.txt"
        total_parts=100 -> "document - part 001.txt"

    Args:
        original_path (Union[str, Path]): Path ke file asli
        part_number (int): Nomor bagian saat ini (dimulai dari 1)
        total_parts (int): Total jumlah bagian

    Returns:
        Path: Path lengkap ke file bagian yang akan dibuat,
              disimpan di direktori yang sama dengan file asli
    """
    path = Path(original_path)
    stem = path.stem
    suffix = path.suffix
    parent = path.parent

    # Hitung lebar zero-padding dari total_parts
    padding_width = len(str(total_parts))
    part_str = str(part_number).zfill(padding_width)

    filename = f"{stem} - part {part_str}{suffix}"
    return parent / filename


# ── Helper internal ───────────────────────────────────────────────────────────


def _process_oversized_lines(
    line_chunks: list[list[str]],
    max_size: int,
) -> list[list[str]] | None:
    """
    Proses setiap chunk dan tangani baris yang melebihi max_size.

    Untuk setiap chunk, cek apakah ada baris yang melebihi max_size.
    Jika ada, coba pecah baris tersebut berdasarkan batas kata.
    Jika ada kata yang melebihi max_size, kembalikan None (tidak bisa diproses).

    Setelah word-split, lakukan re-accumulate ulang barisnya agar
    setiap chunk tetap dalam batas max_size secara kumulatif.

    Args:
        line_chunks (list[list[str]]): Hasil dari split_by_line_boundaries
        max_size (int): Batas ukuran maksimal per chunk dalam bytes

    Returns:
        list[list[str]] | None: Chunks final, atau None jika ada kata > max_size
    """
    final_chunks: list[list[str]] = []

    for chunk in line_chunks:
        # Cek apakah ada baris panjang dalam chunk ini
        oversized_lines = [
            line for line in chunk if len(line.encode("utf-8")) > max_size
        ]

        if not oversized_lines:
            # Semua baris dalam batas ukuran, tambahkan langsung
            final_chunks.append(chunk)
            continue

        # Ada baris yang panjang — perlu word-split
        expanded_lines: list[str] = []

        for line in chunk:
            if len(line.encode("utf-8")) <= max_size:
                expanded_lines.append(line)
            else:
                # Coba pecah baris ini per kata
                word_chunks, success = split_line_by_words(line, max_size)

                if not success:
                    # Ada kata yang melebihi max_size
                    return None

                expanded_lines.extend(word_chunks)

        # Re-accumulate expanded_lines menjadi chunks yang tepat ukurannya,
        # karena gabungan word-chunks bisa > max_size secara kumulatif
        re_split = split_by_line_boundaries(expanded_lines, max_size)
        final_chunks.extend(re_split)

    return final_chunks
