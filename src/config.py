"""
Modul konfigurasi untuk Text File Breaker.

Bertanggung jawab untuk:
- Memuat environment variables dari file .env
- Parsing argument command-line via argparse
- Menggabungkan config dengan prioritas: CLI args > ENV vars > defaults
- Validasi semua nilai config
"""

import argparse
import os
import sys
from pathlib import Path
from typing import Union

from dotenv import load_dotenv

from src.exceptions import ConfigError

# ─── Konstanta default ────────────────────────────────────────────────────────

DEFAULT_MAX_FILE_SIZE: int = 51200  # 50 KB
DEFAULT_LOG_LEVEL: str = "normal"
VALID_LOG_LEVELS: list[str] = ["quiet", "normal", "verbose"]

# Batas wajar ukuran file: 10 GB
MAX_REASONABLE_FILE_SIZE: int = 10 * 1024 * 1024 * 1024


# ─── Fungsi utama ─────────────────────────────────────────────────────────────


def load_config(argv: Union[list[str], None] = None) -> dict:
    """
    Muat dan gabungkan konfigurasi dari CLI args, ENV vars, dan defaults.

    Urutan prioritas: CLI args > ENV vars > default values.
    File .env dimuat secara otomatis dari direktori kerja saat ini.

    Args:
        argv (list[str], optional): Argument list untuk di-parse.
                                    Jika None, gunakan sys.argv[1:].

    Returns:
        dict: Config lengkap dengan keys:
            - input_mode (str): 'files' | 'folder' | 'interactive'
            - input_paths (list[str]): List path file atau folder
            - max_size (int): Ukuran maksimal per bagian dalam bytes
            - log_level (str): 'quiet', 'normal', atau 'verbose'
            - recursive (bool): Scan folder secara rekursif

    Raises:
        ConfigError: Jika validasi config gagal
    """
    # Langkah 1: Muat .env file (opsional, tidak error jika tidak ada)
    _load_dotenv_file()

    # Langkah 2: Parse CLI arguments
    cli_args = parse_cli_arguments(argv)

    # Langkah 3: Muat ENV variables
    env_vars = load_env_variables()

    # Langkah 4: Gabungkan dengan prioritas CLI > ENV > default
    config = _merge_config(cli_args, env_vars)

    # Langkah 5: Validasi config
    validate_config(config)

    return config


def parse_cli_arguments(argv: Union[list[str], None] = None) -> dict:
    """
    Parse command-line arguments saja, tanpa merge dengan ENV variables.

    Args:
        argv (list[str], optional): Argument list untuk di-parse.
                                    Jika None, gunakan sys.argv[1:].

    Returns:
        dict: Hanya nilai yang diset via CLI (nilai None jika tidak diset):
            - files (list[str] | None): List file paths
            - folder (str | None): Folder path
            - max_size (int | None): Ukuran maksimal dalam bytes
            - log_level (str | None): Level logging
            - recursive (bool): Flag rekursif
            - interactive (bool): Flag mode interaktif
    """
    parser = argparse.ArgumentParser(
        prog="text-file-breaker",
        description="Memecah file .txt besar menjadi bagian-bagian lebih kecil.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Contoh penggunaan:\n"
            "  python main.py file1.txt file2.txt\n"
            "  python main.py --folder=/path/to/folder --max-size=102400\n"
            "  python main.py --folder=./docs --recursive\n"
            "  python main.py --interactive\n"
        ),
    )

    # Argumen posisional: file-file input (opsional)
    parser.add_argument(
        "files",
        nargs="*",
        metavar="FILE",
        help="Satu atau beberapa file .txt yang akan dipecah",
    )

    # Opsi folder
    parser.add_argument(
        "--folder",
        metavar="PATH",
        default=None,
        help="Folder yang berisi file .txt untuk diproses",
    )

    # Opsi ukuran maksimal
    parser.add_argument(
        "--max-size",
        metavar="BYTES",
        type=_parse_positive_int,
        default=None,
        dest="max_size",
        help=f"Ukuran maksimal per bagian dalam bytes (default: {DEFAULT_MAX_FILE_SIZE})",
    )

    # Opsi log level
    parser.add_argument(
        "--log-level",
        metavar="LEVEL",
        choices=VALID_LOG_LEVELS,
        default=None,
        dest="log_level",
        help=f"Level logging: {', '.join(VALID_LOG_LEVELS)} (default: {DEFAULT_LOG_LEVEL})",
    )

    # Opsi rekursif
    parser.add_argument(
        "--recursive",
        action="store_true",
        default=False,
        help="Scan folder secara rekursif (hanya berlaku dengan --folder)",
    )

    # Opsi mode interaktif
    parser.add_argument(
        "--interactive",
        action="store_true",
        default=False,
        help="Jalankan dalam mode interaktif (prompt untuk input)",
    )

    # Tangkap SystemExit dari argparse (misal: tipe argument salah, choices tidak valid)
    # dan konversi ke ConfigError agar error handling di atas konsisten.
    try:
        args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    except SystemExit as exc:
        # argparse sudah print pesan error ke stderr; kita raise ConfigError
        raise ConfigError(
            f"Argument CLI tidak valid (lihat pesan di atas untuk detail)"
        ) from exc

    return {
        "files": args.files if args.files else None,
        "folder": args.folder,
        "max_size": args.max_size,
        "log_level": args.log_level,
        "recursive": args.recursive,
        "interactive": args.interactive,
    }


def load_env_variables() -> dict:
    """
    Muat environment variables yang relevan untuk konfigurasi aplikasi.

    Membaca variabel:
        - MAX_FILE_SIZE: Ukuran maksimal file dalam bytes
        - LOG_LEVEL: Level logging

    Returns:
        dict: ENV values yang tersedia (hanya key yang ada di environment):
            - max_size (int | None)
            - log_level (str | None)
    """
    env_config: dict = {}

    # Baca MAX_FILE_SIZE
    raw_max_size = os.getenv("MAX_FILE_SIZE")
    if raw_max_size is not None:
        try:
            env_config["max_size"] = _parse_positive_int(raw_max_size)
        except argparse.ArgumentTypeError as exc:
            raise ConfigError(
                f"Nilai MAX_FILE_SIZE di environment tidak valid: {raw_max_size!r} — {exc}"
            ) from exc

    # Baca LOG_LEVEL
    raw_log_level = os.getenv("LOG_LEVEL")
    if raw_log_level is not None:
        normalized = raw_log_level.strip().lower()
        if normalized in VALID_LOG_LEVELS:
            env_config["log_level"] = normalized

    return env_config


def validate_config(config: dict) -> bool:
    """
    Validasi semua nilai dalam config dict.

    Args:
        config (dict): Config dict yang akan divalidasi

    Returns:
        bool: True jika semua validasi lulus

    Raises:
        ConfigError: Jika ada nilai config yang tidak valid
    """
    # Validasi max_size
    max_size = config.get("max_size")
    if max_size is not None:
        if not isinstance(max_size, int) or max_size <= 0:
            raise ConfigError(
                f"max_size harus berupa integer positif, bukan: {max_size!r}"
            )
        if max_size > MAX_REASONABLE_FILE_SIZE:
            raise ConfigError(
                f"max_size ({max_size:,} bytes) melebihi batas wajar 10 GB"
            )

    # Validasi log_level
    log_level = config.get("log_level")
    if log_level is not None and log_level not in VALID_LOG_LEVELS:
        raise ConfigError(
            f"log_level tidak valid: {log_level!r}. "
            f"Pilihan yang valid: {', '.join(VALID_LOG_LEVELS)}"
        )

    # Validasi input_mode dan input_paths (khusus mode non-interaktif)
    input_mode = config.get("input_mode")
    input_paths = config.get("input_paths", [])

    if input_mode in ("files", "folder") and not input_paths:
        raise ConfigError(
            f"input_paths tidak boleh kosong untuk mode '{input_mode}'"
        )

    return True


# ─── Helper functions ─────────────────────────────────────────────────────────


def _load_dotenv_file() -> None:
    """
    Muat file .env dari direktori kerja saat ini.
    Tidak error jika file .env tidak ditemukan.
    """
    env_path = Path.cwd() / ".env"
    if env_path.is_file():
        load_dotenv(dotenv_path=env_path, override=False)  # CLI/existing env menang


def _merge_config(cli_args: dict, env_vars: dict) -> dict:
    """
    Gabungkan CLI args, ENV vars, dan defaults dengan prioritas yang benar.

    Prioritas: CLI args > ENV vars > default values

    Args:
        cli_args (dict): Hasil dari parse_cli_arguments()
        env_vars (dict): Hasil dari load_env_variables()

    Returns:
        dict: Config yang sudah digabungkan dan dinormalisasi
    """
    # Tentukan max_size: CLI > ENV > default
    max_size = (
        cli_args.get("max_size")
        or env_vars.get("max_size")
        or DEFAULT_MAX_FILE_SIZE
    )

    # Tentukan log_level: CLI > ENV > default
    log_level = (
        cli_args.get("log_level")
        or env_vars.get("log_level")
        or DEFAULT_LOG_LEVEL
    )

    # Tentukan input_mode dan input_paths dari CLI args
    input_mode, input_paths = _determine_input_mode(cli_args)

    return {
        "input_mode": input_mode,
        "input_paths": input_paths,
        "max_size": max_size,
        "log_level": log_level,
        "recursive": cli_args.get("recursive", False),
    }


def _determine_input_mode(cli_args: dict) -> tuple[str, list[str]]:
    """
    Tentukan mode input dan daftar path dari parsed CLI args.

    Args:
        cli_args (dict): Hasil dari parse_cli_arguments()

    Returns:
        tuple[str, list[str]]: (input_mode, input_paths)
    """
    # Mode interaktif: flag --interactive atau tidak ada input sama sekali
    if cli_args.get("interactive"):
        return ("interactive", [])

    has_files = bool(cli_args.get("files"))
    has_folder = bool(cli_args.get("folder"))

    if has_files and not has_folder:
        return ("files", list(cli_args["files"]))

    if has_folder and not has_files:
        return ("folder", [cli_args["folder"]])

    if has_files and has_folder:
        # Files dan folder keduanya diberikan: files mengambil prioritas
        return ("files", list(cli_args["files"]))

    # Tidak ada input sama sekali: masuk ke mode interaktif
    return ("interactive", [])


def _parse_positive_int(value: str) -> int:
    """
    Parse string menjadi integer positif untuk argparse validator.

    Args:
        value (str): Nilai string yang akan di-parse

    Returns:
        int: Nilai integer positif

    Raises:
        argparse.ArgumentTypeError: Jika nilai tidak valid atau tidak positif
    """
    try:
        int_value = int(value)
    except (ValueError, TypeError):
        raise argparse.ArgumentTypeError(
            f"Harus berupa integer, bukan: {value!r}"
        )

    if int_value <= 0:
        raise argparse.ArgumentTypeError(
            f"Harus berupa integer positif (> 0), bukan: {int_value}"
        )

    return int_value
