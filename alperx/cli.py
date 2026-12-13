"""AlperX komut satırı ve etkileşimli menü."""
from __future__ import annotations

import argparse
import re
import sys
import time
from datetime import datetime

from . import __version__, karne as karne_mod, rapor, zaman
from .cekirdek import AFIS, R, TaramaSonucu, baslik_yaz, bulgu_yaz, SEVIYE_RENK
from .moduller import MODULLER

ALAN_DESENI = re.compile(r"^(?=.{1,253}$)(?!-)([a-z0-9-]{1,63}\.)+[a-z]{2,63}$")

YASAL = (f"{R.SARI}⚠  YASAL UYARI{R.SIFIRLA}\n"
         "   AlperX yalnızca SAHİBİ OLDUĞUN veya YAZILI İZİN ALDIĞIN sistemlerde kullanılır.\n"
         "   İzinsiz tarama 5237 sayılı TCK m.243-244 kapsamında suç olabilir.\n"
         "   Sorumluluk tamamen kullanıcıya aittir.")


def hedef_temizle(ham: str) -> str | None:
    h = ham.strip().lower()
    h = re.sub(r"^[a-z]+://", "", h).split("/")[0].split(":")[0]
    return h if ALAN_DESENI.match(h) else None


def tara(hedef: str, secili: list[str], cikti: bool = True) -> tuple[TaramaSonucu, dict]:
    damga = datetime.now().astimezone()
    sonuc = TaramaSonucu(hedef=hedef, baslangic=damga.isoformat(timespec="seconds"))
    t0 = time.time()
    for anahtar in secili:
        ad, modul, tur = MODULLER[anahtar]
        baslik_yaz(f"{ad} [{tur}]")
        once = len(sonuc.bulgular)
        try:
            modul.calistir(hedef, sonuc)
        except KeyboardInterrupt:
            raise
        except Exception as hata:  # Bir modül çökerse tarama devam etsin
            print(f"  {R.KIRMIZI}modül hatası: {hata}{R.SIFIRLA}")
        for b in sonuc.bulgular[once:]:
            bulgu_yaz(b)

    k = karne_mod.hesapla(sonuc.bulgular)
    baslik_yaz("GÜVENLİK KARNESİ")
    renk = R.YESIL if k["puan"] >= 80 else R.SARI if k["puan"] >= 60 else R.KIRMIZI
    print(f"\n      {renk}{R.KALIN}   {k['harf']}   {R.SIFIRLA}  {k['puan']}/100  ·  {k['yorum']}")
    ozet = "  ".join(f"{SEVIYE_RENK[s]}{s}:{k['sayim'].get(s, 0)}{R.SIFIRLA}"
                     for s in ("KRİTİK", "YÜKSEK", "ORTA", "DÜŞÜK", "BİLGİ"))
    print(f"      {ozet}")
    print(f"      {R.GRI}Süre: {time.time() - t0:.1f} sn{R.SIFIRLA}")

    if cikti:
        taban = rapor.klasor(hedef, damga.strftime("%Y%m%d-%H%M%S"))
        j = rapor.json_kaydet(sonuc, k, taban + ".json")
        h = rapor.html_kaydet(sonuc, k, taban + ".html")
        print(f"\n  {R.YESIL}✔{R.SIFIRLA} HTML karne : {h}")
        print(f"  {R.YESIL}✔{R.SIFIRLA} JSON veri  : {j}")
        print(f"  {R.GRI}İpucu: Termux'ta 'termux-open {h}' ile tarayıcıda aç.{R.SIFIRLA}\n")
    return sonuc, k


def menu() -> int:
    print(AFIS.replace("{surum}", __version__))
    print(YASAL)
    while True:
        print(f"\n{R.YESIL}┌──({R.KIRMIZI}alperx{R.YESIL})─[ana menü]{R.SIFIRLA}")
        print(f"{R.YESIL}│{R.SIFIRLA}  [1] Tam tarama (tüm modüller)")
        print(f"{R.YESIL}│{R.SIFIRLA}  [2] Hayalet mod (sadece pasif: DNS + alt alan)")
        print(f"{R.YESIL}│{R.SIFIRLA}  [3] Modül seçerek tara")
        print(f"{R.YESIL}│{R.SIFIRLA}  [4] Zaman makinesi (iki raporu karşılaştır)")
        print(f"{R.YESIL}│{R.SIFIRLA}  [0] Çıkış")
        try:
            secim = input(f"{R.YESIL}└─${R.SIFIRLA} ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if secim == "0":
            print(f"{R.GRI}Görüşürüz, Alp Er.{R.SIFIRLA}")
            return 0
        if secim == "4":
            e = input("  Eski JSON rapor yolu: ").strip()
            y = input("  Yeni JSON rapor yolu: ").strip()
            try:
                zaman.karsilastir(e, y)
            except Exception as h:
                print(f"  {R.KIRMIZI}Hata: {h}{R.SIFIRLA}")
            continue
        if secim not in ("1", "2", "3"):
            continue
        hedef = hedef_temizle(input("  Hedef alan adı (örn. ornek.com): "))
        if not hedef:
            print(f"  {R.KIRMIZI}Geçersiz alan adı.{R.SIFIRLA}")
            continue
        onay = input(f"  {R.SARI}{hedef} için tarama yetkim var (e/h): {R.SIFIRLA}").strip().lower()
        if onay not in ("e", "evet", "y"):
            print("  İptal edildi.")
            continue
        if secim == "1":
            secili = list(MODULLER)
        elif secim == "2":
            secili = ["dns", "alt"]
        else:
            for i, (k, (ad, _, tur)) in enumerate(MODULLER.items(), 1):
                print(f"   {i}) {ad} [{tur}]")
            sec = input("  Numaralar (örn. 1 3 4): ").split()
            anahtarlar = list(MODULLER)
            secili = [anahtarlar[int(s) - 1] for s in sec if s.isdigit() and 0 < int(s) <= len(anahtarlar)]
            if not secili:
                continue
        try:
            tara(hedef, secili)
        except KeyboardInterrupt:
            print(f"\n  {R.SARI}Tarama durduruldu.{R.SIFIRLA}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="alperx",
        description="AlperX · Türkçe saldırı yüzeyi keşif ve güvenlik karnesi aracı (Eren Yılmaz)",
        epilog="Örnek: alperx tara ornek.com --onay   |   alperx zaman eski.json yeni.json")
    p.add_argument("-v", "--surum", action="version", version=f"AlperX {__version__}")
    alt = p.add_subparsers(dest="komut")

    t = alt.add_parser("tara", help="bir alan adını tara")
    t.add_argument("hedef")
    t.add_argument("--onay", action="store_true", help="bu hedefi tarama yetkim olduğunu onaylıyorum")
    t.add_argument("--hayalet", action="store_true", help="sadece pasif modüller (hedefe paket yok)")
    t.add_argument("-m", "--modul", nargs="+", choices=list(MODULLER), help="çalışacak modüller")
    t.add_argument("--rapor-yok", action="store_true", help="HTML/JSON dosyası yazma")
    t.add_argument("--esik", default=None, help="karne bu notun altındaysa çıkış kodu 2 (CI için, örn. BB)")

    z = alt.add_parser("zaman", help="iki JSON raporu karşılaştır")
    z.add_argument("eski")
    z.add_argument("yeni")

    alt.add_parser("menu", help="etkileşimli menü")

    a = p.parse_args(argv)
    if a.komut in (None, "menu"):
        return menu()
    if a.komut == "zaman":
        return zaman.karsilastir(a.eski, a.yeni)

    print(AFIS.replace("{surum}", __version__))
    hedef = hedef_temizle(a.hedef)
    if not hedef:
        print(f"{R.KIRMIZI}Geçersiz alan adı: {a.hedef}{R.SIFIRLA}")
        return 1
    if not a.onay:
        print(YASAL)
        print(f"\n{R.KIRMIZI}Tarama için --onay bayrağı zorunludur.{R.SIFIRLA}")
        return 1
    secili = a.modul or (["dns", "alt"] if a.hayalet else list(MODULLER))
    _, k = tara(hedef, secili, cikti=not a.rapor_yok)
    if a.esik:
        harfler = [n[1] for n in karne_mod.NOTLAR]
        if a.esik.upper() in harfler and harfler.index(k["harf"]) > harfler.index(a.esik.upper()):
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
