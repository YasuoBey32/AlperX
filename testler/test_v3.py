"""v3 iyileştirmeleri: HTML karne filtresi, panel geçmişi, güncelleme, komut satırı."""
import base64
import hashlib
import io
import os
import re
import tempfile
import unittest
from contextlib import redirect_stdout

os.environ.setdefault("ALPERX_DIZIN", tempfile.mkdtemp(prefix="alperx-test-"))

from alperx import __version__, karne, rapor  # noqa: E402
from alperx.araclar import guncelle, link, panel  # noqa: E402
from alperx.cekirdek import Bulgu, TaramaSonucu  # noqa: E402
from alperx.cli import main  # noqa: E402


class TestHTMLFiltre(unittest.TestCase):
    def test_filtre_ve_csp_ozeti(self):
        s = TaramaSonucu("ornek.com", "2026-12-13T12:00:00+03:00")
        s.ekle(Bulgu("HTTP", "YÜKSEK", "HSTS yok", "a", "b"))
        s.ekle(Bulgu("DNS", "BİLGİ", "DNSSEC yok", "a", "b"))
        s.veriler["cve"] = {"jQuery": {"surum": "1.12.4", "kaynak": "npm/jquery",
                                       "aciklar": [{"id": "G", "cve": ["CVE-2020-11022"], "duzeltme": "3.5.0"}]}}
        k = karne.hesapla(s.bulgular)
        yol = rapor.html_kaydet(s, k, os.path.join(tempfile.mkdtemp(), "r.html"))
        with open(yol, encoding="utf-8") as f:
            h = f.read()
        self.assertIn('data-s="YÜKSEK"', h)
        self.assertIn('id="ara"', h)
        self.assertIn("CVE-2020-11022", h)
        betik = re.search(r"<script>(.*?)</script>", h, re.S).group(1)
        ozet = "sha256-" + base64.b64encode(hashlib.sha256(betik.encode()).digest()).decode()
        self.assertEqual(ozet, rapor.FILTRE_JS_OZET)


class TestPanel(unittest.TestCase):
    def test_gecmis_panelde(self):
        link.gecmis_temizle()
        link.gecmis_ekle({"url": "http://ptt-kargo.top/odeme", "host": "ptt-kargo.top", "risk": 88,
                          "karar": "DOLANDIRICI OLABİLİR", "tehdit": {"eslesmeler": [{"kaynak": "USOM"}]}})
        sayfa = panel.ana_sayfa().decode("utf-8")
        self.assertIn("LİNK DEDEKTİFİ GEÇMİŞİ", sayfa)
        self.assertIn("ptt-kargo.top/odeme", sayfa)
        self.assertIn("LİSTE", sayfa)
        link.gecmis_temizle()


class TestGuncelle(unittest.TestCase):
    def test_git_deposu_degilse(self):
        d = tempfile.mkdtemp()
        self.assertIsNone(guncelle.depo_koku(d))
        with redirect_stdout(io.StringIO()):
            kod = guncelle.calistir(kok=None) if guncelle.depo_koku() is None else 1
        self.assertEqual(kod, 1)

    def test_depo_koku_bulunur(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, ".git"))
        alt = os.path.join(d, "alperx", "araclar")
        os.makedirs(alt)
        self.assertEqual(guncelle.depo_koku(alt), d)
        with open(os.path.join(d, "alperx", "__init__.py"), "w") as f:
            f.write('__version__ = "9.9.9"\n')
        self.assertEqual(guncelle.surum_oku(d), "9.9.9")


class TestKomutSatiri(unittest.TestCase):
    def calistir(self, *arg):
        with redirect_stdout(io.StringIO()) as c:
            kod = main(list(arg))
        return kod, c.getvalue()

    def test_surum(self):
        self.assertEqual(__version__, "3.0.0")

    def test_qr_dosyadan(self):
        yol = os.path.join(os.path.dirname(__file__), "veri", "ptt.png")
        kod, cikti = self.calistir("qr", yol, "--dahili", "--json", "--cevrimdisi")
        self.assertEqual(kod, 3)
        self.assertIn("ptt-kargo-teslimat.top", cikti)

    def test_qr_metin_ve_cevrimdisi_link(self):
        kod, cikti = self.calistir("qr", "--metin", "WIFI:S:Kafe;T:nopass;;", "--cevrimdisi")
        self.assertEqual(kod, 0)
        self.assertIn("Wi-Fi", cikti)
        kod, _ = self.calistir("link", "http://turkiye-gov-tr.edevlet-odeme.xyz/iade", "--cevrimdisi",
                               "--gecmis-yok")
        self.assertEqual(kod, 3)


if __name__ == "__main__":
    unittest.main()
