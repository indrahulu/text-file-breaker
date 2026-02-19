# Text File Breaker

Aplikasi Python untuk memecah file `.txt` besar menjadi bagian-bagian lebih kecil dengan tetap menjaga integritas kata dan baris. Mendukung input file tunggal, beberapa file, maupun seluruh folder sekaligus.

---

## Konfigurasi

Konfigurasi dapat dilakukan melalui **CLI argument** (prioritas lebih tinggi) atau **file `.env`**.

**Buat file `.env` dari template:**

```bash
cp .env.example .env
```

**Opsi yang tersedia:**

| Key | Default | Keterangan |
|---|---|---|
| `MAX_FILE_SIZE` | `51200` | Ukuran maksimal per bagian (bytes) |
| `LOG_LEVEL` | `normal` | Level log: `quiet`, `normal`, `verbose` |

---

## Instalasi

```bash
pip install -r requirements.txt
```

---

## Cara Pakai

### Mode interaktif

Jalankan tanpa argumen, aplikasi akan memandu lewat prompt:

```bash
python main.py
```

### Satu atau beberapa file

```bash
python main.py file1.txt file2.txt
```

### Seluruh folder

```bash
python main.py --folder path/ke/folder
```

Tambahkan `--recursive` untuk memindai subfolder secara rekursif:

```bash
python main.py --folder path/ke/folder --recursive
```

### Opsi tambahan via CLI

```bash
python main.py file.txt --max-size 102400 --log-level verbose
```

| Argumen | Keterangan |
|---|---|
| `--max-size <bytes>` | Ukuran maksimal per bagian |
| `--log-level <level>` | `quiet`, `normal`, atau `verbose` |
| `--recursive` | Scan subfolder (mode folder) |

File hasil pecahan disimpan di folder yang sama dengan file asli dengan sufiks `_part1.txt`, `_part2.txt`, dst. File asli tidak dihapus.
