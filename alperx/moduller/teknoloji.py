"""Teknoloji parmak izi: sunucu, CMS, framework, CDN/WAF tespiti ve eski sürüm uyarısı."""
from __future__ import annotations

import re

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

# Bilinen güvenlik açıklı eski sürümler (en düşük güvenli ana sürüm)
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

    # Sürümler
    surumler: dict[str, str] = {}
    m = re.search(r'<meta name="generator" content="WordPress ([\d.]+)', govde, re.I)
    if m:
        surumler["WordPress"] = m.group(1)
    m = re.search(r"jquery[.-](\d+\.\d+\.\d+)(?:\.min)?\.js", govde, re.I) or \
        re.search(r"jquery(?:\.min)?\.js\?ver=(\d+\.\d+\.\d+)", govde, re.I)
    if m:
        surumler["jQuery"] = m.group(1)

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
    for ad, (min_surum, neden) in ESKI.items():
        if ad in surumler:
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
