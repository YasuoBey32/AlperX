"""Şifre Kalkanı: şifren sızdırılmış mı, ne kadar güçlü, ve güçlü şifre üretici.

Şifren ASLA internete gönderilmez. Have I Been Pwned'ın k-anonimlik yöntemi
kullanılır: şifrenin SHA-1 özetinin sadece ilk 5 karakteri gönderilir, eşleşme
senin cihazında yapılır.
"""
from __future__ import annotations

import hashlib
import math
import re
import secrets
import string

from ..cekirdek import R, istek

# Türkiye'de en sık görülen şifre kalıpları
TR_YAYGIN = ["galatasaray", "fenerbahce", "besiktas", "trabzonspor", "cimbom", "ataturk",
             "turkiye", "istanbul", "ankara", "izmir", "sifre", "parola", "qwerty", "asdasd",
             "123456", "654321", "111111", "000000", "aaaaaa", "seviyorum", "askim", "canim",
             "mehmet", "mustafa", "ahmet", "ayse", "fatma", "emine", "zeynep", "elif", "yusuf",
             "1903", "1907", "1905", "1967", "admin", "password", "iloveyou", "allah", "bismillah"]

KLAVYE = ["qwertyuiop", "asdfghjkl", "zxcvbnm", "1234567890", "qazwsx", "ğüşiöç"]

# Hatırlanabilir parola cümleleri için Türkçe kelimeler
KELIMELER = ("ada akrep alev anka arslan atmaca ayaz bahar balina bulut buzul ceylan çakal çam "
             "çelik demir deniz doğan duman ejder elmas fırtına gece gölge güneş hilal ırmak "
             "kartal kaya kılıç kurt kutup lale leylek liman mavi meşe mızrak nehir okyanus orman "
             "pars pusula rüzgar sahil saman şahin şimşek tilki toprak tufan turna yakut yaprak "
             "yıldız yunus zafer zümrüt alp bozkurt yay kalkan sancak tuğ otağ börü").split()


def sizinti_sayisi(sifre: str) -> int | None:
    ozet = hashlib.sha1(sifre.encode("utf-8")).hexdigest().upper()
    on, son = ozet[:5], ozet[5:]
    y = istek(f"https://api.pwnedpasswords.com/range/{on}", basliklar={"Add-Padding": "true"},
              sinir=2_000_000)
    if not y or y.durum != 200:
        return None
    for satir in y.metin(2_000_000).splitlines():
        s, _, adet = satir.partition(":")
        if s.strip() == son:
            return int(adet.strip() or 0)
    return 0


def guc(sifre: str) -> dict:
    havuz = 0
    if re.search(r"[a-zçğıöşü]", sifre):
        havuz += 32
    if re.search(r"[A-ZÇĞİÖŞÜ]", sifre):
        havuz += 32
    if re.search(r"\d", sifre):
        havuz += 10
    if re.search(r"[^\w]", sifre):
        havuz += 33
    entropi = len(sifre) * math.log2(havuz) if havuz else 0.0
    uyarilar = []
    kucuk = sifre.lower()
    for k in TR_YAYGIN:
        if k in kucuk:
            uyarilar.append(f"Çok yaygın kalıp içeriyor: '{k}'")
            entropi *= 0.55
            break
    for k in KLAVYE:
        for i in range(len(k) - 3):
            if k[i:i + 4] in kucuk:
                uyarilar.append("Klavye dizisi içeriyor (qwer, asdf, 1234…)")
                entropi *= 0.7
                break
        else:
            continue
        break
    if re.search(r"(19[5-9]\d|20[0-2]\d)", sifre):
        uyarilar.append("Yıl içeriyor (doğum yılı tahmin edilmesi en kolay şeydir)")
        entropi *= 0.85
    if re.search(r"(.)\1\1", sifre):
        uyarilar.append("Aynı karakter 3+ kez tekrar ediyor")
        entropi *= 0.85
    if len(sifre) < 10:
        uyarilar.append("10 karakterden kısa")
    # Saniyede 10 milyar tahmin (modern GPU kümesi, hızlı özet)
    saniye = (2 ** entropi) / 2 / 1e10
    return {"entropi": round(entropi, 1), "kirilma": sure_yaz(saniye), "uyarilar": uyarilar,
            "seviye": "ÇOK ZAYIF" if entropi < 35 else "ZAYIF" if entropi < 50 else
            "ORTA" if entropi < 65 else "GÜÇLÜ" if entropi < 85 else "ÇOK GÜÇLÜ"}


def sure_yaz(sn: float) -> str:
    if sn > 4.35e26:  # evrenin yaşı (~13.8 milyar yıl) x 1 milyon
        return "evrenin yaşından milyonlarca kat uzun"
    for birim, s in (("milyar yıl", 3.15e16), ("milyon yıl", 3.15e13), ("yıl", 3.15e7),
                     ("gün", 86400), ("saat", 3600), ("dakika", 60)):
        if sn >= s:
            return f"{sn / s:,.0f} {birim}".replace(",", ".")
    return "anında" if sn < 1 else f"{sn:.0f} saniye"


def uret(kelime: int = 0, uzunluk: int = 20) -> str:
    if kelime:
        parcalar = [secrets.choice(KELIMELER).capitalize() for _ in range(kelime)]
        return "-".join(parcalar) + "-" + str(secrets.randbelow(90) + 10)
    alfabe = string.ascii_letters + string.digits + "!@#$%^&*-_=+?"
    while True:
        s = "".join(secrets.choice(alfabe) for _ in range(uzunluk))
        if (any(c.islower() for c in s) and any(c.isupper() for c in s)
                and any(c.isdigit() for c in s) and any(c in "!@#$%^&*-_=+?" for c in s)):
            return s


def yazdir(sifre: str, ag: bool = True) -> None:
    g = guc(sifre)
    renk = {"ÇOK ZAYIF": R.MOR, "ZAYIF": R.KIRMIZI, "ORTA": R.SARI}.get(g["seviye"], R.YESIL)
    print(f"\n{R.KALIN}🔐 ŞİFRE KALKANI{R.SIFIRLA}")
    print(f"  Güç       : {renk}{R.KALIN}{g['seviye']}{R.SIFIRLA}  ({g['entropi']} bit)")
    print(f"  Kırılma   : ~{g['kirilma']} {R.GRI}(10 milyar tahmin/sn){R.SIFIRLA}")
    if ag:
        adet = sizinti_sayisi(sifre)
        if adet is None:
            print(f"  Sızıntı   : {R.GRI}kontrol edilemedi (bağlantı yok){R.SIFIRLA}")
        elif adet:
            print(f"  {R.MOR}{R.KALIN}  ⚠ Sızmış şifreler saldırgan sözlüklerinde ilk sırada denenir: "
                  f"gerçek kırılma süresi ANINDA.{R.SIFIRLA}")
            print(f"  Sızıntı   : {R.KIRMIZI}{R.KALIN}EVET! {adet:,} kez sızdırılmış veri setlerinde görüldü."
                  .replace(",", ".") + f"{R.SIFIRLA}")
            print(f"              {R.KIRMIZI}Bu şifreyi kullandığın HER yerde hemen değiştir.{R.SIFIRLA}")
        else:
            print(f"  Sızıntı   : {R.YESIL}Bilinen sızıntılarda yok ✔{R.SIFIRLA}")
    for u in g["uyarilar"]:
        print(f"  {R.SARI}!{R.SIFIRLA} {u}")
    print(f"\n  {R.GRI}Öneri: {uret(4)}   ya da   {uret()}{R.SIFIRLA}\n")
