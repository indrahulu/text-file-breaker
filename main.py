"""
Entry point untuk Text File Breaker.

Mengkoordinasikan:
- Loading konfigurasi (CLI args + ENV vars + defaults)
- Inisialisasi logger
- Mode interaktif (jika diperlukan)
- Penentuan file input
- Proses splitting
- Exit code berdasarkan hasil
"""

import sys
from pathlib import Path

from src.app import calculate_exit_code, determine_input_files, process_files
from src.cli import (
    prompt_for_config,
    prompt_for_input_method,
    prompt_for_recursive,
)
from src.config import load_config
from src.exceptions import ConfigError, FileBreakerError, InteractiveInputError
from src.logger import get_logger, log_error, log_info


def main() -> int:
    """
    Fungsi utama aplikasi Text File Breaker.

    Mengorkestrasi seluruh alur aplikasi dari parsing argumen
    hingga pemrosesan file dan penentuan exit code.

    Returns:
        int: Exit code
            - 0: Semua berhasil
            - 1: Partial success (ada skip/error, tapi ada yang berhasil)
            - 2: Critical failure (config error, tidak ada file, atau semua gagal)
    """
    try:
        # ── Langkah 1: Muat konfigurasi (CLI + ENV + defaults) ──────────────
        try:
            config = load_config()
        except ConfigError as exc:
            # Tampilkan ke stderr karena logger belum diinisialisasi
            print(f"ERROR: Konfigurasi tidak valid — {exc}", file=sys.stderr)
            return 2

        # ── Langkah 2: Inisialisasi logger ───────────────────────────────────
        logger = get_logger(config["log_level"])

        # ── Langkah 3: Mode interaktif (jika diperlukan) ─────────────────────
        if config["input_mode"] == "interactive":
            config = _handle_interactive_mode(config, logger)
            if config is None:
                # Pengguna membatalkan atau error tidak dapat dipulihkan
                return 2

            # Re-inisialisasi logger dengan log_level yang mungkin diubah
            logger = get_logger(config["log_level"])

        # ── Langkah 4: Tentukan daftar file input ────────────────────────────
        file_paths = determine_input_files(
            input_mode=config["input_mode"],
            input_paths=config["input_paths"],
            logger=logger,
            recursive=config.get("recursive", False),
        )

        if not file_paths:
            log_error(
                "Tidak ada file .txt yang ditemukan untuk diproses. "
                "Periksa path yang diberikan.",
                logger,
            )
            return 2

        log_info(f"Ditemukan {len(file_paths)} file .txt untuk diproses.", logger)

        # ── Langkah 5: Proses semua file ─────────────────────────────────────
        result = process_files(
            file_paths=file_paths,
            max_size=config["max_size"],
            logger=logger,
        )

        # ── Langkah 6: Kembalikan exit code ──────────────────────────────────
        return calculate_exit_code(result)

    except FileBreakerError as exc:
        # Error dari aplikasi yang tidak tertangkap di atas
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    except KeyboardInterrupt:
        print("\nDibatalkan oleh pengguna.", file=sys.stderr)
        return 2

    except Exception as exc:
        # Error tidak terduga
        print(f"ERROR tidak terduga: {exc}", file=sys.stderr)
        return 2


# ─── Helper internal ─────────────────────────────────────────────────────────


def _handle_interactive_mode(config: dict, logger) -> dict | None:
    """
    Koordinasikan prompt interaktif dan perbarui config.

    Memanggil prompt_for_input_method() dan prompt_for_config() dari cli.py,
    lalu menggabungkan hasilnya ke config yang ada.

    Args:
        config (dict): Config awal (dari load_config)
        logger: Logger instance

    Returns:
        dict: Config yang sudah diperbarui dengan input dari pengguna,
              atau None jika pengguna membatalkan
    """
    print("=" * 50)
    print("Text File Breaker — Mode Interaktif")
    print("=" * 50)

    try:
        # Tanya metode input
        input_mode, input_paths = prompt_for_input_method()

        # Jika folder, tanya recursive
        recursive = config.get("recursive", False)
        if input_mode == "folder":
            recursive = prompt_for_recursive()

        # Tanya konfigurasi (max_size, log_level)
        interactive_config = prompt_for_config()

        print()  # Baris kosong sebelum mulai proses

    except InteractiveInputError as exc:
        log_error(f"Input interaktif gagal: {exc}", logger)
        return None

    except (KeyboardInterrupt, EOFError):
        print("\nDibatalkan oleh pengguna.", file=sys.stderr)
        return None

    # Gabungkan ke config yang ada
    updated_config = {
        **config,
        "input_mode": input_mode,
        "input_paths": input_paths,
        "recursive": recursive,
        "max_size": interactive_config["max_size"],
        "log_level": interactive_config["log_level"],
    }

    return updated_config


if __name__ == "__main__":
    sys.exit(main())
