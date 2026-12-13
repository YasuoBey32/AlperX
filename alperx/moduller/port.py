"""Port gözcüsü: en kritik TCP portlarını paralel olarak yoklar (connect taraması).

Root gerektirmez; Termux'ta da çalışır. SYN taraması yapmaz, sadece
bağlantı kurulabiliyor mu diye bakar ve hemen kapatır.
"""
from __future__ import annotations

import socket
from concurrent.futures import ThreadPoolExecutor

from ..cekirdek import Bulgu, TaramaSonucu, bilgi

MODUL = "PORT"

# port: (servis, seviye, neden)
PORTLAR = {
    21: ("FTP", "YÜKSEK", "Şifresiz dosya aktarımı; kimlik bilgileri düz metin gider."),
    22: ("SSH", "BİLGİ", ""),
    23: ("Telnet", "KRİTİK", "Tamamen şifresiz uzaktan erişim."),
    25: ("SMTP", "BİLGİ", ""),
    53: ("DNS", "DÜŞÜK", "Açık DNS çözümleyici DDoS yükseltmesinde kullanılabilir."),
    80: ("HTTP", "BİLGİ", ""),
    110: ("POP3", "DÜŞÜK", "Şifresiz e-posta protokolü."),
    135: ("MS-RPC", "YÜKSEK", "Windows RPC internete açık olmamalı."),
    139: ("NetBIOS", "YÜKSEK", "Windows dosya paylaşımı internete açık."),
    143: ("IMAP", "DÜŞÜK", "Şifresiz e-posta protokolü."),
    443: ("HTTPS", "BİLGİ", ""),
    445: ("SMB", "KRİTİK", "WannaCry/EternalBlue gibi solucanların hedefi."),
    1433: ("MSSQL", "YÜKSEK", "Veritabanı doğrudan internete açık."),
    1521: ("Oracle DB", "YÜKSEK", "Veritabanı doğrudan internete açık."),
    2375: ("Docker API", "KRİTİK", "Kimlik doğrulamasız Docker API = sunucunun tamamen ele geçirilmesi."),
    3000: ("Geliştirme sunucusu", "ORTA", "Node/Grafana gibi geliştirme servisleri açık."),
    3306: ("MySQL", "YÜKSEK", "Veritabanı doğrudan internete açık."),
    3389: ("RDP", "YÜKSEK", "Uzak masaüstü; kaba kuvvet ve fidye yazılımı saldırılarının 1 numaralı kapısı."),
    5432: ("PostgreSQL", "YÜKSEK", "Veritabanı doğrudan internete açık."),
    5900: ("VNC", "YÜKSEK", "Uzak ekran erişimi; çoğu zaman zayıf parolalı."),
    6379: ("Redis", "KRİTİK", "Redis genellikle şifresizdir; uzaktan kod çalıştırmaya kadar gider."),
    8080: ("HTTP-alt", "DÜŞÜK", "Alternatif web portu; çoğu zaman unutulmuş paneller."),
    8443: ("HTTPS-alt", "BİLGİ", ""),
    8888: ("Jupyter/Proxy", "ORTA", "Jupyter Notebook açıksa sunucuda kod çalıştırılabilir."),
    9000: ("PHP-FPM/Portainer", "ORTA", "Yönetim servisi açık olabilir."),
    9200: ("Elasticsearch", "KRİTİK", "Kimlik doğrulamasız Elasticsearch: tüm veri sızar."),
    11211: ("Memcached", "YÜKSEK", "DDoS yükseltme ve veri sızıntısı."),
    27017: ("MongoDB", "KRİTİK", "Kimlik doğrulamasız MongoDB fidye saldırılarının klasik hedefi."),
}


def _yokla(ip: str, port: int) -> int | None:
    try:
        with socket.create_connection((ip, port), timeout=2.5):
            return port
    except OSError:
        return None


def calistir(hedef: str, sonuc: TaramaSonucu) -> None:
    try:
        ip = socket.gethostbyname(hedef)
    except OSError:
        bilgi("Alan adı çözümlenemedi; port taraması atlandı.")
        return
    with ThreadPoolExecutor(max_workers=32) as havuz:
        acik = sorted(p for p in havuz.map(lambda p: _yokla(ip, p), PORTLAR) if p)
    sonuc.veriler["portlar"] = {"ip": ip, "acik": acik}
    bilgi(f"{ip} üzerinde {len(PORTLAR)} kritik port yoklandı, {len(acik)} açık: "
          + (", ".join(f"{p}/{PORTLAR[p][0]}" for p in acik) or "yok"))

    # CDN arkasında tüm portlar "açık" görünebilir; bunu yakala.
    if len(acik) > len(PORTLAR) * 0.7:
        sonuc.ekle(Bulgu(MODUL, "BİLGİ", "Port sonuçları güvenilir değil",
                         "Neredeyse tüm portlar açık görünüyor; hedef büyük ihtimalle bir CDN/WAF arkasında."))
        return
    cdn = [a for a, k in sonuc.veriler.get("teknoloji", {}).get("bulunan", {}).items() if "CDN" in k]
    if cdn:
        bilgi(f"Hedef {cdn[0]} arkasında; açık portlar CDN'e ait olabilir, gerçek sunucu gizli.")
        return
    for p in acik:
        servis, seviye, neden = PORTLAR[p]
        if seviye == "BİLGİ":
            continue
        sonuc.ekle(Bulgu(MODUL, seviye, f"{p}/{servis} portu internete açık", neden,
                         f"{p} portunu güvenlik duvarında kapat veya sadece güvenilen IP'lere aç.",
                         f"{ip}:{p}"))
