"""
Modul penanganan batas kata untuk Text File Breaker.

Bertanggung jawab untuk memecah satu baris panjang menjadi beberapa
word chunks, serta memvalidasi apakah semua kata dalam baris masih
dalam batas ukuran yang diperbolehkan.
"""


def split_line_by_words(
    line: str, max_size: int
) -> tuple[list[str], bool]:
    """
    Coba pecah satu baris menjadi beberapa word chunks.

    Memecah baris berdasarkan batas kata (whitespace). Jika ada satu
    kata yang ukurannya sendiri melebihi max_size, fungsi ini akan
    langsung mengembalikan kegagalan tanpa hasil.

    Catatan: Spacing asli tidak dipreserve — kata-kata disambung ulang
    dengan single space. Ini adalah tradeoff yang acceptable karena
    word-split hanya digunakan sebagai fallback untuk baris yang sangat
    panjang, bukan kasus normal.

    Args:
        line (str): Satu baris teks yang akan dipecah
        max_size (int): Ukuran maksimal per chunk dalam bytes

    Returns:
        tuple[list[str], bool]: Pasangan (chunks, success) di mana:
            - chunks (list[str]): List of word chunks (kosong jika gagal)
            - success (bool): True jika berhasil, False jika ada kata > max_size
    """
    # Pecah berdasarkan whitespace (handle spasi, tab, multiple spaces)
    words = line.split()

    if not words:
        # Baris kosong atau hanya whitespace
        return ([line], True)

    chunks: list[str] = []
    current_chunk: str = ""

    for word in words:
        word_size = _get_byte_size(word)

        # Satu kata saja sudah melebihi max_size — tidak bisa diproses
        if word_size > max_size:
            return ([], False)

        if not current_chunk:
            # Chunk kosong, mulai dengan kata ini
            current_chunk = word
        else:
            # Hitung ukuran jika kata ini ditambahkan (+ 1 byte untuk spasi)
            tentative_size = _get_byte_size(current_chunk) + 1 + word_size

            if tentative_size <= max_size:
                # Kata muat di chunk saat ini
                current_chunk += " " + word
            else:
                # Chunk penuh, simpan dan mulai chunk baru
                chunks.append(current_chunk + "\n")
                current_chunk = word

    # Tambahkan chunk terakhir
    if current_chunk:
        chunks.append(current_chunk + "\n")

    return (chunks, True)


def validate_word_sizes(line: str, max_size: int) -> bool:
    """
    Periksa apakah semua kata dalam baris berukuran <= max_size.

    Digunakan untuk preview sebelum mencoba split, tanpa melakukan
    operasi split yang sebenarnya.

    Args:
        line (str): Baris teks yang akan diperiksa
        max_size (int): Ukuran maksimal per kata dalam bytes

    Returns:
        bool: True jika semua kata OK (semuanya <= max_size),
              False jika ada minimal satu kata yang melebihi max_size
    """
    words = line.split()

    for word in words:
        if _get_byte_size(word) > max_size:
            return False

    return True


def _get_byte_size(text: str) -> int:
    """
    Hitung ukuran string dalam bytes menggunakan UTF-8 encoding.

    Args:
        text (str): String yang akan dihitung ukurannya

    Returns:
        int: Ukuran dalam bytes
    """
    return len(text.encode("utf-8"))
