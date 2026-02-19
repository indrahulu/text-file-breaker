"""
Modul logging untuk Text File Breaker.

Menyediakan fungsi-fungsi logging berbasis function (bukan class)
yang mendukung 3 level output: quiet, normal, verbose.
Menggunakan standard library `logging` dengan state global di module level.
"""

import logging
from typing import Optional

# Nama logger internal
_LOGGER_NAME = "text_file_breaker"

# Level log yang valid
VALID_LOG_LEVELS = ["quiet", "normal", "verbose"]

# State global: level saat ini (default: normal)
_current_level: str = "normal"


def get_logger(level: str = "normal") -> logging.Logger:
    """
    Inisialisasi dan kembalikan logger instance dengan level tertentu.

    Menyimpan level ke state global modul sehingga fungsi log_*
    lainnya dapat menggunakannya tanpa perlu menerima parameter level.

    Args:
        level (str): Level logging — 'quiet', 'normal', atau 'verbose'

    Returns:
        logging.Logger: Logger instance yang sudah dikonfigurasi
    """
    global _current_level

    if level not in VALID_LOG_LEVELS:
        level = "normal"

    _current_level = level

    # Mapping: level string → logging level Python
    level_map = {
        "quiet": logging.ERROR,
        "normal": logging.INFO,
        "verbose": logging.DEBUG,
    }

    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(level_map[level])

    # Hindari duplikasi handler jika get_logger() dipanggil beberapa kali
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setLevel(level_map[level])

        # Format sederhana: hanya pesan (tanpa timestamp/level prefix)
        formatter = logging.Formatter("%(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    else:
        # Update level handler yang sudah ada
        for handler in logger.handlers:
            handler.setLevel(level_map[level])

    # Cegah propagasi ke root logger
    logger.propagate = False

    return logger


def _get_active_logger() -> logging.Logger:
    """
    Kembalikan logger aktif berdasarkan state global.

    Returns:
        logging.Logger: Logger instance yang aktif
    """
    return logging.getLogger(_LOGGER_NAME)


def log_error(message: str, logger: Optional[logging.Logger] = None) -> None:
    """
    Log pesan error. Ditampilkan di semua level (quiet, normal, verbose).

    Args:
        message (str): Pesan error yang akan ditampilkan
        logger (Logger, optional): Logger custom; jika None gunakan global logger
    """
    active = logger if logger else _get_active_logger()
    active.error(message)


def log_info(message: str, logger: Optional[logging.Logger] = None) -> None:
    """
    Log pesan informasi. Ditampilkan di level normal dan verbose.

    Args:
        message (str): Pesan info yang akan ditampilkan
        logger (Logger, optional): Logger custom; jika None gunakan global logger
    """
    active = logger if logger else _get_active_logger()
    active.info(message)


def log_verbose(message: str, logger: Optional[logging.Logger] = None) -> None:
    """
    Log pesan detail. Hanya ditampilkan di level verbose.

    Args:
        message (str): Pesan verbose yang akan ditampilkan
        logger (Logger, optional): Logger custom; jika None gunakan global logger
    """
    active = logger if logger else _get_active_logger()
    active.debug(message)


def log_progress(
    current: int,
    total: int,
    filename: str,
    status: str,
    detail: Optional[str] = None,
    logger: Optional[logging.Logger] = None,
) -> None:
    """
    Laporkan progress saat memproses file. Format output disesuaikan dengan log level.

    Format per level:
        - quiet  : tidak ada output
        - normal : 'OK filename (detail)' atau 'SKIP filename (reason)'
        - verbose: '[n/total] Processing: filename...' dengan langkah detail

    Args:
        current (int): Nomor file yang sedang diproses (1-based)
        total (int): Total jumlah file
        filename (str): Nama file yang sedang diproses
        status (str): Status — 'ok', 'skip', 'error'
        detail (str, optional): Keterangan tambahan (ukuran, alasan skip, dll.)
        logger (Logger, optional): Logger custom; jika None gunakan global logger
    """
    if _current_level == "quiet":
        return

    active = logger if logger else _get_active_logger()
    status_upper = status.upper()

    if _current_level == "normal":
        detail_str = f" ({detail})" if detail else ""
        active.info(f"{status_upper} {filename}{detail_str}")
    elif _current_level == "verbose":
        active.debug(f"[{current}/{total}] Processing: {filename}")
        if detail:
            active.debug(f"      {detail}")


def log_processing_start(
    total: int, logger: Optional[logging.Logger] = None
) -> None:
    """
    Tampilkan pesan mulai pemrosesan. Ditampilkan di level normal dan verbose.

    Args:
        total (int): Total jumlah file yang akan diproses
        logger (Logger, optional): Logger custom; jika None gunakan global logger
    """
    log_info(f"Processing {total} file{'s' if total != 1 else ''}...", logger)


def log_summary(
    total: int,
    success: int,
    skipped: int,
    error: int,
    logger: Optional[logging.Logger] = None,
) -> None:
    """
    Tampilkan ringkasan hasil pemrosesan. Ditampilkan di semua level.

    Args:
        total (int): Total file yang diproses
        success (int): Jumlah file yang berhasil
        skipped (int): Jumlah file yang dilewati
        error (int): Jumlah file yang error
        logger (Logger, optional): Logger custom; jika None gunakan global logger
    """
    active = logger if logger else _get_active_logger()

    # Summary selalu ditampilkan (gunakan error level agar muncul di quiet mode)
    # Gunakan print langsung untuk menghindari prefix level
    summary = f"Summary: {success} success, {skipped} skipped, {error} error"
    active.error(summary) if _current_level == "quiet" else active.info(summary)
