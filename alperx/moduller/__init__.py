"""AlperX web keşif modülleri. Sıra önemlidir: pasiften aktife doğru.

Yeni modül eklemek: bir dosya yaz, içinde MODUL ve calistir(hedef, sonuc) olsun,
sonra buraya kaydet. Ayrıntılar CONTRIBUTING.md'de.
"""
from . import (dns_kesif, alt_alan, takeover, tls_kalkan, http_zirh,
               teknoloji, js_sir, port, ifsa)

# anahtar: (görünen ad, modül, tür)  tür: pasif | hafif | aktif
MODULLER = {
    "dns": ("DNS & E-posta Güvenliği", dns_kesif, "pasif"),
    "alt": ("Alt Alan Adı Keşfi (CT)", alt_alan, "pasif"),
    "takeover": ("Ele Geçirme Radarı", takeover, "pasif"),
    "tls": ("TLS / Sertifika Kalkanı", tls_kalkan, "hafif"),
    "http": ("HTTP Zırhı", http_zirh, "hafif"),
    "tekno": ("Teknoloji Parmak İzi", teknoloji, "hafif"),
    "js": ("JS Sır Avcısı", js_sir, "hafif"),
    "port": ("Port Gözcüsü", port, "aktif"),
    "ifsa": ("İfşa Avcısı", ifsa, "aktif"),
}

PASIF = [k for k, v in MODULLER.items() if v[2] == "pasif"]
