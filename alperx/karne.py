"""Güvenlik Karnesi: bulguları 100 üzerinden puana ve AA–FF harf notuna çevirir.

Türk üniversitelerindeki harf notu sistemi kullanılır; herkes bir bakışta anlar.
"""
from __future__ import annotations

from collections import Counter

from .cekirdek import SEVIYE_PUAN

NOTLAR = [  # (alt sınır, harf, yorum)
    (90, "AA", "Pekiyi. Saldırgan burada pek bir şey bulamaz."),
    (85, "BA", "Çok iyi. Birkaç ince ayar kaldı."),
    (80, "BB", "İyi. Temel savunma yerinde."),
    (75, "CB", "Orta üstü. Kolay düzeltilecek açıklar var."),
    (70, "CC", "Orta. Bir saldırganın ilgisini çeker."),
    (60, "DC", "Zayıf. Ciddi eksikler var."),
    (50, "DD", "Çok zayıf. Hızla müdahale edilmeli."),
    (0, "FF", "Kaldı. Kapı ardına kadar açık."),
]


def hesapla(bulgular: list) -> dict:
    sayim = Counter(b.seviye for b in bulgular)
    ceza = 0
    # Aynı seviyeden çok sayıda bulgu sınırsız düşürmesin diye azalan ceza
    for seviye, adet in sayim.items():
        p = SEVIYE_PUAN.get(seviye, 0)
        ceza += sum(p / (1 + i * 0.5) for i in range(adet))
    puan = max(0, round(100 - ceza))
    # Tek bir kritik bulgu bile notu en fazla DC'ye sınırlar
    if sayim.get("KRİTİK"):
        puan = min(puan, 64)
    for alt, harf, yorum in NOTLAR:
        if puan >= alt:
            return {"puan": puan, "harf": harf, "yorum": yorum, "sayim": dict(sayim)}
    return {"puan": puan, "harf": "FF", "yorum": NOTLAR[-1][2], "sayim": dict(sayim)}
