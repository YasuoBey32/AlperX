"""Telegram botu testleri: sahte API ile, ağ gerektirmez."""
import os
import tempfile
import unittest

os.environ.setdefault("ALPERX_DIZIN", tempfile.mkdtemp(prefix="alperx-test-"))

from alperx import karne  # noqa: E402
from alperx.araclar import bot  # noqa: E402
from alperx.cekirdek import Bulgu, TaramaSonucu  # noqa: E402


class SahteAPI:
    def __init__(self, resim=None):
        self.giden = []
        self.resim = resim

    def gonder(self, sohbet, metin):
        self.giden.append((sohbet, metin))
        return True

    def dosya_indir(self, kimlik):
        return self.resim

    def cagir(self, *a, **k):
        return {"ok": True, "result": []}


def mesaj(no, sohbet, metin=None, **ek):
    m = {"chat": {"id": sohbet}}
    if metin is not None:
        m["text"] = metin
    m.update(ek)
    return {"update_id": no, "message": m}


class TestBot(unittest.TestCase):
    def setUp(self):
        self.taranan = []

        def tara(hedef, secili, cikti=True, sessiz=True):
            self.taranan.append((hedef, tuple(secili)))
            s = TaramaSonucu(hedef, "2026-12-13T12:00:00+03:00")
            s.ekle(Bulgu("DNS", "YÜKSEK", "DMARC kaydı yok", "a", "DMARC ekle"))
            return s, karne.hesapla(s.bulgular)

        self.api = SahteAPI()
        self.bot = bot.Bot(self.api, {42}, tara, ag=False, eszamanli=False, gunluk=lambda *_: None)

    def metinler(self, sohbet):
        return [m for c, m in self.api.giden if c == sohbet]

    def test_link_analizi(self):
        self.bot.guncelleme_isle(mesaj(1, 7, "Kargonuz bekliyor: ptt-kargo-teslimat.top/odeme"))
        cevap = self.metinler(7)[-1]
        self.assertIn("DOLANDIRICI OLABİLİR", cevap)
        self.assertEqual(self.bot.offset, 2)

    def test_sifre_reddedilir_ve_yankilanmaz(self):
        kayit = []
        b = bot.Bot(self.api, set(), None, ag=False, eszamanli=False, gunluk=kayit.append)
        b.guncelleme_isle(mesaj(1, 7, "/sifre Galatasaray1905!"))
        cevap = self.metinler(7)[-1]
        self.assertIn("KAPALI", cevap)
        self.assertNotIn("Galatasaray1905", cevap)
        self.assertFalse(any("Galatasaray1905" in k for k in kayit))

    def test_tara_izinsiz(self):
        self.bot.guncelleme_isle(mesaj(1, 7, "/tara ornek.com"))
        self.assertIn("yetkisi yok", self.metinler(7)[-1])
        self.assertEqual(self.taranan, [])

    def test_tara_izinli_sadece_pasif(self):
        from alperx.moduller import PASIF
        self.bot.guncelleme_isle(mesaj(1, 42, "/tara https://Ornek.com/yol"))
        self.assertEqual(self.taranan, [("ornek.com", tuple(PASIF))])
        self.assertIn("Karne", self.metinler(42)[-1])
        # sohbet başına 10 dakikada bir tarama
        self.bot.guncelleme_isle(mesaj(2, 42, "/tara ornek.com"))
        self.assertEqual(len(self.taranan), 1)

    def test_uret(self):
        self.bot.guncelleme_isle(mesaj(1, 7, "/uret 5"))
        cevap = self.metinler(7)[-1]
        satir = [s for s in cevap.splitlines() if s.startswith("Akılda kalan")][0]
        self.assertEqual(len(satir.split(":", 1)[1].strip().split("-")), 6)

    def test_hiz_siniri(self):
        for i in range(12):
            self.bot.guncelleme_isle(mesaj(i, 9, "merhaba"))
        cevaplar = self.metinler(9)
        self.assertLessEqual(len(cevaplar), 7)
        self.assertEqual(sum("Çok hızlı" in c for c in cevaplar), 1)

    def test_qr_fotografi(self):
        yol = os.path.join(os.path.dirname(__file__), "veri", "ptt.png")
        with open(yol, "rb") as f:
            self.api.resim = f.read()
        self.bot.guncelleme_isle(mesaj(1, 7, photo=[{"file_id": "k", "file_size": 10},
                                                    {"file_id": "b", "file_size": 500}]))
        cevap = self.metinler(7)[-1]
        self.assertIn("QR Analizi", cevap)
        self.assertIn("ptt-kargo-teslimat.top", cevap)

    def test_linkleri_bul(self):
        self.assertEqual(bot.linkleri_bul("bak: https://a.com/x, sonra b-c.xyz/odeme."),
                         ["https://a.com/x", "b-c.xyz/odeme"])
        self.assertEqual(bot.linkleri_bul("dosya.py ve mail ali@ornek.com"), [])
        metin = "🎁 hediye: https://bit.ly/abc"
        u16 = len("🎁 hediye: ".encode("utf-16-le")) // 2
        self.assertEqual(bot.linkleri_bul(metin, [{"type": "url", "offset": u16, "length": 18}]),
                         ["https://bit.ly/abc"])

    def test_izinli_listesi_ve_token(self):
        self.assertEqual(bot.izinli_listesi(" 12, -100345 ; x,"), {12, -100345})
        with self.assertRaises(ValueError):
            bot.TelegramAPI("gecersiz")


if __name__ == "__main__":
    unittest.main()
