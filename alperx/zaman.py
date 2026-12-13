"""Zaman Makinesi: iki taramayı karşılaştırır. Ne düzeldi, ne yeni çıktı?"""
from __future__ import annotations

import json

from .cekirdek import R, SEVIYE_RENK, baslik_yaz


def yukle(yol: str) -> dict:
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def karsilastir(eski_yol: str, yeni_yol: str) -> int:
    eski, yeni = yukle(eski_yol), yukle(yeni_yol)
    a = {f"{b['modul']}|{b['baslik']}": b for b in eski["bulgular"]}
    b = {f"{x['modul']}|{x['baslik']}": x for x in yeni["bulgular"]}

    baslik_yaz(f"ZAMAN MAKİNESİ · {yeni['hedef']}")
    print(f"  {eski['baslangic'][:16]}  →  {yeni['baslangic'][:16]}")
    ek, yk = eski["karne"], yeni["karne"]
    fark = yk["puan"] - ek["puan"]
    renk = R.YESIL if fark > 0 else R.KIRMIZI if fark < 0 else R.GRI
    print(f"  Karne: {ek['harf']} ({ek['puan']})  →  {yk['harf']} ({yk['puan']})  "
          f"{renk}{'+' if fark > 0 else ''}{fark}{R.SIFIRLA}")

    duzelen = [a[k] for k in a if k not in b]
    yeni_c = [b[k] for k in b if k not in a]
    print(f"\n  {R.YESIL}✔ Düzelen ({len(duzelen)}){R.SIFIRLA}")
    for x in duzelen:
        print(f"    - {x['baslik']}")
    print(f"\n  {R.KIRMIZI}✘ Yeni çıkan ({len(yeni_c)}){R.SIFIRLA}")
    for x in yeni_c:
        print(f"    + {SEVIYE_RENK.get(x['seviye'], '')}[{x['seviye']}]{R.SIFIRLA} {x['baslik']}")

    ea, ya = set(eski["veriler"].get("alt_alanlar", [])), set(yeni["veriler"].get("alt_alanlar", []))
    if ya - ea:
        print(f"\n  {R.SARI}◆ Yeni alt alan adları ({len(ya - ea)}){R.SIFIRLA}")
        for x in sorted(ya - ea)[:20]:
            print(f"    + {x}")
    print()
    return 1 if yeni_c else 0
