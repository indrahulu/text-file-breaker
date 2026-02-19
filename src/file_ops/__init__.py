"""
Package file_ops — operasi file untuk Text File Breaker.

Mengekspos fungsi publik dari sub-modul:
- reader  : membaca file teks
- writer  : menulis file teks (termasuk atomic write)
- lister  : listing dan validasi file .txt
"""

from .lister import list_txt_files, validate_file_path
from .reader import get_file_size_bytes, read_text_file
from .writer import write_file_atomic, write_text_file

__all__ = [
    "read_text_file",
    "get_file_size_bytes",
    "write_text_file",
    "write_file_atomic",
    "list_txt_files",
    "validate_file_path",
]
