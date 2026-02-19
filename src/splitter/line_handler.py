"""
Modul penanganan batas baris untuk Text File Breaker.

Bertanggung jawab untuk memecah list of lines menjadi chunks
tanpa memotong baris di tengah, berdasarkan batas ukuran maksimal.
"""

from typing import Union


def split_by_line_boundaries(
    lines: list[str], max_size: int
) -> list[list[str]]:
    """
    Pecah list of lines menjadi beberapa chunks tanpa memotong baris.

    Setiap chunk tidak akan melebihi max_size bytes (UTF-8 encoded).
    Setiap baris selalu dipertahankan utuh — tidak pernah dipotong.

    Jika satu baris sendiri sudah melebihi max_size, baris tersebut
    tetap dimasukkan sebagai chunk tersendiri (satu chunk = satu baris
    panjang). Penanganan lebih lanjut dilakukan oleh word_handler.

    Args:
        lines (list[str]): List of lines (boleh mengandung atau tanpa '\\n')
        max_size (int): Batas ukuran maksimal per chunk dalam bytes

    Returns:
        list[list[str]]: List of chunks, di mana setiap chunk adalah
                         list of lines yang total ukurannya <= max_size
                         (kecuali jika satu baris sendiri > max_size)
    """
    if not lines:
        return []

    chunks: list[list[str]] = []
    current_chunk: list[str] = []
    current_size: int = 0

    for line in lines:
        line_size = _get_byte_size(line)

        # Kasus khusus: satu baris sendiri sudah melebihi max_size
        # Masukkan ke chunk sendiri agar word_handler bisa menanganinya
        if line_size > max_size:
            # Simpan chunk saat ini jika tidak kosong
            if current_chunk:
                chunks.append(current_chunk)
                current_chunk = []
                current_size = 0
            # Baris oversized sebagai chunk tunggal
            chunks.append([line])
            continue

        # Cek apakah baris ini muat di chunk saat ini
        if current_size + line_size <= max_size:
            current_chunk.append(line)
            current_size += line_size
        else:
            # Chunk saat ini penuh, mulai chunk baru
            if current_chunk:
                chunks.append(current_chunk)
            current_chunk = [line]
            current_size = line_size

    # Tambahkan chunk terakhir jika tidak kosong
    if current_chunk:
        chunks.append(current_chunk)

    return chunks


def _get_byte_size(text: str) -> int:
    """
    Hitung ukuran string dalam bytes menggunakan UTF-8 encoding.

    Args:
        text (str): String yang akan dihitung ukurannya

    Returns:
        int: Ukuran dalam bytes
    """
    return len(text.encode("utf-8"))
