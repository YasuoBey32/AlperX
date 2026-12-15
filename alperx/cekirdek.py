"""AlperX ortak yardımcılar: renkler, HTTP istemcisi, bulgu modeli.

Sadece Python standart kütüphanesi kullanılır; bu sayede Termux'ta
derleme gerektiren hiçbir bağımlılık yoktur.
"""
from __future__ import annotations

import json
import os
import socket
import ssl
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field, asdict

from . import __version__

KULLANICI_AJANI = f"AlperX/{__version__} (+https://github.com/YasuoBey32/AlperX; yetkili guvenlik denetimi)"
ZAMAN_ASIMI = 10



def veri_dizini() -> str:
    """Önbellek ve geçmiş dosyalarının yeri: ALPERX_DIZIN ya da ~/.alperx"""
    yol = os.environ.get("ALPERX_DIZIN") or os.path.join(os.path.expanduser("~"), ".alperx")
    os.makedirs(yol, exist_ok=True)
    return yol


# ---------------------------------------------------------------- renkler
_RENK_DESTEGI = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def _r(kod: str) -> str:
    return kod if _RENK_DESTEGI else ""


class R:
    SIFIRLA = _r("\033[0m")
    KALIN = _r("\033[1m")
    KIRMIZI = _r("\033[91m")
    YESIL = _r("\033[92m")
    SARI = _r("\033[93m")
    MAVI = _r("\033[94m")
    MOR = _r("\033[95m")
    CAMGOBEGI = _r("\033[96m")
    GRI = _r("\033[90m")


SEVIYE_RENK = {
    "KRİTİK": R.MOR,
    "YÜKSEK": R.KIRMIZI,
    "ORTA": R.SARI,
    "DÜŞÜK": R.MAVI,
    "BİLGİ": R.GRI,
}

# Her seviyenin karneden düşürdüğü puan
SEVIYE_PUAN = {"KRİTİK": 25, "YÜKSEK": 12, "ORTA": 6, "DÜŞÜK": 2, "BİLGİ": 0}


# ---------------------------------------------------------------- model
@dataclass
class Bulgu:
    modul: str
    seviye: str          # KRİTİK / YÜKSEK / ORTA / DÜŞÜK / BİLGİ
    baslik: str
    aciklama: str = ""
    oneri: str = ""
    kanit: str = ""

    def anahtar(self) -> str:
        """Zaman makinesi karşılaştırması için kararlı kimlik."""
        return f"{self.modul}|{self.baslik}"

    def sozluk(self) -> dict:
        return asdict(self)


@dataclass
class TaramaSonucu:
    hedef: str
    baslangic: str
    bulgular: list = field(default_factory=list)
    veriler: dict = field(default_factory=dict)

    def ekle(self, bulgu: Bulgu) -> None:
        self.bulgular.append(bulgu)


# ---------------------------------------------------------------- http
@dataclass
class Yanit:
    durum: int
    basliklar: dict
    govde: bytes
    url: str

    def metin(self, sinir: int = 200_000) -> str:
        return self.govde[:sinir].decode("utf-8", errors="replace")


class _YonlendirmeYok(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):  # noqa: D401
        return None


def istek(url: str, yontem: str = "GET", yonlendir: bool = True,
          basliklar: dict | None = None, sinir: int = 512_000, veri: bytes | None = None,
          zaman_asimi: float | None = None) -> Yanit | None:
    """Basit, güvenli HTTP isteği. Hata durumunda None döner."""
    h = {"User-Agent": KULLANICI_AJANI, "Accept": "*/*"}
    if basliklar:
        h.update(basliklar)
    req = urllib.request.Request(url, data=veri, method=yontem, headers=h)
    baglam = ssl.create_default_context()
    isleyiciler = [urllib.request.HTTPSHandler(context=baglam)]
    if not yonlendir:
        isleyiciler.append(_YonlendirmeYok())
    acici = urllib.request.build_opener(*isleyiciler)
    try:
        with acici.open(req, timeout=zaman_asimi or ZAMAN_ASIMI) as y:
            return Yanit(y.status, {k.lower(): v for k, v in y.headers.items()},
                         y.read(sinir), y.geturl())
    except urllib.error.HTTPError as e:
        try:
            govde = e.read(sinir)
        except Exception:
            govde = b""
        return Yanit(e.code, {k.lower(): v for k, v in (e.headers or {}).items()},
                     govde, url)
    except (urllib.error.URLError, socket.timeout, ConnectionError, ssl.SSLError, OSError):
        return None


def json_al(url: str, basliklar: dict | None = None, govde: dict | None = None,
            zaman_asimi: float | None = None):
    """JSON GET (ya da govde verilirse JSON POST). Hata durumunda None döner."""
    if govde is not None:
        h = {"Content-Type": "application/json"}
        h.update(basliklar or {})
        y = istek(url, "POST", basliklar=h, sinir=8_000_000,
                  veri=json.dumps(govde).encode("utf-8"), zaman_asimi=zaman_asimi)
    else:
        y = istek(url, basliklar=basliklar, sinir=8_000_000, zaman_asimi=zaman_asimi)
    if not y or y.durum != 200:
        return None
    try:
        return json.loads(y.govde.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None


# ---------------------------------------------------------------- dns
DOH = "https://cloudflare-dns.com/dns-query"
TUR_NO = {"A": 1, "NS": 2, "CNAME": 5, "MX": 15, "TXT": 16, "AAAA": 28, "CAA": 257}


def doh(ad: str, tur: str) -> tuple[list[str], bool, int]:
    """DNS-over-HTTPS sorgusu. (kayıtlar, dnssec_dogrulandi, rcode) döner.

    rcode: 0 = NOERROR, 3 = NXDOMAIN, -1 = sorgu başarısız.
    """
    import urllib.parse
    url = f"{DOH}?name={urllib.parse.quote(ad)}&type={tur}&do=1"
    v = json_al(url, basliklar={"Accept": "application/dns-json"})
    if not v:
        return [], False, -1
    kayitlar = [(c.get("data", "").strip('"') if tur == "TXT" else c.get("data", ""))
                for c in v.get("Answer", []) or [] if c.get("type") == TUR_NO.get(tur)]
    return kayitlar, bool(v.get("AD")), int(v.get("Status", -1))


# ---------------------------------------------------------------- yazdırma
def baslik_yaz(metin: str) -> None:
    print(f"\n{R.KALIN}{R.CAMGOBEGI}━━ {metin} {'━' * max(3, 50 - len(metin))}{R.SIFIRLA}")


def bilgi(metin: str) -> None:
    print(f"  {R.GRI}·{R.SIFIRLA} {metin}")


def bulgu_yaz(b: Bulgu) -> None:
    renk = SEVIYE_RENK.get(b.seviye, "")
    print(f"  {renk}[{b.seviye:^7}]{R.SIFIRLA} {b.baslik}")
    if b.oneri:
        print(f"            {R.GRI}↳ {b.oneri}{R.SIFIRLA}")


AFIS = rf"""{R.YESIL}{R.KALIN}
     █████╗ ██╗     ██████╗ ███████╗██████╗ {R.KIRMIZI}██╗  ██╗{R.YESIL}
    ██╔══██╗██║     ██╔══██╗██╔════╝██╔══██╗{R.KIRMIZI}╚██╗██╔╝{R.YESIL}
    ███████║██║     ██████╔╝█████╗  ██████╔╝{R.KIRMIZI} ╚███╔╝ {R.YESIL}
    ██╔══██║██║     ██╔═══╝ ██╔══╝  ██╔══██╗{R.KIRMIZI} ██╔██╗ {R.YESIL}
    ██║  ██║███████╗██║     ███████╗██║  ██║{R.KIRMIZI}██╔╝ ██╗{R.YESIL}
    ╚═╝  ╚═╝╚══════╝╚═╝     ╚══════╝╚═╝  ╚═╝{R.KIRMIZI}╚═╝  ╚═╝{R.SIFIRLA}
    {R.GRI}[ Türkçe Saldırı Yüzeyi Keşif & Güvenlik Karnesi ]
    [ Saldırı yüzeyini saldırgandan önce gör.        ]
    [ Geliştirici: Eren Yılmaz  ·  v{{surum}}               ]{R.SIFIRLA}
"""
