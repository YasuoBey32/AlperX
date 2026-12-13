"""Ek çıktı biçimleri: Markdown (GitHub/Notion'a yapıştır) ve SARIF (GitHub Code Scanning)."""
from __future__ import annotations

import hashlib
import json

from . import __version__

SIRA = ["KRİTİK", "YÜKSEK", "ORTA", "DÜŞÜK", "BİLGİ"]
SARIF_SEVIYE = {"KRİTİK": "error", "YÜKSEK": "error", "ORTA": "warning", "DÜŞÜK": "note", "BİLGİ": "note"}
SARIF_PUAN = {"KRİTİK": "9.5", "YÜKSEK": "7.5", "ORTA": "5.0", "DÜŞÜK": "3.0", "BİLGİ": "0.0"}
EMOJI = {"KRİTİK": "🟣", "YÜKSEK": "🔴", "ORTA": "🟠", "DÜŞÜK": "🔵", "BİLGİ": "⚪"}


def markdown(sonuc, karne: dict, yol: str) -> str:
    s = [f"# 🛡️ AlperX Güvenlik Karnesi: `{sonuc.hedef}`", "",
         f"**Not:** {karne['harf']} · **Puan:** {karne['puan']}/100 · {karne['yorum']}  ",
         f"**Tarih:** {sonuc.baslangic[:19].replace('T', ' ')}", "",
         "| Seviye | Adet |", "|---|---|"]
    s += [f"| {EMOJI[x]} {x} | {karne['sayim'].get(x, 0)} |" for x in SIRA]
    s += ["", "## Bulgular", ""]
    for b in sorted(sonuc.bulgular, key=lambda b: SIRA.index(b.seviye)):
        s.append(f"- {EMOJI[b.seviye]} **[{b.seviye}] {b.baslik}** _({b.modul})_")
        if b.aciklama:
            s.append(f"  - {b.aciklama}")
        if b.oneri:
            s.append(f"  - ✅ **Çözüm:** {b.oneri}")
        if b.kanit:
            s.append(f"  - `{b.kanit}`")
    s += ["", f"_AlperX v{__version__} · Eren Yılmaz_"]
    with open(yol, "w", encoding="utf-8") as f:
        f.write("\n".join(s) + "\n")
    return yol


def sarif(sonuc, yol: str) -> str:
    kurallar, sonuclar, goruldu = [], [], set()
    for b in sonuc.bulgular:
        kid = f"ALPERX/{b.modul}/{hashlib.md5(b.baslik.encode()).hexdigest()[:8]}"
        if kid not in goruldu:
            goruldu.add(kid)
            kurallar.append({"id": kid, "name": b.baslik[:100],
                             "shortDescription": {"text": b.baslik},
                             "fullDescription": {"text": b.aciklama or b.baslik},
                             "help": {"text": b.oneri or "-"},
                             "properties": {"security-severity": SARIF_PUAN[b.seviye],
                                            "tags": ["security", b.modul]}})
        sonuclar.append({"ruleId": kid, "level": SARIF_SEVIYE[b.seviye],
                         "message": {"text": f"{b.baslik}. {b.oneri}".strip()},
                         "locations": [{"physicalLocation": {"artifactLocation": {
                             "uri": f"https://{sonuc.hedef}/"}}}]})
    veri = {"$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0",
            "runs": [{"tool": {"driver": {"name": "AlperX", "version": __version__,
                                          "informationUri": "https://github.com/YasuoBey32/AlperX",
                                          "rules": kurallar}},
                      "results": sonuclar}]}
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)
    return yol
