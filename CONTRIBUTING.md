# AlperX'e Katkı

AlperX'e katkıda bulunmak istediğin için teşekkürler, Alp Er!

## Yeni modül eklemek

1. `alperx/moduller/` altına `yeni_modul.py` oluştur.
2. İçine `MODUL = "AD"` ve `def calistir(hedef, sonuc):` yaz.
3. Bulguları `sonuc.ekle(Bulgu(MODUL, "ORTA", "Başlık", "Açıklama", "Çözüm"))` ile ekle.
4. `alperx/moduller/__init__.py` içindeki `MODULLER` sözlüğüne kaydet.

## Kurallar

- Sadece Python standart kütüphanesi (Termux uyumluluğu için).
- Tüm metinler Türkçe.
- Her bulgunun bir **çözüm önerisi** olmalı.
- Saldırı (exploit) kodu kabul edilmez; AlperX bir **keşif ve savunma** aracıdır.
- Göndermeden önce: `python3 -m unittest discover -s testler`
