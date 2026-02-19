"""
Modul antarmuka command-line untuk Text File Breaker.

Bertanggung jawab untuk:
- Prompt interaktif kepada pengguna (mode interaktif)
- Validasi input dari pengguna
- Pemisahan tanggung jawab: modul ini TIDAK melakukan merge config
"""

from pathlib import Path
from typing import Callable, Optional

from src.exceptions import InteractiveInputError

# ─── Konstanta ────────────────────────────────────────────────────────────────

VALID_LOG_LEVELS: list[str] = ["quiet", "normal", "verbose"]
DEFAULT_MAX_SIZE: int = 51200   # 50 KB
DEFAULT_LOG_LEVEL: str = "normal"


# ─── Fungsi utama ─────────────────────────────────────────────────────────────


def prompt_for_input_method() -> tuple[str, list[str]]:
    """
    Tanya pengguna untuk memilih metode input (file tunggal/jamak atau folder).

    Returns:
        tuple[str, list[str]]: (input_mode, input_paths)
            - input_mode: 'files' atau 'folder'
            - input_paths: list path yang diberikan pengguna

    Raises:
        InteractiveInputError: Jika pengguna tidak memberikan path yang valid
    """
    print("\nPilih metode input:")
    print("  1. File tunggal atau beberapa file")
    print("  2. Scan seluruh folder")

    # Tanya pilihan (1 atau 2)
    def _validate_menu(value: str) -> bool:
        return value in ("1", "2")

    choice = prompt_from_user(
        "Pilihan (1/2)",
        default="1",
        validator=_validate_menu,
    )

    if choice == "1":
        return _prompt_for_files()
    else:
        return _prompt_for_folder()


def prompt_for_config() -> dict:
    """
    Tanya pengguna untuk konfigurasi max_size dan log_level.

    Returns:
        dict: Konfigurasi dengan keys:
            - max_size (int): Ukuran maksimal per bagian dalam bytes
            - log_level (str): 'quiet', 'normal', atau 'verbose'
    """
    print("\nKonfigurasi pemecahan file:")

    # Tanya max_size
    def _validate_max_size(value: str) -> bool:
        try:
            return int(value) > 0
        except (ValueError, TypeError):
            return False

    raw_size = prompt_from_user(
        f"Ukuran maksimal per bagian dalam bytes",
        default=str(DEFAULT_MAX_SIZE),
        validator=_validate_max_size,
    )
    max_size = int(raw_size)

    # Tanya log_level
    level_options = "/".join(VALID_LOG_LEVELS)

    def _validate_log_level(value: str) -> bool:
        return value.strip().lower() in VALID_LOG_LEVELS

    raw_level = prompt_from_user(
        f"Level logging ({level_options})",
        default=DEFAULT_LOG_LEVEL,
        validator=_validate_log_level,
    )
    log_level = raw_level.strip().lower()

    return {
        "max_size": max_size,
        "log_level": log_level,
    }


def prompt_from_user(
    prompt: str,
    default: Optional[str] = None,
    validator: Optional[Callable[[str], bool]] = None,
) -> str:
    """
    Minta input dari pengguna dengan validasi opsional.

    Menampilkan prompt dengan nilai default (jika ada) dan terus
    meminta input hingga validasi lulus.

    Args:
        prompt (str): Teks pertanyaan yang ditampilkan kepada pengguna
        default (str, optional): Nilai default jika pengguna langsung tekan Enter
        validator (Callable, optional): Fungsi validator; menerima str, return bool

    Returns:
        str: Input yang sudah divalidasi
    """
    default_hint = f" [{default}]" if default is not None else ""
    display_prompt = f"{prompt}{default_hint}: "

    while True:
        try:
            raw = input(display_prompt).strip()
        except (EOFError, KeyboardInterrupt):
            # Ctrl+C atau EOF: gunakan default jika ada, atau raise
            if default is not None:
                print()
                return default
            raise InteractiveInputError("Input dibatalkan oleh pengguna")

        # Jika kosong dan ada default, pakai default
        if not raw and default is not None:
            return default

        # Jika kosong dan tidak ada default, minta lagi
        if not raw:
            print("  Input tidak boleh kosong. Silakan coba lagi.")
            continue

        # Jalankan validator jika ada
        if validator is not None:
            if not validator(raw):
                print(f"  Input tidak valid: {raw!r}. Silakan coba lagi.")
                continue

        return raw


# ─── Helper internal ─────────────────────────────────────────────────────────


def _prompt_for_files() -> tuple[str, list[str]]:
    """
    Minta pengguna memasukkan satu atau lebih path file .txt.

    Returns:
        tuple[str, list[str]]: ('files', [path1, path2, ...])

    Raises:
        InteractiveInputError: Jika tidak ada path valid yang diberikan
    """
    print("\nMasukkan path file .txt (pisahkan dengan koma untuk beberapa file).")
    print("Contoh: C:\\dok\\file1.txt, C:\\dok\\file2.txt")

    raw_paths = prompt_from_user("Path file")
    paths = [p.strip().strip('"').strip("'") for p in raw_paths.split(",")]
    paths = [p for p in paths if p]   # buang string kosong

    if not paths:
        raise InteractiveInputError("Tidak ada path file yang diberikan")

    # Validasi minimal: cek apakah path-path tersebut terlihat seperti file .txt
    valid_paths: list[str] = []
    invalid_paths: list[str] = []

    for p in paths:
        path_obj = Path(p)
        if path_obj.suffix.lower() != ".txt":
            print(f"  Peringatan: '{path_obj.name}' bukan file .txt, di-skip")
            invalid_paths.append(p)
        elif not path_obj.exists():
            print(f"  Peringatan: '{p}' tidak ditemukan, tetap dimasukkan ke daftar")
            valid_paths.append(p)
        else:
            valid_paths.append(p)

    # Jika semua gagal tapi ada yang masuk daftar karena eksistensi dilewati
    if not valid_paths and invalid_paths:
        raise InteractiveInputError(
            "Tidak ada path file .txt yang valid diberikan"
        )

    # Jika tidak ada satupun yang diproses, raise
    if not valid_paths:
        raise InteractiveInputError("Tidak ada path file yang valid")

    return ("files", valid_paths)


def _prompt_for_folder() -> tuple[str, list[str]]:
    """
    Minta pengguna memasukkan path folder dan opsi rekursif.

    Returns:
        tuple[str, list[str]]: ('folder', [folder_path])
            Catatan: recursive flag disimpan di config terpisah.

    Raises:
        InteractiveInputError: Jika folder tidak valid
    """
    print("\nMasukkan path folder yang akan di-scan.")

    raw_folder = prompt_from_user("Path folder")
    folder = raw_folder.strip().strip('"').strip("'")

    if not folder:
        raise InteractiveInputError("Path folder tidak boleh kosong")

    folder_path = Path(folder)
    if not folder_path.exists():
        print(f"  Peringatan: folder '{folder}' tidak ditemukan")
    elif not folder_path.is_dir():
        raise InteractiveInputError(f"Path bukan folder: {folder!r}")

    return ("folder", [folder])


def prompt_for_recursive() -> bool:
    """
    Tanya pengguna apakah scan folder harus dilakukan secara rekursif.

    Returns:
        bool: True jika rekursif, False jika tidak
    """
    def _validate_yn(value: str) -> bool:
        return value.strip().lower() in ("y", "n", "ya", "tidak", "yes", "no")

    answer = prompt_from_user(
        "Scan sub-folder secara rekursif? (y/n)",
        default="n",
        validator=_validate_yn,
    )
    return answer.strip().lower() in ("y", "ya", "yes")
