"""TLS kalkanı: sertifika geçerliliği, bitiş tarihi, protokol sürümü."""
from __future__ import annotations

import socket
import ssl
from datetime import datetime, timezone

from ..cekirdek import Bulgu, TaramaSonucu, bilgi, ZAMAN_ASIMI

MODUL = "TLS"


def _eski_protokol_destekli(hedef: str, surum) -> bool:
    try:
        baglam = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        baglam.check_hostname = False
        baglam.verify_mode = ssl.CERT_NONE
        baglam.minimum_version = surum
        baglam.maximum_version = surum
        with socket.create_connection((hedef, 443), timeout=ZAMAN_ASIMI) as s:
            with baglam.wrap_socket(s, server_hostname=hedef):
                return True
    except Exception:
        return False


def calistir(hedef: str, sonuc: TaramaSonucu) -> None:
    baglam = ssl.create_default_context()
    try:
        with socket.create_connection((hedef, 443), timeout=ZAMAN_ASIMI) as s:
            with baglam.wrap_socket(s, server_hostname=hedef) as ss:
                sertifika = ss.getpeercert()
                protokol = ss.version()
                sifre = ss.cipher()
    except ssl.SSLCertVerificationError as e:
        sonuc.ekle(Bulgu(MODUL, "KRİTİK", "SSL sertifikası doğrulanamadı",
                         "Tarayıcılar kırmızı uyarı gösterir; ortadaki adam saldırısına açık.",
                         "Geçerli bir sertifika kur (Let's Encrypt ücretsiz).", str(e.verify_message)))
        return
    except Exception:
        bilgi("443 portuna TLS bağlantısı kurulamadı; TLS modülü atlandı.")
        return

    bitis = datetime.strptime(sertifika["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
    kalan = (bitis - datetime.now(timezone.utc)).days
    veren = dict(x[0] for x in sertifika.get("issuer", [])).get("organizationName", "?")
    san = [d[1] for d in sertifika.get("subjectAltName", [])]
    sonuc.veriler["tls"] = {"protokol": protokol, "sifre": sifre[0] if sifre else "",
                            "veren": veren, "bitis": bitis.isoformat(), "kalan_gun": kalan,
                            "san": san}
    bilgi(f"{protokol} · {sifre[0] if sifre else '?'} · Veren: {veren}")
    bilgi(f"Sertifika bitişi: {bitis:%d.%m.%Y} ({kalan} gün kaldı)")

    if kalan < 0:
        sonuc.ekle(Bulgu(MODUL, "KRİTİK", "Sertifikanın süresi dolmuş", oneri="Sertifikayı hemen yenile."))
    elif kalan < 14:
        sonuc.ekle(Bulgu(MODUL, "YÜKSEK", f"Sertifika {kalan} gün içinde bitiyor",
                         oneri="Otomatik yenileme (certbot renew) kur."))
    elif kalan < 30:
        sonuc.ekle(Bulgu(MODUL, "DÜŞÜK", f"Sertifika {kalan} gün içinde bitiyor",
                         oneri="Otomatik yenilemenin çalıştığını kontrol et."))

    for ad, surum in (("TLS 1.0", ssl.TLSVersion.TLSv1), ("TLS 1.1", ssl.TLSVersion.TLSv1_1)):
        if _eski_protokol_destekli(hedef, surum):
            sonuc.ekle(Bulgu(MODUL, "ORTA", f"Eski protokol destekleniyor: {ad}",
                             "BEAST/POODLE benzeri saldırılara karşı zayıf; PCI-DSS'e aykırı.",
                             "Sunucuda sadece TLS 1.2 ve 1.3'ü etkin bırak."))
