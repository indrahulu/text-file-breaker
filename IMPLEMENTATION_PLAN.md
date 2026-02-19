# Text File Breaker - Implementation Plan

## Overview
Aplikasi Python yang memecah file `.txt` besar (>50KB) menjadi bagian-bagian lebih kecil dengan mempertahankan integritas kata dan baris. Mendukung input file tunggal, multiple files, atau seluruh folder dengan konfigurasi ukuran maksimal via CLI argument (priority) atau `.env` file. File hasil pecahan disimpan di folder yang sama dengan file asli, dan file asli tidak dihapus.

---

## Project Structure

```
d:\python\text-file-breaker\
├── main.py                      # Entry point aplikasi
├── .env.example                 # Template konfigurasi environment
├── requirements.txt             # Dependencies
├── README.md                    # Dokumentasi pengguna
├── IMPLEMENTATION_PLAN.md       # File ini
│
├── src/
│   ├── __init__.py
│   ├── config.py               # Parse CLI args & env vars
│   ├── exceptions.py           # Custom exception classes
│   ├── logger.py               # Setup logging & progress reporting
│   │
│   ├── file_ops/               # File operations module
│   │   ├── __init__.py
│   │   ├── reader.py           # Baca file dengan UTF-8
│   │   ├── writer.py           # Tulis file dengan atomic write
│   │   └── lister.py           # List & validasi files
│   │
│   ├── splitter/               # File splitting module
│   │   ├── __init__.py
│   │   ├── splitter.py         # Core splitting logic
│   │   ├── word_handler.py     # Word boundary handling
│   │   └── line_handler.py     # Line boundary handling
│   │
│   ├── cli.py                  # Command-line interface & parsing
│   └── app.py                  # Application orchestration logic
│
└── tests/
    ├── __init__.py
    ├── test_splitter.py        # Unit tests untuk splitter
    ├── test_file_handler.py    # Unit tests untuk file operations
    ├── test_config.py          # Unit tests untuk config loading
    ├── test_cli.py             # Unit tests untuk CLI parsing & interactive prompts
    └── test_app.py             # Integration tests untuk app orchestration & exit codes
```

---

## Code Organization Principles

### Modular Architecture
- **Single Responsibility**: Setiap file/module memiliki satu tanggung jawab utama
- **File Size**: Idealnya setiap file tidak melebihi 200-300 baris kode. Jika lebih, pisahkan ke file terpisah
- **Function Size**: Fungsi sebaiknya tidak lebih dari 50 baris. Jika lebih, breakdown menjadi smaller functions
- **Avoid God Objects**: Hindari class atau module yang menghandle terlalu banyak hal

### Module Organization
- **`file_ops/`**: Menangani semua operasi file (read, write, list)
- **`splitter/`**: Menangani logic splitting file (core, word handling, line handling)
- **`cli.py`**: Pure interface layer untuk parse arguments
- **`app.py`**: Orchestration layer yang koordinasi antar modules
- **`config.py`**: Configuration loading (CLI + ENV vars)
- **`logger.py`**: Logging dan progress reporting

### Code Quality & Readability
- **Naming Convention**: 
  - Functions: `snake_case`, descriptive names (e.g., `split_file_at_boundaries()`)
  - Variables: `snake_case`, meaningful names
  - Constants: `UPPER_SNAKE_CASE`
  - Classes: `PascalCase`
- **Documentation**: 
  - Docstring untuk semua public functions dengan format: ```
    """
    Deskripsi singkat dalam Bahasa Indonesia.
    
    Args:
        param1 (type): Deskripsi param1
        param2 (type): Deskripsi param2
    
    Returns:
        type: Deskripsi return value
    
    Raises:
        ExceptionType: Kondisi exception
    """
    ```
  - Inline comments dalam Bahasa Indonesia untuk logic kompleks
- **Minimal Redundancy**: Hindari code duplication, gunakan helper functions
- **Type Hints**: Gunakan Python type hints untuk clarity
  - Input path parameters: `Union[str, Path]` untuk flexibility (terima keduanya)
  - Output/return path values: selalu `Path` object untuk consistency
  - Contoh: `def read_text_file(filepath: Union[str, Path]) -> str`

---

## Cross-Platform Considerations

### File Path Handling
- **Use `pathlib.Path`**: Semua path operations gunakan `pathlib.Path` (automatic cross-platform)
  ```python
  from pathlib import Path
  
  # Bukan: "/path/to/file" atau "C:\\path\\to\\file"
  # Gunakan: Path("path") / "to" / "file"
  ```

### Line Ending Handling
- **UTF-8 with Universal Newline**: Open file dengan mode `'r'` (automatic `\n` normalization)
- **Write Consistent**: Selalu tulis dengan `\n` (Python automatic convert ke OS-specific)
- **Tidak hardcode `\r\n` atau `\n`**: Let Python handle it

### Environment Variables
- **Case-Sensitive on Linux, Case-Insensitive on Windows**: Gunakan consistent uppercase names
  ```python
  MAX_FILE_SIZE = os.getenv('MAX_FILE_SIZE', '51200')
  ```

### Temporary Files
- **Use `tempfile` module**: Automatically handle `/tmp` (Linux) dan `%TEMP%` (Windows)
  ```python
  import tempfile
  with tempfile.NamedTemporaryFile(mode='w', delete=False) as tmp:
      tmp.write(content)
  ```

### Line Ending in Files
```python
# Ketika baca file
lines = file_content.splitlines(keepends=True)  # Preserve line endings

# Ketika tulis file
file.write(content)  # Python handle newline conversion automatically
```

---

## Progress Reporting Guidelines

### Log Levels Integration
- **`quiet`**: Hanya error dan final summary
- **`normal`**: Info messages dan summary (default)
- **`verbose`**: Detailed progress untuk setiap file, step-by-step operations

### Progress Output Examples

**Quiet Mode:**
```
Processing 3 files...
Completed: 2 files successfully, 1 file skipped
```

**Normal Mode (default):**
```
Processing 3 files...
OK file1.txt (45 KB, no split needed)
OK file2.txt (150 KB split to 3 parts)
SKIP file3.txt (word exceeded max size)
Summary: 2 success, 1 skipped
```

**Verbose Mode:**
```
Processing 3 files...
[1/3] Processing: file1.txt (45 KB)
      Size check: 45 KB < 50 KB, no split needed
      
[2/3] Processing: file2.txt (150 KB)
      Reading file... OK
      Calculating split points... 3 parts needed
      Part 1: Writing file2 - part 01.txt (50 KB)... OK
      Part 2: Writing file2 - part 02.txt (50 KB)... OK
      Part 3: Writing file2 - part 03.txt (50 KB)... OK
      
[3/3] Processing: file3.txt (70 KB)
      Reading file... OK
      Splitting at line boundaries... OK
      Splitting at word boundaries... FAIL (word > 50 KB)
      SKIPPED: Word length exceeds max size
      
Summary: 2 success, 1 skipped, 0 error
```

### Output Format Guidelines
- **No emoji**: Plain text output
- **Status prefix**: `OK`, `SKIP`, `ERROR` untuk quick scan
- **Clear messages**: Pesan harus jelas, tidak ambiguous
- **Consistent formatting**: Indentation dan spacing konsisten

---

## Code Style Guide

### Python Style
- **PEP 8 Compliance**: Follow standard Python style guide
- **Line Length**: Max 88 characters (supported by most formatters)
- **Imports**: Organize imports:
  ```python
  # Standard library
  import os
  import sys
  from pathlib import Path
  
  # Third-party
  from dotenv import load_dotenv
  
  # Local imports
  from src.logger import get_logger
  from src.config import load_config
  ```

### Documentation Language
- **Code comments**: Bahasa Indonesia
- **Docstrings**: Bahasa Indonesia dengan format structured
- **Library names, keywords, types**: Keep in English (e.g., `UTF-8`, `byte`, `Path`)
- **Variable/function names**: Keep in English (e.g., `max_file_size`, `split_file()`)

### Example Code
```python
def split_file_by_size(filepath: str, max_size: int) -> dict:
    """
    Memecah file teks menjadi beberapa bagian berdasarkan ukuran maksimal.
    
    Args:
        filepath (str): Path ke file yang akan dipecah
        max_size (int): Ukuran maksimal per bagian dalam bytes
    
    Returns:
        dict: Hasil pemecahan dengan keys: status, parts_created, part_files, error
    
    Raises:
        FileNotFoundError: Jika file tidak ditemukan
        IOError: Jika error saat membaca/menulis file
    """
    # Baca file dengan enkoding UTF-8
    try:
        file_path = Path(filepath)
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        return {'status': 'error', 'error': f'File tidak ditemukan: {filepath}'}
    
    # Cek ukuran file
    if len(content.encode('utf-8')) <= max_size:
        return {'status': 'no_split_needed', 'original_size': len(content.encode('utf-8'))}
    
    # ... logic splitting ...
    
    return {
        'status': 'success',
        'parts_created': part_count,
        'part_files': [str(p) for p in part_paths]
    }
```

---

## Detailed Implementation Steps

### Step 1: Setup Project Structure

**Actions:**
- Create directories: `src/`, `tests/`
- Initialize `__init__.py` files
- Create `requirements.txt` dengan minimal dependencies:
  ```
  python-dotenv==1.0.1
  ```

### Step 2: Implement Configuration System (`src/config.py`)

**Responsibilities:**
- Parse CLI arguments menggunakan `argparse`
- Load environment variables dari `.env` file menggunakan `python-dotenv`
- Merge config dengan precedence: **CLI args > ENV vars > defaults**
- Validate semua config values
- Return normalized config dict

**Default Values:**
```python
DEFAULT_MAX_FILE_SIZE = 51200  # 50KB
DEFAULT_LOG_LEVEL = 'normal'
VALID_LOG_LEVELS = ['quiet', 'normal', 'verbose']
```

**Functions:**

#### `load_config() -> dict`
Merge CLI args, ENV vars, dan defaults dengan proper precedence.

**Output:**
```python
{
    'input_mode': 'files' | 'folder' | 'interactive',
    'input_paths': list[str],  # Bisa file paths atau folder paths
    'max_size': int,           # bytes
    'log_level': str,          # 'quiet', 'normal', atau 'verbose'
    'recursive': bool,         # Untuk folder scan
}
```

**Logic:**
```python
# 1. Load .env file (optional, gunakan load_dotenv())
# 2. Parse CLI arguments via parse_cli_arguments()
# 3. Merge dengan priority: CLI > ENV > defaults
# 4. Validate merged config
# 5. Return config dict
```

#### `parse_cli_arguments(argv: list[str] = None) -> dict`
Parse command-line arguments only (tanpa merge dengan ENV).

**Supported Arguments:**
```bash
# Positional
python main.py file1.txt file2.txt     # Specific files (input_mode='files')

# Options
--folder=PATH              # Folder path (input_mode='folder')
--max-size=BYTES           # Max file size (default: 51200)
--log-level=LEVEL          # quiet | normal | verbose (default: normal)
--recursive                # Recursive folder scan
--interactive              # Interactive mode (prompt user)
-h, --help                 # Show help message
```

**Output:** dict dengan parsed args (hanya CLI values, belum merge ENV)

#### `load_env_variables() -> dict`
Load environment variables dari `.env` file.

**Output:** dict dengan keys: `MAX_FILE_SIZE`, `LOG_LEVEL` (atau empty dict jika .env tidak ada)

#### `validate_config(config: dict) -> bool`
Validate config values. Raise exception jika invalid.

**Validations:**
- `max_size` harus > 0 dan reasonable (< 10GB)
- `log_level` harus dalam `['quiet', 'normal', 'verbose']`
- `input_paths` tidak boleh empty (untuk non-interactive mode)
- Paths harus accessible

**Raises:** `ConfigError` jika ada validation failure

---

### Step 2.5: Implement Exception Classes (`src/exceptions.py`)

**Responsibilities:**
- Define custom exception classes untuk semantic error handling
- Provide clear error messages
- Enable granular exception catching di berbagai modules

**Exception Hierarchy:**
```python
FileBreakerError (base)           # Base exception untuk aplikasi
├── ConfigError                   # Config parsing/validation failed
├── FileOperationError            # File I/O errors (read, write, list)
├── SplittingError                # Splitting logic errors
└── InteractiveInputError         # Interactive input validation failed
```

**Classes:**

#### `FileBreakerError(Exception)`
Base exception class. Inherit semua custom exceptions dari ini.

#### `ConfigError(FileBreakerError)`
Raised ketika config parsing atau validation gagal.
- Used by: `src/config.py`
- Examples: invalid max_size, invalid log_level, file not found

#### `FileOperationError(FileBreakerError)`
Raised ketika file I/O operations gagal.
- Used by: `src/file_ops/reader.py`, `src/file_ops/writer.py`
- Examples: permission denied, encoding error, file not found

#### `SplittingError(FileBreakerError)`
Raised ketika splitting logic encounter error.
- Used by: `src/splitter/splitter.py`
- Examples: word > max_size, internal logic error

#### `InteractiveInputError(FileBreakerError)`
Raised ketika interactive input tidak valid.
- Used by: `src/cli.py` (interactive prompts)
- Examples: invalid file path, invalid max_size input

---

### Step 3: Implement Logger (`src/logger.py`)

**Responsibilities:**
- Initialize logger dengan level yang dapat dikonfigurasi
- Output ke console dengan format yang jelas
- Support 3 levels: `quiet` (error only), `normal` (info + error), `verbose` (debug + info + error)
- Integrate progress reporting sesuai log level

**Functions:**

#### `get_logger(level: str = 'normal') -> Logger`
Initialize dan return logger instance dengan level tertentu.

#### `log_error(message: str) -> None`
Log error message (all levels).

#### `log_info(message: str) -> None`
Log info message (normal & verbose levels).

#### `log_verbose(message: str) -> None`
Log verbose message (verbose level only).

#### `log_progress(current: int, total: int, filename: str, status: str) -> None`
Report progress saat processing files. Format disesuaikan dengan log level:
- Quiet: tidak output
- Normal: `OK filename (size, status)` atau `SKIP filename (reason)`
- Verbose: `[n/total] Processing: filename...` dengan detail steps

#### `log_summary(total: int, success: int, skipped: int, error: int) -> None`
Report summary result di akhir. Output di semua levels.

**Output Format (Plain Text, No Emoji):**
```
Processing 3 files...
OK file1.txt (45 KB, no split needed)
OK file2.txt (150 KB split to 3 parts)
SKIP file3.txt (word exceeded max size)
Summary: 2 success, 1 skipped
```

**Logging Implementation Approach:**
- Simple function-based approach (KISS principle), bukan class-based
- Maintain global logger state di module level
- Thread-safe implementation menggunakan standard logging module
- All functions accept optional `logger` parameter untuk testability

---

### Step 4: Implement File Operations Module (`src/file_ops/`)

**Tanggung jawab keseluruhan**: Menangani semua operasi file I/O (read, write, list)

#### `file_ops/reader.py`

**Functions:**

##### `read_text_file(filepath: Union[str, Path]) -> str`
Baca file dengan UTF-8 encoding. Preserve line endings.
- Raise `FileNotFoundError` jika file tidak ada
- Raise `IOError` jika error saat read
- Return content sebagai string

##### `get_file_size_bytes(filepath: Union[str, Path]) -> int`
Return ukuran file dalam bytes.
- Gunakan byte-accurate calculation (UTF-8 encoded size)
- Raise `FileNotFoundError` jika file tidak ada

#### `file_ops/writer.py`

**Functions:**

##### `write_text_file(filepath: Union[str, Path], content: str, atomic: bool = True) -> None`
Tulis content ke file dengan UTF-8 encoding.
- Jika `atomic=True`: Gunakan temporary file + `os.replace()` (prevent corruption)
- Handle permission errors gracefully
- Raise `IOError` jika gagal

##### `write_file_atomic(filepath: Union[str, Path], content: str) -> None`
Helper function untuk atomic write operation menggunakan `os.replace()`.

**Implementation notes:**
- Buat `tempfile.NamedTemporaryFile` di direktori yang sama dengan target file
- Gunakan `os.replace(tmp_path, filepath)` bukan `os.rename()` — cross-platform safe dan atomic
- Jika target file sudah ada: log verbose `"Overwriting: <filename>"` sebelum replace
- Automatic cleanup temporary file jika terjadi error

#### `file_ops/lister.py`

**Functions:**

##### `list_txt_files(input_paths: list[Union[str, Path]], recursive: bool = False) -> list[Path]`
List semua .txt files dari berbagai input sources.

**Input:**
- `input_paths`: list of file paths atau folder paths
- `recursive`: jika True, scan folder recursively

**Output:**
- List of absolute Path objects ke semua .txt files yang valid
- Return empty list jika no files found

**Logic:**
```python
# Untuk setiap input_path:
# - Jika adalah file .txt: tambah ke result
# - Jika adalah folder: scan (recursive atau non-recursive)
# - Jika path tidak valid: skip dengan warn log
# Return sorted unique list
```

**Error Handling (Graceful):**
- File not found → skip (tidak raise exception)
- Permission denied → skip
- Invalid path → skip
- Log warning untuk setiap skip

##### `validate_file_path(filepath: Union[str, Path]) -> bool`
Validate apakah file path valid dan accessible.
- Check file exists
- Check readable permission
- Return True/False (no exception)

#### Module Init (`file_ops/__init__.py`)
Export public functions:
```python
from .reader import read_text_file, get_file_size_bytes
from .writer import write_text_file, write_file_atomic
from .lister import list_txt_files, validate_file_path

__all__ = [
    'read_text_file',
    'get_file_size_bytes',
    'write_text_file',
    'write_file_atomic',
    'list_txt_files',
    'validate_file_path',
]
```

---

### Step 5: Implement Splitter Module (`src/splitter/`)

**Tanggung jawab keseluruhan**: Menangani logic memecah file berdasarkan size constraints

#### `splitter/line_handler.py`

**Functions:**

##### `split_by_line_boundaries(lines: list[str], max_size: int) -> list[list[str]]`
Split lines menjadi chunks tanpa memotong line.

**Input:**
- `lines`: list of lines (with or without `\n`)
- `max_size`: max bytes per chunk

**Output:**
- list of chunks, dimana setiap chunk adalah list of lines
- Return setiap line intact (tidak dikecil)

**Logic:**
```python
# Accumulate lines ke buffer hingga mencapai max_size
# Hitung byte-size dengan UTF-8 encoding
# Jika menambah line berikutnya > max_size, start chunk baru
# Return list of chunks
```

#### `splitter/word_handler.py`

**Functions:**

##### `split_line_by_words(line: str, max_size: int) -> tuple[list[str], bool]`
Coba split satu line menjadi word chunks.

**Input:**
- `line`: single line of text
- `max_size`: max bytes per chunk

**Output:**
- `(chunks, success)` dimana:
  - `chunks`: list of word chunks
  - `success`: True jika berhasil (no word > max_size), False jika ada word > max_size

**Logic:**
```python
# Split line by whitespace (line.split() — handle spaces, tabs, consecutive spaces)
# Accumulate words ke buffer hingga mencapai max_size
# Jika single word > max_size: return ([], False)
# Else: return (chunks, True)
# Catatan: word-chunks dipisah dengan single space (spacing original tidak dipreserve,
#           ini adalah tradeoff yang acceptable karena word-split adalah fallback untuk
#           oversized lines, bukan normal case)
```

##### `validate_word_sizes(line: str, max_size: int) -> bool`
Check apakah semua words dalam line <= max_size.

**Output:**
- True jika all words OK, False jika ada word > max_size

#### `splitter/splitter.py`

**Functions:**

##### `split_file(filepath: Union[str, Path], max_size: int, logger) -> dict`
Main function untuk split satu file.

**Input:**
- `filepath`: path ke file
- `max_size`: max bytes per part
- `logger`: logger instance

**Output:**
```python
{
    'status': 'success' | 'no_split_needed' | 'skipped' | 'error',
    'file': '/path/to/file.txt',
    'original_size': 150000,
    'parts_created': 3,
    'part_files': [...],
    'error_reason': str or None
}
```

**Algorithm (High-level):**
```python
# 1. Check file size
# 2. If size <= max_size: return no_split_needed
# 3. Read file content
# 4. Split content into lines
# 5. Try split by line boundaries (line_handler)
# 6. For lines > max_size: try split by word boundaries (word_handler)
# 7. If word > max_size found: return skipped
# 8. Write chunks ke part files
# 9. Return success dengan part files list
```

##### `calculate_part_filename(original_path: Union[str, Path], part_number: int, total_parts: int) -> Path`
Generate part filename dari original filename + part number dengan zero-padding dinamis.

**Logic:**
```python
# Hitung zero-padding width dari total_parts
# Input: "/path/to/document.txt", 1, 3   -> Path("/path/to/document - part 1.txt")
# Input: "/path/to/document.txt", 1, 100  -> Path("/path/to/document - part 001.txt")
# padding = len(str(total_parts))
# part_str = str(part_number).zfill(padding)
# Handle Path objects dan strings, selalu return Path
```

#### Module Init (`splitter/__init__.py`)
Export public functions:
```python
from .splitter import split_file, calculate_part_filename
from .line_handler import split_by_line_boundaries
from .word_handler import split_line_by_words, validate_word_sizes

__all__ = [
    'split_file',
    'calculate_part_filename',
    'split_by_line_boundaries',
    'split_line_by_words',
    'validate_word_sizes',
]
```

---

### Step 6: Implement Application Orchestration (`src/app.py`)

**Responsibilities:**
- Koordinasi antar modules (config, logger, file_ops, splitter)
- Main processing loop
- Error handling dan recovery

**Functions:**

##### `process_files(file_paths: list[str], max_size: int, logger) -> dict`
Main function untuk process semua files.

**Input:**
- `file_paths`: list of .txt files
- `max_size`: max bytes per part
- `logger`: logger instance

**Output:**
```python
{
    'total': 10,
    'success': 8,
    'skipped': 1,
    'error': 1,
    'details': [...]
}
```

**Logic:**
```python
# 1. Initialize counters
# 2. For each file in file_paths:
#     a. Log progress (koordinasi dengan logger level)
#     b. Call split_file()
#     c. Update counters
#     d. Store result detail
# 3. Log summary
# 4. Return aggregated result
```

##### `determine_input_files(config: dict, logger) -> list[str]`
Determine file-file yang akan diproses dari config.

**Input:**
- `config`: config dict dengan keys: input_mode, input_paths, recursive
- `logger`: logger instance

**Output:**
- list of absolute Path objects ke .txt files

**Logic:**
```python
# 1. Check input_mode:
#     - 'files': validate dan list provided files
#     - 'folder': call list_txt_files() dengan recursive flag
# 2. Validate paths
# 3. Return file list
```

---

### Step 6: Implement CLI Interface (`src/cli.py`)

**Responsibilities:**
- Pure argument parsing via `argparse` (NO config merging, NO ENV loading)
- Interactive mode untuk user prompts
- Input validation untuk interactive inputs
- Separation of concerns: parsing vs config orchestration

**Functions:**

#### `parse_cli_arguments(argv: list[str] = None) -> dict`
Pure CLI argument parsing tanpa merge dengan ENV.
Deferred ke `src/config.py` untuk merging.

**Supported Commands:**
```bash
# Specific files
python main.py file1.txt file2.txt file3.txt

# Folder scan
python main.py --folder=/path/to/folder

# With options
python main.py file1.txt --max-size=102400 --log-level=verbose

# Folder with recursive
python main.py --folder=/path/to/folder --recursive

# Interactive mode
python main.py --interactive
python main.py  # default ke interactive jika no args
```

**Logic:**
```python
# 1. Create ArgumentParser
# 2. Add arguments dan options
# 3. Parse sys.argv[1:] atau provided argv
# 4. Return parsed args dict (NO config merging yet)
```

#### `prompt_for_input_method() -> tuple[str, list[str]]`
Interactive prompt untuk pilih input method (files/folder) dan get paths.

**Output:**
```python
# Return: (input_mode, input_paths)
('files', ['/path/to/file1.txt', '/path/to/file2.txt'])
or
('folder', ['/path/to/folder'])
```

**Logic:**
```python
# 1. Show menu:
#    1. Single/multiple files
#    2. Folder scan
# 2. Get user choice
# 3. Based on choice:
#    - For files: prompt comma-separated file paths
#    - For folder: prompt folder path + ask recursive (Y/N)
# 4. Validate paths (graceful error handling)
# 5. Return (input_mode, input_paths)
```

#### `prompt_for_config() -> dict`
Interactive prompt untuk ask config (max_size, log_level).

**Output:**
```python
{
    'max_size': 51200,
    'log_level': 'normal',
}
```

**Logic:**
```python
# 1. Ask max_size (default: 51200)
#    - Parse as integer
#    - Validate > 0
#    - On invalid: show error, ask again
# 2. Ask log_level (default: normal)
#    - Show options: quiet, normal, verbose
#    - Validate input
#    - On invalid: show error, ask again
# 3. Return config dict
```

#### `prompt_from_user(prompt: str, default=None, validator=None) -> str`
Helper function untuk safe user input dengan validation.

**Parameters:**
- `prompt`: Question to show
- `default`: Default value jika user press Enter
- `validator`: Optional callable untuk validate input

**Output:** Validated user input (str)

**Logic:**
```python
# 1. Show prompt dengan default (if any)
# 2. Get user input
# 3. If empty dan ada default: return default
# 4. If validator provided: test input
#    - If invalid: show error, ask again
# 5. Return validated input
```

---

### Step 7: Implement Application Orchestration (`src/app.py`)

**Responsibilities:**
- Koordinasi antar modules (config, logger, file_ops, splitter)
- Orchestrate input file determination
- Main processing loop untuk semua files
- Error handling dan recovery
- Manage exit codes

**Functions:**

#### `determine_input_files(input_mode: str, input_paths: list, logger, recursive: bool = False) -> list`
Determine file-file yang akan diproses dari input configuration.

**Input:**
- `input_mode`: `'files'` | `'folder'`
- `input_paths`: list of paths (bisa file atau folder)
- `logger`: logger instance
- `recursive`: recursive scan (applicable untuk folder mode)

**Note:** Mode `'interactive'` diselesaikan di `main.py` sebelum fungsi ini dipanggil,
sehingga `app.py` tidak bergantung pada `cli.py` (separation of concerns).

**Output:**
- list of absolute Path objects ke .txt files yang valid
- Return empty list jika no files found

**Logic:**
```python
# 1. Based on input_mode:
#     - 'files': validate dan list provided files
#     - 'folder': call list_txt_files() dengan recursive flag
# Catatan: mode 'interactive' diselesaikan di main.py sebelum fungsi ini dipanggil,
#           sehingga app.py tidak bergantung pada cli.py (separation of concerns)
# 2. Validate paths (graceful error handling)
# 3. Filter .txt files only
# 4. Remove duplicates
# 5. Sort alphabetically
# 6. Return filtered file list
```

#### `process_files(file_paths: list[str], max_size: int, logger) -> dict`
Main function untuk process semua files dengan splitting logic.

**Input:**
- `file_paths`: list of absolute Path objects (.txt files)
- `max_size`: max bytes per part
- `logger`: logger instance

**Output:**
```python
{
    'total': 10,
    'success': 8,
    'skipped': 1,
    'error': 1,
    'details': [  # per-file results
        {
            'file': '/path/to/file.txt',
            'status': 'success' | 'no_split_needed' | 'skipped' | 'error',
            'original_size': 150000,
            'parts_created': 3,
            'part_files': [...],
            'error_reason': str or None
        },
        ...
    ]
}
```

**Logic:**
```python
# 1. Initialize result counters (success, skipped, error)
# 2. For each file in file_paths:
#     a. Log progress (koordinasi dengan logger level)
#     b. Call split_file() dari splitter module
#     c. Update counters berdasarkan status
#     d. Store result detail
# 3. Log summary result
# 4. Return aggregated result dengan details
```

---

### Step 8: Implement Main Entry Point (`main.py`)

**Responsibilities:**
- Entry point aplikasi
- Orchestrate config loading (merge CLI + ENV + defaults)
- Initialize logger
- Coordinate input file determination
- Coordinate file processing via app module
- Handle exceptions gracefully
- Return appropriate exit code

**Functions:**

#### `main() -> int`
Main function dengan orchestration flow:

**Flow:**
```python
# 1. Try-except untuk handle all exceptions
#
# 2. Parse CLI arguments via parse_cli_arguments() (dari cli.py)
#
# 3. Load full config via load_config() (dari config.py):
#    - Merge CLI + load ENV + apply defaults
#    - Validate config
#
# 4. Initialize logger via get_logger() (dari logger.py)
#    - Set log level dari config
#
# 5. Check if interactive mode needed:
#    - If input_mode='interactive':
#      a. Call prompt_for_input_method() (dari cli.py)
#      b. Call prompt_for_config() (dari cli.py)
#      c. Merge dengan existing config
#
# 6. Determine input files via determine_input_files() (dari app.py)
#    - Get list of .txt files untuk diprocess
#
# 7. If no files found:
#    - Log error/warning
#    - Return exit code 2 (critical error)
#
# 8. Process files via process_files() (dari app.py)
#    - Do actual splitting
#    - Collect results
#
# 9. Log final summary
#
# 10. Return exit code based on results:
#     - 0: Semua sukses (atau no files)
#     - 1: Partial success (ada skip/error tapi ada success)
#     - 2: Critical failure (config error, no files, atau semua failed)

if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
```

**Exit Codes:**
- `0`: Success (semua files processed, atau no files to process tapi bukan error)
- `1`: Partial success (beberapa files skipped atau error, tapi ada yang berhasil)
- `2`: Critical error (config error, no files found/accessible, atau semua file processing gagal)

---

### Step 9: Configuration Template (`.env.example`)

```env
# Maximum file size in bytes (default: 51200 = 50KB)
MAX_FILE_SIZE=51200

# Logging level: quiet, normal, verbose (default: normal)
LOG_LEVEL=normal
```

**Usage:**
```bash
cp .env.example .env
# Edit .env sesuai kebutuhan, atau gunakan CLI args untuk override
```

---

## Edge Cases & Special Handling

### File Encoding & BOM
- **UTF-8 with BOM (Byte Order Mark)**:
  - Files yang di-export dari Excel atau Windows often punya BOM
  - Gunakan `encoding='utf-8-sig'` saat baca untuk auto-strip BOM
  - Saat tulis: gunakan regular `'utf-8'` (no BOM) untuk consistency
  
#### Implementation dalam `file_ops/reader.py`:
```python
# Baca file dengan BOM handling
with open(filepath, 'r', encoding='utf-8-sig') as f:
    content = f.read()
```

### Whitespace Handling
- **Empty lines**: Preserve empty lines (sebagai single `\n`)
- **Multiple consecutive spaces/tabs**: Treat sebagai single word separator
- **Leading/trailing whitespace di line**: Preserve (jangan strip)
- **Lines dengan hanya whitespace**: Keep as-is (empty line)

### Line Ending Consistency
- **Read**: Use `splitlines(keepends=True)` untuk preserve original line endings
- **Write**: Always use standard `\n` (Python automatic convert ke OS-specific)
- **Result**: File yang di-split akan normalized ke system line ending

### Special Characters & Unicode
- **Emoji & Unicode characters**: Calculate byte-size dengan `utf-8` encoding
  ```python
  # Benar:
  byte_size = len(text.encode('utf-8'))
  
  # Salah:
  byte_size = len(text)  # Character count, bukan bytes!
  ```
- **Combining characters**: Handle correctly (already handled by `encode('utf-8')`)

### Handling Very Long Words
- Jika single word > max_size:
  - Return status='skipped' dengan error_reason
  - Log warning dengan filename dan word length
  - Don't force-split word (violate requirement)

### Empty & Tiny Files
- **Empty file (0 bytes)**: status='no_split_needed'
- **Tiny files**: status='no_split_needed' jika size <= max_size
- **Exactly max_size**: status='no_split_needed' (no need to split)

### Path Normalization
- **Always convert ke absolute Path** menggunakan `Path.resolve()`
- **Remove duplicates** di file list
- **Sort alphabetically** untuk consistent processing order

---

## Detailed Splitting Algorithm

### Algorithm Overview
```
1. Read file dengan UTF-8-sig encoding
2. Check original file size (byte-accurate)
3. If size <= max_size: return no_split_needed
4. Split into lines menggunakan splitlines(keepends=True)
5. Process dengan:  
   a. Line boundary splitting (primary)
   b. Word boundary splitting (secondary, jika ada line > max_size)
6. Validate no word exceeds max_size
7. Write chunks ke part files dengan atomic write
8. Return success dengan list of created files
```

### Pseudo-code Detail
```python
def split_file(filepath, max_size):
    # Step 1: Read file
    content = read_text_file(filepath)  # UTF-8-sig encoding
    
    # Step 2: Check size
    file_size_bytes = len(content.encode('utf-8'))
    if file_size_bytes <= max_size:
        return {'status': 'no_split_needed', 'original_size': file_size_bytes}
    
    # Step 3: Split into lines (preserve line endings)
    lines = content.splitlines(keepends=True)
    
    # Step 4: Try split by line boundaries
    chunks = split_by_line_boundaries(lines, max_size)
    # Result: list[list[str]] - setiap chunk adalah list of lines
    
    # Step 5: Handle lines > max_size dengan word boundaries
    final_chunks = []
    for chunk in chunks:
        # Cek apakah ada line > max_size dalam chunk
        long_lines = [line for line in chunk if len(line.encode('utf-8')) > max_size]
        
        if not long_lines:
            # Semua lines OK, add chunk as-is
            final_chunks.append(chunk)
        else:
            # Ada long line(s), try split by word boundaries
            expanded_lines = []
            for line in chunk:
                if len(line.encode('utf-8')) <= max_size:
                    expanded_lines.append(line)
                else:
                    # Try split line by words
                    word_chunks, success = split_line_by_words(line, max_size)
                    
                    if not success:
                        # Word > max_size found
                        return {'status': 'skipped', 'error_reason': 'Word length exceeds max size'}
                    
                    expanded_lines.extend(word_chunks)
            
            # Re-accumulate expanded_lines ke chunks yang tepat ukurannya.
            # Perlu di-split ulang karena gabungan expanded_lines bisa > max_size secara kumulatif.
            re_split = split_by_line_boundaries(expanded_lines, max_size)
            final_chunks.extend(re_split)
    
    # Step 6: Write chunks ke files
    total_parts = len(final_chunks)
    part_files = []
    for part_num, chunk in enumerate(final_chunks, 1):
        part_content = ''.join(chunk)  # Rejoin lines
        part_filename = calculate_part_filename(filepath, part_num, total_parts)
        write_text_file(part_filename, part_content, atomic=True)
        part_files.append(part_filename)
    
    # Step 7: Return success
    return {
        'status': 'success',
        'original_size': file_size_bytes,
        'parts_created': len(part_files),
        'part_files': part_files
    }
```

### Word Boundary Splitting Algorithm
```python
def split_line_by_words(line: str, max_size: int) -> tuple[list[str], bool]:
    \"""
    Coba split satu line menjadi word chunks.
    Return (chunks, success) dimana success=False jika ada word > max_size
    \"""
    words = line.split()  # Split by whitespace (handle spaces, tabs, consecutive spaces)
    chunks = []
    current_chunk = ''
    
    for word in words:
        word_size = len(word.encode('utf-8'))
        
        if word_size > max_size:
            # Single word exceeds max_size
            return ([], False)
        
        chunk_size = len(current_chunk.encode('utf-8'))
        
        if chunk_size + word_size + 1 <= max_size:  # +1 untuk space
            # Word fits dalam current chunk
            if current_chunk:
                current_chunk += ' ' + word
            else:
                current_chunk = word
        else:
            # Current chunk full, start new chunk
            if current_chunk:
                chunks.append(current_chunk + '\\n')
            current_chunk = word
    
    # Add final chunk
    if current_chunk:
        chunks.append(current_chunk + '\\n')
    
    return (chunks, True)
```

---

## README.md Outline

File `README.md` harus berisi sections berikut:

### 1. Project Title & Description
   - Deskripsi singkat aplikasi
   - Use case / problem it solves

### 2. Features
   - Memecah file besar menjadi bagian terkecil
   - Preserve word boundaries (no truncation)
   - Multiple input methods (single file, multiple files, folder)
   - Configurable max file size
   - Progress reporting
   - Cross-platform (Windows & Linux)

### 3. Installation
   ```bash
   git clone ...
   cd text-file-breaker
   pip install -r requirements.txt
   ```

### 4. Configuration
   - Copy `.env.example` to `.env`
   - Explain `MAX_FILE_SIZE` and `LOG_LEVEL` variables

### 5. Usage Examples (5-6 examples)
   - Example 1: Single file
   - Example 2: Multiple files
   - Example 3: Folder scan
   - Example 4: Custom max size
   - Example 5: Verbose logging
   - Example 6: Interactive mode

### 6. Output
   - Bagaimana part files named
   - Location output files
   - Example output summary

### 7. Troubleshooting
   - Common errors dan solutions
   - How to check file encoding

### 8. Limitations
   - Word > max_size akan skip file
   - Tested pada Python 3.9+
   - UTF-8 encoding only

### 9. Future Enhancements
   - List of possible improvements

### 10. License & Author

---

## Error Handling & Edge Cases (Summary)

### File-level Errors
- **File not found** → Log warning, skip file, continue to next
- **Permission denied** → Log warning, skip file, continue to next
- **Invalid encoding** → Log warning, skip file, continue to next

### Word-level Handling
- **Word > max_size** → Skip entire file, log reason: "Word length exceeds max size"
- **Unicode characters** → Handle correctly dengan UTF-8 byte calculation

### Config-level Errors
- **Invalid max_size** → Default to 51200 (raise ConfigError)
- **Invalid log_level** → Default to "normal" (raise ConfigError)
- **No input specified** → Enter interactive mode

### Data Safety
- **Atomic writes** → Use temporary file + `os.replace()` untuk prevent corruption (cross-platform safe, atomic on same filesystem)
- **Original files** → Never delete, only create new part files
- **Overwrite existing parts** → Yes; log verbose `"Overwriting: <filename>"` saat target sudah ada

---

## Testing Strategy

### Unit Tests (`tests/test_splitter.py`)

**Test Cases:**

1. **Empty file**
   - Input: empty.txt (0 bytes)
   - Expected: status = 'no_split_needed'

2. **Small file** (< max_size)
   - Input: small.txt (30 KB)
   - Expected: status = 'no_split_needed'

3. **Exact size file** (== max_size)
   - Input: exact.txt (50 KB)
   - Expected: status = 'no_split_needed'

4. **Two-part split**
   - Input: medium.txt (75 KB)
   - Expected: 2 parts, each ≤ 50 KB

5. **Multi-part split**
   - Input: large.txt (250 KB)
   - Expected: 5 parts, total size = original

6. **No word breaking**
   - Input: file dengan line boundaries
   - Expected: No truncated words

7. **Word too long**
   - Input: file dengan single word > max_size
   - Expected: status = 'skipped'

8. **Unicode handling**
   - Input: file dengan emoji, special chars
   - Expected: Correct byte calculation, no corruption

### Integration Tests (`tests/test_file_handler.py`)

1. **List files**
   - Test: Single file, multiple files, folder scan
   - Verify: Correct file paths returned

2. **Read/Write files**
   - Test: UTF-8 encoding, atomic writes
   - Verify: No data loss

3. **Config loading**
   - Test: CLI args, ENV vars, defaults
   - Verify: Precedence correct (CLI > ENV > defaults)

### Unit Tests (`tests/test_cli.py`)

1. **CLI argument parsing**
   - Test: Files mode, folder mode, interactive flag, unknown args
   - Verify: Correct dict output, no side-effects (tidak load ENV)

2. **Interactive prompt validation**
   - Test: Valid/invalid max_size, valid/invalid log_level input
   - Verify: Re-prompt saat invalid, return correct value saat valid (mock `input()`)

3. **`prompt_from_user` helper**
   - Test: Default value saat empty input, custom validator callable
   - Verify: Validator dipanggil, default dikembalikan dengan benar

### Integration Tests (`tests/test_app.py`)

1. **`determine_input_files`**
   - Test: Files mode dengan valid paths, folder mode, path tidak ada
   - Verify: Return list Path yang benar, return empty list saat no files

2. **`process_files` orchestration**
   - Test: All success, partial skip, partial error
   - Verify: Counter (success/skipped/error) benar, details list lengkap

3. **Exit code logic (`main()`)**
   - Test: Semua sukses → 0, partial skip/error → 1, config error/no files → 2
   - Verify: `main()` return exit code yang tepat (mock file operations)

---

## Verification Checklist

- [ ] Create test `.txt` files: 10KB, 60KB, 100KB, 250KB
- [ ] Run: `python main.py tests_files/ --max-size=50000 --log-level=verbose`
- [ ] Verify:
  - [ ] Original files untouched
  - [ ] Part files created with correct naming (- part 01, 02, 03, etc.)
  - [ ] Each part ≤ 50 KB
  - [ ] No truncated words or lines
  - [ ] Total size of parts = original (allow ≤ 1% variation for encoding)
  - [ ] Can recombine parts → match original (byte-by-byte verification)
  - [ ] Unicode characters preserved correctly
  - [ ] Permission errors handled gracefully
  - [ ] Overwrite behavior works correctly

---

## Dependencies

```
python-dotenv==1.0.1
```

**Reasoning:**
- Standard library sufficient untuk core functionality (argparse, pathlib, logging, codecs)
- `python-dotenv` untuk load `.env` files

---

## Future Enhancements (Post-MVP)

**MVP Scope**: Exclude fitur-fitur berikut. Akan di-add nanti jika user request.

### Core Enhancements
1. **Recombine Feature**: Merge part files kembali ke original file
   - Add `--recombine` mode
   - Auto-detect dan merge numbered parts
   - Verify recombined file match original

2. **Dry-run Mode**: Preview splitting tanpa create files
   - `--dry-run` flag
   - Report berapa files akan di-buat, size setiap part
   - Useful untuk verification sebelum actual split

3. **Custom Output Format**: Customizable part file naming
   - Default: "filename - part 01.txt"
   - Custom templates: "filename_01.txt", "filename.part01.txt", dll.

### Performance & UX Enhancements
4. **Progress Bar**: Visual progress saat processing multiple files
   - Use `tqdm` atau similar library
   - Show: [=====>     ] 50% - file 5/10

5. **Async I/O**: Process multiple files paralel
   - Speed up processing untuk many large files
   - Use `asyncio` atau `concurrent.futures`

6. **Watch Mode**: Monitor folder dan auto-split new files
   - `--watch=/path/to/folder` mode
   - Auto-run splitting saat new .txt files added

### Format Support
7. **Binary Files Support**: Extend ke non-text formats
   - CSV, JSON, binary dengan byte-aware splitting
   - Maintain structure integrity

8. **Compression**: Compress part files
   - `--compress=gzip` option
   - Part files auto-compressed ke .gz format

### Interface
9. **Web UI**: Simple web interface
   - Flask-based UI untuk easy file upload & config
   - Nice for non-technical users

10. **Batch Configuration**: Load splitting rules dari config file
    - YAML/JSON config dengan multiple file patterns
    - Different rules per file type/pattern

---

## Timeline Estimate

- **Setup & Project Structure**: 15 min
- **Config Module** (config.py + exceptions.py): 30 min
- **Logger Module**: 20 min
- **File Operations Module** (reader, writer, lister): 40 min
- **Splitter Module** (line_handler, word_handler, splitter): 60 min
- **CLI Interface** (parsing + interactive prompts): 30 min
- **App Orchestration Module**: 25 min
- **Main Entry Point**: 15 min
- **Testing** (unit + integration): 60 min
- **Cross-platform Verification & Polish**: 30 min
- **Documentation & README**: 20 min

**Total: ~6 hours**

---

## Implementation Priority

### Phase 1: Foundation (1-2 hours)
1. Project structure setup
2. Exception classes
3. Config loading (CLI + ENV merge)
4. Logger setup

**Exit Criteria sebelum lanjut ke Phase 2:**
- [ ] Jalankan `python -c "from src.config import load_config; print(load_config())"` dengan berbagai kombinasi CLI args dan `.env` — output dict harus reflect precedence yang benar (CLI > ENV > default)
- [ ] Verifikasi `ConfigError` ter-raise untuk input invalid (misal: `--max-size=abc`)
- [ ] Logger output sesuai level: quiet hanya error, normal ada info, verbose ada detail

---

### Phase 2: Core File Operations (1-1.5 hours)
1. File reader/writer
2. File lister
3. Atomic write implementation

**Exit Criteria sebelum lanjut ke Phase 3:**
- [ ] Tulis test script kecil: baca file UTF-8 (dengan BOM) → tulis ke file baru → compare isi — tidak ada data loss
- [ ] Verifikasi atomic write: simulasikan interrupt saat write, file original/target tidak corrupt
- [ ] `list_txt_files` dengan folder yang berisi nested subfolder: recursive=True mengembalikan semua .txt, recursive=False hanya top-level

---

### Phase 3: Splitting Logic (1-1.5 hours)
1. Line boundary splitting
2. Word boundary splitting
3. Main split function dengan error handling

**Exit Criteria sebelum lanjut ke Phase 4:**
- [ ] Jalankan `split_file()` secara isolated (tanpa CLI/app) pada file 60KB → hasilkan 2 part, masing-masing ≤ 50KB
- [ ] Verifikasi tidak ada kata terpotong di batas antar part: cek kata terakhir part N = kata pertama part N+1 tidak overlap
- [ ] Test file dengan satu line sangat panjang (> max_size): word-split bekerja dengan benar
- [ ] Test file dengan satu kata > max_size: status = `'skipped'`
- [ ] Verifikasi `calculate_part_filename` untuk total_parts = 1, 9, 10, 99, 100 (zero-padding konsisten)

---

### Phase 4: Interface & Orchestration (1 hour)
1. CLI argument parsing
2. Interactive prompts
3. App orchestration
4. Main entry point

**Exit Criteria sebelum lanjut ke Phase 5:**
- [ ] `python main.py file.txt --max-size=51200 --log-level=verbose` berjalan end-to-end tanpa error
- [ ] `python main.py --folder=./testdir` memproses semua .txt di folder
- [ ] `python main.py` (tanpa args) masuk interactive mode dan menghasilkan config yang valid
- [ ] Exit code 0 saat semua sukses, exit code 1 saat ada skip, exit code 2 saat config error

---

### Phase 5: Testing & Polish (1-1.5 hours)
1. Unit tests (`test_splitter.py`, `test_file_handler.py`, `test_config.py`, `test_cli.py`, `test_app.py`)
2. Integration tests end-to-end
3. Cross-platform verification (Windows path separator, line endings)
4. Edge case verification

**Exit Criteria (Definition of Done):**
- [ ] Semua unit tests pass: `python -m pytest tests/ -v`
- [ ] Test dengan file 10KB, 60KB, 100KB, 250KB — hasil splitting akurat
- [ ] Recombine manual (concatenate parts) → match original byte-by-byte
- [ ] File original tidak berubah setelah processing
- [ ] Tidak ada `.txt` yang lolos tanpa diproses di folder scan

---

## Implementation Notes

### Code Organization
- Setiap file ketat dibawah 300 baris untuk readability
- Setiap function ketat dibawah 50 baris untuk maintainability
- Gunakan helper functions untuk break down complex logic
- Type hints untuk semua function signatures
- Single responsibility per module

### Exception Handling Strategy
- Custom `FileBreakerError` hierarchy untuk semantic error handling
- Raise exception hanya untuk recoverable errors (file I/O, config)
- Skip gracefully jika ada recoverable errors
- Exit dengan ERROR code jika ada unrecoverable errors

### Module Separation of Concerns
- **config.py**: Merge CLI + ENV + defaults (responsibility: config only)
- **cli.py**: Parsing + interactive prompts (NO config merging)
- **app.py**: Orchestration + input file determination + processing
- **main.py**: Entry point + exception handling + exit codes

### Logging Strategy
- Function-based approach (KISS) bukan class-based
- Global logger state maintained per log level
- All modules dapat akses logger via imported functions
- Progress reporting integrated di orchestration layer (app.py)

### Testing Strategy
- Unit tests untuk individual functions (splitter, file ops)
- Integration tests untuk cross-module flows
- Create realistic test files (10KB, 60KB, 100KB, 250KB)
- Verify: No data loss, Correct splitting, No truncated words, File integrity

### Cross-Platform
- Gunakan `pathlib.Path` untuk semua path operations
- Test di Windows (Command Prompt) dan Linux (Bash)
- Use universal newline handling (Python automatic)
- Gunakan `tempfile` untuk temporary files
- Handle BOM dalam UTF-8 files

### Bahasa & Documentation
- Comments dan docstrings: Bahasa Indonesia
- Variable/function names: English (standard convention)
- Output messages: Plain text, no emoji, no color codes
- Error messages: Clear, actionable, specific
- Docstring format: Multi-line dengan Args, Returns, Raises sections

### Progress & Logging
- Integrate progress reporting di app.py process_files()
- Adjust output verbosity sesuai log level (quiet/normal/verbose)
- Provide status prefix (OK, SKIP, ERROR) untuk quick scan
- Always show final summary regardless of log level
- File size reported in human-readable format (KB, MB)

### Data Integrity
- Atomic write operations menggunakan tempfile + `os.replace()` (cross-platform, prevent partial write corruption)
- Never delete original files
- Overwrite existing part files (user responsibility untuk backup)
- Byte-accurate size calculations (UTF-8 encoding)
- Preserve original line endings saat baca, normalize saat tulis

### Return Types & Data Structures
- Use plain `dict` untuk flexibility
- Can use `dataclasses` untuk type safety di core modules
- Keep data structures as simple as possible
- Clear key naming dalam result dicts

---

## Key Principles & Requirements

### Primary Requirements (MVP)
- ✅ Memecah file .txt besar menjadi bagian lebih kecil (max 50KB default)
- ✅ Preserve word boundaries (no truncation, no split di tengah kata)
- ✅ Support multiple input methods (single file, multiple files, folder, interactive)
- ✅ Configurable max size via CLI argument atau .env
- ✅ CLI argument take precedence over .env
- ✅ Original files tidak dihapus
- ✅ Part files named: "filename - part 01.txt", "- part 02.txt", dll.
- ✅ Cross-platform compatible (Windows & Linux)
- ✅ UTF-8 encoding support
- ✅ Progress reporting dengan log levels (quiet/normal/verbose)

### Core Design Principles
- **Line First, Word Second**: Prioritas split di line boundary, fallback ke word boundary
- **Skip on Word Overflow**: Jika ada word > max_size, skip file (don't force-split)
- **Graceful Error Handling**: Skip problematic files, continue processing others
- **Atomic Operations**: Use temporary files untuk prevent corruption
- **Minimal Dependencies**: Hanya `python-dotenv`, leverage standard library

### Scope Constraints (NOT in MVP)
- ❌ Recombine feature (future)
- ❌ Dry-run mode (future)
- ❌ Custom output naming format (future)
- ❌ Compression (future)
- ❌ Async processing (future)
- ❌ Web UI (future)

---

## Final Notes

- Aplikasi ini prioritas pada **line boundary** (jangan pecah di tengah line)
- Jika line > max_size, coba split by **word boundary**
- Jika word > max_size → **skip file** dengan warning jelas
- **Configuration precedence**: CLI args > ENV vars > default values
- **UTF-8 encoding** untuk support Indonesian characters dan Unicode (with BOM handling)
- **No deletion** dari file original, hanya create part files
- **Atomic writes** untuk prevent data corruption
- **Cross-platform compatible**: Windows & Linux
- **Simple & maintainable**: No over-engineering, use standard patterns

---

**Status**: Ready for implementation
**Last Updated**: 2026-02-19
**Version**: 1.0 (MVP Specification)
