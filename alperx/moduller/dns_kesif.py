"""DNS keşfi: DNS-over-HTTPS ile kayıtlar, SPF, DMARC, CAA, DNSSEC.

Yerel DNS çözümleyicisine bağımlı değildir; Termux'ta da sorunsuz çalışır.
"""
from __future__ import annotations

from ..cekirdek import Bulgu, TaramaSonucu, bilgi, doh

MODUL = "DNS"
TURLER = ["A", "AAAA", "MX", "NS", "TXT", "CAA"]


def sorgula(ad: str, tur: str) -> tuple[list[str], bool]:
    k, ad_, _ = doh(ad, tur)
    return k, ad_


def calistir(hedef: str, sonuc: TaramaSonucu) -> None:
    kayit = {}
    dnssec = False
    for tur in TURLER:
        k, ad = sorgula(hedef, tur)
        kayit[tur] = k
        dnssec = dnssec or ad
        if k:
            bilgi(f"{tur:<5} {', '.join(k[:4])}{' …' if len(k) > 4 else ''}")
    sonuc.veriler["dns"] = kayit

    if not kayit["A"] and not kayit["AAAA"]:
        sonuc.ekle(Bulgu(MODUL, "BİLGİ", "Alan adı bir IP adresine çözümlenmiyor",
                         "A/AAAA kaydı bulunamadı."))

    # SPF
    spf = [t for t in kayit["TXT"] if t.lower().startswith("v=spf1")]
    if kayit["MX"] and not spf:
        sonuc.ekle(Bulgu(MODUL, "YÜKSEK", "SPF kaydı yok",
                         "Bu alan adı adına herkes e-posta gönderebilir (sahte e-posta / phishing).",
                         "TXT kaydı ekle: v=spf1 include:<sağlayıcın> -all"))
    elif len(spf) > 1:
        sonuc.ekle(Bulgu(MODUL, "ORTA", "Birden fazla SPF kaydı var",
                         "RFC 7208'e göre birden fazla SPF kaydı 'permerror' üretir.",
                         "SPF kayıtlarını tek bir TXT kaydında birleştir.", " | ".join(spf)))
    elif spf:
        s = spf[0].replace(" ", "").lower()
        if s.endswith("+all"):
            sonuc.ekle(Bulgu(MODUL, "KRİTİK", "SPF '+all' ile bitiyor",
                             "Tüm dünyaya bu alan adı adına e-posta gönderme izni veriliyor.",
                             "'+all' yerine '-all' kullan.", spf[0]))
        elif s.endswith("?all"):
            sonuc.ekle(Bulgu(MODUL, "ORTA", "SPF '?all' (nötr) kullanıyor",
                             "SPF koruması fiilen etkisiz.", "'~all' veya '-all' kullan.", spf[0]))

    # DMARC
    dmarc, _ = sorgula(f"_dmarc.{hedef}", "TXT")
    dmarc = [d for d in dmarc if d.lower().startswith("v=dmarc1")]
    sonuc.veriler["dmarc"] = dmarc
    if kayit["MX"] or spf:
        if not dmarc:
            sonuc.ekle(Bulgu(MODUL, "YÜKSEK", "DMARC kaydı yok",
                             "Sahte e-postalar alıcı sunucular tarafından reddedilmez.",
                             "_dmarc TXT kaydı ekle: v=DMARC1; p=quarantine; rua=mailto:dmarc@" + hedef))
        else:
            d = dmarc[0].replace(" ", "").lower()
            if "p=none" in d:
                sonuc.ekle(Bulgu(MODUL, "ORTA", "DMARC politikası 'p=none'",
                                 "DMARC sadece izliyor, sahte e-postaları engellemiyor.",
                                 "İzleme bittikten sonra p=quarantine ya da p=reject'e geç.", dmarc[0]))

    if not kayit["CAA"]:
        sonuc.ekle(Bulgu(MODUL, "DÜŞÜK", "CAA kaydı yok",
                         "Herhangi bir sertifika otoritesi bu alan adı için sertifika üretebilir.",
                         "CAA kaydı ekle: 0 issue \"letsencrypt.org\""))
    if not dnssec:
        sonuc.ekle(Bulgu(MODUL, "DÜŞÜK", "DNSSEC doğrulanmadı",
                         "DNS yanıtları imzalı değil; DNS zehirleme saldırılarına karşı korumasız.",
                         "Alan adı sağlayıcının panelinden DNSSEC'i etkinleştir."))
