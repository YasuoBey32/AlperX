"""Alt alan adı keşfi: Sertifika Şeffaflık (CT) kayıtları üzerinden pasif tarama.

Hedefe tek bir paket bile gönderilmez; veriler crt.sh'tan okunur.
"""
from __future__ import annotations

import re
import urllib.parse

from ..cekirdek import Bulgu, TaramaSonucu, json_al, bilgi

MODUL = "ALT-ALAN"
GECERLI = re.compile(r"^[a-z0-9.-]+$")

# Saldırganların ilk baktığı "tatlı" alt alan adları
HASSAS = ("dev", "test", "staging", "stage", "beta", "admin", "panel", "yonetim",
          "internal", "vpn", "jenkins", "gitlab", "git", "jira", "grafana", "kibana",
          "phpmyadmin", "db", "backup", "yedek", "old", "eski", "api-dev", "uat", "demo")


def calistir(hedef: str, sonuc: TaramaSonucu) -> None:
    url = f"https://crt.sh/?q=%25.{urllib.parse.quote(hedef)}&output=json"
    veri = json_al(url)
    if veri is None:
        bilgi("crt.sh şu an yanıt vermiyor; alt alan keşfi atlandı.")
        sonuc.veriler["alt_alanlar"] = []
        return

    alanlar: set[str] = set()
    for satir in veri:
        for ad in str(satir.get("name_value", "")).split("\n"):
            ad = ad.strip().lower().lstrip("*.")
            if ad != hedef and ad.endswith("." + hedef) and GECERLI.match(ad):
                alanlar.add(ad)

    liste = sorted(alanlar)
    sonuc.veriler["alt_alanlar"] = liste
    bilgi(f"{len(liste)} alt alan adı bulundu (Sertifika Şeffaflık kayıtları).")
    for ad in liste[:15]:
        bilgi(f"  {ad}")
    if len(liste) > 15:
        bilgi(f"  … ve {len(liste) - 15} tane daha (raporda tamamı var)")

    hassas = [a for a in liste if any(a.split(".")[0] == h or a.split(".")[0].startswith(h + "-")
                                      for h in HASSAS)]
    if hassas:
        sonuc.ekle(Bulgu(MODUL, "ORTA", f"{len(hassas)} hassas görünen alt alan adı herkese açık",
                         "Geliştirme, test veya yönetim ortamları genellikle daha zayıf korunur "
                         "ve saldırganların ilk hedefidir.",
                         "Bu ortamları VPN/IP kısıtlaması arkasına al veya kaldır.",
                         ", ".join(hassas[:10])))
    if len(liste) > 50:
        sonuc.ekle(Bulgu(MODUL, "BİLGİ", "Geniş saldırı yüzeyi",
                         f"{len(liste)} alt alan adı tespit edildi. Her biri ayrı bir giriş kapısı.",
                         "Kullanılmayan alt alan adlarını ve DNS kayıtlarını temizle."))
