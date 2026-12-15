"""Link Dedektifi: SMS, WhatsApp ve e-postayla gelen şüpheli linkleri analiz eder.

Türkiye'deki en yaygın dolandırıcılık kalıplarına göre ayarlanmıştır:
sahte e-Devlet, sahte kargo ("PTT'de paketiniz bekliyor"), sahte banka,
sahte HGS/OGS cezası, sahte iade ve sahte çekiliş sayfaları.

Varsayılan olarak linke HİÇ girilmez; sadece adresin kendisi ve alan adının
kayıt bilgileri (RDAP) incelenir. --takip ile yönlendirme zinciri de izlenir.
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
import time
import urllib.parse
from datetime import datetime, timezone

from ..cekirdek import R, istek, json_al, doh, veri_dizini

# Resmi alan adı -> akılda kalan anahtar kelimeler
MARKALAR = {
    "turkiye.gov.tr": ["edevlet", "e-devlet", "turkiye-gov", "turkiyegov", "edevletkapisi"],
    "gib.gov.tr": ["gib", "vergi"],
    "sgk.gov.tr": ["sgk"],
    "ptt.gov.tr": ["ptt", "pttkargo"],
    "yurticikargo.com": ["yurtici", "yurticikargo"],
    "araskargo.com.tr": ["araskargo"],
    "mngkargo.com.tr": ["mngkargo"],
    "suratkargo.com.tr": ["suratkargo"],
    "hepsijet.com": ["hepsijet"],
    "trendyol.com": ["trendyol"],
    "hepsiburada.com": ["hepsiburada"],
    "n11.com": ["n11"],
    "sahibinden.com": ["sahibinden"],
    "getir.com": ["getir"],
    "ziraatbank.com.tr": ["ziraat", "ziraatbank"],
    "garantibbva.com.tr": ["garanti", "garantibbva", "bonus"],
    "isbank.com.tr": ["isbank", "isbankasi", "maximum"],
    "akbank.com": ["akbank", "axess"],
    "yapikredi.com.tr": ["yapikredi", "worldcard"],
    "halkbank.com.tr": ["halkbank"],
    "vakifbank.com.tr": ["vakifbank"],
    "qnb.com.tr": ["qnb", "finansbank", "enpara"],
    "denizbank.com": ["denizbank"],
    "papara.com": ["papara"],
    "turkcell.com.tr": ["turkcell"],
    "vodafone.com.tr": ["vodafone"],
    "turktelekom.com.tr": ["turktelekom"],
    "kgm.gov.tr": ["hgs", "ogs", "kgm", "otoyol"],
    "egm.gov.tr": ["egm", "trafikcezasi", "emniyet"],
    "apple.com": ["apple", "icloud"],
    "google.com": ["google", "gmail"],
    "instagram.com": ["instagram"],
    "whatsapp.com": ["whatsapp"],
    "netflix.com": ["netflix"],
}

YEMLER = ["odeme", "ödeme", "iade", "kargo", "teslimat", "gumruk", "gümrük", "ceza", "borc",
          "borç", "dogrula", "doğrula", "onay", "giris", "giriş", "hesap", "askida", "askıda",
          "kampanya", "hediye", "cekilis", "çekiliş", "kazandiniz", "kazandınız", "bonus",
          "sifre", "şifre", "guncelle", "güncelle", "basvuru", "başvuru", "destek", "yardim",
          "aidat", "tazminat", "secure", "verify", "login", "update", "account", "wallet"]

RISKLI_TLD = {"xyz", "top", "icu", "cyou", "click", "shop", "online", "site", "live", "buzz",
              "rest", "monster", "sbs", "cfd", "lol", "quest", "support", "info", "tk", "ml",
              "ga", "cf", "gq", "zip", "mov", "work", "fit", "bond", "help", "pw"}

KISALTICI = {"bit.ly", "tinyurl.com", "t.co", "cutt.ly", "is.gd", "rb.gy", "shorturl.at",
             "t.ly", "ow.ly", "s.id", "rebrand.ly", "tiny.cc", "goo.su", "v.gd", "qr.ae"}

HOMOGLIF = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t",
                          "8": "b", "@": "a", "$": "s", "|": "l"})


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    onceki = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        simdi = [i]
        for j, cb in enumerate(b, 1):
            simdi.append(min(onceki[j] + 1, simdi[j - 1] + 1, onceki[j - 1] + (ca != cb)))
        onceki = simdi
    return onceki[-1]


def kayitli_alan(host: str) -> str:
    """Basit kayıtlı alan adı çıkarımı (.com.tr, .gov.tr gibi ikili uzantıları tanır)."""
    p = host.split(".")
    if len(p) >= 3 and p[-2] in ("com", "gov", "org", "net", "edu", "gen", "bel", "k12", "co", "web", "av", "biz"):
        return ".".join(p[-3:])
    return ".".join(p[-2:])


def alan_yasi(alan: str) -> int | None:
    v = json_al(f"https://rdap.org/domain/{alan}")
    if not v:
        return None
    for o in v.get("events", []):
        if o.get("eventAction") == "registration":
            try:
                t = datetime.fromisoformat(o["eventDate"].replace("Z", "+00:00"))
                return (datetime.now(timezone.utc) - t).days
            except Exception:
                return None
    return None


def analiz(url: str, takip: bool = False, ag: bool = True, tehdit_listesi: bool = True,
           listeler: dict | None = None) -> dict:
    """Linki analiz eder. ag=False: hiçbir ağ isteği yapılmaz (sadece adres incelenir).

    listeler: tehdit.toplu_listeler() çıktısı verilirse onu kullanır (test/önbellek).
    """
    ham = url.strip()
    sema_yok = not re.match(r"^[a-z][a-z0-9+.-]*://", ham, re.I)
    if sema_yok:
        ham = "http://" + ham
    p = urllib.parse.urlparse(ham)
    host = (p.hostname or "").lower()
    puan = 0
    isaretler: list[tuple[int, str]] = []

    def isaret(agirlik: int, metin: str) -> None:
        nonlocal puan
        puan += agirlik
        isaretler.append((agirlik, metin))

    # Punycode / IDN homograf
    gorunen = host
    if "xn--" in host:
        try:
            gorunen = host.encode().decode("idna")
        except Exception:
            pass
        isaret(35, f"Punycode (taklit karakter) alan adı: {gorunen}")
    import unicodedata
    ascii_host = unicodedata.normalize("NFKD", gorunen).encode("ascii", "ignore").decode()
    try:
        ipaddress.ip_address(host)
        isaret(30, "Alan adı yerine çıplak IP adresi kullanılıyor")
    except ValueError:
        pass
    if "@" in p.netloc:
        isaret(30, "Adreste '@' var: tarayıcı @ öncesini yok sayar, gerçek hedef gizleniyor")
    if p.scheme == "http" and not sema_yok:
        isaret(10, "Şifresiz bağlantı (HTTPS değil)")
    if p.port and p.port not in (80, 443):
        isaret(10, f"Standart dışı port: {p.port}")

    kayit = kayitli_alan(host)
    tld = host.rsplit(".", 1)[-1] if "." in host else ""
    if tld in RISKLI_TLD:
        isaret(15, f"Dolandırıcıların sık kullandığı uzantı: .{tld}")
    if host in KISALTICI or kayit in KISALTICI:
        isaret(30, "Link kısaltıcı: gerçek hedef gizli (--takip ile açılabilir)")
    if host.count(".") >= 4:
        isaret(10, f"Çok fazla alt alan adı ({host.count('.')} nokta)")
    if gorunen.count("-") >= 3:
        isaret(10, "Alan adında çok sayıda tire")

    # Marka taklidi
    sade = re.sub(r"[^a-z0-9]", "", kayitli_alan(ascii_host).split(".")[0].translate(HOMOGLIF))
    tum_host = re.sub(r"[^a-z0-9]", "", ascii_host.translate(HOMOGLIF))
    taklit = None
    for resmi, kelimeler in MARKALAR.items():
        resmi_kok = kayitli_alan(resmi)
        if kayit == resmi_kok or host.endswith("." + resmi_kok):
            taklit = None
            isaret(-40, f"Resmi alan adı: {resmi_kok}")
            break
        resmi_ad = resmi_kok.split(".")[0]
        if any(k.replace("-", "") in tum_host for k in kelimeler) or \
                (len(sade) > 4 and levenshtein(sade, resmi_ad) <= 2):
            taklit = resmi_kok
    if taklit:
        isaret(45, f"'{taklit}' markasını taklit ediyor ama resmi alan adı değil")

    yol = urllib.parse.unquote(f"{p.path}?{p.query}").lower()
    yemler = sorted({y for y in YEMLER if y in yol or y in host})
    if yemler:
        isaret(min(20, 6 * len(yemler)), f"Tuzak kelimeler: {', '.join(yemler[:6])}")
        if taklit:
            isaret(10, "Marka taklidi + tuzak kelime: klasik oltalama (phishing) kalıbı")

    # Resmi zararlı bağlantı listeleri (USOM, OpenPhish)
    tehdit_sonuc = {"eslesmeler": [], "kontrol_edildi": []}
    if tehdit_listesi and host and (ag or listeler is not None):
        from . import tehdit
        tehdit_sonuc = tehdit.kontrol(ham, host, kayit, ag=ag, listeler=listeler)
        kaynaklar = sorted({e["kaynak"] for e in tehdit_sonuc["eslesmeler"]})
        for kaynak in kaynaklar:
            ilk = next(e for e in tehdit_sonuc["eslesmeler"] if e["kaynak"] == kaynak)
            tarih = f", {ilk['tarih']}" if ilk.get("tarih") else ""
            isaret(70, f"{kaynak} zararlı bağlantı listesinde: {ilk['tur']} ({ilk['kayit'][:60]}{tarih})")

    yas = None
    zincir: list[str] = []
    if ag and host and not host.replace(".", "").isdigit():
        yas = alan_yasi(kayit)
        if yas is not None:
            if yas < 30:
                isaret(30, f"Alan adı sadece {yas} günlük")
            elif yas < 180:
                isaret(12, f"Alan adı yeni sayılır ({yas} gün)")
            elif yas > 1500 and kayit not in KISALTICI:
                isaret(-10, f"Alan adı {yas // 365} yıllık (eski alan adları daha güvenilir)")
        a, _, rcode = doh(host, "A")
        if rcode == 3:
            isaretler.append((0, "Alan adı artık çözümlenmiyor (kapatılmış olabilir)"))
    if takip and ag:
        su_an = ham
        for _ in range(8):
            y = istek(su_an, yontem="GET", yonlendir=False, sinir=4096)
            if not y:
                break
            zincir.append(f"{y.durum}  {su_an}")
            konum = y.basliklar.get("location")
            if y.durum in (301, 302, 303, 307, 308) and konum:
                su_an = urllib.parse.urljoin(su_an, konum)
                continue
            break
        if len(zincir) > 1:
            son = urllib.parse.urlparse(su_an.split()[-1]).hostname or ""
            if kayitli_alan(son) != kayit:
                isaret(10, f"Başka bir alan adına yönlendiriyor: {son}")

    puan = max(0, min(100, puan))
    if puan >= 60:
        karar, renk = "DOLANDIRICI OLABİLİR", R.KIRMIZI
    elif puan >= 30:
        karar, renk = "ŞÜPHELİ", R.SARI
    else:
        karar, renk = "BELİRGİN RİSK YOK", R.YESIL
    return {"url": url, "host": host, "kayitli_alan": kayit, "risk": puan, "karar": karar,
            "renk": renk, "isaretler": isaretler, "alan_yasi_gun": yas, "zincir": zincir,
            "tehdit": tehdit_sonuc, "zaman": datetime.now().astimezone().isoformat(timespec="seconds")}


def yazdir(s: dict) -> None:
    print(f"\n{R.KALIN}🔗 LİNK DEDEKTİFİ{R.SIFIRLA}  {R.GRI}{s['url']}{R.SIFIRLA}")
    dolu = s["risk"] // 5
    print(f"  Risk: {s['renk']}{'█' * dolu}{R.GRI}{'░' * (20 - dolu)}{R.SIFIRLA} {s['risk']}/100")
    print(f"  Karar: {s['renk']}{R.KALIN}{s['karar']}{R.SIFIRLA}\n")
    for agirlik, metin in s["isaretler"]:
        simge = (f"{R.KIRMIZI}✘{R.SIFIRLA}" if agirlik >= 25 else f"{R.SARI}!{R.SIFIRLA}" if agirlik > 0
                 else f"{R.YESIL}✔{R.SIFIRLA}" if agirlik < 0 else f"{R.GRI}·{R.SIFIRLA}")
        print(f"  {simge} {metin}")
    t = s.get("tehdit") or {}
    if t.get("kontrol_edildi"):
        temiz = not t.get("eslesmeler")
        durum = (f"{R.YESIL}kayıt yok ✔{R.SIFIRLA}" if temiz else f"{R.KIRMIZI}{R.KALIN}LİSTEDE!{R.SIFIRLA}")
        print(f"\n  {R.GRI}Zararlı bağlantı listeleri ({', '.join(t['kontrol_edildi'])}):{R.SIFIRLA} {durum}")
    if s["zincir"]:
        print(f"\n  {R.GRI}Yönlendirme zinciri:{R.SIFIRLA}")
        for z in s["zincir"]:
            print(f"    {z}")
    if s["risk"] >= 30:
        print(f"\n  {R.SARI}Tavsiye:{R.SIFIRLA} Linke tıklama, bilgi girme. Kurumun resmi uygulamasından "
              "veya adresi elle yazarak kontrol et.\n  Bilgi girdiysen hemen bankanı ara; "
              "linki Siber Güvenlik Başkanlığı'na (siberguvenlik.gov.tr, eski USOM) ihbar et.")
    print()


# ------------------------------------------------------------------ geçmiş
GECMIS_SINIR = 100


def _gecmis_yolu() -> str:
    return os.path.join(veri_dizini(), "link_gecmisi.json")


def gecmis_oku() -> list:
    """En yeni başta olacak şekilde link analiz geçmişi."""
    try:
        with open(_gecmis_yolu(), encoding="utf-8") as f:
            v = json.load(f)
        return v if isinstance(v, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def gecmis_ekle(s: dict, kaynak: str = "cli") -> None:
    kayit = {"url": s["url"][:500], "host": s.get("host", ""), "risk": s["risk"], "karar": s["karar"],
             "zaman": s.get("zaman") or datetime.now().astimezone().isoformat(timespec="seconds"),
             "liste": bool((s.get("tehdit") or {}).get("eslesmeler")), "kaynak": kaynak}
    gecmis = [kayit] + gecmis_oku()
    try:
        with open(_gecmis_yolu(), "w", encoding="utf-8") as f:
            json.dump(gecmis[:GECMIS_SINIR], f, ensure_ascii=False, indent=1)
        os.chmod(_gecmis_yolu(), 0o600)
    except OSError:
        pass


def gecmis_temizle() -> None:
    try:
        os.remove(_gecmis_yolu())
    except OSError:
        pass


def gecmis_yazdir(adet: int = 20) -> None:
    g = gecmis_oku()[:adet]
    print(f"\n{R.KALIN}🔗 LİNK DEDEKTİFİ · GEÇMİŞ{R.SIFIRLA}  {R.GRI}({len(g)} kayıt){R.SIFIRLA}\n")
    if not g:
        print("  Henüz analiz yok.\n")
        return
    for k in g:
        renk = R.KIRMIZI if k["risk"] >= 60 else R.SARI if k["risk"] >= 30 else R.YESIL
        liste = f" {R.MOR}[LİSTE]{R.SIFIRLA}" if k.get("liste") else ""
        print(f"  {R.GRI}{k['zaman'][:16].replace('T', ' ')}{R.SIFIRLA} {renk}{k['risk']:>3}{R.SIFIRLA} "
              f"{k['url'][:70]}{liste}")
    print()
