"""Ele geçirme radarı: sahipsiz kalmış CNAME kayıtlarıyla alt alan adı ele geçirme riski.

Bir alt alan adı silinmiş bir GitHub Pages / Heroku / S3 kaynağını gösteriyorsa,
saldırgan o kaynağı kendi adına açıp senin alan adında içerik yayınlayabilir.
Bu modül sadece DNS ve tek bir HTTP isteğiyle *riski tespit eder*; hiçbir kaynak açmaz.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from ..cekirdek import Bulgu, TaramaSonucu, bilgi, doh, istek

MODUL = "ELE-GEÇİRME"
EN_FAZLA = 60

# (servis, CNAME son eki, sahipsizlik imzası)
SERVISLER = [
    ("GitHub Pages", "github.io", "There isn't a GitHub Pages site here"),
    ("Heroku", "herokuapp.com", "No such app"),
    ("Heroku", "herokudns.com", "No such app"),
    ("AWS S3", "s3.amazonaws.com", "NoSuchBucket"),
    ("AWS S3", "s3-website", "NoSuchBucket"),
    ("Azure", "azurewebsites.net", "404 Web Site not found"),
    ("Azure", "cloudapp.net", ""),
    ("Azure", "trafficmanager.net", ""),
    ("Azure Blob", "blob.core.windows.net", "The specified container does not exist"),
    ("Shopify", "myshopify.com", "Sorry, this shop is currently unavailable"),
    ("Fastly", "fastly.net", "Fastly error: unknown domain"),
    ("Netlify", "netlify.app", "Not Found - Request ID"),
    ("Vercel", "vercel.app", "DEPLOYMENT_NOT_FOUND"),
    ("Surge", "surge.sh", "project not found"),
    ("Bitbucket", "bitbucket.io", "Repository not found"),
    ("Ghost", "ghost.io", "Domain error"),
    ("Pantheon", "pantheonsite.io", "The gods are wise"),
    ("Zendesk", "zendesk.com", "Help Center Closed"),
    ("Tumblr", "domains.tumblr.com", "There's nothing here"),
    ("WordPress.com", "wordpress.com", "Do you want to register"),
    ("Readme.io", "readme.io", "Project doesnt exist"),
]


def _kontrol(alt: str) -> tuple[str, str, str, str] | None:
    cname, _, _ = doh(alt, "CNAME")
    if not cname:
        return None
    hedef = cname[-1].rstrip(".").lower()
    for servis, ek, imza in SERVISLER:
        if ek not in hedef:
            continue
        _, _, rcode = doh(hedef, "A")
        if rcode == 3:
            return alt, hedef, servis, "CNAME hedefi artık mevcut değil (NXDOMAIN)"
        if imza:
            y = istek(f"https://{alt}/", sinir=30_000) or istek(f"http://{alt}/", sinir=30_000)
            if y and imza.encode() in y.govde:
                return alt, hedef, servis, f"Servis sahipsiz sayfa döndürüyor: “{imza}”"
        return None
    return None


def calistir(hedef: str, sonuc: TaramaSonucu) -> None:
    altlar = list(sonuc.veriler.get("alt_alanlar") or [])[:EN_FAZLA]
    altlar = [hedef, f"www.{hedef}"] + [a for a in altlar if a != f"www.{hedef}"]
    with ThreadPoolExecutor(max_workers=12) as havuz:
        sonuclar = [r for r in havuz.map(_kontrol, altlar) if r]
    bilgi(f"{len(altlar)} alan adının CNAME zinciri kontrol edildi, {len(sonuclar)} risk bulundu.")
    sonuc.veriler["ele_gecirme"] = [dict(zip(("alt", "cname", "servis", "neden"), r)) for r in sonuclar]
    for alt, cname, servis, neden in sonuclar:
        sonuc.ekle(Bulgu(MODUL, "KRİTİK", f"{alt} ele geçirilebilir ({servis})",
                         f"{neden}. Saldırgan bu kaynağı kendi hesabında açıp senin alan adında "
                         "phishing sayfası yayınlayabilir veya çerez çalabilir.",
                         "Sahipsiz DNS kaydını hemen sil ya da kaynağı yeniden sahiplen.",
                         f"{alt} → CNAME → {cname}"))
