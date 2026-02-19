"""
Custom exception classes untuk Text File Breaker.

Menyediakan hierarki exception yang semantik sehingga setiap
modul dapat menangkap error secara granular sesuai konteksnya.
"""


class FileBreakerError(Exception):
    """
    Base exception untuk semua error dalam aplikasi Text File Breaker.

    Semua custom exception harus mewarisi class ini agar
    penanganan error tingkat atas dapat dilakukan secara seragam.
    """


class ConfigError(FileBreakerError):
    """
    Exception untuk kegagalan parsing atau validasi konfigurasi.

    Digunakan oleh: src/config.py

    Contoh kondisi:
        - max_size bukan angka positif
        - log_level tidak valid
        - File input tidak ditemukan saat validasi config
    """


class FileOperationError(FileBreakerError):
    """
    Exception untuk kegagalan operasi file I/O.

    Digunakan oleh: src/file_ops/reader.py, src/file_ops/writer.py

    Contoh kondisi:
        - Permission denied saat membaca atau menulis file
        - Encoding error saat membaca konten file
        - File tidak ditemukan saat operasi I/O
    """


class SplittingError(FileBreakerError):
    """
    Exception untuk kegagalan logic pemecahan file.

    Digunakan oleh: src/splitter/splitter.py

    Contoh kondisi:
        - Kata tunggal melebihi max_size
        - Internal logic error saat proses splitting
    """


class InteractiveInputError(FileBreakerError):
    """
    Exception untuk input yang tidak valid dalam mode interaktif.

    Digunakan oleh: src/cli.py (interactive prompts)

    Contoh kondisi:
        - Path file yang diinput tidak valid
        - Nilai max_size yang diinput bukan angka
    """
