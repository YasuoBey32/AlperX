"""AlperX saf Python QR kod çözücü.

Kullanım:
    from alperx.qrcoz import dosya_coz
    metinler = dosya_coz("fotograf.jpg")   # ["https://..."]

Hiçbir dış bağımlılık yoktur (Pillow, zbar, OpenCV gerekmez). PNG, JPEG
(temel), BMP ve PPM/PGM okunur; QR sürüm 1-40, tüm hata düzeltme seviyeleri,
sayısal/alfasayısal/bayt/kanji kipleri ve ECI (UTF-8 vb.) desteklenir.
"""
from __future__ import annotations

from .algila import BulucuAra, ikili_otsu, ikili_uyarlamali, matrisler, ucluler
from .coz import CozmeHatasi, ayna, matris_coz
from .goruntu import Gri, GoruntuHatasi, dosya_oku, oku

__all__ = ["dosya_coz", "bayt_coz", "goruntu_coz", "GoruntuHatasi", "CozmeHatasi"]


def _ikili_denemeler(g: Gri):
    yield lambda: ikili_uyarlamali(g, 0.15)
    yield lambda: ikili_otsu(g)
    yield lambda: ikili_uyarlamali(g, 0.05, max(15, min(g.gen, g.yuk) // 4))
    yield lambda: bytearray(1 - v for v in ikili_uyarlamali(g, 0.15))  # ters renkli QR


def goruntu_coz(g: Gri, ayrintili: bool = False) -> list:
    """Gri görüntüdeki QR kodları çözer. Benzersiz metinlerin listesini döndürür."""
    sonuclar: list = []
    gorulen: set = set()
    olcekler = [g]
    if max(g.gen, g.yuk) > 1400:
        olcekler = [g.kucult(1000), g]
    elif max(g.gen, g.yuk) < 120:
        olcekler = [_buyut(g, 3)]
    for gg in olcekler:
        for uret in _ikili_denemeler(gg):
            b = uret()
            for adim in (2, 1):
                desenler = BulucuAra(b, gg.gen, gg.yuk).ara(adim)
                for uclu in ucluler(desenler):
                    for m in matrisler(b, gg.gen, gg.yuk, uclu):
                        for aday in (m, ayna(m)):
                            try:
                                r = matris_coz(aday)
                            except (CozmeHatasi, IndexError, ValueError):
                                continue
                            if r["metin"] not in gorulen:
                                gorulen.add(r["metin"])
                                sonuclar.append(r if ayrintili else r["metin"])
                            break
                        else:
                            continue
                        break
                if sonuclar:
                    return sonuclar
    return sonuclar


def _buyut(g: Gri, k: int) -> Gri:
    p = bytearray(g.gen * k * g.yuk * k)
    ng = g.gen * k
    for y in range(g.yuk * k):
        kaynak = (y // k) * g.gen
        for x in range(ng):
            p[y * ng + x] = g.p[kaynak + x // k]
    return Gri(ng, g.yuk * k, p)


def bayt_coz(veri: bytes, ayrintili: bool = False) -> list:
    return goruntu_coz(oku(veri), ayrintili)


def dosya_coz(yol: str, ayrintili: bool = False) -> list:
    return goruntu_coz(dosya_oku(yol), ayrintili)
