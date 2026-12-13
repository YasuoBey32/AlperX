"""Nöbetçi: bir hedefi belirli aralıklarla tarar, yeni bir risk çıkınca Telegram'dan haber verir.

Ayar (ortam değişkenleri):
    ALPERX_TG_TOKEN   Telegram bot token'ı (@BotFather'dan)
    ALPERX_TG_CHAT    Mesajın gideceği sohbet kimliği

Termux'ta telefon kilitliyken de çalışması için:  termux-wake-lock
"""
from __future__ import annotations

import json
import os
import time
import urllib.parse
import urllib.request

from ..cekirdek import R


def telegram(mesaj: str) -> bool:
    token, sohbet = os.environ.get("ALPERX_TG_TOKEN"), os.environ.get("ALPERX_TG_CHAT")
    if not token or not sohbet:
        return False
    veri = urllib.parse.urlencode({"chat_id": sohbet, "text": mesaj[:4000],
                                   "disable_web_page_preview": "true"}).encode()
    try:
        urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", veri, timeout=10)
        return True
    except Exception:
        return False


def aralik_sn(metin: str) -> int:
    birim = {"d": 60, "s": 3600, "g": 86400}
    metin = metin.strip().lower()
    if metin[-1] in birim:
        return max(300, int(float(metin[:-1]) * birim[metin[-1]]))
    return max(300, int(metin))


def calistir(hedef: str, secili: list[str], aralik: str, tara_fn) -> int:
    sn = aralik_sn(aralik)
    tg = bool(os.environ.get("ALPERX_TG_TOKEN"))
    print(f"{R.YESIL}[NÖBET]{R.SIFIRLA} {hedef} her {sn // 60} dakikada bir taranacak. "
          f"Telegram: {'açık' if tg else 'kapalı (ALPERX_TG_TOKEN / ALPERX_TG_CHAT ayarla)'}  ·  Ctrl+C ile çık")
    telegram(f"🛡️ AlperX nöbeti başladı: {hedef}")
    onceki: dict | None = None
    while True:
        sonuc, karne = tara_fn(hedef, secili, cikti=True, sessiz=True)
        simdi = {f"{b.modul}|{b.baslik}": b for b in sonuc.bulgular}
        altlar = set(sonuc.veriler.get("alt_alanlar", []))
        if onceki is not None:
            yeni = [simdi[k] for k in simdi if k not in onceki["b"]]
            duzelen = [k.split("|", 1)[1] for k in onceki["b"] if k not in simdi]
            yeni_alt = sorted(altlar - onceki["alt"])
            if yeni or duzelen or yeni_alt or karne["harf"] != onceki["harf"]:
                satirlar = [f"🛡️ AlperX · {hedef}",
                            f"Karne: {onceki['harf']} → {karne['harf']} ({karne['puan']}/100)"]
                satirlar += [f"🔴 [{b.seviye}] {b.baslik}" for b in yeni]
                satirlar += [f"🟢 Düzeldi: {d}" for d in duzelen]
                satirlar += [f"🆕 Yeni alt alan: {a}" for a in yeni_alt[:10]]
                mesaj = "\n".join(satirlar)
                print(f"\n{R.SARI}{mesaj}{R.SIFIRLA}")
                telegram(mesaj)
            else:
                print(f"{R.GRI}[{time.strftime('%H:%M')}] Değişiklik yok · {karne['harf']}{R.SIFIRLA}")
        else:
            print(f"{R.GRI}[{time.strftime('%H:%M')}] İlk tarama · {karne['harf']} ({karne['puan']}){R.SIFIRLA}")
        onceki = {"b": simdi, "alt": altlar, "harf": karne["harf"]}
        try:
            time.sleep(sn)
        except KeyboardInterrupt:
            print("\nNöbet bitti.")
            return 0


def ornek_json() -> str:
    return json.dumps({"ALPERX_TG_TOKEN": "123456:ABC...", "ALPERX_TG_CHAT": "123456789"}, indent=2)
