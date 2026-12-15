"""CVE eşleştirme: sürümü tespit edilen bileşenlerin bilinen açıklarını OSV.dev'den getirir.

OSV.dev (Google'ın açık kaynak güvenlik açığı veritabanı) ücretsizdir ve anahtar
gerektirmez: https://api.osv.dev/v1/query

Kaynak seçimi:
  * JS kütüphaneleri (jQuery, Bootstrap, AngularJS, Lodash...) -> npm ekosistemi
    (GitHub Security Advisory verisi; sürüm aralıkları kesin).
  * Sunucu yazılımları (nginx, Apache, PHP, WordPress, OpenSSL) -> Debian güvenlik
    izleyicisi verisi. Sürüm başlıktan (Server: nginx/1.18.0) okunduğu için
    dağıtımın yamayı geri taşımış olma ihtimali vardır; bulgu bunu belirtir.

Sonuçlar ~/.alperx/osv_onbellek.json içinde 24 saat önbelleklenir. Ağ yoksa
sessizce boş liste döner.
"""
from __future__ import annotations

import json
import os
import re
import time

from .cekirdek import Bulgu, json_al, veri_dizini

OSV_URL = "https://api.osv.dev/v1/query"
ONBELLEK_SN = 24 * 3600
MODUL = "CVE"

# Bileşen adı -> (ekosistem, paket adı şablonu, tür)
BILESENLER = {
    "jQuery": ("npm", "jquery", "js"),
    "jQuery UI": ("npm", "jquery-ui", "js"),
    "Bootstrap": ("npm", "bootstrap", "js"),
    "AngularJS": ("npm", "angular", "js"),
    "Lodash": ("npm", "lodash", "js"),
    "Moment.js": ("npm", "moment", "js"),
    "Vue.js": ("npm", "vue", "js"),
    "Underscore.js": ("npm", "underscore", "js"),
    "Handlebars": ("npm", "handlebars", "js"),
    "DOMPurify": ("npm", "dompurify", "js"),
    "nginx": ("Debian", "nginx", "sunucu"),
    "Apache": ("Debian", "apache2", "sunucu"),
    "PHP": ("Debian", "php{maj}.{min}", "sunucu"),
    "WordPress": ("Debian", "wordpress", "sunucu"),
    "OpenSSL": ("Debian", "openssl", "sunucu"),
}

# Debian kayıtlarında ürünle ilgisiz (ör. üçüncü parti modül) açıkları elemek için anahtar kelimeler
URUN_KELIME = {"nginx": ("nginx",), "Apache": ("apache", "httpd", "mod_"), "PHP": ("php",),
               "WordPress": ("wordpress",), "OpenSSL": ("openssl", "tls", "ssl")}

GHSA_SEVIYE = {"CRITICAL": 4, "HIGH": 3, "MODERATE": 2, "MEDIUM": 2, "LOW": 1}
SEVIYE_ADI = {4: "kritik", 3: "yüksek", 2: "orta", 1: "düşük", 0: "bilinmiyor"}


def surum_demeti(s: str) -> tuple:
    """'1.18.0-6ubuntu14' -> (1, 18, 0). Debian epoch'u (1:) ve son ekleri atar."""
    s = s.split(":", 1)[-1]
    s = re.split(r"[-+~]", s)[0]
    return tuple(int(x) for x in re.findall(r"\d+", s)[:4])


def paket_adi(bilesen: str, surum: str) -> str | None:
    if bilesen not in BILESENLER:
        return None
    sablon = BILESENLER[bilesen][1]
    if "{maj}" in sablon:
        d = surum_demeti(surum)
        if len(d) < 2:
            return None
        return sablon.format(maj=d[0], min=d[1])
    return sablon


# ------------------------------------------------------------------ önbellek
def _onbellek_yolu() -> str:
    return os.path.join(veri_dizini(), "osv_onbellek.json")


def _onbellek() -> dict:
    try:
        with open(_onbellek_yolu(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def _kaydet(v: dict) -> None:
    if len(v) > 300:
        for k in sorted(v, key=lambda k: v[k][0])[:len(v) - 300]:
            v.pop(k, None)
    try:
        with open(_onbellek_yolu(), "w", encoding="utf-8") as f:
            json.dump(v, f)
    except OSError:
        pass


def sorgula(ekosistem: str, paket: str, surum: str, ag: bool = True) -> list | None:
    """OSV.dev ham açık listesi. None: sorgulanamadı (ağ yok)."""
    anahtar = f"{ekosistem}|{paket}|{surum}"
    onb = _onbellek()
    if anahtar in onb and time.time() - onb[anahtar][0] < ONBELLEK_SN:
        return onb[anahtar][1]
    if not ag:
        return None
    aciklar: list = []
    govde = {"package": {"name": paket, "ecosystem": ekosistem}, "version": surum}
    for _ in range(5):  # sayfalama
        v = json_al(OSV_URL, govde=govde, zaman_asimi=25)
        if v is None:
            return None
        aciklar.extend(v.get("vulns", []) or [])
        jeton = v.get("next_page_token")
        if not jeton:
            break
        govde["page_token"] = jeton
    sade = [_sadelestir(a, paket) for a in aciklar]
    onb[anahtar] = [time.time(), sade]
    _kaydet(onb)
    return sade


def _sadelestir(a: dict, paket: str) -> dict:
    """Önbellek için gereken alanları çıkarır."""
    duzeltmeler = []
    for etk in a.get("affected", []) or []:
        p = (etk.get("package") or {}).get("name", "")
        if p and p.lower() != paket.lower():
            continue
        for aralik in etk.get("ranges", []) or []:
            for olay in aralik.get("events", []) or []:
                if "fixed" in olay:
                    duzeltmeler.append(olay["fixed"])
    seviye = ""
    ds = a.get("database_specific") or {}
    if isinstance(ds.get("severity"), str):
        seviye = ds["severity"].upper()
    return {"id": a.get("id", ""), "aliases": a.get("aliases", []) or [],
            "related": (a.get("related", []) or []) + (a.get("upstream", []) or []), "summary": a.get("summary", "") or "",
            "details": (a.get("details", "") or "")[:600], "fixed": duzeltmeler, "severity": seviye}


# ------------------------------------------------------------------ yorumlama
def cve_kimlikleri(a: dict) -> list:
    kimlikler = []
    for k in [a.get("id", "")] + a.get("aliases", []) + a.get("related", []):
        m = re.search(r"CVE-\d{4}-\d{4,}", k or "")
        if m and m.group(0) not in kimlikler:
            kimlikler.append(m.group(0))
    return kimlikler


def ozet(a: dict) -> str:
    if re.match(r"^D[SL]A-\d+", a.get("id", "")) and not a.get("details"):
        n = len(cve_kimlikleri(a))
        return f"Debian güvenlik bülteni {a['id']}" + (f" ({n} CVE)" if n else "")
    if a.get("summary") and not re.match(r"^[\w.+-]+ - security update$", a["summary"]):
        return a["summary"].strip()
    d = (a.get("details") or "").strip().replace("\n", " ")
    d = re.sub(r"^Issue summary:\s*", "", d)
    if d:
        cumle = re.split(r"(?<=[.!?])\s", d)[0]
        return cumle[:180] + ("…" if len(cumle) > 180 else "")
    return a.get("summary", "").strip() or "Ayrıntı yok"


def degerlendir(bilesen: str, surum: str, aciklar: list) -> list:
    """Ham açıkları tespit edilen sürüme göre süzer ve sıralar.

    Dönen her kayıt: {"id", "cve", "ozet", "duzeltme", "seviye"}.
    """
    tur = BILESENLER[bilesen][2] if bilesen in BILESENLER else "js"
    mevcut = surum_demeti(surum)
    sonuc = []
    for a in aciklar:
        duzeltmeler = [f for f in a.get("fixed", []) if surum_demeti(f)]
        if tur == "sunucu":
            # Debian: yalnızca yukarı akış sürümü daha yeni olan bir düzeltmesi bulunan açıklar
            buyukler = [f for f in duzeltmeler if surum_demeti(f) > mevcut]
            if not buyukler:
                continue
            metin = (a.get("details", "") + " " + a.get("summary", "")).lower()
            kelimeler = URUN_KELIME.get(bilesen, ())
            if a.get("details") and kelimeler and not any(k in metin for k in kelimeler):
                continue
            duzeltme = min(buyukler, key=surum_demeti)
        else:
            buyukler = [f for f in duzeltmeler if surum_demeti(f) > mevcut]
            duzeltme = min(buyukler, key=surum_demeti) if buyukler else (duzeltmeler[0] if duzeltmeler else "")
        sonuc.append({"id": a["id"], "cve": cve_kimlikleri(a), "ozet": ozet(a),
                      "duzeltme": duzeltme, "seviye": GHSA_SEVIYE.get(a.get("severity", ""), 0)})
    if tur == "sunucu" and any(x["id"].startswith("DEBIAN-CVE") for x in sonuc):
        # CVE başına kayıtlar varken bülten (DSA/DLA) kopyalarını ele
        kapsanan = {c for x in sonuc if x["id"].startswith("DEBIAN-CVE") for c in x["cve"]}
        sonuc = [x for x in sonuc if x["id"].startswith("DEBIAN-CVE") or
                 any(c not in kapsanan for c in x["cve"])]

    def sira(x):
        kimlik = (x["cve"] or [x["id"]])[0]
        sayilar = [int(p) for p in re.findall(r"\d+", kimlik)] or [0]
        return (-x["seviye"], [-p for p in sayilar])

    sonuc.sort(key=sira)
    return sonuc


def bulgu_uret(bilesen: str, surum: str, aciklar: list, en_fazla: int = 8) -> Bulgu | None:
    if not aciklar:
        return None
    tur = BILESENLER.get(bilesen, ("", "", "js"))[2]
    en_yuksek = max(a["seviye"] for a in aciklar)
    if tur == "sunucu":
        seviye = "ORTA"
    else:
        seviye = {4: "YÜKSEK", 3: "YÜKSEK", 2: "ORTA", 1: "DÜŞÜK"}.get(en_yuksek, "ORTA")
    cve_say = sum(max(1, len(a["cve"])) for a in aciklar)
    ilk_cveler = []
    for a in aciklar:
        for c in a["cve"] or [a["id"]]:
            if c not in ilk_cveler:
                ilk_cveler.append(c)
    satirlar = []
    for a in aciklar[:en_fazla]:
        kimlik = ", ".join(a["cve"][:3]) or a["id"]
        duz = f" (düzeltildi: {a['duzeltme']})" if a["duzeltme"] else " (bu sürüm hattında düzeltme yok)"
        sev = f" [{SEVIYE_ADI[a['seviye']]}]" if a["seviye"] else ""
        satirlar.append(f"• {kimlik}{sev}: {a['ozet']}{duz}")
    if len(aciklar) > en_fazla:
        satirlar.append(f"• … ve {len(aciklar) - en_fazla} kayıt daha")
    hedef_surum = max((a["duzeltme"] for a in aciklar if a["duzeltme"]), key=surum_demeti, default="")
    if tur == "sunucu":
        aciklama = ("Sunucunun kendini tanıttığı sürüm için Debian güvenlik veritabanında yamalanmış "
                    "açıklar var. Dağıtımın (Ubuntu/Debian) yamaları eski sürüm numarasına geri taşımış "
                    "olabilir; paket güncel değilse bu açıklar gerçektir.\n" + "\n".join(satirlar))
        oneri = (f"{bilesen} paketini dağıtımın güvenlik güncellemeleriyle güncelle "
                 f"(apt upgrade) ve Server başlığında sürüm göstermeyi kapat.")
    else:
        aciklama = (f"Sayfada kullanılan {bilesen} {surum} sürümünde OSV.dev'de kayıtlı "
                    f"bilinen güvenlik açıkları var.\n" + "\n".join(satirlar))
        oneri = (f"{bilesen} kütüphanesini en az {hedef_surum} sürümüne (tercihen en güncel "
                 f"kararlı sürüme) yükselt." if hedef_surum else
                 f"{bilesen} kütüphanesini en güncel kararlı sürüme yükselt.")
        if any(not a["duzeltme"] for a in aciklar):
            oneri += (" Bazı açıkların bu sürüm hattında düzeltmesi yok (destek bitmiş olabilir); "
                      "güncel bir ana sürüme geçişi planla.")
    gosterilen = ", ".join(ilk_cveler[:3]) + ("…" if len(ilk_cveler) > 3 else "")
    if tur == "sunucu":
        baslik = f"{bilesen} {surum}: Debian güvenlik veritabanında {len(aciklar)} olası açık ({gosterilen})"
    else:
        baslik = f"{bilesen} {surum}: {len(aciklar)} bilinen açık ({gosterilen})"
    eko, _, _ = BILESENLER.get(bilesen, ("npm", "", ""))
    return Bulgu(MODUL, seviye, baslik, aciklama, oneri,
                 f"OSV.dev · {eko}/{paket_adi(bilesen, surum)}@{surum} · {cve_say} CVE")


def tara(surumler: dict, ag: bool = True) -> tuple[list, dict]:
    """{bileşen: sürüm} -> (bulgular, ayrıntı). Ağ yoksa ([], {})."""
    bulgular, ayrinti = [], {}
    for bilesen, surum in surumler.items():
        paket = paket_adi(bilesen, surum)
        if not paket:
            continue
        eko = BILESENLER[bilesen][0]
        ham = sorgula(eko, paket, surum, ag=ag)
        if ham is None:
            continue
        aciklar = degerlendir(bilesen, surum, ham)
        ayrinti[bilesen] = {"surum": surum, "kaynak": f"{eko}/{paket}",
                            "aciklar": [{"id": a["id"], "cve": a["cve"], "duzeltme": a["duzeltme"]}
                                        for a in aciklar]}
        b = bulgu_uret(bilesen, surum, aciklar)
        if b:
            bulgular.append(b)
    return bulgular, ayrinti
