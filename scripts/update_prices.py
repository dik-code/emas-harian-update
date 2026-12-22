#!/usr/bin/env python3
"""
Skrip otomatis pembaruan prices.json untuk EmasKu Harian (GitHub Actions).
Hanya menggunakan pustaka standar Python sehingga tidak perlu pip install.

Catatan:
- Mencoba mengambil harga spot emas dunia (XAU/USD & kurs USD/IDR) dan harga
  emas Indonesia (Antam/Pegadaian) dari sumber web publik.
- Jika sumber memblokir request otomatis atau struktur HTML berubah, data lama
  di prices.json TIDAK akan dirusak (aman untuk cron harian).
"""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone, timedelta

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRICES_PATH = os.path.join(ROOT_DIR, "prices.json")
WIB = timezone(timedelta(hours=7))

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    ),
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
}

DAYS_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
MONTHS_ID = [
    "", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
    "Jul", "Agu", "Sep", "Okt", "Nov", "Des"
]


def format_date_label(dt: datetime) -> str:
    return f"{DAYS_ID[dt.weekday()]}, {dt.day} {MONTHS_ID[dt.month]} {dt.year}"


def fetch_text(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def clean_idr(val_str: str) -> int:
    digits = re.sub(r"[^0-9]", "", val_str)
    return int(digits) if digits else 0


def parse_spot_usd_idr() -> dict:
    """Mengambil kurs USD/IDR dari ExchangeRate API publik (tanpa key)."""
    result = {}
    try:
        raw = fetch_text("https://open.er-api.com/v6/latest/USD")
        data = json.loads(raw)
        idr_rate = data.get("rates", {}).get("IDR")
        if idr_rate and idr_rate > 10000:
            result["usdIdr"] = round(float(idr_rate), 2)
    except Exception as exc:
        print(f"[INFO] Gagal ambil kurs USD/IDR: {exc}")
    return result


def parse_hargaemas_com() -> dict:
    """Mencoba parsing harga 1 gr Antam & Antam Pegadaian dari hargaemas.com."""
    found = {}
    try:
        html = fetch_text("https://hargaemas.com/")
        # Cari baris 1 gram untuk Antam dan Pegadaian: contoh "| 1 | 2.438.000 Beli | 2.475.000 |"
        m = re.search(
            r">\s*1\s*</td>\s*<td[^>]*>\s*([0-9\.]{7,11})[^<]*</td>\s*<td[^>]*>\s*([0-9\.]{7,11})",
            html,
            flags=re.IGNORECASE,
        )
        if m:
            antam = clean_idr(m.group(1))
            pgd = clean_idr(m.group(2))
            if 1000000 <= antam <= 10000000:
                found["antamLm"] = antam
            if 1000000 <= pgd <= 10000000:
                found["antamPegadaian"] = pgd

        # Cari teks buyback
        mb = re.search(r"BUYBACK[^0-9]{0,40}([0-9\.]{7,11})", html, flags=re.IGNORECASE)
        if mb:
            bb = clean_idr(mb.group(1))
            if 1000000 <= bb <= 10000000:
                found["buyback"] = bb
    except Exception as exc:
        print(f"[INFO] Gagal ambil data dari hargaemas.com: {exc}")
    return found


def scale_denominations(denoms: list, new_1g: int) -> list:
    base_1g = next((d["price"] for d in denoms if d["gram"] == 1), new_1g)
    if base_1g <= 0:
        return denoms
    ratio = new_1g / base_1g
    updated = []
    for d in denoms:
        if d["gram"] == 1:
            updated.append({"gram": 1, "price": new_1g})
        else:
            p = int(round((d["price"] * ratio) / 1000.0) * 1000)
            updated.append({"gram": d["gram"], "price": p})
    return updated


def main():
    if not os.path.exists(PRICES_PATH):
        raise SystemExit(f"File tidak ditemukan: {PRICES_PATH}")

    with open(PRICES_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    now_wib = datetime.now(WIB)
    today_iso = now_wib.strftime("%Y-%m-%d")

    fx = parse_spot_usd_idr()
    scraped = parse_hargaemas_com()
    changed = False

    if "usdIdr" in fx:
        old_fx = data["spot"]["usdIdr"]
        new_fx = fx["usdIdr"]
        if new_fx != old_fx:
            data["spot"]["usdIdrDelta"] = round(new_fx - old_fx, 2)
            data["spot"]["usdIdr"] = new_fx
            # Perbarui estimasi Spot IDR per gram berdasarkan XAU/oz terakhir
            new_idr_oz = round(data["spot"]["usdOz"] * new_fx)
            new_idr_gr = round(new_idr_oz / 31.1034768)
            data["spot"]["idrGrDelta"] = new_idr_gr - data["spot"]["idrGr"]
            data["spot"]["idrOz"] = new_idr_oz
            data["spot"]["idrGr"] = new_idr_gr
            changed = True

    if "antamLm" in scraped:
        new_price = scraped["antamLm"]
        cur = data["brands"]["antamLm"]
        if new_price != cur["price1g"]:
            cur["prev1g"] = cur["price1g"]
            cur["price1g"] = new_price
            cur["denominations"] = scale_denominations(cur["denominations"], new_price)
            changed = True

    if "buyback" in scraped:
        new_bb = scraped["buyback"]
        cur = data["brands"]["antamLm"]
        if new_bb != cur["buyback1g"]:
            cur["prevBuyback1g"] = cur["buyback1g"]
            cur["buyback1g"] = new_bb
            changed = True

    if "antamPegadaian" in scraped:
        new_pgd = scraped["antamPegadaian"]
        cur = data["brands"]["antamPegadaian"]
        if new_pgd != cur["price1g"]:
            cur["prev1g"] = cur["price1g"]
            cur["price1g"] = new_pgd
            cur["denominations"] = scale_denominations(cur["denominations"], new_pgd)
            changed = True

    if changed:
        data["updatedAt"] = now_wib.isoformat(timespec="seconds")
        data["date"] = today_iso
        data["lastUpdatedLabel"] = format_date_label(now_wib)
        data["sourceNote"] = f"Diperbarui otomatis via GitHub Actions ({today_iso} {now_wib.strftime('%H:%M')} WIB)"

        entry = {
            "date": today_iso,
            "antamLm": data["brands"]["antamLm"]["price1g"],
            "buyback": data["brands"]["antamLm"]["buyback1g"],
            "ubs": data["brands"]["ubs"]["price1g"],
            "galeri24": data["brands"]["galeri24"]["price1g"],
            "source": "Otomatis",
        }
        hist = data.get("history", [])
        idx = next((i for i, h in enumerate(hist) if h["date"] == today_iso), -1)
        if idx >= 0:
            hist[idx] = entry
        else:
            hist.append(entry)
        data["history"] = hist[-60:]  # simpan maks 60 hari terakhir

        with open(PRICES_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"[OK] prices.json berhasil diperbarui untuk {today_iso}.")
    else:
        print("[OK] Tidak ada perubahan harga baru atau sumber tidak mengembalikan angka baru.")


if __name__ == "__main__":
    main()
