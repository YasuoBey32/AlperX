"""Link Dedektifi ve Şifre Kalkanı için ağ gerektirmeyen testler."""
import unittest

from alperx.araclar import link, sifre
from alperx.cikti import sarif, markdown
from alperx.cekirdek import Bulgu, TaramaSonucu
from alperx import karne


class TestLink(unittest.TestCase):
    def analiz(self, url):
        return link.analiz(url, ag=False)

    def test_sahte_edevlet(self):
        s = self.analiz("https://turkiye-gov-tr.edevlet-odeme.xyz/iade/dogrula")
        self.assertGreaterEqual(s["risk"], 60)

    def test_sahte_kargo(self):
        self.assertGreaterEqual(self.analiz("http://ptt-kargo-teslimat.top/odeme")["risk"], 60)

    def test_punycode_taklit(self):
        self.assertGreaterEqual(self.analiz("http://xn--trendyl-4ya.com")["risk"], 60)

    def test_resmi_site_guvenli(self):
        self.assertLess(self.analiz("https://www.turkiye.gov.tr/")["risk"], 30)
        self.assertLess(self.analiz("https://www.ziraatbank.com.tr/tr")["risk"], 30)

    def test_kayitli_alan(self):
        self.assertEqual(link.kayitli_alan("a.b.ornek.com.tr"), "ornek.com.tr")
        self.assertEqual(link.kayitli_alan("www.ornek.com"), "ornek.com")

    def test_levenshtein(self):
        self.assertEqual(link.levenshtein("garanti", "garamti"), 1)


class TestSifre(unittest.TestCase):
    def test_zayif(self):
        self.assertIn(sifre.guc("galatasaray1905")["seviye"], ("ÇOK ZAYIF", "ZAYIF", "ORTA"))

    def test_guclu(self):
        self.assertIn(sifre.guc("Kartal-Yakut-Pusula-Bozkurt-42")["seviye"], ("GÜÇLÜ", "ÇOK GÜÇLÜ"))

    def test_uret(self):
        s = sifre.uret()
        self.assertEqual(len(s), 20)
        self.assertEqual(len(sifre.uret(4).split("-")), 5)


class TestCikti(unittest.TestCase):
    def test_sarif_ve_md(self):
        import json, os, tempfile
        s = TaramaSonucu("ornek.com", "2026-12-13T12:00:00+03:00")
        s.ekle(Bulgu("HTTP", "YÜKSEK", "HSTS başlığı yok", "a", "b"))
        k = karne.hesapla(s.bulgular)
        d = tempfile.mkdtemp()
        with open(sarif(s, os.path.join(d, "r.sarif")), encoding="utf-8") as f:
            v = json.load(f)
        self.assertEqual(v["version"], "2.1.0")
        with open(markdown(s, k, os.path.join(d, "r.md")), encoding="utf-8") as f:
            self.assertIn("HSTS", f.read())


if __name__ == "__main__":
    unittest.main()
