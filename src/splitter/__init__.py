"""
Package splitter untuk Text File Breaker.

Menyediakan fungsi-fungsi untuk memecah file teks besar menjadi
beberapa bagian dengan mempertahankan integritas kata dan baris.
"""

from .line_handler import split_by_line_boundaries
from .splitter import calculate_part_filename, split_file
from .word_handler import split_line_by_words, validate_word_sizes

__all__ = [
    "split_file",
    "calculate_part_filename",
    "split_by_line_boundaries",
    "split_line_by_words",
    "validate_word_sizes",
]
