"""AlperX Telegram botu: bota şüpheli link ya da QR fotoğrafı gönder, analiz gelsin.

Ayar (ortam değişkenleri):
    ALPERX_TG_TOKEN    @BotFather'dan alınan bot token'ı (zorunlu)
    ALPERX_TG_IZINLI   /tara komutunu kullanabilecek sohbet kimlikleri, virgülle: 123,456

Komutlar:
    (link gönder)      Link Dedektifi analizi (linke girilmez, önizleme kapalı)
    (QR fotoğrafı)     QR çözülür, içindeki link analiz edilir
    /link <url>        Link analizi
    /uret [n]          Güçlü şifre üret (n kelimeli parola cümlesi, varsayılan 4)
    /sifre             Güvenlik nedeniyle KAPALI: şifre bota asla yazılmaz
    /tara alan.com     Sadece izinli sohbetlerde, sadece hayalet (pasif) modda tarama
    /kimlik            Sohbet kimliğini gösterir (izin listesi için)
    /yardim            Komut listesi

Bot long-polling (getUpdates) ile çalışır; sunucu, alan adı ya da açık port gerekmez.
Termux'ta telefon kilitliyken de çalışması için: termux-wake-lock
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from .. import __version__
from ..cekirdek import R, istek
from . import link as link_mod, sifre as sifre_mod

API_KOK = "https://api.telegram.org"
MESAJ_SINIR = 4000
QR_BOYUT_SINIR = 8 * 1024 * 1024

YARDIM = (
    "🛡️ AlperX Güvenlik Botu v{surum}\n"
    "Türkçe siber güvenlik çakısı · Eren Yılmaz\n\n"
    "🔗 Şüpheli bir link gönder: SMS, WhatsApp ya da e-postadan gelen linki buraya yapıştır. "
    "Linke tıklamadan analiz ederim (marka taklidi, yeni alan adı, USOM zararlı listesi...).\n"
    "📷 QR kodun fotoğrafını gönder: içindeki linki çözüp kontrol ederim.\n\n"
    "Komutlar:\n"
    "/link <url> · link analizi\n"
    "/uret [kelime sayısı] · güçlü şifre üret\n"
    "/tara alan.com · pasif güvenlik taraması (sadece yetkili sohbetler)\n"
    "/kimlik · sohbet kimliğin\n"
    "/yardim · bu mesaj\n\n"
    "🔒 Şifreni asla bota yazma. Sızıntı kontrolü için cihazında: alperx sifre"
)

SIFRE_RED = (
    "🔒 Güvenlik nedeniyle şifre kontrolü botta KAPALI.\n\n"
    "Telegram mesajları sunucularda saklanır; şifreni hiçbir bota, hiçbir sohbete yazma. "
    "Bir şifre yazdıysan o mesajı sil ve şifreyi değiştir.\n\n"
    "✔ Şifrenin sızıp sızmadığını kendi cihazında güvenle öğren (şifre cihazdan çıkmaz):\n"
    "   alperx sifre\n"
    "✔ Yeni güçlü şifre için: /uret"
)

URL_DESENI = re.compile(
    r"(?i)\b((?:https?://|www\.)[^\s<>\"']+|"
    r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,24})(?:/[^\s<>\"']*)?)")

# Bilinen dosya uzantılarına benzeyen ama link olmayan kelimeleri elemek için
_LINK_OLMAYAN_TLD = {"py", "txt", "jpg", "png", "pdf", "doc", "docx", "xls", "exe", "apk", "json", "md"}


def linkleri_bul(metin: str, varliklar: list | None = None, en_fazla: int = 3) -> list:
    """Mesajdaki linkleri çıkarır. Telegram 'entities' verilirse önce onları kullanır."""
    bulunan: list = []
    for v in varliklar or []:
        if v.get("type") == "text_link" and v.get("url"):
            bulunan.append(v["url"])
        elif v.get("type") == "url":
            # Telegram ofsetleri UTF-16 kod birimidir
            u16 = metin.encode("utf-16-le")
            bas, uz = v.get("offset", 0) * 2, v.get("length", 0) * 2
            bulunan.append(u16[bas:bas + uz].decode("utf-16-le", errors="ignore"))
    if not bulunan:
        for m in URL_DESENI.finditer(metin):
            if m.start() > 0 and metin[m.start() - 1] in "@.-_/":
                continue  # e-posta adresinin alan kısmı ya da daha uzun bir kelimenin parçası
            aday = m.group(1).rstrip(".,;:!?)]}'\"")
            uzanti = aday.split("/")[0].rsplit(".", 1)[-1].lower()
            if "://" not in aday and uzanti in _LINK_OLMAYAN_TLD:
                continue
            if "@" in aday.split("/")[0] and "://" not in aday:
                continue  # e-posta adresi
            bulunan.append(aday)
    tekil: list = []
    for b in bulunan:
        if b and b not in tekil:
            tekil.append(b)
    return tekil[:en_fazla]


class HizSiniri:
    """Sohbet başına jeton kovası: kapasite kadar ani istek, sonra dolum hızında."""

    def __init__(self, kapasite: int = 6, dolum_sn: float = 10.0, saat=time.monotonic):
        self.kapasite, self.dolum_sn, self.saat = kapasite, dolum_sn, saat
        self.kova: dict = {}
        self.uyarildi: set = set()
        self.kilit = threading.Lock()

    def izin(self, anahtar, maliyet: float = 1.0) -> bool:
        with self.kilit:
            simdi = self.saat()
            jeton, son = self.kova.get(anahtar, (float(self.kapasite), simdi))
            jeton = min(self.kapasite, jeton + (simdi - son) / self.dolum_sn)
            if jeton >= maliyet:
                self.kova[anahtar] = (jeton - maliyet, simdi)
                self.uyarildi.discard(anahtar)
                return True
            self.kova[anahtar] = (jeton, simdi)
            return False

    def ilk_uyari(self, anahtar) -> bool:
        """Sınır aşıldığında sadece bir kez uyarı mesajı gönderilsin."""
        with self.kilit:
            if anahtar in self.uyarildi:
                return False
            self.uyarildi.add(anahtar)
            return True


class TelegramAPI:
    def __init__(self, token: str):
        if not re.match(r"^\d{5,}:[A-Za-z0-9_-]{20,}$", token or ""):
            raise ValueError("Geçersiz bot token'ı (biçim: 123456789:ABC...)")
        self.token = token

    def cagir(self, metod: str, zaman_asimi: float = 20, **parametre) -> dict | None:
        url = f"{API_KOK}/bot{self.token}/{metod}"
        govde = json.dumps(parametre).encode("utf-8")
        y = istek(url, "POST", basliklar={"Content-Type": "application/json"}, veri=govde,
                  sinir=2_000_000, zaman_asimi=zaman_asimi)
        if not y:
            return None
        try:
            v = json.loads(y.govde.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return None
        return v if isinstance(v, dict) else None

    def gonder(self, sohbet: int, metin: str) -> bool:
        parcalar = [metin[i:i + MESAJ_SINIR] for i in range(0, len(metin), MESAJ_SINIR)] or [""]
        basarili = True
        for p in parcalar:
            v = self.cagir("sendMessage", chat_id=sohbet, text=p,
                           link_preview_options={"is_disabled": True},
                           disable_web_page_preview=True)
            basarili = basarili and bool(v and v.get("ok"))
        return basarili

    def dosya_indir(self, dosya_kimligi: str, sinir: int = QR_BOYUT_SINIR) -> bytes | None:
        v = self.cagir("getFile", file_id=dosya_kimligi)
        if not v or not v.get("ok"):
            return None
        yol = v["result"].get("file_path")
        if not yol or v["result"].get("file_size", 0) > sinir:
            return None
        y = istek(f"{API_KOK}/file/bot{self.token}/{urllib.parse.quote(yol)}", sinir=sinir,
                  zaman_asimi=30)
        return y.govde if y and y.durum == 200 else None


def izinli_listesi(metin: str | None) -> set:
    izinli = set()
    for parca in (metin or "").replace(";", ",").split(","):
        parca = parca.strip()
        if re.fullmatch(r"-?\d+", parca):
            izinli.add(int(parca))
    return izinli


# ------------------------------------------------------------------ biçimlendirme
def link_mesaji(s: dict) -> str:
    simge = "🔴" if s["risk"] >= 60 else "🟡" if s["risk"] >= 30 else "🟢"
    satirlar = [f"🔗 Link Dedektifi", s["url"][:300], "",
                f"{simge} Risk: {s['risk']}/100 · {s['karar']}", ""]
    for agirlik, metin in s["isaretler"]:
        isaret = "✘" if agirlik >= 25 else "!" if agirlik > 0 else "✔" if agirlik < 0 else "·"
        satirlar.append(f"{isaret} {metin}")
    t = s.get("tehdit") or {}
    if t.get("kontrol_edildi"):
        durum = "LİSTEDE ⚠️" if t.get("eslesmeler") else "kayıt yok ✔"
        satirlar.append(f"🛡️ {' / '.join(t['kontrol_edildi'])}: {durum}")
    if s["risk"] >= 30:
        satirlar += ["", "💡 Linke tıklama, bilgi girme. Kurumun resmi uygulamasından kontrol et. "
                         "Bilgi girdiysen hemen bankanı ara; linki siberguvenlik.gov.tr üzerinden ihbar et."]
    return "\n".join(satirlar)


def tarama_mesaji(hedef: str, sonuc, karne: dict) -> str:
    simge = {"KRİTİK": "🟣", "YÜKSEK": "🔴", "ORTA": "🟠", "DÜŞÜK": "🔵", "BİLGİ": "⚪"}
    sira = ["KRİTİK", "YÜKSEK", "ORTA", "DÜŞÜK", "BİLGİ"]
    bulgular = sorted(sonuc.bulgular, key=lambda b: sira.index(b.seviye) if b.seviye in sira else 9)
    satirlar = [f"👻 Hayalet tarama · {hedef}", "",
                f"🎓 Karne: {karne['harf']} ({karne['puan']}/100) · {karne['yorum']}",
                "  ".join(f"{simge[s]}{karne['sayim'].get(s, 0)}" for s in sira), ""]
    for b in bulgular[:12]:
        satirlar.append(f"{simge.get(b.seviye, '•')} [{b.seviye}] {b.baslik}")
        if b.oneri and b.seviye in ("KRİTİK", "YÜKSEK"):
            satirlar.append(f"   ↳ {b.oneri}")
    if len(bulgular) > 12:
        satirlar.append(f"… ve {len(bulgular) - 12} bulgu daha (tam rapor bot sahibinin cihazında).")
    if not bulgular:
        satirlar.append("Pasif modda bulgu yok. 🎉")
    alt = sonuc.veriler.get("alt_alanlar", [])
    if alt:
        satirlar += ["", f"🌐 {len(alt)} alt alan adı bulundu."]
    return "\n".join(satirlar)


def qr_mesaji(sonuc: dict) -> str:
    satirlar = ["📷 QR Analizi", f"Tür: {sonuc['tur']}",
                f"İçerik: {sonuc['icerik'][:300]}{'…' if len(sonuc['icerik']) > 300 else ''}"]
    for u in sonuc["uyarilar"]:
        satirlar.append(f"! {u}")
    if sonuc.get("link"):
        satirlar += ["", link_mesaji(sonuc["link"])]
    return "\n".join(satirlar)


# ------------------------------------------------------------------ bot
class Bot:
    def __init__(self, api, izinli: set | None = None, tara_fn=None, ag: bool = True,
                 hiz: HizSiniri | None = None, tarama_hiz: HizSiniri | None = None,
                 eszamanli: bool = True, gunluk=print):
        self.api = api
        self.izinli = izinli or set()
        self.tara_fn = tara_fn
        self.ag = ag
        self.hiz = hiz or HizSiniri(6, 10.0)
        self.tarama_hiz = tarama_hiz or HizSiniri(1, 600.0)  # sohbet başına 10 dakikada 1 tarama
        self.havuz = ThreadPoolExecutor(max_workers=3) if eszamanli else None
        self.tarama_kilidi = threading.Lock()
        self.gunluk = gunluk
        self.offset = 0

    # -------------------------------------------------- yardımcılar
    def _isle_arka(self, fn, *a) -> None:
        if self.havuz:
            self.havuz.submit(self._guvenli, fn, *a)
        else:
            self._guvenli(fn, *a)

    def _guvenli(self, fn, *a) -> None:
        try:
            fn(*a)
        except Exception as h:  # bot asla çökmesin
            self.gunluk(f"  ! işlem hatası: {type(h).__name__}: {h}")
            try:
                self.api.gonder(a[0], "⚠️ Bir hata oluştu, lütfen tekrar dene.")
            except Exception:
                pass

    # -------------------------------------------------- işleyiciler
    def guncelleme_isle(self, g: dict) -> None:
        self.offset = max(self.offset, g.get("update_id", 0) + 1)
        mesaj = g.get("message") or g.get("edited_message") or g.get("channel_post")
        if not mesaj:
            return
        sohbet = (mesaj.get("chat") or {}).get("id")
        if sohbet is None:
            return
        if not self.hiz.izin(sohbet):
            if self.hiz.ilk_uyari(sohbet):
                self.api.gonder(sohbet, "⏳ Çok hızlı gidiyorsun. Birkaç saniye bekleyip tekrar dene.")
            return
        metin = mesaj.get("text") or mesaj.get("caption") or ""
        varliklar = mesaj.get("entities") or mesaj.get("caption_entities") or []
        # QR fotoğrafı
        if mesaj.get("photo") or (mesaj.get("document") or {}).get("mime_type", "").startswith("image/"):
            dosya = (max(mesaj["photo"], key=lambda p: p.get("file_size", 0) or p.get("width", 0))
                     if mesaj.get("photo") else mesaj["document"])
            self.gunluk(f"  · {sohbet}: QR fotoğrafı")
            self._isle_arka(self.qr_isle, sohbet, dosya.get("file_id"))
            return
        if not metin:
            return
        if metin.startswith("/"):
            komut, _, arguman = metin.partition(" ")
            komut = komut.split("@")[0].lower()
            arguman = arguman.strip()
            self.gunluk(f"  · {sohbet}: {komut}")  # argüman (olası şifre) asla yazdırılmaz
            return self.komut_isle(sohbet, komut, arguman, varliklar, metin)
        linkler = linkleri_bul(metin, varliklar)
        if linkler:
            self.gunluk(f"  · {sohbet}: {len(linkler)} link")
            self._isle_arka(self.link_isle, sohbet, linkler)
        else:
            self.api.gonder(sohbet, "Bana şüpheli bir link ya da QR kod fotoğrafı gönder, analiz edeyim. "
                                    "Komutlar için /yardim")

    def komut_isle(self, sohbet: int, komut: str, arguman: str, varliklar: list, metin: str) -> None:
        if komut in ("/start", "/yardim", "/help", "/basla"):
            self.api.gonder(sohbet, YARDIM.format(surum=__version__))
        elif komut in ("/sifre", "/şifre", "/parola", "/password"):
            self.api.gonder(sohbet, SIFRE_RED)
        elif komut in ("/uret", "/üret", "/generate"):
            try:
                kelime = int(arguman) if arguman else 4
            except ValueError:
                kelime = 4
            kelime = max(3, min(8, kelime))
            self.api.gonder(sohbet, "🎲 Güçlü şifre önerileri:\n\n"
                                    f"Akılda kalan : {sifre_mod.uret(kelime)}\n"
                                    f"Rastgele     : {sifre_mod.uret()}\n\n"
                                    "ℹ️ Şifreler botun çalıştığı cihazda güvenli rastgeleyle üretildi ama bu mesaj Telegram'da "
                                    "saklanır: kullandıktan sonra mesajı silmeni öneririm. "
                                    "En güvenlisi cihazında: alperx sifre --uret")
        elif komut in ("/kimlik", "/id"):
            yetki = "✔ /tara yetkisi var" if sohbet in self.izinli else "✘ /tara yetkisi yok"
            self.api.gonder(sohbet, f"🆔 Sohbet kimliği: {sohbet}\n{yetki}")
        elif komut == "/link":
            linkler = linkleri_bul(arguman, None) or ([arguman] if arguman else [])
            if not linkler:
                self.api.gonder(sohbet, "Kullanım: /link https://ornek.com/odeme")
                return
            self._isle_arka(self.link_isle, sohbet, linkler)
        elif komut == "/qr":
            self.api.gonder(sohbet, "📷 QR kodun net bir fotoğrafını ya da ekran görüntüsünü gönder. "
                                    "İçindeki linki tıklamadan analiz ederim.")
        elif komut == "/tara":
            self.tara_isle(sohbet, arguman)
        else:
            self.api.gonder(sohbet, "Bilinmeyen komut. Komutlar için /yardim")

    def link_isle(self, sohbet: int, linkler: list) -> None:
        for u in linkler:
            s = link_mod.analiz(u, takip=False, ag=self.ag)
            self.api.gonder(sohbet, link_mesaji(s))

    def qr_isle(self, sohbet: int, dosya_kimligi: str | None) -> None:
        from .. import qrcoz
        from . import qr as qr_mod
        veri = self.api.dosya_indir(dosya_kimligi) if dosya_kimligi else None
        if not veri:
            self.api.gonder(sohbet, "⚠️ Fotoğraf indirilemedi (en fazla 8 MB).")
            return
        try:
            metinler = qrcoz.bayt_coz(veri)
        except qrcoz.GoruntuHatasi as h:
            self.api.gonder(sohbet, f"⚠️ Görüntü okunamadı: {h}")
            return
        if not metinler:
            self.api.gonder(sohbet, "🔍 Fotoğrafta QR kod bulamadım. Daha yakından, düz ve net çekip "
                                    "tekrar gönder (parlama olmasın). Ekran görüntüsü en iyisidir.")
            return
        for m in metinler[:3]:
            self.api.gonder(sohbet, qr_mesaji(qr_mod.analiz(m, ag=self.ag)))

    def tara_isle(self, sohbet: int, arguman: str) -> None:
        if sohbet not in self.izinli:
            self.api.gonder(sohbet, "⛔ Bu sohbetin tarama yetkisi yok.\n"
                                    f"Bot sahibi ALPERX_TG_IZINLI listesine {sohbet} kimliğini "
                                    "eklerse /tara kullanılabilir.\n\n"
                                    "Web taraması yalnızca sahibi olduğun ya da yazılı izin aldığın "
                                    "sistemlerde yapılır (TCK m.243-244).")
            return
        from ..cli import hedef_temizle
        hedef = hedef_temizle(arguman)
        if not hedef:
            self.api.gonder(sohbet, "Kullanım: /tara ornek.com  (sadece alan adı)")
            return
        if self.tara_fn is None:
            self.api.gonder(sohbet, "⚠️ Tarama bu bot örneğinde kapalı.")
            return
        if not self.tarama_hiz.izin(sohbet):
            self.api.gonder(sohbet, "⏳ Sohbet başına 10 dakikada bir tarama yapılabilir.")
            return
        if not self.tarama_kilidi.acquire(blocking=False):
            self.api.gonder(sohbet, "⏳ Şu an başka bir tarama sürüyor, biraz sonra tekrar dene.")
            return
        self.api.gonder(sohbet, f"👻 {hedef} için hayalet (pasif) tarama başladı. Hedefe doğrudan "
                                "paket gönderilmez; DNS, sertifika şeffaflık kayıtları ve ele geçirme "
                                "radarı kullanılır. ~30 sn sürer…")
        self._isle_arka(self._tara_calistir, sohbet, hedef)

    def _tara_calistir(self, sohbet: int, hedef: str) -> None:
        try:
            from ..moduller import PASIF
            sonuc, karne = self.tara_fn(hedef, list(PASIF), cikti=True, sessiz=True)
            self.api.gonder(sohbet, tarama_mesaji(hedef, sonuc, karne))
        finally:
            self.tarama_kilidi.release()

    # -------------------------------------------------- döngü
    def bir_tur(self, zaman_asimi: int = 30) -> int:
        v = self.api.cagir("getUpdates", zaman_asimi=zaman_asimi + 15, offset=self.offset,
                           timeout=zaman_asimi, allowed_updates=["message", "edited_message"])
        if v is None or not v.get("ok"):
            raise ConnectionError((v or {}).get("description", "Telegram'a ulaşılamadı"))
        for g in v.get("result", []):
            self.guncelleme_isle(g)
        return len(v.get("result", []))

    def calistir(self) -> int:
        bekleme = 2
        while True:
            try:
                self.bir_tur()
                bekleme = 2
            except KeyboardInterrupt:
                print("\nBot durduruldu.")
                if self.havuz:
                    self.havuz.shutdown(wait=False)
                return 0
            except ConnectionError as h:
                self.gunluk(f"  {R.SARI}! bağlantı sorunu: {h} · {bekleme} sn sonra yeniden{R.SIFIRLA}")
                try:
                    time.sleep(bekleme)
                except KeyboardInterrupt:
                    print("\nBot durduruldu.")
                    return 0
                bekleme = min(60, bekleme * 2)


def baslat(tara_fn, izinli_metin: str | None = None, kontrol: bool = False) -> int:
    token = os.environ.get("ALPERX_TG_TOKEN", "").strip()
    if not token:
        print(f"{R.KIRMIZI}ALPERX_TG_TOKEN ayarlı değil.{R.SIFIRLA}")
        print("  1) Telegram'da @BotFather → /newbot ile bot oluştur, token'ı al")
        print("  2) export ALPERX_TG_TOKEN=\"123456:ABC...\"")
        print("  3) (isteğe bağlı) export ALPERX_TG_IZINLI=\"<senin sohbet kimliğin>\"  → /tara yetkisi")
        print("  4) alperx bot")
        return 1
    try:
        api = TelegramAPI(token)
    except ValueError as h:
        print(f"{R.KIRMIZI}{h}{R.SIFIRLA}")
        return 1
    ben = api.cagir("getMe")
    if not ben or not ben.get("ok"):
        print(f"{R.KIRMIZI}Telegram'a bağlanılamadı ya da token reddedildi.{R.SIFIRLA}")
        return 1
    ad = ben["result"].get("username", "?")
    izinli = izinli_listesi(izinli_metin if izinli_metin is not None else os.environ.get("ALPERX_TG_IZINLI"))
    print(f"\n  🤖 {R.YESIL}@{ad}{R.SIFIRLA} hazır · AlperX v{__version__}")
    print(f"  /tara yetkili sohbetler: {', '.join(map(str, sorted(izinli))) or 'yok (sadece link/QR/şifre üretimi)'}")
    if kontrol:
        return 0
    api.cagir("setMyCommands", commands=[
        {"command": "yardim", "description": "Komutlar ve kullanım"},
        {"command": "link", "description": "Şüpheli link analizi"},
        {"command": "uret", "description": "Güçlü şifre üret"},
        {"command": "qr", "description": "QR fotoğrafı nasıl gönderilir"},
        {"command": "tara", "description": "Pasif güvenlik taraması (yetkili)"},
        {"command": "kimlik", "description": "Sohbet kimliğini göster"},
    ])
    print("  Durdurmak için Ctrl+C · Termux'ta: termux-wake-lock\n")
    return Bot(api, izinli, tara_fn).calistir()
