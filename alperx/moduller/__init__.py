"""AlperX tarama modülleri. Sıra önemlidir: pasiften aktife doğru."""
from . import dns_kesif, alt_alan, tls_kalkan, http_zirh, ifsa

MODULLER = {
    "dns": ("DNS & E-posta Güvenliği", dns_kesif, "pasif"),
    "alt": ("Alt Alan Adı Keşfi (CT)", alt_alan, "pasif"),
    "tls": ("TLS / Sertifika Kalkanı", tls_kalkan, "hafif"),
    "http": ("HTTP Zırhı (başlıklar, çerezler)", http_zirh, "hafif"),
    "ifsa": ("İfşa Avcısı (açık dosyalar)", ifsa, "aktif"),
}
