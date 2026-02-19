"""
Modul pembaca file untuk Text File Breaker.

Bertanggung jawab untuk:
- Membaca file teks dengan encoding UTF-8 (dengan BOM handling via utf-8-sig)
- Menghitung ukuran file dalam bytes secara akurat (UTF-8 encoded)
"""

from pathlib import Path
from typing import Union

from src.exceptions import FileOperationError


def read_text_file(filepath: Union[str, Path]) -> str:
    """
    Baca file teks dengan encoding UTF-8, dengan dukungan BOM otomatis.

    Menggunakan encoding 'utf-8-sig' agar BOM (Byte Order Mark) yang
    sering muncul pada file dari Windows/Excel otomatis di-strip.
    Line endings di-normalisasi oleh Python secara otomatis (universal newline).

    Args:
        filepath (Union[str, Path]): Path ke file yang akan dibaca

    Returns:
        str: Konten file sebagai string

    Raises:
        FileNotFoundError: Jika file tidak ditemukan di path yang diberikan
        FileOperationError: Jika terjadi error saat membaca file
                            (permission denied, encoding error, dll.)
    """
    file_path = Path(filepath)

    if not file_path.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {file_path}")

    try:
        # utf-8-sig: otomatis strip BOM jika ada, fallback ke UTF-8 biasa
        with open(file_path, "r", encoding="utf-8-sig") as f:
            content = f.read()
        return content
    except PermissionError as exc:
        raise FileOperationError(
            f"Tidak ada izin untuk membaca file: {file_path}"
        ) from exc
    except UnicodeDecodeError as exc:
        raise FileOperationError(
            f"Gagal decode file (bukan UTF-8): {file_path}"
        ) from exc
    except OSError as exc:
        raise FileOperationError(
            f"Gagal membaca file: {file_path} — {exc}"
        ) from exc


def get_file_size_bytes(filepath: Union[str, Path]) -> int:
    """
    Kembalikan ukuran file dalam bytes secara akurat menggunakan UTF-8 encoding.

    Menggunakan os.stat via pathlib untuk mendapatkan ukuran file di disk
    (bukan jumlah karakter), sehingga akurat untuk file UTF-8 yang mungkin
    mengandung multi-byte characters.

    Args:
        filepath (Union[str, Path]): Path ke file yang akan diperiksa ukurannya

    Returns:
        int: Ukuran file dalam bytes

    Raises:
        FileNotFoundError: Jika file tidak ditemukan di path yang diberikan
        FileOperationError: Jika terjadi error saat mengakses metadata file
    """
    file_path = Path(filepath)

    if not file_path.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {file_path}")

    try:
        return file_path.stat().st_size
    except PermissionError as exc:
        raise FileOperationError(
            f"Tidak ada izin untuk mengakses file: {file_path}"
        ) from exc
    except OSError as exc:
        raise FileOperationError(
            f"Gagal membaca metadata file: {file_path} — {exc}"
        ) from exc
