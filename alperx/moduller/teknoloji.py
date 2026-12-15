"""Teknoloji parmak izi: sunucu, CMS, framework, CDN/WAF tespiti, sürüm tespiti ve
OSV.dev ile CVE eşleştirme (bilinen açıklar, düzeltilmiş sürüm)."""
from __future__ import annotations

import re

from .. import osv
from ..cekirdek import Bulgu, TaramaSonucu, istek, bilgi

MODUL = "TEKNOLOJİ"

# (ad, kategori, nerede: "h" başlık / "g" gövde / "c" çerez, desen)
IMZALAR = [
    ("Cloudflare", "CDN/WAF", "h", r"cf-ray|server:\s*cloudflare"),
    ("Akamai", "CDN/WAF", "h", r"akamai|x-akamai"),
    ("AWS CloudFront", "CDN", "h", r"x-amz-cf-id|cloudfront"),
    ("Fastly", "CDN", "h", r"x-fastly|fastly"),
    ("Sucuri", "WAF", "h", r"x-sucuri"),
    ("Imperva", "WAF", "h", r"x-iinfo|incap_ses"),
    ("Vercel", "Barındırma", "h", r"x-vercel-id|server:\s*vercel"),
    ("Netlify", "Barındırma", "h", r"x-nf-request-id|server:\s*netlify"),
    ("GitHub Pages", "Barındırma", "h", r"server:\s*github\.com"),
    ("nginx", "Web sunucusu", "h", r"server:\s*nginx"),
    ("Apache", "Web sunucusu", "h", r"server:\s*apache"),
    ("LiteSpeed", "Web sunucusu", "h", r"server:\s*litespeed"),
    ("Microsoft IIS", "Web sunucusu", "h", r"server:\s*microsoft-iis"),
    ("PHP", "Dil", "h", r"x-powered-by:\s*php"),
    ("ASP.NET", "Framework", "h", r"x-aspnet-version|x-powered-by:\s*asp\.net"),
    ("Express", "Framework", "h", r"x-powered-by:\s*express"),
    ("Next.js", "Framework", "h", r"x-powered-by:\s*next\.js|x-nextjs"),
    ("Next.js", "Framework", "g", r"/_next/static|__NEXT_DATA__"),
    ("Nuxt", "Framework", "g", r"/_nuxt/|__NUXT__"),
    ("React", "JS kütüphanesi", "g", r"data-reactroot|react-dom"),
    ("Vue.js", "JS kütüphanesi", "g", r"data-v-[0-9a-f]{6}|vue(\.min)?\.js"),
    ("Angular", "JS kütüphanesi", "g", r"ng-version="),
    ("AngularJS", "JS kütüphanesi", "g", r"angular(?:\.min)?\.js|ng-app="),
    ("jQuery UI", "JS kütüphanesi", "g", r"jquery-ui(?:\.min)?\.(?:js|css)|jqueryui/"),
    ("Lodash", "JS kütüphanesi", "g", r"lodash(?:\.min)?\.js|lodash@"),
    ("Moment.js", "JS kütüphanesi", "g", r"moment(?:\.min)?\.js|moment@"),
    ("jQuery", "JS kütüphanesi", "g", r"jquery[.-]?(\d+\.\d+\.\d+)?(\.min)?\.js"),
    ("Bootstrap", "CSS", "g", r"bootstrap(\.min)?\.(css|js)"),
    ("WordPress", "CMS", "g", r"wp-content|wp-includes"),
    ("Joomla", "CMS", "g", r"/media/jui/|content=\"Joomla"),
    ("Drupal", "CMS", "g", r"drupal-settings-json|sites/default/files"),
    ("Shopify", "E-ticaret", "g", r"cdn\.shopify\.com"),
    ("WooCommerce", "E-ticaret", "g", r"woocommerce"),
    ("ikas", "E-ticaret", "g", r"ikas"),
    ("Ticimax", "E-ticaret", "g", r"ticimax"),
    ("IdeaSoft", "E-ticaret", "g", r"ideasoft"),
    ("Laravel", "Framework", "c", r"laravel_session|xsrf-token"),
    ("Django", "Framework", "c", r"csrftoken"),
    ("Google Analytics", "Analitik", "g", r"googletagmanager\.com|google-analytics\.com"),
    ("Yandex Metrica", "Analitik", "g", r"mc\.yandex\.ru"),
    ("reCAPTCHA", "Güvenlik", "g", r"google\.com/recaptcha"),
]

# Sürüm tespit desenleri: (bileşen, yer, desen) — ilk yakalama grubu sürümdür
SURUM_DESENLERI = [
    ("nginx", "h", r"server:\s*nginx/(\d+\.\d+\.\d+)"),
    ("Apache", "h", r"server:\s*apache/(\d+\.\d+\.\d+)"),
    ("OpenSSL", "h", r"openssl/(\d+\.\d+\.\d+[a-z]?)"),
    ("PHP", "h", r"php/(\d+\.\d+\.\d+)"),
    ("WordPress", "g", r'<meta name="generator" content="WordPress (\d+\.\d+(?:\.\d+)?)'),
    ("WordPress", "g", r"wp-includes/[^\"'\s]+\?ver=(\d+\.\d+(?:\.\d+)?)[\"'&]"),
    ("jQuery", "g", r"jquery[.-](\d+\.\d+\.\d+)(?:\.slim)?(?:\.min)?\.js"),
    ("jQuery", "g", r"jquery(?:\.min)?\.js\?ver=(\d+\.\d+\.\d+)"),
    ("jQuery", "g", r"/jquery/(\d+\.\d+\.\d+)/jquery"),
    ("jQuery", "g", r"jquery@(\d+\.\d+\.\d+)"),
    ("jQuery UI", "g", r"jquery-ui[.-](\d+\.\d+\.\d+)|jqueryui/(\d+\.\d+\.\d+)|jquery-ui@(\d+\.\d+\.\d+)"),
    ("Bootstrap", "g", r"bootstrap(?:@|/)(\d+\.\d+\.\d+)"),
    ("Bootstrap", "g", r"bootstrap(?:\.bundle)?(?:\.min)?\.(?:css|js)\?ver=(\d+\.\d+\.\d+)"),
    ("AngularJS", "g", r"angular(?:js)?(?:@|/)(1\.\d+\.\d+)"),
    ("Lodash", "g", r"lodash(?:\.js)?(?:@|/)(\d+\.\d+\.\d+)"),
    ("Moment.js", "g", r"moment(?:\.js)?(?:@|/)(\d+\.\d+\.\d+)"),
    ("Vue.js", "g", r"vue(?:@|/)(\d+\.\d+\.\d+)"),
    ("Handlebars", "g", r"handlebars(?:\.js)?(?:@|/)(\d+\.\d+\.\d+)"),
    ("Underscore.js", "g", r"underscore(?:\.js)?(?:@|/)(\d+\.\d+\.\d+)"),
    ("DOMPurify", "g", r"dompurify(?:@|/)(\d+\.\d+\.\d+)"),
]

# Ağ yokken (OSV.dev'e ulaşılamazsa) kullanılan yedek eski sürüm kontrolü
ESKI = {
    "jQuery": ((3, 5, 0), "jQuery 3.5 öncesi sürümlerde XSS açıkları var (CVE-2020-11022/11023)."),
    "WordPress": ((6, 4, 0), "Eski WordPress sürümleri bilinen açıklar içerir."),
}


def _surum(metin: str) -> tuple[int, ...] | None:
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", metin)
    return tuple(int(x or 0) for x in m.groups()) if m else None


def calistir(hedef: str, sonuc: TaramaSonucu) -> None:
    y = istek(f"https://{hedef}/")
    if not y:
        bilgi("Ana sayfa alınamadı; teknoloji tespiti atlandı.")
        return
    bas = "\n".join(f"{k}: {v}" for k, v in y.basliklar.items()).lower()
    govde = y.metin()
    cerez = y.basliklar.get("set-cookie", "").lower()

    bulunan: dict[str, str] = {}
    for ad, kat, yer, desen in IMZALAR:
        kaynak = {"h": bas, "g": govde, "c": cerez}[yer]
        if re.search(desen, kaynak, re.I):
            bulunan.setdefault(ad, kat)

    surumler = surum_bul(bas, govde)
    for ad in surumler:
        bulunan.setdefault(ad, "Sürümü tespit edilen bileşen")

    sonuc.veriler["teknoloji"] = {"bulunan": bulunan, "surumler": surumler}
    if bulunan:
        gruplu: dict[str, list[str]] = {}
        for ad, kat in bulunan.items():
            gruplu.setdefault(kat, []).append(ad + (f" {surumler[ad]}" if ad in surumler else ""))
        for kat, adlar in gruplu.items():
            bilgi(f"{kat:<15} {', '.join(adlar)}")
    else:
        bilgi("Belirgin bir teknoloji imzası bulunamadı.")

    if not any(k in ("CDN/WAF", "WAF") for k in bulunan.values()):
        sonuc.ekle(Bulgu(MODUL, "BİLGİ", "WAF/CDN koruması tespit edilmedi",
                         "Sunucu doğrudan internete açık görünüyor; DDoS ve bot saldırılarına daha savunmasız.",
                         "Cloudflare gibi ücretsiz bir WAF/CDN katmanı düşün."))
    # CVE eşleştirme (OSV.dev). Ağ yoksa sessizce yedek kontrole düşülür.
    cve_bulgulari, ayrinti = osv.tara(surumler) if surumler else ([], {})
    if ayrinti:
        sonuc.veriler["cve"] = ayrinti
        toplam = sum(len(v["aciklar"]) for v in ayrinti.values())
        bilgi(f"OSV.dev: {len(ayrinti)} bileşen sorgulandı, {toplam} bilinen açık eşleşti")
    for b in cve_bulgulari:
        sonuc.ekle(b)
    for ad, (min_surum, neden) in ESKI.items():
        if ad in surumler and ad not in ayrinti:
            s = _surum(surumler[ad])
            if s and s < min_surum:
                sonuc.ekle(Bulgu(MODUL, "YÜKSEK" if ad == "WordPress" else "ORTA",
                                 f"Eski {ad} sürümü: {surumler[ad]}", neden,
                                 f"{ad}'i en son sürüme güncelle.", f"{ad} {surumler[ad]}"))
    if "WordPress" in bulunan:
        r = istek(f"https://{hedef}/wp-json/wp/v2/users", sinir=20_000)
        if r and r.durum == 200 and r.govde.strip().startswith(b"[") and b'"slug"' in r.govde:
            sonuc.ekle(Bulgu(MODUL, "ORTA", "WordPress kullanıcı adları herkese açık",
                             "REST API kullanıcı listesini veriyor; kaba kuvvet saldırısının ilk adımı.",
                             "/wp-json/wp/v2/users uç noktasını yetkisiz erişime kapat.",
                             f"https://{hedef}/wp-json/wp/v2/users"))


def surum_bul(basliklar: str, govde: str) -> dict:
    """Başlık ve gövdeden bileşen sürümlerini çıkarır. {bileşen: sürüm}"""
    surumler: dict[str, str] = {}
    for ad, yer, desen in SURUM_DESENLERI:
        if ad in surumler:
            continue
        m = re.search(desen, basliklar if yer == "h" else govde, re.I)
        if m:
            deger = next((g for g in m.groups() if g), None)
            if deger:
                surumler[ad] = deger
    return surumler
