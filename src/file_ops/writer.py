"""
Modul penulisan file untuk Text File Breaker.

Bertanggung jawab untuk:
- Menulis file teks dengan encoding UTF-8
- Operasi atomic write menggunakan temporary file + os.replace()
  untuk mencegah korupsi data jika terjadi interrupt
"""

import os
import tempfile
from pathlib import Path
from typing import Union

from src.exceptions import FileOperationError


def write_text_file(
    filepath: Union[str, Path],
    content: str,
    atomic: bool = True,
) -> None:
    """
    Tulis string konten ke file dengan encoding UTF-8.

    Secara default menggunakan atomic write untuk mencegah file corrupt
    jika terjadi interrupt di tengah proses penulisan.

    Args:
        filepath (Union[str, Path]): Path tujuan penulisan file
        content (str): Konten string yang akan ditulis
        atomic (bool): Jika True, gunakan atomic write via temporary file.
                       Default True untuk keamanan data.

    Raises:
        FileOperationError: Jika terjadi error saat menulis
                            (permission denied, disk penuh, dll.)
    """
    file_path = Path(filepath)

    if atomic:
        write_file_atomic(file_path, content)
    else:
        _write_direct(file_path, content)


def write_file_atomic(filepath: Union[str, Path], content: str) -> None:
    """
    Tulis konten ke file menggunakan atomic write operation.

    Cara kerja:
    1. Buat temporary file di direktori yang sama dengan target
    2. Tulis konten ke temporary file
    3. Gunakan os.replace() untuk rename atomically ke target
    4. Jika error, temporary file otomatis dibersihkan

    Menggunakan os.replace() (bukan os.rename()) karena lebih aman
    secara cross-platform dan atomic pada filesystem yang sama.

    Args:
        filepath (Union[str, Path]): Path tujuan file akhir
        content (str): Konten string yang akan ditulis

    Raises:
        FileOperationError: Jika terjadi error saat menulis atau rename
    """
    file_path = Path(filepath)
    parent_dir = file_path.parent

    # Buat direktori tujuan jika belum ada
    try:
        parent_dir.mkdir(parents=True, exist_ok=True)
    except PermissionError as exc:
        raise FileOperationError(
            f"Tidak ada izin untuk membuat direktori: {parent_dir}"
        ) from exc
    except OSError as exc:
        raise FileOperationError(
            f"Gagal membuat direktori: {parent_dir} — {exc}"
        ) from exc

    tmp_path = None
    try:
        # Buat temporary file di direktori yang sama agar os.replace() atomic.
        # Gunakan newline='\n' agar ukuran file konsisten dengan kalkulasi UTF-8
        # in-memory (mencegah konversi CRLF otomatis di Windows).
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=parent_dir,
            delete=False,
            suffix=".tmp",
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(content)

        # Atomic replace: target lama (jika ada) diganti sekaligus
        os.replace(tmp_path, file_path)

    except PermissionError as exc:
        _cleanup_temp(tmp_path)
        raise FileOperationError(
            f"Tidak ada izin untuk menulis file: {file_path}"
        ) from exc
    except OSError as exc:
        _cleanup_temp(tmp_path)
        raise FileOperationError(
            f"Gagal menulis file: {file_path} — {exc}"
        ) from exc


# ─── Helper privat ────────────────────────────────────────────────────────────


def _write_direct(filepath: Path, content: str) -> None:
    """
    Tulis konten langsung ke file tanpa atomic operation.

    Digunakan hanya ketika atomic=False dipilih secara eksplisit.
    Kurang aman dibanding atomic write, tapi berguna untuk testing.

    Args:
        filepath (Path): Path tujuan
        content (str): Konten yang akan ditulis

    Raises:
        FileOperationError: Jika gagal menulis ke file
    """
    try:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        # newline='\n' agar konsisten dengan kalkulasi UTF-8 in-memory
        with open(filepath, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
    except PermissionError as exc:
        raise FileOperationError(
            f"Tidak ada izin untuk menulis file: {filepath}"
        ) from exc
    except OSError as exc:
        raise FileOperationError(
            f"Gagal menulis file: {filepath} — {exc}"
        ) from exc


def _cleanup_temp(tmp_path: Union[Path, None]) -> None:
    """
    Hapus temporary file jika ada dan masih exist.

    Fungsi helper untuk cleanup saat terjadi error di atomic write.
    Tidak raise exception agar tidak menyembunyikan error asli.

    Args:
        tmp_path (Path | None): Path ke temporary file yang akan dihapus
    """
    if tmp_path is not None and tmp_path.exists():
        try:
            tmp_path.unlink()
        except OSError:
            # Abaikan error cleanup, jangan sembunyikan error utama
            pass
