"""Tehdit istihbaratı beslemeleri: USOM (T.C. Siber Güvenlik Başkanlığı) zararlı
bağlantı listesi ve OpenPhish topluluk beslemesi.

USOM'un düz metin listesi (usom.gov.tr/url-list.txt) 1 Haziran 2026'da kapatıldı;
liste artık siberguvenlik.gov.tr/api/address/index JSON API'sinden yayımlanıyor
(anahtar gerektirmez). AlperX iki yolu birlikte kullanır:

  1. Canlı sorgu: alan adı API'de aranır (?q=), sonuç 24 saat önbelleklenir.
     Böylece 480 binden fazla kaydın tamamı taranmış olur.
  2. Toplu liste: en yeni zararlı alan adları ve URL'ler ile OpenPhish beslemesi
     24 saatte bir ~/.alperx/ altına indirilir; ağ yokken bile eşleşme yapılır.

Ağ yoksa ve önbellek de yoksa sessizce boş sonuç döner.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.parse

from ..cekirdek import istek, veri_dizini

USOM_API = "https://siberguvenlik.gov.tr/api/address/index"
USOM_SAYFA = "https://siberguvenlik.gov.tr/zararli-baglantilar"
OPENPHISH = "https://raw.githubusercontent.com/openphish/public_feed/refs/heads/main/feed.txt"
ONBELLEK_SN = 24 * 3600
TOPLU_ADET = 5000
CANLI_SORGU_SINIR = 600  # önbellekte tutulacak en fazla canlı sorgu sonucu

USOM_TUR = {
    "PH": "Oltalama (phishing)",
    "BP": "Bankacılık oltalaması",
    "MD": "Zararlı yazılım barındıran/yayan alan adı",
    "MI": "Zararlı yazılım barındıran/yayan IP",
    "MU": "Zararlı yazılım barındıran/yayan URL",
    "MC": "Zararlı yazılım komuta-kontrol merkezi",
    "CA": "Siber saldırı kaynağı (port tarama, kaba kuvvet)",
}

# Paylaşımlı barındırma kökleri: bunların kendisi eşleşme sayılmaz, alt alan adı aranır
PAYLASIMLI = {"pages.dev", "vercel.app", "netlify.app", "github.io", "web.app", "firebaseapp.com",
              "workers.dev", "herokuapp.com", "glitch.me", "blogspot.com", "weebly.com",
              "wixsite.com", "000webhostapp.com", "ngrok.io", "ngrok-free.app", "r2.dev",
              "azurewebsites.net", "onrender.com", "repl.co", "replit.app", "my-homeip.de",
              "duckdns.org", "ddns.net", "translate.goog", "sites.google.com", "docs.google.com"}


# ------------------------------------------------------------------ yardımcılar
def _yol(ad: str) -> str:
    return os.path.join(veri_dizini(), ad)


def _taze(yol: str, sure: int = ONBELLEK_SN) -> bool:
    try:
        return time.time() - os.path.getmtime(yol) < sure
    except OSError:
        return False


def _normal(adres: str) -> str:
    """Karşılaştırma için: şema, www., sondaki / kaldırılır, küçük harf."""
    a = adres.strip().lower()
    a = re.sub(r"^[a-z][a-z0-9+.-]*://", "", a)
    a = a.split("#")[0]
    if a.startswith("www."):
        a = a[4:]
    return a.rstrip("/")


def _host(adres: str) -> str:
    return _normal(adres).split("/")[0].split("?")[0].split(":")[0].split("@")[-1]


def eslesir(kayit: str, tur: str, url: str, host: str) -> bool:
    """Bir liste kaydının verilen URL/host ile eşleşip eşleşmediği."""
    k = _normal(kayit)
    if not k:
        return False
    h = re.sub(r"^www\.", "", host.lower())
    if tur in ("domain", "ip", "ip6") or "/" not in k:
        k = k.split("/")[0]
        if k in PAYLASIMLI:
            return False
        return h == k or h.endswith("." + k)
    # URL kaydı: aynı host ve yol öneki
    u = _normal(url)
    return u == k or u.startswith(k + "/") or u.startswith(k + "?") or u.startswith(k)


# ------------------------------------------------------------------ toplu listeler
def _indir_usom(tur: str) -> list | None:
    y = istek(f"{USOM_API}?type={tur}&per-page={TOPLU_ADET}", sinir=20_000_000, zaman_asimi=40)
    if not y or y.durum != 200:
        return None
    try:
        v = json.loads(y.govde.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None
    return [{"url": m.get("url", ""), "type": m.get("type", tur), "desc": m.get("desc", ""),
             "date": (m.get("date") or "")[:10]} for m in v.get("models", []) if m.get("url")]


def _indir_openphish() -> list | None:
    y = istek(OPENPHISH, sinir=5_000_000, zaman_asimi=30)
    if not y or y.durum != 200:
        return None
    return [s.strip() for s in y.metin(5_000_000).splitlines() if s.strip().startswith("http")]


def toplu_listeler(ag: bool = True, zorla: bool = False) -> dict:
    """{"usom": [kayıt...], "openphish": [url...], "guncel": bool} — 24 saat önbellekli."""
    sonuc = {"usom": [], "openphish": [], "guncel": True}
    yol_u, yol_o = _yol("usom_liste.json"), _yol("openphish.txt")
    if ag and (zorla or not _taze(yol_u)):
        kayitlar = []
        for tur in ("domain", "url"):
            parca = _indir_usom(tur)
            if parca:
                kayitlar.extend(parca)
        if kayitlar:
            with open(yol_u, "w", encoding="utf-8") as f:
                json.dump(kayitlar, f, ensure_ascii=False)
    if ag and (zorla or not _taze(yol_o)):
        op = _indir_openphish()
        if op:
            with open(yol_o, "w", encoding="utf-8") as f:
                f.write("\n".join(op))
    try:
        with open(yol_u, encoding="utf-8") as f:
            sonuc["usom"] = json.load(f)
        sonuc["guncel"] = _taze(yol_u)
    except (OSError, json.JSONDecodeError):
        sonuc["guncel"] = False
    try:
        with open(yol_o, encoding="utf-8") as f:
            sonuc["openphish"] = [s for s in f.read().splitlines() if s]
    except OSError:
        pass
    return sonuc


# ------------------------------------------------------------------ canlı USOM sorgusu
def _canli_onbellek() -> dict:
    try:
        with open(_yol("usom_sorgu.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def _canli_kaydet(veri: dict) -> None:
    if len(veri) > CANLI_SORGU_SINIR:
        for k in sorted(veri, key=lambda k: veri[k][0])[:len(veri) - CANLI_SORGU_SINIR]:
            veri.pop(k, None)
    try:
        with open(_yol("usom_sorgu.json"), "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False)
    except OSError:
        pass


def usom_canli(terim: str, ag: bool = True) -> list | None:
    """USOM API'de serbest metin araması. None: sorgulanamadı."""
    terim = terim.strip().lower()
    if not terim:
        return []
    onb = _canli_onbellek()
    if terim in onb and time.time() - onb[terim][0] < ONBELLEK_SN:
        return onb[terim][1]
    if not ag:
        return onb[terim][1] if terim in onb else None
    y = istek(f"{USOM_API}?q={urllib.parse.quote(terim)}&per-page=200", sinir=4_000_000, zaman_asimi=15)
    if not y or y.durum != 200:
        return None
    try:
        v = json.loads(y.govde.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None
    kayitlar = [{"url": m.get("url", ""), "type": m.get("type", ""), "desc": m.get("desc", ""),
                 "date": (m.get("date") or "")[:10]} for m in v.get("models", []) if m.get("url")]
    onb[terim] = [time.time(), kayitlar]
    _canli_kaydet(onb)
    return kayitlar


# ------------------------------------------------------------------ ana kontrol
def kontrol(url: str, host: str, kayitli_alan: str = "", ag: bool = True,
            listeler: dict | None = None) -> dict:
    """URL'yi USOM ve OpenPhish ile karşılaştırır.

    {"eslesmeler": [{"kaynak","tur","kayit","tarih"}], "kontrol_edildi": [kaynak adları]}
    """
    eslesmeler: list = []
    kontrol_edildi: list = []
    gorulen: set = set()

    def ekle(kaynak: str, tur: str, kayit: str, tarih: str = "") -> None:
        anahtar = (kaynak, _normal(kayit))
        if anahtar not in gorulen:
            gorulen.add(anahtar)
            eslesmeler.append({"kaynak": kaynak, "tur": tur, "kayit": kayit, "tarih": tarih})

    if not host:
        return {"eslesmeler": [], "kontrol_edildi": []}
    # 1) canlı USOM sorgusu (tüm veritabanı)
    canli_basarili = False
    terimler = [re.sub(r"^www\.", "", host.lower())]
    if kayitli_alan and kayitli_alan not in terimler and kayitli_alan not in PAYLASIMLI:
        terimler.append(kayitli_alan)
    for terim in terimler:
        sonuc = usom_canli(terim, ag=ag)
        if sonuc is None:
            continue
        canli_basarili = True
        for k in sonuc:
            if eslesir(k["url"], k["type"], url, host):
                ekle("USOM", USOM_TUR.get(k["desc"], k["desc"] or "Zararlı"), k["url"], k["date"])
    # 2) toplu listeler (önbellek; ağ yoksa bayat önbellek de kullanılır)
    if listeler is None:
        listeler = toplu_listeler(ag=ag)
    if listeler.get("usom"):
        for k in listeler["usom"]:
            if eslesir(k["url"], k["type"], url, host):
                ekle("USOM", USOM_TUR.get(k["desc"], k["desc"] or "Zararlı"), k["url"], k.get("date", ""))
    if canli_basarili or listeler.get("usom"):
        kontrol_edildi.append("USOM")
    if listeler.get("openphish"):
        kontrol_edildi.append("OpenPhish")
        u = _normal(url)
        h = _host(url)
        for k in listeler["openphish"]:
            kn = _normal(k)
            kh = kn.split("/")[0]
            # OpenPhish kayıtları URL'dir: aynı host + aynı yol öneki ya da aynı oltalama alan adı
            if kh != h:
                continue
            if u.startswith(kn) or kn == kh:
                ekle("OpenPhish", "Oltalama (phishing)", k)
            elif kh not in PAYLASIMLI:
                ekle("OpenPhish", "Bu alan adında oltalama sayfası bildirilmiş", k)
    return {"eslesmeler": eslesmeler, "kontrol_edildi": kontrol_edildi}
