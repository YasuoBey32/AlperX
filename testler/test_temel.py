"""Ağ gerektirmeyen temel testler."""
import unittest

from alperx.cli import hedef_temizle
from alperx.cekirdek import Bulgu
from alperx import karne


class TestHedef(unittest.TestCase):
    def test_url_temizlenir(self):
        self.assertEqual(hedef_temizle("https://Ornek.com/yol?a=1"), "ornek.com")
        self.assertEqual(hedef_temizle("ornek.com.tr:8443"), "ornek.com.tr")

    def test_gecersiz(self):
        self.assertIsNone(hedef_temizle("localhost"))
        self.assertIsNone(hedef_temizle("ornek .com"))


class TestKarne(unittest.TestCase):
    def test_temiz_site_aa(self):
        self.assertEqual(karne.hesapla([])["harf"], "AA")

    def test_kritik_tavan(self):
        k = karne.hesapla([Bulgu("X", "KRİTİK", "test")])
        self.assertLessEqual(k["puan"], 64)


if __name__ == "__main__":
    unittest.main()
