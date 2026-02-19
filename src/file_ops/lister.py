"""
Modul daftar file untuk Text File Breaker.

Bertanggung jawab untuk:
- Listing semua file .txt dari berbagai input source (file, folder)
- Validasi aksesibilitas file
- Deduplication dan sorting hasil listing
"""

import logging
from pathlib import Path
from typing import Union

# Nama logger internal (sama dengan yang digunakan di logger.py)
_LOGGER_NAME = "text_file_breaker"


def list_txt_files(
    input_paths: list[Union[str, Path]],
    recursive: bool = False,
) -> list[Path]:
    """
    Kumpulkan semua file .txt dari daftar path yang diberikan.

    Setiap elemen input_paths bisa berupa:
    - Path ke file .txt langsung → ditambahkan ke hasil
    - Path ke folder → di-scan untuk file .txt (recursive atau tidak)
    - Path tidak valid / tidak dapat diakses → di-skip dengan log warning

    Args:
        input_paths (list[Union[str, Path]]): Daftar path file atau folder
        recursive (bool): Jika True, scan sub-folder secara rekursif.
                          Default False (hanya top-level folder).

    Returns:
        list[Path]: Daftar absolute Path ke file .txt yang valid,
                    sudah di-sort alfabetis dan tanpa duplikat.
                    Return list kosong jika tidak ada file ditemukan.
    """
    logger = logging.getLogger(_LOGGER_NAME)
    collected: list[Path] = []

    for raw_path in input_paths:
        path = Path(raw_path).resolve()

        if not path.exists():
            logger.warning("Path tidak ditemukan, di-skip: %s", path)
            continue

        if path.is_file():
            # Input langsung adalah file
            _collect_single_file(path, collected, logger)

        elif path.is_dir():
            # Input adalah folder → scan untuk .txt
            _collect_from_folder(path, collected, recursive, logger)

        else:
            # Bukan file biasa dan bukan folder (symlink rusak, dll.)
            logger.warning("Path bukan file atau folder, di-skip: %s", path)

    # Hapus duplikat (pertahankan absolute path), lalu sort alfabetis
    unique_sorted = sorted(set(collected), key=lambda p: str(p).lower())
    return unique_sorted


def validate_file_path(filepath: Union[str, Path]) -> bool:
    """
    Periksa apakah path file valid dan dapat dibaca.

    Fungsi ini tidak melempar exception; selalu return True atau False
    sehingga aman digunakan dalam kondisi filtering.

    Args:
        filepath (Union[str, Path]): Path file yang akan divalidasi

    Returns:
        bool: True jika file ada dan dapat dibaca, False jika tidak
    """
    try:
        file_path = Path(filepath).resolve()
        if not file_path.exists():
            return False
        if not file_path.is_file():
            return False
        # Coba buka file untuk memastikan permission baca tersedia
        with open(file_path, "r", encoding="utf-8-sig"):
            pass
        return True
    except (PermissionError, OSError):
        return False


# ─── Helper privat ────────────────────────────────────────────────────────────


def _collect_single_file(
    path: Path,
    collected: list[Path],
    logger: logging.Logger,
) -> None:
    """
    Tambahkan satu file ke daftar collected jika memenuhi syarat.

    File harus berekstensi .txt (case-insensitive) dan dapat dibaca.
    File yang tidak memenuhi syarat di-skip dengan log warning.

    Args:
        path (Path): Path file yang sudah di-resolve (absolute)
        collected (list[Path]): Daftar akumulasi file valid
        logger (logging.Logger): Logger untuk mencatat warning
    """
    if path.suffix.lower() != ".txt":
        logger.warning("Bukan file .txt, di-skip: %s", path)
        return

    if not validate_file_path(path):
        logger.warning("File tidak dapat diakses (permission/tidak ada), di-skip: %s", path)
        return

    collected.append(path)


def _collect_from_folder(
    folder: Path,
    collected: list[Path],
    recursive: bool,
    logger: logging.Logger,
) -> None:
    """
    Scan folder dan kumpulkan semua file .txt yang dapat dibaca.

    Args:
        folder (Path): Path folder yang sudah di-resolve (absolute)
        collected (list[Path]): Daftar akumulasi file valid
        recursive (bool): Jika True, scan sub-folder secara rekursif
        logger (logging.Logger): Logger untuk mencatat warning
    """
    try:
        # Pilih glob pattern sesuai mode
        pattern = "**/*.txt" if recursive else "*.txt"
        txt_files = list(folder.glob(pattern))
    except PermissionError:
        logger.warning("Tidak ada izin untuk mengakses folder: %s", folder)
        return
    except OSError as exc:
        logger.warning("Gagal scan folder: %s — %s", folder, exc)
        return

    if not txt_files:
        logger.warning("Tidak ada file .txt ditemukan di folder: %s", folder)
        return

    for file_path in txt_files:
        if not validate_file_path(file_path):
            logger.warning(
                "File tidak dapat diakses, di-skip: %s", file_path
            )
            continue
        collected.append(file_path.resolve())
