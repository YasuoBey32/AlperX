# 🛡️ AlperX Güvenlik Karnesi: `demo-magaza.example`

**Not:** FF · **Puan:** 27/100 · Kaldı. Kapı ardına kadar açık.  
**Tarih:** 2026-12-15 14:26:53

| Seviye | Adet |
|---|---|
| 🟣 KRİTİK | 1 |
| 🔴 YÜKSEK | 2 |
| 🟠 ORTA | 8 |
| 🔵 DÜŞÜK | 5 |
| ⚪ BİLGİ | 3 |

## Bulgular

- 🟣 **[KRİTİK] .env dosyası herkese açık (şifreler/API anahtarları)** _(İFŞA)_
  - Bu dosya saldırganlara doğrudan iç bilgi veya erişim sağlayabilir.
  - ✅ **Çözüm:** /.env yolunu sunucuda engelle ve dosyayı web kökünden kaldır.
  - `https://demo-magaza.example/.env`
- 🔴 **[YÜKSEK] HTTP trafiği HTTPS'e yönlendirilmiyor** _(HTTP)_
  - Ziyaretçiler şifresiz bağlantıda kalabilir; ağdaki herkes trafiği okuyabilir.
  - ✅ **Çözüm:** Tüm HTTP isteklerini 301 ile HTTPS'e yönlendir.
- 🔴 **[YÜKSEK] HSTS başlığı yok** _(HTTP)_
  - Tarayıcı HTTPS'i zorunlu tutmuyor; SSL-strip saldırısına açık.
  - ✅ **Çözüm:** Strict-Transport-Security: max-age=31536000; includeSubDomains
- 🟠 **[ORTA] Content-Security-Policy yok** _(HTTP)_
  - XSS saldırılarına karşı ikinci savunma hattı eksik.
  - ✅ **Çözüm:** Önce Content-Security-Policy-Report-Only ile başla.
- 🟠 **[ORTA] Clickjacking koruması yok** _(HTTP)_
  - Site başka bir sayfaya iframe ile gömülebilir.
  - ✅ **Çözüm:** X-Frame-Options: DENY (veya CSP frame-ancestors 'none')
- 🟠 **[ORTA] 'PHPSESSID' çerezinde eksik bayrak: Secure, HttpOnly, SameSite** _(HTTP)_
  - Oturum çerezleri çalınabilir veya CSRF'e açık olabilir.
  - ✅ **Çözüm:** Çerezleri Secure; HttpOnly; SameSite=Lax ile gönder.
- 🟠 **[ORTA] nginx 1.18.0: Debian güvenlik veritabanında 49 olası açık (CVE-2026-132779, CVE-2026-125283, CVE-2026-123640…)** _(CVE)_
  - Sunucunun kendini tanıttığı sürüm için Debian güvenlik veritabanında yamalanmış açıklar var. Dağıtımın (Ubuntu/Debian) yamaları eski sürüm numarasına geri taşımış olabilir; paket güncel değilse bu açıklar gerçektir.
• CVE-2026-132779: When NGINX Plus or NGINX Open Source is configured to use TLS 1.3 early data using the ssl_early_data on directive, an attacker can use a specially crafted TLS 1.3 connection to dr… (düzeltildi: 1.22.1-9+deb12u12)
• CVE-2026-125283: When NGINX Plus or NGINX Open Source is configured to use the try_files and alias directives with a map variable, certain combinations of regular expression captures in map and try… (düzeltildi: 1.22.1-9+deb12u11)
• CVE-2026-123640: Description When NGINX Plus or NGINX Open Source is configured with the ngx_stream_ssl_preread_module module, a specially crafted ClientHello message from an unauthenticated attack… (düzeltildi: 1.22.1-9+deb12u11)
• CVE-2026-123634: This issue occurs when NGINX Plus or NGINX Open Source is configured as a proxy, the proxied server name includes variables, and a Server Side Includes (SSI) or mirror directive se… (düzeltildi: 1.22.1-9+deb12u11)
• CVE-2026-123633: When NGINX Plus or NGINX Open Source is configured to use HTTP/2 for client connections and proxy client requests to a backend, a specially crafted request can result in use-after-… (düzeltildi: 1.22.1-9+deb12u11)
• CVE-2026-123007: This issue affects NGINX Plus or NGINX Open Source configurations that use HTTP/2. (düzeltildi: 1.22.1-9+deb12u11)
• CVE-2026-121810: Description: This issue affects NGINX Plus and NGINX Open Source configurations that use HTTP/3. (düzeltildi: 1.26.3-3+deb13u11)
• CVE-2026-120967: When NGINX Plus or NGINX Open Source is configured to require client certificates ("ssl_verify_client on") in a non-default stream virtual server, a remote attacker could bypass ve… (düzeltildi: 1.26.3-3+deb13u11)
• … ve 41 kayıt daha
  - ✅ **Çözüm:** nginx paketini dağıtımın güvenlik güncellemeleriyle güncelle (apt upgrade) ve Server başlığında sürüm göstermeyi kapat.
  - `OSV.dev · Debian/nginx@1.18.0 · 59 CVE`
- 🟠 **[ORTA] PHP 7.4.3: Debian güvenlik veritabanında 14 olası açık (CVE-2026-17543, CVE-2026-7260, CVE-2026-6722…)** _(CVE)_
  - Sunucunun kendini tanıttığı sürüm için Debian güvenlik veritabanında yamalanmış açıklar var. Dağıtımın (Ubuntu/Debian) yamaları eski sürüm numarasına geri taşımış olabilir; paket güncel değilse bu açıklar gerçektir.
• CVE-2026-17543, CVE-2026-7260: Debian güvenlik bülteni DLA-4733-1 (2 CVE) (düzeltildi: 7.4.33-1+deb11u12)
• CVE-2026-6722, CVE-2026-6735, CVE-2026-7258: Debian güvenlik bülteni DLA-4586-1 (6 CVE) (düzeltildi: 7.4.33-1+deb11u11)
• CVE-2025-14178: Debian güvenlik bülteni DLA-4447-1 (1 CVE) (düzeltildi: 7.4.33-1+deb11u10)
• CVE-2025-1220, CVE-2025-1735, CVE-2025-6491: Debian güvenlik bülteni DLA-4254-1 (3 CVE) (düzeltildi: 7.4.33-1+deb11u9)
• CVE-2025-1217, CVE-2025-1219, CVE-2025-1734: Debian güvenlik bülteni DLA-4088-1 (5 CVE) (düzeltildi: 7.4.33-1+deb11u8)
• CVE-2024-11233, CVE-2024-11234, CVE-2024-11236: Debian güvenlik bülteni DLA-3986-1 (5 CVE) (düzeltildi: 7.4.33-1+deb11u7)
• CVE-2023-3823, CVE-2023-3824, CVE-2024-2756: Debian güvenlik bülteni DSA-5660-1 (4 CVE) (düzeltildi: 7.4.33-1+deb11u5)
• CVE-2023-3247: Debian güvenlik bülteni DSA-5424-1 (1 CVE) (düzeltildi: 7.4.33-1+deb11u4)
• … ve 6 kayıt daha
  - ✅ **Çözüm:** PHP paketini dağıtımın güvenlik güncellemeleriyle güncelle (apt upgrade) ve Server başlığında sürüm göstermeyi kapat.
  - `OSV.dev · Debian/php7.4@7.4.3 · 45 CVE`
- 🟠 **[ORTA] jQuery 1.12.4: 4 bilinen açık (CVE-2020-11023, CVE-2020-11022, CVE-2019-11358…)** _(CVE)_
  - Sayfada kullanılan jQuery 1.12.4 sürümünde OSV.dev'de kayıtlı bilinen güvenlik açıkları var.
• CVE-2020-11023 [orta]: Potential XSS vulnerability in jQuery (düzeltildi: 3.5.0)
• CVE-2020-11022 [orta]: Potential XSS vulnerability in jQuery (düzeltildi: 3.5.0)
• CVE-2019-11358 [orta]: XSS in jQuery as used in Drupal, Backdrop CMS, and other products (düzeltildi: 3.4.0)
• CVE-2015-9251 [orta]: Cross-Site Scripting (XSS) in jquery (düzeltildi: 3.0.0)
  - ✅ **Çözüm:** jQuery kütüphanesini en az 3.5.0 sürümüne (tercihen en güncel kararlı sürüme) yükselt.
  - `OSV.dev · npm/jquery@1.12.4 · 4 CVE`
- 🟠 **[ORTA] Bootstrap 3.3.7: 7 bilinen açık (CVE-2024-6485, CVE-2019-8331, CVE-2018-20677…)** _(CVE)_
  - Sayfada kullanılan Bootstrap 3.3.7 sürümünde OSV.dev'de kayıtlı bilinen güvenlik açıkları var.
• CVE-2024-6485 [orta]: Bootstrap Cross-Site Scripting (XSS) vulnerability for data-* attributes (bu sürüm hattında düzeltme yok)
• CVE-2019-8331 [orta]: Bootstrap Vulnerable to Cross-Site Scripting (düzeltildi: 3.4.1)
• CVE-2018-20677 [orta]: bootstrap Cross-site Scripting vulnerability (düzeltildi: 3.4.0)
• CVE-2018-20676 [orta]: XSS vulnerability that affects bootstrap (düzeltildi: 3.4.0)
• CVE-2018-14042 [orta]: Bootstrap Cross-site Scripting vulnerability (düzeltildi: 3.4.0)
• CVE-2018-14040 [orta]: Bootstrap vulnerable to Cross-Site Scripting (XSS) (düzeltildi: 3.4.0)
• CVE-2016-10735 [orta]: Bootstrap Cross-site Scripting vulnerability (düzeltildi: 3.4.0)
  - ✅ **Çözüm:** Bootstrap kütüphanesini en az 3.4.1 sürümüne (tercihen en güncel kararlı sürüme) yükselt. Bazı açıkların bu sürüm hattında düzeltmesi yok (destek bitmiş olabilir); güncel bir ana sürüme geçişi planla.
  - `OSV.dev · npm/bootstrap@3.3.7 · 7 CVE`
- 🟠 **[ORTA] Herkese açık JS içinde Google API anahtarı** _(JS-SIR)_
  - Tarayıcıya gönderilen her dosyayı herkes okuyabilir. Bu anahtar çalınmış sayılmalı.
  - ✅ **Çözüm:** Anahtarı HEMEN iptal et/yenile, sunucu tarafına taşı ve ortam değişkeninden oku.
  - `https://demo-magaza.example/js/uygulama.js  →  AIzaSy…XXXX`
- 🔵 **[DÜŞÜK] X-Content-Type-Options yok** _(HTTP)_
  - Tarayıcı MIME türünü tahmin edebilir (MIME sniffing).
  - ✅ **Çözüm:** X-Content-Type-Options: nosniff
- 🔵 **[DÜŞÜK] Referrer-Policy yok** _(HTTP)_
  - URL'lerdeki hassas bilgiler başka sitelere sızabilir.
  - ✅ **Çözüm:** Referrer-Policy: strict-origin-when-cross-origin
- 🔵 **[DÜŞÜK] Permissions-Policy yok** _(HTTP)_
  - Kamera, mikrofon, konum gibi API'ler kısıtlanmamış.
  - ✅ **Çözüm:** Permissions-Policy: camera=(), microphone=(), geolocation=()
- 🔵 **[DÜŞÜK] 'server' başlığı yazılım sürümünü sızdırıyor** _(HTTP)_
  - Saldırgan bilinen açıkları (CVE) doğrudan bu sürüme göre arar.
  - ✅ **Çözüm:** Sürüm bilgisini başlıklardan kaldır.
  - `server: nginx/1.18.0`
- 🔵 **[DÜŞÜK] 'x-powered-by' başlığı yazılım sürümünü sızdırıyor** _(HTTP)_
  - Saldırgan bilinen açıkları (CVE) doğrudan bu sürüme göre arar.
  - ✅ **Çözüm:** Sürüm bilgisini başlıklardan kaldır.
  - `x-powered-by: PHP/7.4.3`
- ⚪ **[BİLGİ] WAF/CDN koruması tespit edilmedi** _(TEKNOLOJİ)_
  - Sunucu doğrudan internete açık görünüyor; DDoS ve bot saldırılarına daha savunmasız.
  - ✅ **Çözüm:** Cloudflare gibi ücretsiz bir WAF/CDN katmanı düşün.
- ⚪ **[BİLGİ] Herkese açık JS içinde Firebase veritabanı** _(JS-SIR)_
  - Tarayıcıya gönderilen her dosyayı herkes okuyabilir. Bu anahtar çalınmış sayılmalı.
  - ✅ **Çözüm:** Anahtarı HEMEN iptal et/yenile, sunucu tarafına taşı ve ortam değişkeninden oku.
  - `https://demo-magaza.example/js/uygulama.js  →  https:….com`
- ⚪ **[BİLGİ] security.txt yok** _(İFŞA)_
  - Açık bulan iyi niyetli araştırmacılar sana nasıl ulaşacağını bilemez.
  - ✅ **Çözüm:** /.well-known/security.txt oluştur (RFC 9116).

_AlperX v3.0.0 · Eren Yılmaz_
