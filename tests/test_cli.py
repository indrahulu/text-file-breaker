"""
Unit tests untuk modul antarmuka command-line (cli.py).

Mencakup:
- prompt_from_user(): helper dengan validasi dan default
- prompt_for_config(): tanya max_size dan log_level
- prompt_for_input_method(): tanya metode input
- prompt_for_recursive(): tanya flag rekursif
"""

from pathlib import Path
from unittest.mock import patch

import pytest

from src.cli import (
    prompt_for_config,
    prompt_for_input_method,
    prompt_for_recursive,
    prompt_from_user,
)
from src.exceptions import InteractiveInputError


# ─── prompt_from_user() ───────────────────────────────────────────────────────


class TestPromptFromUser:
    """Unit tests untuk helper prompt_from_user."""

    def test_returns_user_input(self):
        """Mengembalikan input pengguna yang valid."""
        with patch("builtins.input", return_value="hello"):
            result = prompt_from_user("Masukkan sesuatu")
        assert result == "hello"

    def test_uses_default_on_empty_input(self):
        """Input kosong → gunakan default."""
        with patch("builtins.input", return_value=""):
            result = prompt_from_user("Prompt", default="nilai_default")
        assert result == "nilai_default"

    def test_empty_input_no_default_reprompts(self):
        """Input kosong tanpa default → minta lagi, lalu terima input valid."""
        call_count = 0

        def mock_input(_prompt):
            nonlocal call_count
            call_count += 1
            return "" if call_count < 3 else "isian"

        with patch("builtins.input", side_effect=mock_input):
            result = prompt_from_user("Prompt")

        assert result == "isian"
        assert call_count == 3

    def test_validator_rejects_invalid_input(self):
        """Validator menolak input tidak valid dan minta ulang."""
        inputs = ["buruk", "buruk2", "bagus"]
        with patch("builtins.input", side_effect=inputs):
            result = prompt_from_user(
                "Prompt",
                validator=lambda v: v == "bagus",
            )
        assert result == "bagus"

    def test_validator_accepts_valid_input(self):
        """Validator menerima input pertama yang valid."""
        with patch("builtins.input", return_value="valid"):
            result = prompt_from_user(
                "Prompt",
                validator=lambda v: len(v) > 3,
            )
        assert result == "valid"

    def test_eof_with_default_returns_default(self):
        """EOFError dengan default → menggunakan default."""
        with patch("builtins.input", side_effect=EOFError):
            result = prompt_from_user("Prompt", default="eof_default")
        assert result == "eof_default"

    def test_eof_without_default_raises(self):
        """EOFError tanpa default → raise InteractiveInputError."""
        with patch("builtins.input", side_effect=EOFError):
            with pytest.raises(InteractiveInputError):
                prompt_from_user("Prompt")

    def test_strips_whitespace_from_input(self):
        """Whitespace di awal/akhir input di-strip."""
        with patch("builtins.input", return_value="  hello  "):
            result = prompt_from_user("Prompt")
        assert result == "hello"

    def test_validator_not_called_on_empty_default(self):
        """Validator tidak dipanggil jika input kosong dan ada default."""
        validator_called = []

        def validator(v):
            validator_called.append(v)
            return True

        with patch("builtins.input", return_value=""):
            result = prompt_from_user("Prompt", default="default", validator=validator)

        assert result == "default"
        assert len(validator_called) == 0


# ─── prompt_for_config() ──────────────────────────────────────────────────────


class TestPromptForConfig:
    """Unit tests untuk prompt konfigurasi max_size dan log_level."""

    def test_valid_max_size_and_log_level(self):
        """Input valid menghasilkan dict config yang benar."""
        with patch("builtins.input", side_effect=["51200", "normal"]):
            config = prompt_for_config()
        assert config["max_size"] == 51200
        assert config["log_level"] == "normal"

    def test_default_values_on_empty_input(self):
        """Input kosong → gunakan default (51200 dan 'normal')."""
        with patch("builtins.input", side_effect=["", ""]):
            config = prompt_for_config()
        assert config["max_size"] == 51200
        assert config["log_level"] == "normal"

    def test_custom_max_size(self):
        """max_size kustom disimpan sebagai integer."""
        with patch("builtins.input", side_effect=["102400", "normal"]):
            config = prompt_for_config()
        assert config["max_size"] == 102400
        assert isinstance(config["max_size"], int)

    def test_verbose_log_level(self):
        """log_level='verbose' diterima."""
        with patch("builtins.input", side_effect=["51200", "verbose"]):
            config = prompt_for_config()
        assert config["log_level"] == "verbose"

    def test_quiet_log_level(self):
        """log_level='quiet' diterima."""
        with patch("builtins.input", side_effect=["51200", "quiet"]):
            config = prompt_for_config()
        assert config["log_level"] == "quiet"

    def test_invalid_max_size_reprompts(self):
        """max_size tidak valid → minta ulang hingga valid."""
        # Input: dua kali tidak valid, lalu valid
        with patch("builtins.input", side_effect=["abc", "0", "51200", "normal"]):
            config = prompt_for_config()
        assert config["max_size"] == 51200

    def test_invalid_log_level_reprompts(self):
        """log_level tidak valid → minta ulang hingga valid."""
        with patch("builtins.input", side_effect=["51200", "debug", "info", "normal"]):
            config = prompt_for_config()
        assert config["log_level"] == "normal"

    def test_log_level_case_insensitive(self):
        """log_level input tidak sensitif huruf (NORMAL → normal)."""
        with patch("builtins.input", side_effect=["51200", "NORMAL"]):
            config = prompt_for_config()
        assert config["log_level"] == "normal"

    def test_returns_dict_with_required_keys(self):
        """Config yang dikembalikan selalu punya key max_size dan log_level."""
        with patch("builtins.input", side_effect=["51200", "normal"]):
            config = prompt_for_config()
        assert "max_size" in config
        assert "log_level" in config


# ─── prompt_for_input_method() ────────────────────────────────────────────────


class TestPromptForInputMethod:
    """Unit tests untuk prompt pemilihan metode input."""

    def test_choice_1_files_mode(self, tmp_path):
        """Pilihan 1 → mode 'files' dengan path file yang diberikan."""
        f = tmp_path / "test.txt"
        f.write_text("content\n", encoding="utf-8")

        with patch("builtins.input", side_effect=["1", str(f)]):
            mode, paths = prompt_for_input_method()

        assert mode == "files"
        assert len(paths) > 0

    def test_choice_2_folder_mode(self, tmp_path):
        """Pilihan 2 → mode 'folder' dengan path folder yang diberikan."""
        with patch("builtins.input", side_effect=["2", str(tmp_path)]):
            mode, paths = prompt_for_input_method()

        assert mode == "folder"
        assert str(tmp_path) in paths[0]

    def test_default_choice_is_1(self, tmp_path):
        """Default pilihan adalah 1 (files mode)."""
        f = tmp_path / "test.txt"
        f.write_text("content\n", encoding="utf-8")

        # Input kosong → gunakan default (1), lalu berikan path
        with patch("builtins.input", side_effect=["", str(f)]):
            mode, paths = prompt_for_input_method()

        assert mode == "files"

    def test_invalid_choice_reprompts(self, tmp_path):
        """Pilihan tidak valid (bukan 1 atau 2) → minta ulang."""
        f = tmp_path / "test.txt"
        f.write_text("content\n", encoding="utf-8")

        with patch("builtins.input", side_effect=["5", "abc", "1", str(f)]):
            mode, paths = prompt_for_input_method()

        assert mode == "files"

    def test_multiple_files_comma_separated(self, tmp_path):
        """Input beberapa file dipisah koma."""
        f1 = tmp_path / "a.txt"
        f2 = tmp_path / "b.txt"
        f1.write_text("a\n", encoding="utf-8")
        f2.write_text("b\n", encoding="utf-8")

        combined_paths = f"{f1}, {f2}"
        with patch("builtins.input", side_effect=["1", combined_paths]):
            mode, paths = prompt_for_input_method()

        assert mode == "files"
        assert len(paths) == 2


# ─── prompt_for_recursive() ──────────────────────────────────────────────────


class TestPromptForRecursive:
    """Unit tests untuk prompt flag rekursif."""

    @pytest.mark.parametrize("answer", ["y", "Y", "ya", "Ya", "yes", "Yes"])
    def test_affirmative_answers_return_true(self, answer):
        """Jawaban positif (y/ya/yes) → True."""
        with patch("builtins.input", return_value=answer):
            assert prompt_for_recursive() is True

    @pytest.mark.parametrize("answer", ["n", "N", "tidak", "Tidak", "no", "No"])
    def test_negative_answers_return_false(self, answer):
        """Jawaban negatif (n/tidak/no) → False."""
        with patch("builtins.input", return_value=answer):
            assert prompt_for_recursive() is False

    def test_empty_input_defaults_to_false(self):
        """Input kosong → default False (tidak rekursif)."""
        with patch("builtins.input", return_value=""):
            assert prompt_for_recursive() is False

    def test_invalid_answer_reprompts(self):
        """Jawaban tidak valid → minta ulang."""
        with patch("builtins.input", side_effect=["maybe", "perhaps", "n"]):
            result = prompt_for_recursive()
        assert result is False
