"""Saf Python QR çözücü ve QR dolandırıcılık analizi testleri (ağ gerektirmez)."""
import os
import random
import unittest

from alperx import qrcoz
from alperx.qrcoz import coz, goruntu, algila
from alperx.araclar import qr

VERI = os.path.join(os.path.dirname(__file__), "veri")


def yol(ad):
    return os.path.join(VERI, ad)


class TestReedSolomon(unittest.TestCase):
    def test_hatasiz(self):
        veri = list(range(1, 20))
        kod = veri + coz.rs_kodla(veri, 7)
        duz, n = coz.rs_duzelt(kod, 7)
        self.assertEqual((duz, n), (kod, 0))

    def test_kapasite_kadar_hata_duzeltilir(self):
        r = random.Random(1905)
        for _ in range(60):
            ec = r.choice([10, 16, 22, 28])
            veri = [r.randrange(256) for _ in range(r.randint(8, 40))]
            kod = veri + coz.rs_kodla(veri, ec)
            bozuk = list(kod)
            for p in r.sample(range(len(kod)), ec // 2):
                bozuk[p] ^= r.randint(1, 255)
            duz, n = coz.rs_duzelt(bozuk, ec)
            self.assertEqual(duz, kod)
            self.assertEqual(n, ec // 2)

    def test_fazla_hata_reddedilir(self):
        veri = [7] * 16
        kod = veri + coz.rs_kodla(veri, 10)
        for p in range(8):
            kod[p] ^= 0x55
        with self.assertRaises(coz.CozmeHatasi):
            coz.rs_duzelt(kod, 10)

    def test_bicim_kodlari_benzersiz(self):
        kodlar = [k for k, _ in coz.BICIM_KODLARI]
        self.assertEqual(len(set(kodlar)), 32)
        # BCH(15,5) en küçük Hamming uzaklığı 7'dir
        en_kucuk = min(bin(a ^ b).count("1") for i, a in enumerate(kodlar) for b in kodlar[i + 1:])
        self.assertGreaterEqual(en_kucuk, 7)


class TestGoruntu(unittest.TestCase):
    def test_png_ve_bmp_okunur(self):
        g = goruntu.dosya_oku(yol("ptt.png"))
        self.assertEqual(g.gen * g.yuk, len(g.p))
        self.assertIn(0, g.p)
        self.assertIn(255, g.p)
        b = goruntu.dosya_oku(yol("wifi.bmp"))
        self.assertEqual(b.gen, b.yuk)

    def test_bilinmeyen_bicim(self):
        with self.assertRaises(goruntu.GoruntuHatasi):
            goruntu.oku(b"merhaba dunya bu bir resim degil")
        with self.assertRaises(goruntu.GoruntuHatasi):
            goruntu.oku(b"RIFF\x00\x00\x00\x00WEBPVP8 ")

    def test_kucult(self):
        g = goruntu.Gri(100, 50, bytearray([200] * 5000))
        k = g.kucult(25)
        self.assertLessEqual(max(k.gen, k.yuk), 25)
        self.assertEqual(set(k.p), {200})


class TestQRCoz(unittest.TestCase):
    def test_png(self):
        self.assertEqual(qrcoz.dosya_coz(yol("ptt.png")), ["https://ptt-kargo-teslimat.top/odeme"])

    def test_egik_jpeg(self):
        self.assertEqual(qrcoz.dosya_coz(yol("edevlet-egik.jpg")), ["https://www.turkiye.gov.tr/"])

    def test_surum10_buyuk(self):
        r = qrcoz.dosya_coz(yol("buyuk.png"), ayrintili=True)[0]
        self.assertEqual(r["surum"], 10)
        self.assertTrue(r["metin"].startswith("https://ornek.com.tr/kampanya?kod=A1b2"))

    def test_utf8_turkce(self):
        self.assertEqual(qrcoz.dosya_coz(yol("utf8.png")), ["Merhaba Alp Er! ğüşıöç ĞÜŞİÖÇ"])

    def test_bmp_wifi(self):
        self.assertEqual(qrcoz.dosya_coz(yol("wifi.bmp")), ["WIFI:S:Kafe;T:nopass;;"])

    def test_bozuk_moduller_duzeltilir(self):
        g = goruntu.dosya_oku(yol("ptt.png"))
        b = algila.ikili_uyarlamali(g)
        uclu = algila.ucluler(algila.BulucuAra(b, g.gen, g.yuk).ara())[0]
        m = next(algila.matrisler(b, g.gen, g.yuk, uclu))
        for x, y in ((20, 20), (22, 15), (12, 24)):  # veri bölgesinde modül boz
            m[y][x] ^= 1
        r = coz.matris_coz(m)
        self.assertEqual(r["metin"], "https://ptt-kargo-teslimat.top/odeme")
        self.assertGreater(r["duzeltilen"], 0)

    def test_bos_goruntu(self):
        self.assertEqual(qrcoz.goruntu_coz(goruntu.Gri(64, 64, bytearray([255] * 4096))), [])


class TestQRAnaliz(unittest.TestCase):
    def test_link_analize_gider(self):
        s = qr.analiz("https://ptt-kargo-teslimat.top/odeme", ag=False)
        self.assertEqual(s["tur"], "Web bağlantısı")
        self.assertGreaterEqual(s["link"]["risk"], 60)

    def test_turler(self):
        self.assertEqual(qr.turu("WIFI:S:x;T:WPA;P:1;;")["tur"], "Wi-Fi ağı")
        self.assertIn("2FA", qr.turu("otpauth://totp/x?secret=ABC")["tur"])
        self.assertIn("Kripto", qr.turu("bitcoin:bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh")["tur"])
        self.assertEqual(qr.turu("tel:09001234567")["tur"], "Telefon araması")
        self.assertEqual(qr.turu("Sadece bir not")["tur"], "Düz metin")
        self.assertEqual(qr.turu("Detay: www.ornek.com/x")["url"], "http://www.ornek.com/x")

    def test_emv_odeme(self):
        def tlv(e, v):
            return f"{e}{len(v):02d}{v}"
        metin = (tlv("00", "01") + tlv("01", "12") + tlv("53", "949") + tlv("54", "125.00") +
                 tlv("58", "TR") + tlv("59", "ORNEK OTOPARK") + tlv("60", "ANKARA") + "6304ABCD")
        e = qr.emv_coz(metin)
        self.assertEqual((e["isyeri"], e["sehir"], e["tutar"], e["para"]), ("ORNEK OTOPARK", "ANKARA", "125.00", "TL"))
        self.assertTrue(e["dinamik"])
        self.assertIn("Ödeme", qr.turu(metin)["tur"])


if __name__ == "__main__":
    unittest.main()
