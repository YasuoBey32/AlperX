# AlperX'e Katkı

AlperX'e katkıda bulunmak istediğin için teşekkürler, Alp Er!

## Proje yapısı

| Yer | Ne yaşar? |
|---|---|
| `alperx/moduller/` | Web keşif modülleri (`alperx tara`): dns, alt, takeover, tls, http, tekno, js, port, ifsa |
| `alperx/araclar/` | Tarama dışı araçlar: link, tehdit, qr, bot, sifre, kalkan, panel, nobet, guncelle |
| `alperx/qrcoz/` | Saf Python QR çözücü (görüntü okuma → algılama → çözme) |
| `alperx/osv.py` | OSV.dev CVE eşleştirme |
| `alperx/rapor.py`, `alperx/cikti.py` | JSON + HTML, Markdown + SARIF raporları |
| `testler/` | unittest testleri, `testler/veri/` gerçek QR görüntüleri |

## Yeni web modülü eklemek

1. `alperx/moduller/` altına `yeni_modul.py` oluştur.
2. İçine `MODUL = "AD"` ve `def calistir(hedef, sonuc):` yaz.
3. Bulguları `sonuc.ekle(Bulgu(MODUL, "ORTA", "Başlık", "Açıklama", "Çözüm", "kanıt"))` ile ekle.
4. `alperx/moduller/__init__.py` içindeki `MODULLER` sözlüğüne `(görünen ad, modül, tür)` olarak kaydet.
   Tür `pasif` (hedefe paket gitmez), `hafif` (birkaç normal istek) ya da `aktif` olmalı; hayalet mod ve
   Telegram botunun `/tara` komutu yalnızca `pasif` modülleri çalıştırır.

## CVE eşleştirmeye bileşen eklemek (`alperx/osv.py`)

1. `alperx/moduller/teknoloji.py` içindeki `SURUM_DESENLERI` listesine sürümü yakalayan bir desen ekle.
2. `osv.BILESENLER` sözlüğüne `"Ad": (ekosistem, paket adı, tür)` ekle. Ekosistem OSV.dev adıdır
   (`npm`, `PyPI`, `Debian`…); tür `js` ya da `sunucu`. Paket adında `{maj}`/`{min}` kullanılabilir (ör. `php{maj}.{min}`).
3. Sunucu yazılımıysa ilgisiz kayıtları elemek için `URUN_KELIME` sözlüğüne anahtar kelimeler ekle.
4. Testte ağ kullanma: `osv.degerlendir()` ve `osv.bulgu_uret()` fonksiyonlarını sahte OSV kayıtlarıyla test et.

## Tehdit beslemesi eklemek (`alperx/araclar/tehdit.py`)

Yeni bir zararlı bağlantı listesi için bir `_indir_<ad>()` fonksiyonu yaz, `toplu_listeler()` içinde
önbelleğe (`~/.alperx/`, 24 saat) al ve `kontrol()` içinde eşleştir. Ağ yoksa ve önbellek de yoksa
sessizce boş sonuç dönmeli; Link Dedektifi hiçbir zaman ağ hatası yüzünden çökmemeli.

## QR içerik türü eklemek (`alperx/araclar/qr.py`)

`turu()` fonksiyonuna yeni şemayı (ör. `BEGIN:VEVENT`) ve kullanıcıya gösterilecek Türkçe uyarıları ekle.
Çözücünün kendisi (`alperx/qrcoz/`) için değişiklik yapıyorsan `testler/veri/` altına gerçek bir örnek
görüntü ve beklenen metni içeren bir test ekle.

## Telegram botuna komut eklemek (`alperx/araclar/bot.py`)

`Bot.komut_isle()` içine komutu ekle, `YARDIM` metnini güncelle. Kurallar:
- Ağa/hedefe dokunan her komut izin listesi (`ALPERX_TG_IZINLI`) ve hız sınırı arkasında olmalı.
- Şifre, token gibi sırlar bota asla yazdırılmamalı.
- Testler sahte bir API nesnesiyle yazılır (`testler/test_bot.py`), gerçek Telegram'a bağlanmaz.

## Yeni araç eklemek

Web taraması dışındaki araçlar `alperx/araclar/` altında yaşar. Yeni bir araç için bir dosya yaz,
`cli.py` içinde bir alt komut ve menü satırı ekle, README'deki komut listesini güncelle.

## Kurallar

- Sadece Python standart kütüphanesi (Termux uyumluluğu için), Python 3.8+.
- Tüm metinler, yorumlar ve çıktılar Türkçe.
- Her bulgunun bir seviyesi (KRİTİK/YÜKSEK/ORTA/DÜŞÜK/BİLGİ) ve **somut çözüm önerisi** olmalı.
- Saldırı (exploit) kodu kabul edilmez; AlperX bir **keşif ve savunma** aracıdır. Hedefe dokunan her
  özellik `--onay` ile yetki beyanı istemeli.
- Testler ağ gerektirmemeli.
- Göndermeden önce: `python3 -m unittest discover -s testler`
