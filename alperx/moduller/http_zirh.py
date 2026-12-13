"""HTTP zırhı: güvenlik başlıkları, HTTPS yönlendirmesi, çerez bayrakları, bilgi sızıntısı."""
from __future__ import annotations

import re

from ..cekirdek import Bulgu, TaramaSonucu, istek, bilgi

MODUL = "HTTP"

BASLIKLAR = {
    "strict-transport-security": ("YÜKSEK", "HSTS başlığı yok",
                                  "Tarayıcı HTTPS'i zorunlu tutmuyor; SSL-strip saldırısına açık.",
                                  "Strict-Transport-Security: max-age=31536000; includeSubDomains"),
    "content-security-policy": ("ORTA", "Content-Security-Policy yok",
                                "XSS saldırılarına karşı ikinci savunma hattı eksik.",
                                "Önce Content-Security-Policy-Report-Only ile başla."),
    "x-frame-options": ("ORTA", "Clickjacking koruması yok",
                        "Site başka bir sayfaya iframe ile gömülebilir.",
                        "X-Frame-Options: DENY (veya CSP frame-ancestors 'none')"),
    "x-content-type-options": ("DÜŞÜK", "X-Content-Type-Options yok",
                               "Tarayıcı MIME türünü tahmin edebilir (MIME sniffing).",
                               "X-Content-Type-Options: nosniff"),
    "referrer-policy": ("DÜŞÜK", "Referrer-Policy yok",
                        "URL'lerdeki hassas bilgiler başka sitelere sızabilir.",
                        "Referrer-Policy: strict-origin-when-cross-origin"),
    "permissions-policy": ("DÜŞÜK", "Permissions-Policy yok",
                           "Kamera, mikrofon, konum gibi API'ler kısıtlanmamış.",
                           "Permissions-Policy: camera=(), microphone=(), geolocation=()"),
}

SURUM_DESENI = re.compile(r"\d+\.\d+")


def calistir(hedef: str, sonuc: TaramaSonucu) -> None:
    # 1) HTTP -> HTTPS yönlendirmesi
    duz = istek(f"http://{hedef}/", yonlendir=False)
    if duz is not None:
        konum = duz.basliklar.get("location", "")
        if duz.durum in (301, 302, 307, 308) and konum.startswith("https://"):
            bilgi(f"HTTP → HTTPS yönlendirmesi var ({duz.durum}).")
        elif duz.durum < 400:
            sonuc.ekle(Bulgu(MODUL, "YÜKSEK", "HTTP trafiği HTTPS'e yönlendirilmiyor",
                             "Ziyaretçiler şifresiz bağlantıda kalabilir; ağdaki herkes trafiği okuyabilir.",
                             "Tüm HTTP isteklerini 301 ile HTTPS'e yönlendir."))

    # 2) HTTPS ana sayfa
    y = istek(f"https://{hedef}/")
    if y is None:
        sonuc.ekle(Bulgu(MODUL, "BİLGİ", "HTTPS üzerinden bağlanılamadı",
                         "443 portu kapalı ya da sertifika doğrulanamadı."))
        return
    b = y.basliklar
    sonuc.veriler["http"] = {"durum": y.durum, "son_url": y.url,
                             "basliklar": {k: v for k, v in b.items()}}
    bilgi(f"HTTPS yanıtı: {y.durum}  ·  {y.url}")

    for ad, (seviye, baslik, aciklama, oneri) in BASLIKLAR.items():
        if ad == "x-frame-options" and "frame-ancestors" in b.get("content-security-policy", ""):
            continue
        if ad not in b:
            sonuc.ekle(Bulgu(MODUL, seviye, baslik, aciklama, oneri))

    hsts = b.get("strict-transport-security", "")
    m = re.search(r"max-age=(\d+)", hsts)
    if m and int(m.group(1)) < 15_552_000:
        sonuc.ekle(Bulgu(MODUL, "DÜŞÜK", "HSTS süresi çok kısa",
                         "max-age en az 6 ay (15552000) olmalı.", "max-age=31536000 kullan.", hsts))

    # 3) Sürüm sızıntısı
    for ad in ("server", "x-powered-by", "x-aspnet-version", "x-generator"):
        deger = b.get(ad, "")
        if deger and SURUM_DESENI.search(deger):
            sonuc.ekle(Bulgu(MODUL, "DÜŞÜK", f"'{ad}' başlığı yazılım sürümünü sızdırıyor",
                             "Saldırgan bilinen açıkları (CVE) doğrudan bu sürüme göre arar.",
                             "Sürüm bilgisini başlıklardan kaldır.", f"{ad}: {deger}"))

    # 4) Çerezler
    ham = b.get("set-cookie", "")
    if ham:
        for cerez in re.split(r",(?=\s*[A-Za-z0-9_\-]+=)", ham):
            ad = cerez.split("=", 1)[0].strip()
            kucuk = cerez.lower()
            eksik = [n for n, k in (("Secure", "secure"), ("HttpOnly", "httponly"),
                                    ("SameSite", "samesite")) if k not in kucuk]
            if eksik:
                sonuc.ekle(Bulgu(MODUL, "ORTA" if "Secure" in eksik or "HttpOnly" in eksik else "DÜŞÜK",
                                 f"'{ad}' çerezinde eksik bayrak: {', '.join(eksik)}",
                                 "Oturum çerezleri çalınabilir veya CSRF'e açık olabilir.",
                                 "Çerezleri Secure; HttpOnly; SameSite=Lax ile gönder."))

    # 5) CORS
    acao = b.get("access-control-allow-origin", "")
    if acao == "*" and b.get("access-control-allow-credentials", "").lower() == "true":
        sonuc.ekle(Bulgu(MODUL, "YÜKSEK", "Tehlikeli CORS yapılandırması",
                         "Her kökene kimlik bilgili istek izni veriliyor.",
                         "Access-Control-Allow-Origin'i güvenilen alan adlarıyla sınırla."))
