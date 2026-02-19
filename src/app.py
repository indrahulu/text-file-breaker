"""
Modul orkestrasi aplikasi untuk Text File Breaker.

Bertanggung jawab untuk:
- Menentukan daftar file yang akan diproses dari konfigurasi input
- Mengkoordinasikan proses splitting semua file
- Mengumpulkan dan melaporkan hasil pemrosesan
- Mengelola exit code berdasarkan hasil
"""

import logging
from pathlib import Path
from typing import Union

from src.file_ops.lister import list_txt_files, validate_file_path
from src.logger import log_error, log_info, log_progress, log_summary, log_verbose
from src.splitter.splitter import split_file

_LOGGER_NAME = "text_file_breaker"


# ─── Fungsi utama ─────────────────────────────────────────────────────────────


def determine_input_files(
    input_mode: str,
    input_paths: list[Union[str, Path]],
    logger: logging.Logger,
    recursive: bool = False,
) -> list[Path]:
    """
    Tentukan daftar file .txt yang akan diproses dari konfigurasi input.

    Mode 'interactive' harus sudah diselesaikan di main.py sebelum
    memanggil fungsi ini, sehingga app.py tidak bergantung pada cli.py.

    Args:
        input_mode (str): 'files' atau 'folder'
        input_paths (list): Daftar path file atau folder
        logger (Logger): Logger instance untuk output warning
        recursive (bool): Scan sub-folder secara rekursif (khusus mode 'folder')

    Returns:
        list[Path]: Daftar file .txt yang valid, ter-sort alfabetis, tanpa duplikat.
                    Kembalikan list kosong jika tidak ada file ditemukan.
    """
    if input_mode == "files":
        return _collect_files_mode(input_paths, logger)
    elif input_mode == "folder":
        return _collect_folder_mode(input_paths, recursive, logger)
    else:
        log_error(
            f"input_mode tidak dikenal: {input_mode!r}. "
            "Gunakan 'files' atau 'folder'.",
            logger,
        )
        return []


def process_files(
    file_paths: list[Union[str, Path]],
    max_size: int,
    logger: logging.Logger,
) -> dict:
    """
    Proses semua file dengan splitting logic dan kumpulkan hasilnya.

    Setiap file diproses satu per satu; error pada satu file tidak
    menghentikan pemrosesan file berikutnya.

    Args:
        file_paths (list): Daftar path file .txt yang akan diproses
        max_size (int): Ukuran maksimal per bagian dalam bytes
        logger (Logger): Logger instance untuk output progress

    Returns:
        dict: Hasil pemrosesan dengan keys:
            - total (int): Total file yang diproses
            - success (int): File yang berhasil dipecah
            - no_split_needed (int): File yang tidak perlu dipecah (ukuran kecil)
            - skipped (int): File yang di-skip (misal: kata > max_size)
            - error (int): File yang gagal karena error
            - details (list[dict]): Detail per-file (status, ukuran, part files, dll.)
    """
    total = len(file_paths)
    success_count = 0
    no_split_count = 0
    skipped_count = 0
    error_count = 0
    details: list[dict] = []

    log_info(f"Memproses {total} file...", logger)

    for idx, filepath in enumerate(file_paths, 1):
        file_path = Path(filepath)
        filename = file_path.name

        log_verbose(f"[{idx}/{total}] Memproses: {filename}", logger)

        # Jalankan split_file
        result = split_file(file_path, max_size, logger)
        status = result.get("status", "error")

        # Update counter berdasarkan status
        if status == "success":
            success_count += 1
            detail_msg = _format_success_detail(result)
            log_progress(idx, total, filename, "ok", detail_msg, logger)
        elif status == "no_split_needed":
            no_split_count += 1
            size_kb = result.get("original_size", 0) / 1024
            log_progress(idx, total, filename, "ok", f"tidak perlu dipecah ({size_kb:.1f} KB)", logger)
        elif status == "skipped":
            skipped_count += 1
            reason = result.get("error_reason", "alasan tidak diketahui")
            log_progress(idx, total, filename, "skip", reason, logger)
        else:
            error_count += 1
            reason = result.get("error_reason", "error tidak diketahui")
            log_progress(idx, total, filename, "error", reason, logger)

        details.append(result)

    # Tampilkan ringkasan akhir
    log_summary(total, success_count + no_split_count, skipped_count, error_count, logger)

    return {
        "total": total,
        "success": success_count,
        "no_split_needed": no_split_count,
        "skipped": skipped_count,
        "error": error_count,
        "details": details,
    }


def calculate_exit_code(result: dict) -> int:
    """
    Tentukan exit code berdasarkan hasil pemrosesan.

    Exit codes:
        0: Semua file berhasil diproses (success + no_split_needed)
        1: Partial success — ada file yang berhasil, ada yang skip/error
        2: Critical failure — semua file gagal atau tidak ada file

    Args:
        result (dict): Hasil dari process_files()

    Returns:
        int: Exit code (0, 1, atau 2)
    """
    total = result.get("total", 0)
    success = result.get("success", 0)
    no_split = result.get("no_split_needed", 0)
    skipped = result.get("skipped", 0)
    error = result.get("error", 0)

    files_ok = success + no_split
    files_failed = skipped + error

    if total == 0:
        # Tidak ada file yang diproses
        return 2

    if files_ok > 0 and files_failed == 0:
        # Semua berhasil
        return 0

    if files_ok > 0 and files_failed > 0:
        # Sebagian berhasil, sebagian gagal
        return 1

    # Semua gagal
    return 2


# ─── Helper internal ─────────────────────────────────────────────────────────


def _collect_files_mode(
    input_paths: list[Union[str, Path]],
    logger: logging.Logger,
) -> list[Path]:
    """
    Kumpulkan dan validasi file dari mode 'files'.

    Hanya menerima file .txt yang ada dan dapat dibaca.
    File yang tidak valid di-skip dengan log warning.

    Args:
        input_paths (list): Daftar path file
        logger (Logger): Logger instance

    Returns:
        list[Path]: Daftar file valid, ter-sort alfabetis
    """
    collected: list[Path] = []

    for raw in input_paths:
        path = Path(raw).resolve()

        if not path.exists():
            log_error(f"File tidak ditemukan, di-skip: {path}", logger)
            continue

        if not path.is_file():
            log_error(f"Path bukan file, di-skip: {path}", logger)
            continue

        if path.suffix.lower() != ".txt":
            log_error(f"Bukan file .txt, di-skip: {path.name}", logger)
            continue

        if not validate_file_path(path):
            log_error(f"File tidak dapat dibaca, di-skip: {path.name}", logger)
            continue

        collected.append(path)

    # Deduplicate dan sort
    unique_sorted = sorted(set(collected), key=lambda p: str(p).lower())
    return unique_sorted


def _collect_folder_mode(
    input_paths: list[Union[str, Path]],
    recursive: bool,
    logger: logging.Logger,
) -> list[Path]:
    """
    Kumpulkan file .txt dari folder menggunakan list_txt_files().

    Args:
        input_paths (list): Daftar path folder (biasanya hanya 1)
        recursive (bool): Scan sub-folder secara rekursif
        logger (Logger): Logger instance

    Returns:
        list[Path]: Daftar file .txt yang ditemukan, ter-sort
    """
    # Validasi folder
    valid_folders: list[Path] = []

    for raw in input_paths:
        folder = Path(raw).resolve()

        if not folder.exists():
            log_error(f"Folder tidak ditemukan: {folder}", logger)
            continue

        if not folder.is_dir():
            log_error(f"Path bukan folder: {folder}", logger)
            continue

        valid_folders.append(folder)

    if not valid_folders:
        return []

    files = list_txt_files(valid_folders, recursive=recursive)

    scan_mode = "rekursif" if recursive else "non-rekursif"
    log_verbose(
        f"Ditemukan {len(files)} file .txt (scan {scan_mode}) di: "
        + ", ".join(str(f) for f in valid_folders),
        logger,
    )

    return files


def _format_success_detail(result: dict) -> str:
    """
    Format keterangan sukses untuk log progress.

    Args:
        result (dict): Hasil split_file() dengan status 'success'

    Returns:
        str: String keterangan singkat
    """
    parts = result.get("parts_created", 0)
    original_size = result.get("original_size", 0)
    size_str = _format_size(original_size)
    return f"{size_str} -> {parts} bagian"


def _format_size(size_bytes: int) -> str:
    """
    Format ukuran file ke string yang mudah dibaca.

    Args:
        size_bytes (int): Ukuran dalam bytes

    Returns:
        str: String terformat (misal: '150.3 KB' atau '2.1 MB')
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
