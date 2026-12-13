# 🛡️ AlperX Güvenlik Karnesi: `example.com`

**Not:** DC · **Puan:** 62/100 · Zayıf. Ciddi eksikler var.  
**Tarih:** 2026-12-13 12:06:44

| Seviye | Adet |
|---|---|
| 🟣 KRİTİK | 0 |
| 🔴 YÜKSEK | 2 |
| 🟠 ORTA | 3 |
| 🔵 DÜŞÜK | 4 |
| ⚪ BİLGİ | 1 |

## Bulgular

- 🔴 **[YÜKSEK] HTTP trafiği HTTPS'e yönlendirilmiyor** _(HTTP)_
  - Ziyaretçiler şifresiz bağlantıda kalabilir; ağdaki herkes trafiği okuyabilir.
  - ✅ **Çözüm:** Tüm HTTP isteklerini 301 ile HTTPS'e yönlendir.
- 🔴 **[YÜKSEK] HSTS başlığı yok** _(HTTP)_
  - Tarayıcı HTTPS'i zorunlu tutmuyor; SSL-strip saldırısına açık.
  - ✅ **Çözüm:** Strict-Transport-Security: max-age=31536000; includeSubDomains
- 🟠 **[ORTA] 1 hassas görünen alt alan adı herkese açık** _(ALT-ALAN)_
  - Geliştirme, test veya yönetim ortamları genellikle daha zayıf korunur ve saldırganların ilk hedefidir.
  - ✅ **Çözüm:** Bu ortamları VPN/IP kısıtlaması arkasına al veya kaldır.
  - `dev.example.com`
- 🟠 **[ORTA] Content-Security-Policy yok** _(HTTP)_
  - XSS saldırılarına karşı ikinci savunma hattı eksik.
  - ✅ **Çözüm:** Önce Content-Security-Policy-Report-Only ile başla.
- 🟠 **[ORTA] Clickjacking koruması yok** _(HTTP)_
  - Site başka bir sayfaya iframe ile gömülebilir.
  - ✅ **Çözüm:** X-Frame-Options: DENY (veya CSP frame-ancestors 'none')
- 🔵 **[DÜŞÜK] CAA kaydı yok** _(DNS)_
  - Herhangi bir sertifika otoritesi bu alan adı için sertifika üretebilir.
  - ✅ **Çözüm:** CAA kaydı ekle: 0 issue "letsencrypt.org"
- 🔵 **[DÜŞÜK] X-Content-Type-Options yok** _(HTTP)_
  - Tarayıcı MIME türünü tahmin edebilir (MIME sniffing).
  - ✅ **Çözüm:** X-Content-Type-Options: nosniff
- 🔵 **[DÜŞÜK] Referrer-Policy yok** _(HTTP)_
  - URL'lerdeki hassas bilgiler başka sitelere sızabilir.
  - ✅ **Çözüm:** Referrer-Policy: strict-origin-when-cross-origin
- 🔵 **[DÜŞÜK] Permissions-Policy yok** _(HTTP)_
  - Kamera, mikrofon, konum gibi API'ler kısıtlanmamış.
  - ✅ **Çözüm:** Permissions-Policy: camera=(), microphone=(), geolocation=()
- ⚪ **[BİLGİ] security.txt yok** _(İFŞA)_
  - Açık bulan iyi niyetli araştırmacılar sana nasıl ulaşacağını bilemez.
  - ✅ **Çözüm:** /.well-known/security.txt oluştur (RFC 9116).

_AlperX v2.0.0 · Eren Yılmaz_
