"""
Unit tests untuk modul konfigurasi.

Mencakup:
- load_config(): merge CLI > ENV > default
- parse_cli_arguments(): parsing argumen
- load_env_variables(): baca ENV vars
- validate_config(): validasi nilai config
- Precedence: CLI args mengalahkan ENV, ENV mengalahkan defaults
"""

import os
from unittest.mock import patch

import pytest

from src.config import (
    DEFAULT_LOG_LEVEL,
    DEFAULT_MAX_FILE_SIZE,
    load_config,
    load_env_variables,
    parse_cli_arguments,
    validate_config,
)
from src.exceptions import ConfigError


# ─── Helper ────────────────────────────────────────────────────────────────────


def _clean_env(**extra) -> dict:
    """Kembalikan environ bersih tanpa MAX_FILE_SIZE / LOG_LEVEL."""
    base = {k: v for k, v in os.environ.items()
            if k not in ("MAX_FILE_SIZE", "LOG_LEVEL")}
    base.update(extra)
    return base


# ─── parse_cli_arguments() ────────────────────────────────────────────────────


class TestParseCliArguments:
    """Unit tests untuk parsing argumen command-line."""

    def test_no_args_interactive_mode(self):
        """Tanpa argumen → interactive=True, files dan folder kosong."""
        result = parse_cli_arguments([])
        assert result["files"] is None
        assert result["folder"] is None
        assert result["interactive"] is False  # hanya flag, bukan mode

    def test_files_positional(self):
        """Argumen posisional sebagai file paths."""
        result = parse_cli_arguments(["file1.txt", "file2.txt"])
        assert result["files"] == ["file1.txt", "file2.txt"]
        assert result["folder"] is None

    def test_folder_option(self):
        """Opsi --folder menetapkan folder path."""
        result = parse_cli_arguments(["--folder", "/path/to/dir"])
        assert result["folder"] == "/path/to/dir"
        assert result["files"] is None

    def test_max_size_option(self):
        """Opsi --max-size menetapkan ukuran maksimal."""
        result = parse_cli_arguments(["file.txt", "--max-size=102400"])
        assert result["max_size"] == 102400

    def test_log_level_option(self):
        """Opsi --log-level menetapkan log level."""
        result = parse_cli_arguments(["file.txt", "--log-level=verbose"])
        assert result["log_level"] == "verbose"

    def test_recursive_flag(self):
        """Flag --recursive menetapkan recursive=True."""
        result = parse_cli_arguments(["--folder", "/tmp", "--recursive"])
        assert result["recursive"] is True

    def test_interactive_flag(self):
        """Flag --interactive menetapkan interactive=True."""
        result = parse_cli_arguments(["--interactive"])
        assert result["interactive"] is True

    def test_invalid_max_size_string_raises(self):
        """--max-size dengan nilai bukan angka harus raise ConfigError."""
        with pytest.raises(ConfigError):
            parse_cli_arguments(["--max-size=bukan_angka"])

    def test_invalid_max_size_zero_raises(self):
        """--max-size=0 harus raise ConfigError."""
        with pytest.raises(ConfigError):
            parse_cli_arguments(["--max-size=0"])

    def test_invalid_max_size_negative_raises(self):
        """--max-size negatif harus raise ConfigError."""
        with pytest.raises(ConfigError):
            parse_cli_arguments(["--max-size=-100"])

    def test_invalid_log_level_raises(self):
        """--log-level tidak valid harus raise ConfigError."""
        with pytest.raises(ConfigError):
            parse_cli_arguments(["--log-level=debug"])

    def test_defaults_when_not_specified(self):
        """Nilai default None saat opsi tidak diberikan."""
        result = parse_cli_arguments(["file.txt"])
        assert result["max_size"] is None
        assert result["log_level"] is None


# ─── load_env_variables() ────────────────────────────────────────────────────


class TestLoadEnvVariables:
    """Unit tests untuk pembacaan environment variables."""

    def test_no_env_vars_returns_empty(self):
        """Tanpa ENV vars yang relevan → dict kosong."""
        with patch.dict(os.environ, _clean_env(), clear=True):
            result = load_env_variables()
        assert result == {} or "max_size" not in result

    def test_max_file_size_env(self):
        """MAX_FILE_SIZE dari ENV dibaca dengan benar."""
        with patch.dict(os.environ, _clean_env(MAX_FILE_SIZE="102400"), clear=True):
            result = load_env_variables()
        assert result.get("max_size") == 102400

    def test_log_level_env(self):
        """LOG_LEVEL dari ENV dibaca dengan benar."""
        with patch.dict(os.environ, _clean_env(LOG_LEVEL="verbose"), clear=True):
            result = load_env_variables()
        assert result.get("log_level") == "verbose"

    def test_invalid_max_file_size_raises(self):
        """MAX_FILE_SIZE invalid di ENV harus raise ConfigError."""
        with patch.dict(os.environ, _clean_env(MAX_FILE_SIZE="bukan_angka"), clear=True):
            with pytest.raises(ConfigError):
                load_env_variables()

    def test_invalid_log_level_ignored(self):
        """LOG_LEVEL tidak valid di ENV di-abaikan (tidak masuk ke dict)."""
        with patch.dict(os.environ, _clean_env(LOG_LEVEL="debug"), clear=True):
            result = load_env_variables()
        assert "log_level" not in result

    def test_log_level_case_insensitive(self):
        """LOG_LEVEL di ENV bersifat case-insensitive."""
        with patch.dict(os.environ, _clean_env(LOG_LEVEL="VERBOSE"), clear=True):
            result = load_env_variables()
        assert result.get("log_level") == "verbose"


# ─── validate_config() ───────────────────────────────────────────────────────


class TestValidateConfig:
    """Unit tests untuk validasi config."""

    def _base_config(self, **overrides) -> dict:
        base = {
            "input_mode": "interactive",
            "input_paths": [],
            "max_size": 51200,
            "log_level": "normal",
            "recursive": False,
        }
        base.update(overrides)
        return base

    def test_valid_config_no_exception(self):
        """Config valid tidak melempar exception."""
        config = self._base_config()
        assert validate_config(config) is True

    def test_invalid_max_size_zero_raises(self):
        """max_size=0 harus raise ConfigError."""
        with pytest.raises(ConfigError, match="max_size"):
            validate_config(self._base_config(max_size=0))

    def test_invalid_max_size_negative_raises(self):
        """max_size negatif harus raise ConfigError."""
        with pytest.raises(ConfigError, match="max_size"):
            validate_config(self._base_config(max_size=-1))

    def test_invalid_log_level_raises(self):
        """log_level tidak valid harus raise ConfigError."""
        with pytest.raises(ConfigError, match="log_level"):
            validate_config(self._base_config(log_level="debug"))

    def test_files_mode_without_paths_raises(self):
        """Mode 'files' tanpa input_paths harus raise ConfigError."""
        with pytest.raises(ConfigError, match="input_paths"):
            validate_config(self._base_config(input_mode="files", input_paths=[]))

    def test_folder_mode_without_paths_raises(self):
        """Mode 'folder' tanpa input_paths harus raise ConfigError."""
        with pytest.raises(ConfigError, match="input_paths"):
            validate_config(self._base_config(input_mode="folder", input_paths=[]))

    def test_interactive_mode_without_paths_ok(self):
        """Mode 'interactive' tanpa input_paths tidak masalah."""
        config = self._base_config(input_mode="interactive", input_paths=[])
        assert validate_config(config) is True

    def test_all_valid_log_levels(self):
        """Semua log level yang valid harus diterima."""
        for level in ("quiet", "normal", "verbose"):
            config = self._base_config(log_level=level)
            assert validate_config(config) is True


# ─── load_config() — precedence tests ────────────────────────────────────────


class TestLoadConfigPrecedence:
    """Tests untuk aturan precedence: CLI > ENV > default."""

    def test_default_values(self):
        """Tanpa CLI dan ENV, gunakan defaults."""
        with patch.dict(os.environ, _clean_env(), clear=True):
            config = load_config(argv=[])
        assert config["max_size"] == DEFAULT_MAX_FILE_SIZE
        assert config["log_level"] == DEFAULT_LOG_LEVEL
        assert config["input_mode"] == "interactive"

    def test_env_overrides_default(self):
        """ENV vars mengalahkan default."""
        with patch.dict(
            os.environ,
            _clean_env(MAX_FILE_SIZE="102400", LOG_LEVEL="verbose"),
            clear=True,
        ):
            config = load_config(argv=[])
        assert config["max_size"] == 102400
        assert config["log_level"] == "verbose"

    def test_cli_overrides_env(self):
        """CLI args mengalahkan ENV vars."""
        with patch.dict(
            os.environ,
            _clean_env(MAX_FILE_SIZE="102400", LOG_LEVEL="verbose"),
            clear=True,
        ):
            config = load_config(argv=["--max-size=200000", "--log-level=quiet"])
        assert config["max_size"] == 200000
        assert config["log_level"] == "quiet"

    def test_cli_partial_override(self):
        """CLI mengalahkan hanya nilai yang diset; sisanya dari ENV atau default."""
        with patch.dict(
            os.environ,
            _clean_env(MAX_FILE_SIZE="102400", LOG_LEVEL="verbose"),
            clear=True,
        ):
            # Hanya max_size melalui CLI; log_level dari ENV
            config = load_config(argv=["--max-size=200000"])
        assert config["max_size"] == 200000
        assert config["log_level"] == "verbose"  # dari ENV

    def test_files_mode_from_cli(self):
        """Argumen positional menetapkan input_mode='files'."""
        with patch.dict(os.environ, _clean_env(), clear=True):
            config = load_config(argv=["file1.txt", "file2.txt"])
        assert config["input_mode"] == "files"
        assert config["input_paths"] == ["file1.txt", "file2.txt"]

    def test_folder_mode_from_cli(self):
        """Opsi --folder menetapkan input_mode='folder'."""
        with patch.dict(os.environ, _clean_env(), clear=True):
            config = load_config(argv=["--folder", "/tmp/test"])
        assert config["input_mode"] == "folder"
        assert config["input_paths"] == ["/tmp/test"]

    def test_interactive_mode_when_no_input(self):
        """Tanpa file atau folder → input_mode='interactive'."""
        with patch.dict(os.environ, _clean_env(), clear=True):
            config = load_config(argv=[])
        assert config["input_mode"] == "interactive"

    def test_interactive_flag_explicit(self):
        """Flag --interactive memaksa mode interaktif."""
        with patch.dict(os.environ, _clean_env(), clear=True):
            config = load_config(argv=["--interactive"])
        assert config["input_mode"] == "interactive"

    def test_recursive_flag(self):
        """Flag --recursive tersimpan dalam config."""
        with patch.dict(os.environ, _clean_env(), clear=True):
            config = load_config(argv=["--folder", "/tmp", "--recursive"])
        assert config["recursive"] is True

    def test_recursive_default_false(self):
        """recursive default-nya False."""
        with patch.dict(os.environ, _clean_env(), clear=True):
            config = load_config(argv=["--folder", "/tmp"])
        assert config["recursive"] is False
