"""JS sır avcısı: sitenin herkese açık JavaScript dosyalarında sızmış API anahtarları.

Bulunan anahtarlar raporda maskelenir (ilk 6 + son 4 karakter); tam değer asla yazılmaz.
"""
from __future__ import annotations

import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from ..cekirdek import Bulgu, TaramaSonucu, istek, bilgi

MODUL = "JS-SIR"
EN_FAZLA_DOSYA = 25

DESENLER = [
    ("AWS erişim anahtarı", "KRİTİK", r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("Google API anahtarı", "ORTA", r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    ("Stripe gizli anahtarı", "KRİTİK", r"\bsk_live_[0-9a-zA-Z]{24,}\b"),
    ("GitHub token", "KRİTİK", r"\b(ghp|gho|ghu|ghs|ghr)_[0-9A-Za-z]{36}\b"),
    ("GitHub ince taneli token", "KRİTİK", r"\bgithub_pat_[0-9A-Za-z_]{60,}\b"),
    ("Slack token", "YÜKSEK", r"\bxox[baprs]-[0-9A-Za-z\-]{10,}\b"),
    ("Slack webhook", "YÜKSEK", r"https://hooks\.slack\.com/services/T[0-9A-Z]+/B[0-9A-Z]+/[0-9A-Za-z]+"),
    ("Discord webhook", "YÜKSEK", r"https://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w\-]+"),
    ("Telegram bot token", "YÜKSEK", r"\b\d{8,10}:AA[0-9A-Za-z_\-]{33}\b"),
    ("OpenAI API anahtarı", "KRİTİK", r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{40,}\b"),
    ("SendGrid anahtarı", "YÜKSEK", r"\bSG\.[\w\-]{22}\.[\w\-]{43}\b"),
    ("Twilio anahtarı", "YÜKSEK", r"\bSK[0-9a-fA-F]{32}\b"),
    ("Mailgun anahtarı", "YÜKSEK", r"\bkey-[0-9a-zA-Z]{32}\b"),
    ("Özel anahtar (private key)", "KRİTİK", r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    ("Firebase veritabanı", "BİLGİ", r"https://[a-z0-9\-]+\.firebaseio\.com"),
    ("Veritabanı bağlantı dizesi", "KRİTİK",
     r"\b(?:mongodb(?:\+srv)?|postgres(?:ql)?|mysql|redis)://[^\s'\"<>]+:[^\s'\"<>@]+@[^\s'\"<>]+"),
]
DERLI = [(a, s, re.compile(d)) for a, s, d in DESENLER]


def maskele(deger: str) -> str:
    if len(deger) <= 12:
        return deger[:3] + "…"
    return f"{deger[:6]}…{deger[-4:]}"


def _tara(url: str) -> list[tuple[str, str, str, str]]:
    y = istek(url, sinir=3_000_000)
    if not y or y.durum != 200:
        return []
    metin = y.metin(3_000_000)
    bulunan = []
    for ad, seviye, desen in DERLI:
        for m in desen.finditer(metin):
            bulunan.append((ad, seviye, url, maskele(m.group(0))))
    return bulunan


def calistir(hedef: str, sonuc: TaramaSonucu) -> None:
    taban = f"https://{hedef}/"
    y = istek(taban)
    if not y:
        bilgi("Ana sayfa alınamadı; JS taraması atlandı.")
        return
    html = y.metin()
    kaynaklar = set()
    for src in re.findall(r"<script[^>]+src=[\"']([^\"']+)", html, re.I):
        tam = urllib.parse.urljoin(y.url, src)
        alan = urllib.parse.urlparse(tam).hostname or ""
        if alan == hedef or alan.endswith("." + hedef):
            kaynaklar.add(tam)
    dosyalar = sorted(kaynaklar)[:EN_FAZLA_DOSYA]

    bulunan = []
    # Satır içi scriptler de taranır
    for ad, seviye, desen in DERLI:
        for m in desen.finditer(html):
            bulunan.append((ad, seviye, y.url, maskele(m.group(0))))
    with ThreadPoolExecutor(max_workers=8) as havuz:
        for liste in havuz.map(_tara, dosyalar):
            bulunan.extend(liste)

    bilgi(f"Ana sayfa + {len(dosyalar)} JavaScript dosyası tarandı.")
    goruldu = set()
    for ad, seviye, url, maske in bulunan:
        if (ad, maske) in goruldu:
            continue
        goruldu.add((ad, maske))
        sonuc.ekle(Bulgu(MODUL, seviye, f"Herkese açık JS içinde {ad}",
                         "Tarayıcıya gönderilen her dosyayı herkes okuyabilir. Bu anahtar çalınmış sayılmalı.",
                         "Anahtarı HEMEN iptal et/yenile, sunucu tarafına taşı ve ortam değişkeninden oku.",
                         f"{url}  →  {maske}"))
