"""QR Dolandırıcılık Analizi (quishing): fotoğraftaki ya da ekran görüntüsündeki QR
kodu çözer, içeriğin türünü açıklar, içindeki linki Link Dedektifi'ne gönderir.

Çözme sırası:
  1. Sistemde `zbarimg` varsa (Termux: pkg install zbar) önce o denenir.
  2. Yoksa ya da okuyamazsa AlperX'in saf Python QR çözücüsü (alperx.qrcoz) devreye girer.
  3. İkisi de olmazsa kullanıcı QR içeriğini metin olarak verebilir (--metin).

Yaygın QR dolandırıcılıkları: otopark/şarj istasyonu üstüne yapıştırılmış sahte ödeme
QR'ı, sahte "kargo teslim" QR'ı, restoran menüsü yerine oltalama sitesi, kripto cüzdan
adresi değiştirilmiş bağış QR'ı, otomatik SMS/arama başlatan QR.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess

from ..cekirdek import R

URL_DESENI = re.compile(r"(?i)\b((?:https?://|www\.)[^\s<>\"']+)")


def zbar_coz(yol: str) -> list | None:
    """zbarimg ile çözer. zbarimg yoksa None, okuyamazsa []."""
    arac = shutil.which("zbarimg")
    if not arac:
        return None
    try:
        c = subprocess.run([arac, "--raw", "-q", "-Sdisable", "-Sqrcode.enable", yol],
                           capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if c.returncode not in (0, 4):
        return []
    metin = c.stdout.decode("utf-8", errors="replace").strip()
    return [metin] if metin else []


def coz(yol: str, dahili: bool = False) -> tuple[list, str]:
    """(metinler, kullanılan yöntem) döner. Görüntü okunamazsa GoruntuHatasi fırlatır."""
    if not os.path.isfile(yol):
        raise FileNotFoundError(yol)
    if not dahili:
        z = zbar_coz(yol)
        if z:
            return z, "zbarimg"
    from .. import qrcoz
    return qrcoz.dosya_coz(yol), "AlperX dahili çözücü"


# ------------------------------------------------------------------ içerik türleri
def emv_coz(metin: str) -> dict | None:
    """EMVCo ödeme QR'ı (TR Karekod, FAST/TR QR, kartlı ödeme) TLV alanlarını çözer."""
    if not metin.startswith("000201"):
        return None
    alanlar: dict = {}
    i = 0
    try:
        while i + 4 <= len(metin):
            etiket, uz = metin[i:i + 2], int(metin[i + 2:i + 4])
            alanlar[etiket] = metin[i + 4:i + 4 + uz]
            i += 4 + uz
    except ValueError:
        return None
    para = {"949": "TL", "840": "USD", "978": "EUR", "826": "GBP"}
    return {"isyeri": alanlar.get("59", ""), "sehir": alanlar.get("60", ""),
            "tutar": alanlar.get("54", ""), "para": para.get(alanlar.get("53", ""), alanlar.get("53", "")),
            "dinamik": alanlar.get("01") == "12"}


def turu(metin: str) -> dict:
    """QR içeriğinin türünü ve kullanıcıya özel uyarıları belirler."""
    m = metin.strip()
    kucuk = m.lower()
    uyarilar: list = []
    url = None
    if kucuk.startswith(("http://", "https://")):
        tur, url = "Web bağlantısı", m.split()[0]
    elif kucuk.startswith("urlto:"):
        tur, url = "Web bağlantısı", m[6:].strip()
    elif kucuk.startswith("mebkm:"):
        tur = "Yer imi"
        b = re.search(r"URL:(.+?)(?<!\\);", m, re.I)
        url = b.group(1).replace("\\:", ":") if b else None
    elif kucuk.startswith("wifi:"):
        tur = "Wi-Fi ağı"
        ag = re.search(r"S:([^;]*)", m)
        sifre = re.search(r"T:([^;]*)", m)
        uyarilar.append(f"Telefonun '{ag.group(1) if ag else '?'}' ağına otomatik bağlanır. "
                        "Halka açık yerlerde sahte Wi-Fi ile trafiğin izlenebilir.")
        if sifre and sifre.group(1).upper() in ("NOPASS", ""):
            uyarilar.append("Şifresiz (açık) ağ: bu ağda banka/şifre işlemi yapma.")
    elif kucuk.startswith(("tel:",)):
        tur = "Telefon araması"
        uyarilar.append(f"Arama başlatır: {m[4:]}. Yurt dışı ya da 0900 ile başlayan ücretli "
                        "numaralara dikkat.")
    elif kucuk.startswith(("smsto:", "sms:", "mms:")):
        tur = "SMS gönderme"
        uyarilar.append("Hazır bir SMS gönderir; ücretli servis aboneliği dolandırıcılığında kullanılır.")
    elif kucuk.startswith("mailto:"):
        tur = "E-posta"
    elif kucuk.startswith("begin:vcard") or kucuk.startswith("mecard:"):
        tur = "Kartvizit"
    elif kucuk.startswith("otpauth://"):
        tur = "İki adımlı doğrulama (2FA) anahtarı"
        uyarilar.append("Bu QR bir hesabın 2FA gizli anahtarını içerir: kimseyle paylaşma, "
                        "sana başkası gönderdiyse hesabını ele geçirmeye çalışıyor olabilir.")
    elif re.match(r"^(bitcoin|ethereum|litecoin|tron|usdt|solana|bnb):", kucuk) or \
            re.match(r"^(0x[0-9a-f]{40}|(bc1|[13])[a-z0-9]{25,62}|T[1-9A-HJ-NP-Za-km-z]{33})$", m):
        tur = "Kripto para ödeme adresi"
        uyarilar.append("Kripto ödemeleri geri alınamaz. Bağış/ödeme QR'larının üstüne sahte "
                        "etiket yapıştırılır: adresi resmi kaynaktan karakter karakter doğrula.")
    elif m.startswith("000201"):
        tur = "Ödeme QR'ı (TR Karekod / EMV)"
        e = emv_coz(m) or {}
        if e.get("isyeri"):
            uyarilar.append(f"Alıcı işyeri: {e['isyeri']} {('/ ' + e['sehir']) if e.get('sehir') else ''}"
                            f"{(' · Tutar: ' + e['tutar'] + ' ' + e['para']) if e.get('tutar') else ''}")
        uyarilar.append("Ödemeden önce banka uygulamasında görünen alıcı adının kasadaki işyeriyle "
                        "aynı olduğunu kontrol et (otopark ve şarj istasyonlarında sahte etiket yaygın).")
    else:
        bulunan = URL_DESENI.search(m)
        if bulunan:
            tur, url = "Metin içinde bağlantı", bulunan.group(1)
        elif re.match(r"^[a-z0-9-]+(\.[a-z0-9-]+)+(/\S*)?$", kucuk):
            tur, url = "Web bağlantısı (şemasız)", m
        else:
            tur = "Düz metin"
    if url and url.lower().startswith("www."):
        url = "http://" + url
    return {"tur": tur, "url": url, "uyarilar": uyarilar}


def analiz(metin: str, ag: bool = True, takip: bool = False) -> dict:
    t = turu(metin)
    sonuc = {"icerik": metin, "tur": t["tur"], "uyarilar": t["uyarilar"], "link": None}
    if t["url"]:
        from . import link
        sonuc["link"] = link.analiz(t["url"], takip=takip, ag=ag)
        # QR'daki kısaltılmış linkler ekstra şüphelidir: kullanıcı adresi göremez
        if sonuc["link"]["risk"] < 30 and any("kısaltıcı" in m for _, m in sonuc["link"]["isaretler"]):
            sonuc["uyarilar"].append("QR içinde kısaltılmış link: gerçek adresi göremezsin.")
    return sonuc


def yazdir(s: dict, yontem: str = "") -> None:
    print(f"\n{R.KALIN}📷 QR ANALİZİ{R.SIFIRLA}  {R.GRI}{yontem}{R.SIFIRLA}")
    gosterim = s["icerik"] if len(s["icerik"]) < 300 else s["icerik"][:300] + "…"
    print(f"  İçerik : {R.CAMGOBEGI}{gosterim}{R.SIFIRLA}")
    print(f"  Tür    : {R.KALIN}{s['tur']}{R.SIFIRLA}")
    for u in s["uyarilar"]:
        print(f"  {R.SARI}!{R.SIFIRLA} {u}")
    if s["link"]:
        from . import link
        link.yazdir(s["link"])
    else:
        print()


def cozulemedi_yazdir(hata: str = "") -> None:
    print(f"\n  {R.KIRMIZI}QR kod okunamadı.{R.SIFIRLA} {R.GRI}{hata}{R.SIFIRLA}")
    print("  İpuçları:")
    print("   · QR'ı daha yakından, düz ve net çek; parlama ve bulanıklıktan kaçın.")
    print("   · Ekran görüntüsü (PNG) en iyi sonucu verir.")
    if not shutil.which("zbarimg"):
        print("   · Daha güçlü okuyucu: Termux'ta  pkg install zbar   ·  Debian/Kali: sudo apt install zbar-tools")
    print("   · Telefonunun kamera uygulaması QR'ı gösteriyorsa linke DOKUNMADAN metni kopyala ve:")
    print("       alperx qr --metin \"<QR içeriği>\"\n")
