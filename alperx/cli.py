"""AlperX komut satırı ve etkileşimli menü."""
from __future__ import annotations

import argparse
import contextlib
import getpass
import io
import re
import sys
import time
from datetime import datetime

from . import __version__, karne as karne_mod, rapor, zaman, cikti
from .cekirdek import AFIS, R, TaramaSonucu, baslik_yaz, bulgu_yaz, SEVIYE_RENK
from .moduller import MODULLER, PASIF

ALAN_DESENI = re.compile(r"^(?=.{1,253}$)(?!-)([a-z0-9-]{1,63}\.)+[a-z]{2,63}$")

YASAL = (f"{R.SARI}⚠  YASAL UYARI{R.SIFIRLA}\n"
         "   Web taraması yalnızca SAHİBİ OLDUĞUN veya YAZILI İZİN ALDIĞIN sistemlerde yapılır.\n"
         "   İzinsiz tarama 5237 sayılı TCK m.243-244 kapsamında suç olabilir.\n"
         "   Sorumluluk tamamen kullanıcıya aittir.")


def hedef_temizle(ham: str) -> str | None:
    h = ham.strip().lower()
    h = re.sub(r"^[a-z]+://", "", h).split("/")[0].split(":")[0].split("@")[-1]
    return h if ALAN_DESENI.match(h) else None


def karne_yaz(k: dict, sure: float) -> None:
    baslik_yaz("GÜVENLİK KARNESİ")
    renk = R.YESIL if k["puan"] >= 80 else R.SARI if k["puan"] >= 60 else R.KIRMIZI
    print(f"\n      {renk}{R.KALIN}   {k['harf']}   {R.SIFIRLA}  {k['puan']}/100  ·  {k['yorum']}")
    ozet = "  ".join(f"{SEVIYE_RENK[s]}{s}:{k['sayim'].get(s, 0)}{R.SIFIRLA}"
                     for s in ("KRİTİK", "YÜKSEK", "ORTA", "DÜŞÜK", "BİLGİ"))
    print(f"      {ozet}")
    print(f"      {R.GRI}Süre: {sure:.1f} sn{R.SIFIRLA}")


def kaydet(sonuc: TaramaSonucu, k: dict, ad: str, bicimler: set[str]) -> list[str]:
    damga = datetime.fromisoformat(sonuc.baslangic).strftime("%Y%m%d-%H%M%S")
    taban = rapor.klasor(ad, damga)
    yollar = [rapor.json_kaydet(sonuc, k, taban + ".json"),
              rapor.html_kaydet(sonuc, k, taban + ".html")]
    if "md" in bicimler:
        yollar.append(cikti.markdown(sonuc, k, taban + ".md"))
    if "sarif" in bicimler:
        yollar.append(cikti.sarif(sonuc, taban + ".sarif"))
    return yollar


def tara(hedef: str, secili: list[str], cikti: bool = True, sessiz: bool = False,
         bicimler: set[str] | None = None) -> tuple[TaramaSonucu, dict]:
    tampon = io.StringIO()
    baglam = contextlib.redirect_stdout(tampon) if sessiz else contextlib.nullcontext()
    with baglam:
        sonuc = TaramaSonucu(hedef=hedef, baslangic=datetime.now().astimezone().isoformat(timespec="seconds"))
        t0 = time.time()
        # Ele geçirme radarı alt alan listesine ihtiyaç duyar
        if "takeover" in secili and "alt" not in secili:
            secili = ["alt"] + secili
        for anahtar in [k for k in MODULLER if k in secili]:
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
        karne_yaz(k, time.time() - t0)
        if cikti:
            yollar = kaydet(sonuc, k, hedef, bicimler or set())
            print()
            for y in yollar:
                print(f"  {R.YESIL}✔{R.SIFIRLA} {y}")
            print(f"  {R.GRI}İpucu: Termux'ta 'termux-open {yollar[1]}' · ya da 'alperx panel'{R.SIFIRLA}\n")
    return sonuc, k


def kalkan_calistir(cikti_yaz: bool = True) -> dict:
    from .araclar import kalkan
    sonuc = TaramaSonucu(hedef="bu-cihaz", baslangic=datetime.now().astimezone().isoformat(timespec="seconds"))
    t0 = time.time()
    baslik_yaz("SİSTEM KALKANI · cihaz denetimi")
    kalkan.calistir(sonuc)
    for b in sonuc.bulgular:
        bulgu_yaz(b)
    k = karne_mod.hesapla(sonuc.bulgular)
    karne_yaz(k, time.time() - t0)
    if cikti_yaz:
        for y in kaydet(sonuc, k, "bu-cihaz", set()):
            print(f"  {R.YESIL}✔{R.SIFIRLA} {y}")
        print()
    return k


def coklu(dosya: str, secili: list[str], bicimler: set[str]) -> int:
    with open(dosya, encoding="utf-8") as f:
        hedefler = [h for h in (hedef_temizle(s) for s in f if s.strip() and not s.startswith("#")) if h]
    tablo = []
    for i, h in enumerate(hedefler, 1):
        print(f"\n{R.KALIN}[{i}/{len(hedefler)}] {h}{R.SIFIRLA}")
        _, k = tara(h, secili, sessiz=True, bicimler=bicimler)
        tablo.append((h, k))
        print(f"  → {k['harf']} ({k['puan']}/100)")
    baslik_yaz(f"TOPLU SONUÇ · {len(tablo)} hedef")
    for h, k in sorted(tablo, key=lambda x: x[1]["puan"]):
        renk = R.YESIL if k["puan"] >= 80 else R.SARI if k["puan"] >= 60 else R.KIRMIZI
        print(f"  {renk}{k['harf']:>3}{R.SIFIRLA} {k['puan']:>3}  {h}")
    print()
    return 0


def menu() -> int:
    from .araclar import link as link_mod, sifre as sifre_mod, panel
    print(AFIS.replace("{surum}", __version__))
    while True:
        print(f"\n{R.YESIL}┌──({R.KIRMIZI}alperx{R.YESIL})─[ana menü]{R.SIFIRLA}")
        print(f"{R.YESIL}│{R.SIFIRLA}  {R.KALIN}HERKES İÇİN{R.SIFIRLA}")
        print(f"{R.YESIL}│{R.SIFIRLA}  [1] 🔗 Link Dedektifi   {R.GRI}SMS/WhatsApp'tan gelen link dolandırıcı mı?{R.SIFIRLA}")
        print(f"{R.YESIL}│{R.SIFIRLA}  [2] 🔐 Şifre Kalkanı    {R.GRI}Şifrem sızdı mı, ne kadar güçlü?{R.SIFIRLA}")
        print(f"{R.YESIL}│{R.SIFIRLA}  [3] 🎲 Şifre Üret       {R.GRI}Güçlü ve akılda kalan şifre{R.SIFIRLA}")
        print(f"{R.YESIL}│{R.SIFIRLA}  [4] 🛡️  Sistem Kalkanı   {R.GRI}Bu cihaz ne kadar güvenli?{R.SIFIRLA}")
        print(f"{R.YESIL}│{R.SIFIRLA}  {R.KALIN}SİTE SAHİPLERİ & GÜVENLİKÇİLER{R.SIFIRLA}")
        print(f"{R.YESIL}│{R.SIFIRLA}  [5] 🎯 Tam tarama (9 modül)")
        print(f"{R.YESIL}│{R.SIFIRLA}  [6] 👻 Hayalet mod (hedefe paket gitmez)")
        print(f"{R.YESIL}│{R.SIFIRLA}  [7] 🧩 Modül seçerek tara")
        print(f"{R.YESIL}│{R.SIFIRLA}  [8] ⏳ Zaman makinesi (iki raporu karşılaştır)")
        print(f"{R.YESIL}│{R.SIFIRLA}  [9] 🖥️  Web paneli aç")
        print(f"{R.YESIL}│{R.SIFIRLA}  [0] Çıkış")
        try:
            secim = input(f"{R.YESIL}└─${R.SIFIRLA} ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        try:
            if secim == "0":
                print(f"{R.GRI}Görüşürüz, Alp Er.{R.SIFIRLA}")
                return 0
            if secim == "1":
                url = input("  Link: ").strip()
                takip = input("  Yönlendirmeleri takip edeyim mi? (linke bağlanır) (e/h): ").strip().lower() == "e"
                link_mod.yazdir(link_mod.analiz(url, takip=takip))
            elif secim == "2":
                sifre_mod.yazdir(getpass.getpass("  Şifre (ekranda görünmez): "))
            elif secim == "3":
                print(f"\n  Akılda kalan : {R.YESIL}{sifre_mod.uret(4)}{R.SIFIRLA}")
                print(f"  Rastgele     : {R.YESIL}{sifre_mod.uret()}{R.SIFIRLA}\n")
            elif secim == "4":
                kalkan_calistir()
            elif secim == "8":
                zaman.karsilastir(input("  Eski JSON: ").strip(), input("  Yeni JSON: ").strip())
            elif secim == "9":
                panel.baslat(tara)
            elif secim in ("5", "6", "7"):
                print(YASAL)
                hedef = hedef_temizle(input("  Hedef alan adı (örn. ornek.com): "))
                if not hedef:
                    print(f"  {R.KIRMIZI}Geçersiz alan adı.{R.SIFIRLA}")
                    continue
                onay = input(f"  {R.SARI}{hedef} için tarama yetkim var (e/h): {R.SIFIRLA}").strip().lower()
                if onay not in ("e", "evet", "y"):
                    print("  İptal edildi.")
                    continue
                if secim == "5":
                    secili = list(MODULLER)
                elif secim == "6":
                    secili = PASIF
                else:
                    anahtarlar = list(MODULLER)
                    for i, k in enumerate(anahtarlar, 1):
                        print(f"   {i}) {MODULLER[k][0]} [{MODULLER[k][2]}]")
                    sec = input("  Numaralar (örn. 1 3 4): ").split()
                    secili = [anahtarlar[int(s) - 1] for s in sec
                              if s.isdigit() and 0 < int(s) <= len(anahtarlar)]
                    if not secili:
                        continue
                tara(hedef, secili, bicimler={"md"})
        except KeyboardInterrupt:
            print(f"\n  {R.SARI}Durduruldu.{R.SIFIRLA}")
        except Exception as h:
            print(f"  {R.KIRMIZI}Hata: {h}{R.SIFIRLA}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="alperx",
        description="AlperX · Türkçe siber güvenlik çakısı (Eren Yılmaz)",
        epilog="Örnekler:\n  alperx link https://ptt-kargo-teslimat.xyz\n  alperx sifre\n"
               "  alperx kalkan\n  alperx tara ornek.com --onay\n  alperx panel",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-v", "--surum", action="version", version=f"AlperX {__version__}")
    alt = p.add_subparsers(dest="komut")

    t = alt.add_parser("tara", help="alan adı tara ve güvenlik karnesi çıkar")
    t.add_argument("hedef", nargs="?")
    t.add_argument("-l", "--liste", help="her satırda bir hedef olan dosya")
    t.add_argument("--onay", action="store_true", help="bu hedefi tarama yetkim olduğunu onaylıyorum")
    t.add_argument("--hayalet", action="store_true", help="sadece pasif modüller (hedefe paket yok)")
    t.add_argument("-m", "--modul", nargs="+", choices=list(MODULLER), help="çalışacak modüller")
    t.add_argument("-c", "--cikti", nargs="+", choices=["md", "sarif"], default=[], help="ek rapor biçimleri")
    t.add_argument("--rapor-yok", action="store_true", help="dosya yazma")
    t.add_argument("--esik", default=None, help="karne bu notun altındaysa çıkış kodu 2 (CI için, örn. BB)")

    lk = alt.add_parser("link", help="şüpheli linki analiz et (dolandırıcılık tespiti)")
    lk.add_argument("url")
    lk.add_argument("--takip", action="store_true", help="yönlendirme zincirini izle (linke bağlanır)")
    lk.add_argument("--json", action="store_true", help="JSON çıktı")

    sf = alt.add_parser("sifre", help="şifre sızıntı ve güç kontrolü / üretimi")
    sf.add_argument("--uret", action="store_true", help="güçlü şifre üret")
    sf.add_argument("--kelime", type=int, default=0, help="kelimeli şifre için kelime sayısı")
    sf.add_argument("--uzunluk", type=int, default=20)
    sf.add_argument("--cevrimdisi", action="store_true", help="sızıntı kontrolü yapma")

    alt.add_parser("kalkan", help="bu cihazın güvenlik denetimi (Termux/Kali/Linux)")

    pn = alt.add_parser("panel", help="tarayıcıdan kullanılan web paneli")
    pn.add_argument("--port", type=int, default=8484)
    pn.add_argument("--adres", default="127.0.0.1")

    nb = alt.add_parser("nobet", help="hedefi sürekli izle, değişince Telegram'dan haber ver")
    nb.add_argument("hedef")
    nb.add_argument("--aralik", default="6s", help="tarama aralığı: 30d / 6s / 1g (dakika/saat/gün)")
    nb.add_argument("--onay", action="store_true")
    nb.add_argument("--hayalet", action="store_true")

    z = alt.add_parser("zaman", help="iki JSON raporu karşılaştır")
    z.add_argument("eski")
    z.add_argument("yeni")

    alt.add_parser("menu", help="etkileşimli menü")

    a = p.parse_args(argv)
    if a.komut in (None, "menu"):
        return menu()
    if a.komut == "zaman":
        return zaman.karsilastir(a.eski, a.yeni)
    if a.komut == "link":
        from .araclar import link as link_mod
        s = link_mod.analiz(a.url, takip=a.takip)
        if a.json:
            import json
            s.pop("renk")
            print(json.dumps(s, ensure_ascii=False, indent=2))
        else:
            link_mod.yazdir(s)
        return 3 if s["risk"] >= 60 else 0
    if a.komut == "sifre":
        from .araclar import sifre as sifre_mod
        if a.uret:
            print(sifre_mod.uret(a.kelime, a.uzunluk))
            return 0
        sifre = getpass.getpass("Şifre (ekranda görünmez): ") if sys.stdin.isatty() else sys.stdin.readline().rstrip("\n")
        sifre_mod.yazdir(sifre, ag=not a.cevrimdisi)
        return 0
    if a.komut == "kalkan":
        print(AFIS.replace("{surum}", __version__))
        kalkan_calistir()
        return 0
    if a.komut == "panel":
        from .araclar import panel
        return panel.baslat(tara, a.adres, a.port)

    # tara / nobet: yetki zorunlu
    print(AFIS.replace("{surum}", __version__))
    if not a.onay:
        print(YASAL)
        print(f"\n{R.KIRMIZI}Web taraması için --onay bayrağı zorunludur.{R.SIFIRLA}")
        return 1
    if a.komut == "nobet":
        from .araclar import nobet
        hedef = hedef_temizle(a.hedef)
        if not hedef:
            print(f"{R.KIRMIZI}Geçersiz alan adı.{R.SIFIRLA}")
            return 1
        return nobet.calistir(hedef, PASIF if a.hayalet else list(MODULLER), a.aralik, tara)

    secili = a.modul or (PASIF if a.hayalet else list(MODULLER))
    if a.liste:
        return coklu(a.liste, secili, set(a.cikti))
    hedef = hedef_temizle(a.hedef or "")
    if not hedef:
        print(f"{R.KIRMIZI}Geçersiz alan adı: {a.hedef}{R.SIFIRLA}")
        return 1
    _, k = tara(hedef, secili, cikti=not a.rapor_yok, bicimler=set(a.cikti))
    if a.esik:
        harfler = [n[1] for n in karne_mod.NOTLAR]
        if a.esik.upper() in harfler and harfler.index(k["harf"]) > harfler.index(a.esik.upper()):
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
