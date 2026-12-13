"""Rapor üretici: JSON (makine için) ve tek dosyalık HTML karne (insan için)."""
from __future__ import annotations

import html
import json
import os

from . import __version__

SEVIYE_SIRA = ["KRİTİK", "YÜKSEK", "ORTA", "DÜŞÜK", "BİLGİ"]
SEVIYE_CSS = {"KRİTİK": "#c026d3", "YÜKSEK": "#ef4444", "ORTA": "#f59e0b",
              "DÜŞÜK": "#3b82f6", "BİLGİ": "#64748b"}
HARF_CSS = {"AA": "#22c55e", "BA": "#4ade80", "BB": "#a3e635", "CB": "#facc15",
            "CC": "#fb923c", "DC": "#f97316", "DD": "#ef4444", "FF": "#dc2626"}


def json_kaydet(sonuc, karne: dict, yol: str) -> str:
    veri = {"arac": f"AlperX {__version__}", "hedef": sonuc.hedef, "baslangic": sonuc.baslangic,
            "karne": karne, "bulgular": [b.sozluk() for b in sonuc.bulgular],
            "veriler": sonuc.veriler}
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)
    return yol


def html_kaydet(sonuc, karne: dict, yol: str) -> str:
    e = html.escape
    sirali = sorted(sonuc.bulgular, key=lambda b: SEVIYE_SIRA.index(b.seviye))
    satirlar = []
    for b in sirali:
        renk = SEVIYE_CSS[b.seviye]
        satirlar.append(f"""
        <details class="bulgu" style="border-left-color:{renk}">
          <summary><span class="rozet" style="background:{renk}">{e(b.seviye)}</span>
            <span class="modul">{e(b.modul)}</span> {e(b.baslik)}</summary>
          {f'<p>{e(b.aciklama)}</p>' if b.aciklama else ''}
          {f'<p class="oneri">▸ <b>Çözüm:</b> {e(b.oneri)}</p>' if b.oneri else ''}
          {f'<pre>{e(b.kanit)}</pre>' if b.kanit else ''}
        </details>""")
    sayim = "".join(
        f'<div class="kutu"><b style="color:{SEVIYE_CSS[s]}">{karne["sayim"].get(s, 0)}</b><span>{s}</span></div>'
        for s in SEVIYE_SIRA)
    alt = sonuc.veriler.get("alt_alanlar", [])
    alt_html = "".join(f"<li>{e(a)}</li>" for a in alt) or "<li>Bulunamadı</li>"
    tls = sonuc.veriler.get("tls", {})
    tek = sonuc.veriler.get("teknoloji", {}).get("bulunan", {})
    tek_html = " ".join(f'<span class="etiket">{e(a)} <i>{e(k)}</i></span>' for a, k in tek.items()) or "-"
    prt = sonuc.veriler.get("portlar", {})
    prt_html = (f"{e(prt.get('ip', ''))} · açık: " + (", ".join(str(p) for p in prt.get("acik", [])) or "yok")) if prt else "-"
    harf_renk = HARF_CSS.get(karne["harf"], "#22c55e")

    sayfa = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AlperX Karnesi · {e(sonuc.hedef)}</title>
<style>
 :root{{--bg:#05080a;--kart:#0b1215;--yazi:#d1fae5;--soluk:#5f7d73;--yesil:#22c55e}}
 *{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--yazi);
   font:15px/1.55 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}
 body:before{{content:"";position:fixed;inset:0;pointer-events:none;
   background:repeating-linear-gradient(0deg,rgba(34,197,94,.04) 0 1px,transparent 1px 3px)}}
 .kap{{max-width:920px;margin:auto;padding:28px 18px 60px}}
 .ust{{color:var(--yesil);font-size:12px;letter-spacing:2px}}
 h1{{margin:6px 0 2px;font-size:26px}} .soluk{{color:var(--soluk)}}
 .karne{{display:flex;gap:22px;align-items:center;background:var(--kart);border:1px solid #12301f;
   border-radius:14px;padding:22px;margin:22px 0}}
 .harf{{font-size:72px;font-weight:800;color:{harf_renk};text-shadow:0 0 24px {harf_renk}66;line-height:1}}
 .puan{{font-size:20px}} .kutular{{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:16px 0}}
 .kutu{{background:var(--kart);border-radius:10px;padding:10px;text-align:center}}
 .kutu b{{display:block;font-size:24px}} .kutu span{{font-size:11px;color:var(--soluk)}}
 h2{{color:var(--yesil);font-size:15px;letter-spacing:1px;margin-top:30px}}
 .bulgu{{background:var(--kart);border-left:4px solid;border-radius:8px;margin:8px 0;padding:10px 14px}}
 .bulgu summary{{cursor:pointer}} .rozet{{color:#fff;font-size:11px;padding:2px 7px;border-radius:5px;margin-right:6px}}
 .modul{{color:var(--soluk);font-size:12px;margin-right:4px}} .oneri{{color:#86efac}}
 pre{{background:#000;padding:8px;border-radius:6px;overflow:auto;color:#a7f3d0;white-space:pre-wrap}}
 .etiket{{display:inline-block;background:var(--kart);border:1px solid #12301f;border-radius:6px;padding:2px 8px;margin:3px;font-size:13px}}
 .etiket i{{color:var(--soluk);font-style:normal;font-size:11px}}
 ul.alt{{columns:2;font-size:13px;color:#a7f3d0}} footer{{margin-top:40px;font-size:12px;color:var(--soluk)}}
 @media(max-width:560px){{.kutular{{grid-template-columns:repeat(3,1fr)}} ul.alt{{columns:1}}}}
</style></head><body><div class="kap">
 <div class="ust">// ALPERX · SALDIRI YÜZEYİ KARNESİ</div>
 <h1>{e(sonuc.hedef)}</h1>
 <div class="soluk">Tarama: {e(sonuc.baslangic[:19].replace('T', ' '))}</div>
 <div class="karne"><div class="harf">{karne['harf']}</div>
   <div><div class="puan">{karne['puan']} / 100</div><div class="soluk">{e(karne['yorum'])}</div></div></div>
 <div class="kutular">{sayim}</div>
 <h2>&gt; BULGULAR ({len(sirali)})</h2>
 {''.join(satirlar) or '<p>Hiç bulgu yok. Tebrikler!</p>'}
 <h2>&gt; TLS</h2>
 <p class="soluk">{e(str(tls.get('protokol', '-')))} · {e(str(tls.get('veren', '-')))} ·
   {e(str(tls.get('kalan_gun', '-')))} gün kaldı</p>
 <h2>&gt; TEKNOLOJİLER</h2><p>{tek_html}</p>
 <h2>&gt; PORTLAR</h2><p class="soluk">{prt_html}</p>
 <h2>&gt; ALT ALAN ADLARI ({len(alt)})</h2><ul class="alt">{alt_html}</ul>
 <footer>AlperX v{__version__} · Geliştirici: Eren Yılmaz · MIT Lisansı<br>
 Bu rapor yalnızca yetkili güvenlik denetimi amacıyla üretilmiştir.</footer>
</div></body></html>"""
    with open(yol, "w", encoding="utf-8") as f:
        f.write(sayfa)
    return yol


def rapor_dizini() -> str:
    yol = os.environ.get("ALPERX_RAPOR") or os.path.join(os.path.expanduser("~"), "alperx-raporlar")
    os.makedirs(yol, exist_ok=True)
    return yol


def klasor(hedef: str, zaman: str) -> str:
    return os.path.join(rapor_dizini(), f"{hedef}_{zaman}")
