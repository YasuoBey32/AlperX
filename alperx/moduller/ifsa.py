"""İfşa avcısı: yanlışlıkla herkese açık bırakılmış hassas dosyalar.

Her dosya için tek bir GET isteği atılır ve içerik imzayla doğrulanır;
böylece "her şeye 200 dönen" sitelerde sahte alarm üretilmez.
"""
from __future__ import annotations

import secrets

from ..cekirdek import Bulgu, TaramaSonucu, istek, bilgi

MODUL = "İFŞA"

# (yol, seviye, başlık, içerikte aranacak imza)
HEDEFLER = [
    ("/.git/HEAD", "KRİTİK", "Git deposu herkese açık (.git)", "ref:"),
    ("/.env", "KRİTİK", ".env dosyası herkese açık (şifreler/API anahtarları)", "="),
    ("/.DS_Store", "DÜŞÜK", ".DS_Store dosyası açık (dizin yapısı sızıyor)", "Bud1"),
    ("/wp-config.php.bak", "KRİTİK", "WordPress yapılandırma yedeği açık", "DB_PASSWORD"),
    ("/config.php.bak", "YÜKSEK", "PHP yapılandırma yedeği açık", "<?php"),
    ("/backup.zip", "YÜKSEK", "Site yedeği (backup.zip) indirilebilir", "PK"),
    ("/backup.sql", "KRİTİK", "Veritabanı dökümü (backup.sql) indirilebilir", "INSERT INTO"),
    ("/phpinfo.php", "ORTA", "phpinfo() sayfası açık", "PHP Version"),
    ("/server-status", "ORTA", "Apache server-status açık", "Apache Server Status"),
    ("/.svn/entries", "YÜKSEK", "SVN deposu herkese açık", ""),
    ("/docker-compose.yml", "ORTA", "docker-compose.yml açık (altyapı bilgisi)", "services"),
    ("/.htpasswd", "KRİTİK", ".htpasswd açık (parola özetleri)", ":"),
]


HTML_BEKLENEN = {"/phpinfo.php", "/server-status"}


def _imza_var(govde: bytes, imza: str) -> bool:
    if not imza:
        return len(govde) > 0
    return imza.encode() in govde[:20_000]


def calistir(hedef: str, sonuc: TaramaSonucu) -> None:
    taban = f"https://{hedef}"

    # Sahte pozitif kontrolü: var olmayan bir sayfa 200 dönüyor mu?
    kontrol = istek(f"{taban}/alperx-{secrets.token_hex(6)}.txt")
    joker_govde = kontrol.govde[:2000] if kontrol and kontrol.durum == 200 else None

    bulunan = []
    for yol, seviye, baslik, imza in HEDEFLER:
        y = istek(taban + yol, yonlendir=False, sinir=64_000)
        if not y or y.durum != 200 or not y.govde:
            continue
        if joker_govde is not None and y.govde[:2000] == joker_govde:
            continue
        bas = y.govde[:600].lower()
        html_mi = b"<html" in bas or b"<!doctype" in bas
        if html_mi and yol not in HTML_BEKLENEN:
            continue
        if _imza_var(y.govde, imza):
            bulunan.append(yol)
            sonuc.ekle(Bulgu(MODUL, seviye, baslik,
                             "Bu dosya saldırganlara doğrudan iç bilgi veya erişim sağlayabilir.",
                             f"{yol} yolunu sunucuda engelle ve dosyayı web kökünden kaldır.",
                             taban + yol))

    # robots.txt: "saklanan" yolları göster
    r = istek(f"{taban}/robots.txt")
    if r and r.durum == 200 and b"isallow" in r.govde:
        yollar = [s.split(":", 1)[1].strip() for s in r.metin().splitlines()
                  if s.lower().startswith("disallow:") and s.split(":", 1)[1].strip() not in ("", "/")]
        sonuc.veriler["robots_gizli"] = yollar[:50]
        if yollar:
            bilgi(f"robots.txt {len(yollar)} 'gizli' yol listeliyor: {', '.join(yollar[:5])}")

    # security.txt: iyi uygulama kontrolü
    st = istek(f"{taban}/.well-known/security.txt")
    if not (st and st.durum == 200 and b"contact" in st.govde.lower()):
        sonuc.ekle(Bulgu(MODUL, "BİLGİ", "security.txt yok",
                         "Açık bulan iyi niyetli araştırmacılar sana nasıl ulaşacağını bilemez.",
                         "/.well-known/security.txt oluştur (RFC 9116)."))

    bilgi(f"{len(HEDEFLER)} hassas yol denendi, {len(bulunan)} ifşa bulundu.")
