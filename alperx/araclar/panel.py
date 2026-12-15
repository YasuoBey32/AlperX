"""AlperX Web Paneli: tarayıcıdan tarama başlat, raporları ve not geçmişini gör,
link ve şifre kontrol et. Sadece standart kütüphane (http.server).

Varsayılan olarak sadece bu cihazdan erişilir (127.0.0.1). Termux'ta telefonun
tarayıcısından http://127.0.0.1:8484 adresini aç.
"""
from __future__ import annotations

import glob
import html
import json
import os
import secrets
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .. import __version__
from ..rapor import FILTRE_JS_OZET, HARF_CSS, rapor_dizini
from . import link as link_mod, sifre as sifre_mod

e = html.escape
ISLER: dict[str, dict] = {}
KILIT = threading.Lock()
TARA_FN = None  # cli.tara, döngüsel içe aktarmayı önlemek için çalışma anında verilir
JETON = secrets.token_urlsafe(16)  # CSRF koruması

CSS = """
:root{--bg:#05080a;--kart:#0b1215;--y:#22c55e;--yazi:#d1fae5;--s:#5f7d73}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--yazi);
font:15px/1.55 ui-monospace,Menlo,Consolas,monospace}
body:before{content:"";position:fixed;inset:0;pointer-events:none;
background:repeating-linear-gradient(0deg,rgba(34,197,94,.04) 0 1px,transparent 1px 3px)}
.kap{max-width:1000px;margin:auto;padding:22px 16px 60px}a{color:var(--y)}
h1{margin:0;font-size:22px}h1 b{color:#ef4444}.s{color:var(--s)}
.izgara{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:14px;margin-top:18px}
.kart{background:var(--kart);border:1px solid #12301f;border-radius:12px;padding:16px}
.kart h2{margin:0 0 10px;font-size:14px;color:var(--y);letter-spacing:1px}
input,select,button{font:inherit;background:#000;color:var(--yazi);border:1px solid #1f3a2b;
border-radius:8px;padding:9px;width:100%;margin:4px 0}button{background:var(--y);color:#000;font-weight:700;cursor:pointer}
table{width:100%;border-collapse:collapse}td{padding:7px 4px;border-bottom:1px solid #12301f;vertical-align:middle}
.harf{font-weight:800;font-size:20px}.rozet{padding:2px 8px;border-radius:6px;color:#000;font-weight:700}
pre{background:#000;padding:10px;border-radius:8px;white-space:pre-wrap;color:#a7f3d0}
label{display:flex;gap:8px;align-items:center;font-size:13px}label input{width:auto}
"""


def sablon(baslik: str, govde: str, yenile: bool = False) -> bytes:
    meta = '<meta http-equiv="refresh" content="4">' if yenile else ""
    return f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">{meta}
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(baslik)} · AlperX</title>
<style>{CSS}</style></head><body><div class="kap">
<a href="/" style="text-decoration:none"><h1>ALPER<b>X</b> <span class="s">// panel v{__version__}</span></h1></a>
{govde}<p class="s" style="margin-top:40px;font-size:12px">AlperX · Eren Yılmaz · MIT ·
Yalnızca yetkili olduğun sistemleri tara.</p></div></body></html>""".encode("utf-8")


def raporlar() -> dict[str, list[dict]]:
    gruplar: dict[str, list[dict]] = {}
    for yol in sorted(glob.glob(os.path.join(rapor_dizini(), "*.json"))):
        try:
            with open(yol, encoding="utf-8") as f:
                v = json.load(f)
        except Exception:
            continue
        if "karne" not in v or "hedef" not in v:
            continue
        gruplar.setdefault(v["hedef"], []).append(
            {"ad": os.path.basename(yol)[:-5], "zaman": v["baslangic"][:16].replace("T", " "),
             "harf": v["karne"]["harf"], "puan": v["karne"]["puan"]})
    return gruplar


def egri(puanlar: list[int]) -> str:
    if len(puanlar) < 2:
        return ""
    g, y = 110, 28
    adim = g / (len(puanlar) - 1)
    nokta = " ".join(f"{i * adim:.1f},{y - p / 100 * y:.1f}" for i, p in enumerate(puanlar))
    return (f'<svg width="{g}" height="{y}" style="vertical-align:middle"><polyline points="{nokta}" '
            f'fill="none" stroke="#22c55e" stroke-width="2"/></svg>')


def ana_sayfa() -> bytes:
    satir = []
    for hedef, liste in sorted(raporlar().items()):
        son = liste[-1]
        renk = HARF_CSS.get(son["harf"], "#22c55e")
        satir.append(f"""<tr><td><b>{e(hedef)}</b><br><span class="s">{e(son['zaman'])} · {len(liste)} tarama</span></td>
<td>{egri([x['puan'] for x in liste])}</td>
<td class="harf" style="color:{renk}">{son['harf']}</td>
<td><a href="/rapor/{urllib.parse.quote(son['ad'])}.html">Karne ›</a></td></tr>""")
    calisan = "".join(f"<li>{e(i['hedef'])}: {e(i['durum'])}</li>" for i in ISLER.values())
    gecmis = link_mod.gecmis_oku()[:15]
    gecmis_satir = "".join(
        f"""<tr><td class="s" style="white-space:nowrap">{e(k['zaman'][5:16].replace('T', ' '))}</td>
<td style="word-break:break-all">{e(k['url'][:90])}{' <span class="rozet" style="background:#c026d3">LİSTE</span>' if k.get('liste') else ''}</td>
<td><span class="rozet" style="background:{'#ef4444' if k['risk'] >= 60 else '#f59e0b' if k['risk'] >= 30 else '#22c55e'}">{k['risk']}</span></td></tr>"""
        for k in gecmis)
    gecmis_html = (f"""<div class="kart" style="margin-top:14px"><h2>&gt; LİNK DEDEKTİFİ GEÇMİŞİ</h2>
<table>{gecmis_satir}</table>
<form method="post" action="/gecmis-temizle" style="margin-top:8px"><input type="hidden" name="j" value="{JETON}">
<button style="background:#1f2937;color:#d1fae5;width:auto">Geçmişi temizle</button></form></div>""" if gecmis else "")
    govde = f"""
<div class="izgara">
 <div class="kart"><h2>&gt; YENİ TARAMA</h2>
  <form method="post" action="/tara"><input type="hidden" name="j" value="{JETON}">
   <input name="hedef" placeholder="ornek.com" required>
   <select name="mod"><option value="tam">Tam tarama (9 modül)</option>
    <option value="hayalet">Hayalet mod (sadece pasif)</option></select>
   <label><input type="checkbox" name="onay" required> Bu hedefi taramaya yetkim var</label>
   <button>Taramayı başlat</button></form>
  {f'<ul class="s">{calisan}</ul>' if calisan else ''}</div>
 <div class="kart"><h2>&gt; LİNK DEDEKTİFİ</h2>
  <form method="post" action="/link"><input type="hidden" name="j" value="{JETON}">
   <input name="url" placeholder="SMS'le gelen şüpheli link" required>
   <label><input type="checkbox" name="takip"> Yönlendirmeleri takip et</label>
   <button>Analiz et</button></form></div>
 <div class="kart"><h2>&gt; ŞİFRE KALKANI</h2>
  <form method="post" action="/sifre"><input type="hidden" name="j" value="{JETON}">
   <input name="sifre" type="password" placeholder="Şifre (cihazdan çıkmaz)" required>
   <button>Kontrol et</button></form>
  <p class="s" style="font-size:12px">Güçlü öneri: {e(sifre_mod.uret(4))}</p></div>
</div>
<div class="kart" style="margin-top:14px"><h2>&gt; HEDEFLER VE NOT GEÇMİŞİ</h2>
<table>{''.join(satir) or '<tr><td class="s">Henüz rapor yok. İlk taramanı başlat.</td></tr>'}</table></div>
{gecmis_html}"""
    return sablon("Panel", govde, yenile=bool(ISLER))


def _arka_plan(kimlik: str, hedef: str, secili: list[str]) -> None:
    try:
        TARA_FN(hedef, secili, cikti=True, sessiz=True)
        ISLER[kimlik]["durum"] = "bitti ✔"
    except Exception as h:
        ISLER[kimlik]["durum"] = f"hata: {h}"
    threading.Timer(20, lambda: ISLER.pop(kimlik, None)).start()


class Isleyici(BaseHTTPRequestHandler):
    server_version = "AlperX"

    def log_message(self, *a):  # sessiz
        pass

    def _gonder(self, govde: bytes, tur: str = "text/html; charset=utf-8", kod: int = 200,
                betik: bool = False) -> None:
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        # Raporlardaki filtre betiğine yalnızca özetiyle (hash) izin verilir
        betik_izni = f"; script-src '{FILTRE_JS_OZET}'" if betik else ""
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'unsafe-inline'; img-src 'self' data:" + betik_izni)
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(govde)

    def do_GET(self) -> None:
        yol = urllib.parse.urlparse(self.path).path
        if yol == "/":
            return self._gonder(ana_sayfa())
        if yol.startswith("/rapor/"):
            ad = os.path.basename(urllib.parse.unquote(yol[7:]))
            tam = os.path.join(rapor_dizini(), ad)
            if ad.endswith((".html", ".json", ".md", ".sarif")) and os.path.isfile(tam):
                with open(tam, "rb") as f:
                    tur = "text/html; charset=utf-8" if ad.endswith(".html") else "text/plain; charset=utf-8"
                    return self._gonder(f.read(), tur, betik=ad.endswith(".html"))
        self._gonder(sablon("Bulunamadı", "<p>Sayfa bulunamadı.</p>"), kod=404)

    def do_POST(self) -> None:
        uz = min(int(self.headers.get("Content-Length", 0)), 10_000)
        v = {k: x[0] for k, x in urllib.parse.parse_qs(self.rfile.read(uz).decode()).items()}
        if v.get("j") != JETON:
            return self._gonder(sablon("Hata", "<p>Geçersiz istek (CSRF).</p>"), kod=403)
        yol = self.path
        if yol == "/tara":
            from ..cli import hedef_temizle
            from ..moduller import MODULLER, PASIF
            hedef = hedef_temizle(v.get("hedef", ""))
            if not hedef or v.get("onay") != "on":
                return self._gonder(sablon("Hata", "<p>Geçersiz hedef veya onay verilmedi.</p>"), kod=400)
            secili = PASIF if v.get("mod") == "hayalet" else list(MODULLER)
            kimlik = secrets.token_hex(4)
            with KILIT:
                ISLER[kimlik] = {"hedef": hedef, "durum": "taranıyor…"}
            threading.Thread(target=_arka_plan, args=(kimlik, hedef, secili), daemon=True).start()
            self.send_response(303)
            self.send_header("Location", "/")
            return self.end_headers()
        if yol == "/gecmis-temizle":
            link_mod.gecmis_temizle()
            self.send_response(303)
            self.send_header("Location", "/")
            return self.end_headers()
        if yol == "/link":
            if not v.get("url", "").strip():
                return self._gonder(sablon("Hata", "<p>Link boş.</p>"), kod=400)
            s = link_mod.analiz(v.get("url", ""), takip=v.get("takip") == "on")
            link_mod.gecmis_ekle(s, "panel")
            renk = "#ef4444" if s["risk"] >= 60 else "#f59e0b" if s["risk"] >= 30 else "#22c55e"
            isaret = "".join(f"<li>{'✘' if a >= 25 else '!' if a > 0 else '✔' if a < 0 else '·'} {e(m)}</li>"
                             for a, m in s["isaretler"])
            zincir = f"<pre>{e(chr(10).join(s['zincir']))}</pre>" if s["zincir"] else ""
            govde = f"""<div class="kart" style="margin-top:18px"><h2>&gt; LİNK DEDEKTİFİ</h2>
<p class="s">{e(s['url'])}</p><p class="harf" style="color:{renk}">{e(s['karar'])} · {s['risk']}/100</p>
<ul>{isaret}</ul>{zincir}<p><a href="/">‹ Panele dön</a></p></div>"""
            return self._gonder(sablon("Link", govde))
        if yol == "/sifre":
            sifre = v.get("sifre", "")
            g = sifre_mod.guc(sifre)
            adet = sifre_mod.sizinti_sayisi(sifre)
            sizinti = ("kontrol edilemedi" if adet is None else
                       "<b style='color:#ef4444'>EVET, " + f"{adet:,}".replace(",", ".") + " kez sızdırılmış!</b>"
                       if adet else "<b style='color:#22c55e'>Bilinen sızıntılarda yok ✔</b>")
            uyari = "".join(f"<li>{e(u)}</li>" for u in g["uyarilar"])
            govde = f"""<div class="kart" style="margin-top:18px"><h2>&gt; ŞİFRE KALKANI</h2>
<p class="harf">{e(g['seviye'])}</p><p>Kırılma süresi: ~{e(g['kirilma'])} · Sızıntı: {sizinti}</p>
<ul>{uyari}</ul><p class="s">Öneri: {e(sifre_mod.uret(4))}</p><p><a href="/">‹ Panele dön</a></p></div>"""
            return self._gonder(sablon("Şifre", govde))
        self._gonder(sablon("Bulunamadı", "<p>Bulunamadı.</p>"), kod=404)


def baslat(tara_fn, adres: str = "127.0.0.1", port: int = 8484) -> int:
    global TARA_FN
    TARA_FN = tara_fn
    sunucu = ThreadingHTTPServer((adres, port), Isleyici)
    print(f"\n  🛡️  AlperX paneli yayında: http://{adres}:{port}")
    if adres not in ("127.0.0.1", "localhost"):
        print("  ⚠  Panel ağa açık! Aynı ağdaki herkes erişebilir.")
    print("  Durdurmak için Ctrl+C\n")
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        print("\nPanel kapatıldı.")
    return 0
