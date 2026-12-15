"""USOM/OpenPhish eşleştirme ve OSV.dev CVE eşleştirme testleri (ağ gerektirmez)."""
import json
import os
import tempfile
import time
import unittest

os.environ.setdefault("ALPERX_DIZIN", tempfile.mkdtemp(prefix="alperx-test-"))

from alperx import osv  # noqa: E402
from alperx.araclar import link, tehdit  # noqa: E402
from alperx.moduller.teknoloji import surum_bul  # noqa: E402

LISTELER = {
    "usom": [{"url": "yolcum360.com", "type": "domain", "desc": "PH", "date": "2026-11-29"},
             {"url": "trndyol.pages.dev", "type": "domain", "desc": "BP", "date": "2026-12-13"},
             {"url": "kampanya-firsat.shop/odeme/", "type": "url", "desc": "PH", "date": "2026-12-01"}],
    "openphish": ["https://facebook-six-delta.vercel.app/", "https://sites.google.com/view/sahte-giris"],
}


class TestTehdit(unittest.TestCase):
    def test_eslesir(self):
        self.assertTrue(tehdit.eslesir("yolcum360.com", "domain", "https://www.yolcum360.com/a", "www.yolcum360.com"))
        self.assertTrue(tehdit.eslesir("yolcum360.com", "domain", "http://pay.yolcum360.com", "pay.yolcum360.com"))
        self.assertFalse(tehdit.eslesir("yolcum360.com", "domain", "http://yolcum360.com.tr", "yolcum360.com.tr"))
        self.assertFalse(tehdit.eslesir("pages.dev", "domain", "https://iyi.pages.dev", "iyi.pages.dev"))
        self.assertTrue(tehdit.eslesir("kampanya-firsat.shop/odeme/", "url",
                                       "http://kampanya-firsat.shop/odeme/?id=1", "kampanya-firsat.shop"))

    def test_kontrol_ve_link_riski(self):
        r = tehdit.kontrol("https://trndyol.pages.dev/giris", "trndyol.pages.dev", "pages.dev",
                           ag=False, listeler=LISTELER)
        self.assertEqual([e["kaynak"] for e in r["eslesmeler"]], ["USOM"])
        self.assertIn("Bankacılık", r["eslesmeler"][0]["tur"])
        s = link.analiz("https://yolcum360.com/", ag=False, listeler=LISTELER)
        self.assertGreaterEqual(s["risk"], 60)
        self.assertTrue(any("USOM" in m for _, m in s["isaretler"]))

    def test_openphish_paylasimli_kok(self):
        r = tehdit.kontrol("https://facebook-six-delta.vercel.app/login", "facebook-six-delta.vercel.app",
                           "vercel.app", ag=False, listeler=LISTELER)
        self.assertEqual([e["kaynak"] for e in r["eslesmeler"]], ["OpenPhish"])
        # sites.google.com'un tamamı değil, yalnızca bildirilen yol eşleşir
        r = tehdit.kontrol("https://sites.google.com/view/baska", "sites.google.com", "google.com",
                           ag=False, listeler=LISTELER)
        self.assertEqual(r["eslesmeler"], [])

    def test_resmi_site_temiz(self):
        r = tehdit.kontrol("https://www.trendyol.com/", "www.trendyol.com", "trendyol.com",
                           ag=False, listeler=LISTELER)
        self.assertEqual(r["eslesmeler"], [])
        self.assertEqual(r["kontrol_edildi"], ["USOM", "OpenPhish"])

    def test_link_gecmisi(self):
        link.gecmis_temizle()
        for i in range(link.GECMIS_SINIR + 5):
            link.gecmis_ekle({"url": f"http://ornek{i}.xyz", "host": "", "risk": 40, "karar": "ŞÜPHELİ"})
        g = link.gecmis_oku()
        self.assertEqual(len(g), link.GECMIS_SINIR)
        self.assertEqual(g[0]["url"], f"http://ornek{link.GECMIS_SINIR + 4}.xyz")
        link.gecmis_temizle()
        self.assertEqual(link.gecmis_oku(), [])


NPM_JQUERY = [
    {"id": "GHSA-gxr4-xjj5-5px2", "aliases": ["CVE-2020-11022"], "related": [], "details": "",
     "summary": "Potential XSS vulnerability in jQuery", "fixed": ["3.5.0"], "severity": "MODERATE"},
    {"id": "GHSA-rmxg-73gg-4p98", "aliases": ["CVE-2015-9251"], "related": [], "details": "",
     "summary": "Cross-Site Scripting (XSS) in jquery", "fixed": ["3.0.0"], "severity": "MODERATE"},
]
DEBIAN_NGINX = [
    {"id": "DEBIAN-CVE-2021-23017", "aliases": [], "related": [], "summary": "",
     "details": "A security issue in nginx resolver was identified, which might allow an attacker...",
     "fixed": ["1.20.1-1"], "severity": ""},
    {"id": "DEBIAN-CVE-2020-36309", "aliases": [], "related": [], "summary": "",
     "details": "ngx_http_lua_module before 0.10.16 in OpenResty allows unsafe characters...",
     "fixed": ["1.22.0-3"], "severity": ""},  # nginx kelimesi var: kalır
    {"id": "DEBIAN-CVE-2009-4487", "aliases": [], "related": [], "summary": "",
     "details": "nginx 0.7.64 writes data to a log file without sanitizing", "fixed": [], "severity": ""},
    {"id": "DSA-5000-1", "aliases": [], "related": ["CVE-2021-23017"], "summary": "nginx - security update",
     "details": "", "fixed": ["1.18.0-6.1+deb11u1"], "severity": ""},
]


class TestCVE(unittest.TestCase):
    def test_surum_bul(self):
        bas = "server: nginx/1.18.0 (ubuntu)\nx-powered-by: php/7.4.3"
        govde = ('<script src="https://ajax.googleapis.com/ajax/libs/jquery/1.12.4/jquery.min.js"></script>'
                 '<link href="https://maxcdn.bootstrapcdn.com/bootstrap/3.3.7/css/bootstrap.min.css">'
                 '<script src="//ajax.googleapis.com/ajax/libs/angularjs/1.5.8/angular.min.js"></script>'
                 '<link href="/wp-includes/css/dist/style.min.css?ver=6.1.1" rel="stylesheet">')
        s = surum_bul(bas, govde)
        self.assertEqual(s, {"nginx": "1.18.0", "PHP": "7.4.3", "WordPress": "6.1.1", "jQuery": "1.12.4",
                             "Bootstrap": "3.3.7", "AngularJS": "1.5.8"})

    def test_surum_demeti_ve_paket(self):
        self.assertEqual(osv.surum_demeti("1:1.18.0-6ubuntu14.4"), (1, 18, 0))
        self.assertEqual(osv.surum_demeti("6.8.1+dfsg1-1"), (6, 8, 1))
        self.assertEqual(osv.paket_adi("PHP", "8.2.12"), "php8.2")
        self.assertIsNone(osv.paket_adi("Bilinmeyen", "1.0"))

    def test_npm_degerlendirme(self):
        a = osv.degerlendir("jQuery", "1.12.4", NPM_JQUERY)
        self.assertEqual([x["cve"] for x in a], [["CVE-2020-11022"], ["CVE-2015-9251"]])
        b = osv.bulgu_uret("jQuery", "1.12.4", a)
        self.assertEqual(b.seviye, "ORTA")
        self.assertIn("en az 3.5.0", b.oneri)
        self.assertIn("CVE-2020-11022", b.baslik)

    def test_debian_degerlendirme(self):
        a = osv.degerlendir("nginx", "1.18.0", DEBIAN_NGINX)
        kimlikler = [x["id"] for x in a]
        self.assertIn("DEBIAN-CVE-2021-23017", kimlikler)
        self.assertNotIn("DEBIAN-CVE-2009-4487", kimlikler)  # düzeltmesi yok
        self.assertNotIn("DSA-5000-1", kimlikler)            # CVE zaten kapsanıyor
        b = osv.bulgu_uret("nginx", "1.18.0", a)
        self.assertIn("olası", b.baslik)
        self.assertIn("1.20.1-1", b.aciklama)

    def test_agsiz_onbellekten(self):
        self.assertEqual(osv.tara({"jQuery": "9.9.9"}, ag=False), ([], {}))
        onb = {"npm|jquery|1.12.4": [time.time(), NPM_JQUERY]}
        with open(os.path.join(os.environ["ALPERX_DIZIN"], "osv_onbellek.json"), "w") as f:
            json.dump(onb, f)
        bulgular, ayrinti = osv.tara({"jQuery": "1.12.4"}, ag=False)
        self.assertEqual(len(bulgular), 1)
        self.assertEqual(ayrinti["jQuery"]["kaynak"], "npm/jquery")


if __name__ == "__main__":
    unittest.main()
