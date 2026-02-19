"""
Verifikasi EXIT CRITERIA - Phase 2: Core File Operations
=========================================================
Jalankan dari root project:
    python verify/phase2.py

Kriteria (dari IMPLEMENTATION_PLAN.md):
 [2a] Baca file UTF-8 BOM -> tulis ulang -> tidak ada data loss
 [2b] Atomic write: file tidak corrupt jika write diinterrupt
 [2c] list_txt_files: recursive=True semua .txt, recursive=False hanya top-level
"""

import os
import sys
import tempfile
from pathlib import Path

# Pastikan root project ada di sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.file_ops import list_txt_files, read_text_file, write_text_file

# ─── Helper ───────────────────────────────────────────────────────────────────

PASS = "PASS"
FAIL = "FAIL"
_results: list[tuple[str, str]] = []


def check(label: str, condition: bool, detail: str = "") -> None:
    status = PASS if condition else FAIL
    suffix = f" — {detail}" if detail else ""
    print(f"  [{status}] {label}{suffix}")
    _results.append((label, status))


tmpdir = Path(tempfile.mkdtemp())

print("=" * 60)
print("EXIT CRITERIA PHASE 2: Core File Operations")
print("=" * 60)

# ─── [2a] UTF-8 BOM: baca -> tulis -> tidak ada data loss ────────────────────

print("\n--- [2a] UTF-8 BOM: baca -> tulis -> tidak ada data loss ---")

# Buat file dengan BOM (utf-8-sig) secara eksplisit
bom_content = "Baris pertama dengan BOM\nBaris kedua: emoji 🎉\nBaris ketiga: é à ü\n"
bom_file = tmpdir / "bom_test.txt"
bom_file.write_bytes(b"\xef\xbb\xbf" + bom_content.encode("utf-8"))

read_back = read_text_file(bom_file)
check("BOM ter-strip saat baca (karakter pertama bukan \\ufeff)",
      not read_back.startswith("\ufeff"),
      repr(read_back[:3]))
check("konten identik setelah strip BOM",
      read_back == bom_content,
      f"match={read_back == bom_content}")

out_file = tmpdir / "bom_output.txt"
write_text_file(out_file, read_back, atomic=True)
read_back2 = read_text_file(out_file)
check("no data loss setelah tulis ulang",
      read_back2 == bom_content,
      f"match={read_back2 == bom_content}")

# Unicode multi-byte (CJK, Arab, Korea)
unicode_content = "日本語テスト\n한국어 테스트\nعربي\n"
uni_file = tmpdir / "unicode.txt"
uni_file.write_text(unicode_content, encoding="utf-8")
uni_read = read_text_file(uni_file)
check("Unicode multi-byte (CJK/Arab/Korea): no data loss",
      uni_read == unicode_content,
      f"match={uni_read == unicode_content}")

# ─── [2b] Atomic write: tidak corrupt saat interrupt ─────────────────────────

print("\n--- [2b] Atomic write tidak corrupt saat diinterrupt ---")

# Tulis file awal yang valid
atomic_target = tmpdir / "atomic_test.txt"
original_content = "Konten asli yang valid\n" * 100
write_text_file(atomic_target, original_content, atomic=True)
check("file target dibuat dengan benar", atomic_target.exists())
check("konten file awal benar",
      atomic_target.read_text(encoding="utf-8") == original_content)

# Verifikasi tidak ada .tmp tersisa setelah write sukses
write_text_file(atomic_target, "Konten baru\n", atomic=True)
tmp_leftover = list(tmpdir.glob("*.tmp"))
check("tidak ada .tmp tersisa setelah write sukses",
      len(tmp_leftover) == 0,
      f"{len(tmp_leftover)} file .tmp ditemukan")
check("konten terupdate dengan benar",
      atomic_target.read_text(encoding="utf-8") == "Konten baru\n")

# Simulasi interrupt: mock os.replace() agar raise OSError
#   -> target harus tetap berisi konten lama (atomic terjaga)
target_pre = tmpdir / "atomic_interrupt.txt"
safe_content = "Konten aman\n" * 50
write_text_file(target_pre, safe_content, atomic=True)

_original_replace = os.replace


def _mock_replace_fail(src, dst):
    _original_replace(src, dst)  # jangan panggil — langsung raise
    raise OSError("Simulasi interrupt / disk full")


# Override os.replace agar gagal sebelum rename selesai
import os as _os_mod
_os_mod.replace = lambda s, d: (_ for _ in ()).throw(OSError("Simulasi interrupt"))

try:
    write_text_file(target_pre, "Konten baru yang TIDAK boleh masuk\n", atomic=True)
    check("exception ter-propagate saat interrupt", False, "tidak raise exception")
except Exception:
    check("exception ter-propagate saat interrupt", True)
finally:
    _os_mod.replace = _original_replace

check("target masih berisi konten lama (atomic terjaga)",
      target_pre.read_text(encoding="utf-8") == safe_content)
check("tidak ada .tmp tersisa setelah interrupt",
      len(list(tmpdir.glob("*.tmp"))) == 0)

# ─── [2c] list_txt_files: recursive vs non-recursive ─────────────────────────

print("\n--- [2c] list_txt_files: recursive vs non-recursive ---")

# Bangun struktur folder:
#   list_test/
#     file_top1.txt
#     file_top2.txt
#     not_txt.csv
#     sub1/
#       file_sub1.txt
#       file_sub2.txt
#       sub2/
#         file_deep.txt
list_root = tmpdir / "list_test"
(list_root / "sub1" / "sub2").mkdir(parents=True)
for f in ["file_top1.txt", "file_top2.txt", "not_txt.csv"]:
    (list_root / f).write_text("isi", encoding="utf-8")
for f in ["file_sub1.txt", "file_sub2.txt"]:
    (list_root / "sub1" / f).write_text("isi", encoding="utf-8")
(list_root / "sub1" / "sub2" / "file_deep.txt").write_text("isi", encoding="utf-8")

# Non-recursive: hanya top-level .txt (2 file, tidak ada .csv, tidak ada subfolder)
nr = list_txt_files([list_root], recursive=False)
names_nr = sorted(p.name for p in nr)
check("non-recursive: 2 file top-level saja",
      names_nr == ["file_top1.txt", "file_top2.txt"],
      str(names_nr))
check("non-recursive: tidak ada .csv",
      all(p.suffix == ".txt" for p in nr))
check("non-recursive: tidak ada file dari subfolder",
      all(p.parent == list_root for p in nr))

# Recursive: semua 5 .txt dari semua level
rec = list_txt_files([list_root], recursive=True)
names_rec = sorted(p.name for p in rec)
expected_rec = sorted(["file_top1.txt", "file_top2.txt",
                        "file_sub1.txt", "file_sub2.txt", "file_deep.txt"])
check("recursive: 5 file .txt dari semua level",
      names_rec == expected_rec,
      str(names_rec))
check("recursive: tidak ada .csv",
      all(p.suffix == ".txt" for p in rec))

# Input file tunggal (bukan folder)
single = list_txt_files([list_root / "file_top1.txt"], recursive=False)
check("input file tunggal: dikembalikan langsung",
      len(single) == 1 and single[0].name == "file_top1.txt",
      str([p.name for p in single]))

# Path tidak valid: di-skip tanpa exception
invalid = list_txt_files([Path("/tidak/ada/sama/sekali.txt")], recursive=False)
check("path tidak valid: di-skip, return list kosong",
      invalid == [],
      str(invalid))

# ─── Ringkasan ────────────────────────────────────────────────────────────────

total  = len(_results)
passed = sum(1 for _, s in _results if s == PASS)
failed = sum(1 for _, s in _results if s == FAIL)
print()
print("=" * 60)
print(f"HASIL PHASE 2: {passed}/{total} PASS  |  {failed} FAIL")
if failed == 0:
    print("Semua exit criteria Phase 2 LULUS.")
else:
    print("PERINGATAN: Ada exit criteria yang GAGAL:")
    for label, status in _results:
        if status == FAIL:
            print(f"  - {label}")
print("=" * 60)
sys.exit(0 if failed == 0 else 1)
