"""Görüntüde QR kod bulma: ikilileştirme, bulucu desen (finder) tespiti,
hizalama deseni araması, perspektif dönüşümü ve modül örnekleme.

Yaklaşım ZXing'in yıllardır sahada kanıtlanmış algoritmasının saf Python
uyarlamasıdır: satır satır 1:1:3:1:1 oranlı siyah-beyaz dizileri aranır,
dikey/yatay/çapraz çapraz kontrolle doğrulanır, en iyi üçlü seçilir.
"""
from __future__ import annotations

import math

from .goruntu import Gri


# ------------------------------------------------------------------ ikilileştirme
def ikili_uyarlamali(g: Gri, oran: float = 0.15, pencere: int | None = None) -> bytearray:
    """Bradley-Roth yerel eşikleme (integral görüntü). 1 = siyah."""
    w, h, p = g.gen, g.yuk, g.p
    s = pencere or max(15, min(w, h) // 8)
    yari = s // 2
    integ = [0] * ((w + 1) * (h + 1))
    w1 = w + 1
    for y in range(h):
        satir_top = 0
        taban = y * w
        ust = y * w1
        alt = (y + 1) * w1
        for x in range(w):
            satir_top += p[taban + x]
            integ[alt + x + 1] = integ[ust + x + 1] + satir_top
    cikti = bytearray(w * h)
    esik = 1.0 - oran
    for y in range(h):
        y1, y2 = max(0, y - yari), min(h - 1, y + yari)
        taban = y * w
        a1, a2 = y1 * w1, (y2 + 1) * w1
        for x in range(w):
            x1, x2 = max(0, x - yari), min(w - 1, x + yari)
            say = (x2 - x1 + 1) * (y2 - y1 + 1)
            top = integ[a2 + x2 + 1] - integ[a1 + x2 + 1] - integ[a2 + x1] + integ[a1 + x1]
            if p[taban + x] * say <= top * esik:
                cikti[taban + x] = 1
    return cikti


def ikili_otsu(g: Gri) -> bytearray:
    """Global Otsu eşiği. 1 = siyah."""
    hist = [0] * 256
    for v in g.p:
        hist[v] += 1
    toplam = len(g.p)
    top_hepsi = sum(i * hist[i] for i in range(256))
    agirlik_b = top_b = 0
    en_iyi, esik = -1.0, 127
    for t in range(256):
        agirlik_b += hist[t]
        if agirlik_b == 0:
            continue
        agirlik_f = toplam - agirlik_b
        if agirlik_f == 0:
            break
        top_b += t * hist[t]
        mb = top_b / agirlik_b
        mf = (top_hepsi - top_b) / agirlik_f
        ara = agirlik_b * agirlik_f * (mb - mf) ** 2
        if ara > en_iyi:
            en_iyi, esik = ara, t
    return bytearray(1 if v <= esik else 0 for v in g.p)


# ------------------------------------------------------------------ bulucu desenler
class Desen:
    __slots__ = ("x", "y", "boy", "sayi")

    def __init__(self, x: float, y: float, boy: float, sayi: int = 1):
        self.x, self.y, self.boy, self.sayi = x, y, boy, sayi

    def yakin(self, boy: float, x: float, y: float) -> bool:
        if abs(y - self.y) <= boy and abs(x - self.x) <= boy:
            fark = abs(boy - self.boy)
            return fark <= 1.0 or fark <= self.boy
        return False

    def birlestir(self, x: float, y: float, boy: float) -> None:
        n = self.sayi + 1
        self.x = (self.sayi * self.x + x) / n
        self.y = (self.sayi * self.y + y) / n
        self.boy = (self.sayi * self.boy + boy) / n
        self.sayi = n


def _oran_tamam(s: list) -> bool:
    toplam = sum(s)
    if toplam < 7 or min(s) == 0:
        return False
    modul = toplam / 7.0
    sapma = modul / 1.6
    return (abs(modul - s[0]) < sapma and abs(modul - s[1]) < sapma and
            abs(3 * modul - s[2]) < 3 * sapma and abs(modul - s[3]) < sapma and
            abs(modul - s[4]) < sapma)


def _oran_capraz(s: list) -> bool:
    toplam = sum(s)
    if toplam < 7 or min(s) == 0:
        return False
    modul = toplam / 7.0
    sapma = modul / 1.333
    return (abs(modul - s[0]) < sapma and abs(modul - s[1]) < sapma and
            abs(3 * modul - s[2]) < 3 * sapma and abs(modul - s[3]) < sapma and
            abs(modul - s[4]) < sapma)


class BulucuAra:
    def __init__(self, b: bytearray, w: int, h: int):
        self.b, self.w, self.h = b, w, h
        self.desenler: list[Desen] = []

    def siyah(self, x: int, y: int) -> bool:
        return self.b[y * self.w + x] == 1

    def _dikey(self, bas_y: int, x: int, en_cok: int, ozgun_toplam: int) -> float | None:
        b, w, h = self.b, self.w, self.h
        s = [0] * 5
        y = bas_y
        while y >= 0 and b[y * w + x]:
            s[2] += 1
            y -= 1
        if y < 0:
            return None
        while y >= 0 and not b[y * w + x] and s[1] <= en_cok:
            s[1] += 1
            y -= 1
        if y < 0 or s[1] > en_cok:
            return None
        while y >= 0 and b[y * w + x] and s[0] <= en_cok:
            s[0] += 1
            y -= 1
        if s[0] > en_cok:
            return None
        y = bas_y + 1
        while y < h and b[y * w + x]:
            s[2] += 1
            y += 1
        if y == h:
            return None
        while y < h and not b[y * w + x] and s[3] < en_cok:
            s[3] += 1
            y += 1
        if y == h or s[3] >= en_cok:
            return None
        while y < h and b[y * w + x] and s[4] < en_cok:
            s[4] += 1
            y += 1
        if s[4] >= en_cok:
            return None
        if 5 * abs(sum(s) - ozgun_toplam) >= 2 * ozgun_toplam:
            return None
        return (y - s[4] - s[3]) - s[2] / 2.0 if _oran_tamam(s) else None

    def _yatay(self, bas_x: int, y: int, en_cok: int, ozgun_toplam: int) -> float | None:
        b, w = self.b, self.w
        taban = y * w
        s = [0] * 5
        x = bas_x
        while x >= 0 and b[taban + x]:
            s[2] += 1
            x -= 1
        if x < 0:
            return None
        while x >= 0 and not b[taban + x] and s[1] <= en_cok:
            s[1] += 1
            x -= 1
        if x < 0 or s[1] > en_cok:
            return None
        while x >= 0 and b[taban + x] and s[0] <= en_cok:
            s[0] += 1
            x -= 1
        if s[0] > en_cok:
            return None
        x = bas_x + 1
        while x < w and b[taban + x]:
            s[2] += 1
            x += 1
        if x == w:
            return None
        while x < w and not b[taban + x] and s[3] < en_cok:
            s[3] += 1
            x += 1
        if x == w or s[3] >= en_cok:
            return None
        while x < w and b[taban + x] and s[4] < en_cok:
            s[4] += 1
            x += 1
        if s[4] >= en_cok:
            return None
        if 5 * abs(sum(s) - ozgun_toplam) >= ozgun_toplam:
            return None
        return (x - s[4] - s[3]) - s[2] / 2.0 if _oran_tamam(s) else None

    def _capraz(self, cy: int, cx: int) -> bool:
        s = [0] * 5
        b, w, h = self.b, self.w, self.h
        i = 0
        while cy >= i and cx >= i and b[(cy - i) * w + cx - i]:
            s[2] += 1
            i += 1
        if s[2] == 0:
            return False
        while cy >= i and cx >= i and not b[(cy - i) * w + cx - i]:
            s[1] += 1
            i += 1
        if s[1] == 0:
            return False
        while cy >= i and cx >= i and b[(cy - i) * w + cx - i]:
            s[0] += 1
            i += 1
        if s[0] == 0:
            return False
        i = 1
        while cy + i < h and cx + i < w and b[(cy + i) * w + cx + i]:
            s[2] += 1
            i += 1
        while cy + i < h and cx + i < w and not b[(cy + i) * w + cx + i]:
            s[3] += 1
            i += 1
        if s[3] == 0:
            return False
        while cy + i < h and cx + i < w and b[(cy + i) * w + cx + i]:
            s[4] += 1
            i += 1
        if s[4] == 0:
            return False
        return _oran_capraz(s)

    def _aday(self, s: list, i: int, j: int) -> bool:
        toplam = sum(s)
        merkez_x = (j - s[4] - s[3]) - s[2] / 2.0
        merkez_y = self._dikey(i, int(merkez_x), s[2], toplam)
        if merkez_y is None:
            return False
        merkez_x2 = self._yatay(int(merkez_x), int(merkez_y), s[2], toplam)
        if merkez_x2 is None or not self._capraz(int(merkez_y), int(merkez_x2)):
            return False
        boy = toplam / 7.0
        for d in self.desenler:
            if d.yakin(boy, merkez_x2, merkez_y):
                d.birlestir(merkez_x2, merkez_y, boy)
                return True
        self.desenler.append(Desen(merkez_x2, merkez_y, boy))
        return True

    def ara(self, adim: int = 2) -> list:
        b, w, h = self.b, self.w, self.h
        for i in range(adim - 1, h, adim):
            s = [0] * 5
            durum = 0
            taban = i * w
            j = 0
            while j < w:
                if b[taban + j]:
                    if durum & 1:
                        durum += 1
                    s[durum] += 1
                else:
                    if not durum & 1:
                        if durum == 4:
                            if _oran_tamam(s) and self._aday(s, i, j):
                                durum = 0
                                s = [0] * 5
                            else:
                                s = [s[2], s[3], s[4], 1, 0]
                                durum = 3
                        else:
                            durum += 1
                            s[durum] += 1
                    else:
                        s[durum] += 1
                j += 1
            if durum == 4 and _oran_tamam(s):
                self._aday(s, i, w)
        return self.desenler


def _uzaklik(a, b) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


def ucluler(desenler: list, en_fazla: int = 4) -> list:
    """En olası bulucu desen üçlülerini (sol-alt, sol-üst, sağ-üst) sırasıyla döndürür."""
    adaylar = sorted(desenler, key=lambda d: -d.sayi)[:12]
    if len(adaylar) < 3:
        return []
    puanli = []
    n = len(adaylar)
    for a in range(n):
        for b in range(a + 1, n):
            for c in range(b + 1, n):
                u = [adaylar[a], adaylar[b], adaylar[c]]
                boylar = [d.boy for d in u]
                if max(boylar) > 1.5 * min(boylar):
                    continue
                d1, d2, d3 = sorted((_uzaklik(u[0], u[1]), _uzaklik(u[1], u[2]), _uzaklik(u[0], u[2])))
                ort_boy = sum(boylar) / 3
                if d1 < 7 * ort_boy:  # bulucular en az ~14 modül uzakta olur
                    continue
                dik = abs(d3 * d3 - (d1 * d1 + d2 * d2)) / (d3 * d3)
                ikizkenar = abs(d1 - d2) / d2
                puan = dik + ikizkenar - 0.01 * sum(d.sayi for d in u)
                if dik < 0.5 and ikizkenar < 0.5:
                    puanli.append((puan, u))
    puanli.sort(key=lambda t: t[0])
    sonuc = []
    for _, u in puanli[:en_fazla]:
        sonuc.append(sirala(u))
    return sonuc


def sirala(u: list) -> tuple:
    a, b, c = u
    ab, bc, ac = _uzaklik(a, b), _uzaklik(b, c), _uzaklik(a, c)
    if bc >= ab and bc >= ac:
        sol_ust, p1, p2 = a, b, c
    elif ac >= bc and ac >= ab:
        sol_ust, p1, p2 = b, a, c
    else:
        sol_ust, p1, p2 = c, a, b
    # Çapraz çarpım işaretiyle sol-alt / sağ-üst ayrımı (görüntü koordinatları, y aşağı)
    capraz = (p2.x - sol_ust.x) * (p1.y - sol_ust.y) - (p2.y - sol_ust.y) * (p1.x - sol_ust.x)
    if capraz < 0:
        p1, p2 = p2, p1
    return p1, sol_ust, p2  # sol-alt, sol-üst, sağ-üst


# ------------------------------------------------------------------ perspektif
class Perspektif:
    def __init__(self, a11, a21, a31, a12, a22, a32, a13, a23, a33):
        self.a = (a11, a21, a31, a12, a22, a32, a13, a23, a33)

    @staticmethod
    def kareden_dortgene(x0, y0, x1, y1, x2, y2, x3, y3):
        dx3 = x0 - x1 + x2 - x3
        dy3 = y0 - y1 + y2 - y3
        if abs(dx3) < 1e-9 and abs(dy3) < 1e-9:
            return Perspektif(x1 - x0, x2 - x1, x0, y1 - y0, y2 - y1, y0, 0.0, 0.0, 1.0)
        dx1, dx2 = x1 - x2, x3 - x2
        dy1, dy2 = y1 - y2, y3 - y2
        payda = dx1 * dy2 - dx2 * dy1
        if abs(payda) < 1e-12:
            payda = 1e-12
        a13 = (dx3 * dy2 - dx2 * dy3) / payda
        a23 = (dx1 * dy3 - dx3 * dy1) / payda
        return Perspektif(x1 - x0 + a13 * x1, x3 - x0 + a23 * x3, x0,
                          y1 - y0 + a13 * y1, y3 - y0 + a23 * y3, y0, a13, a23, 1.0)

    def ters(self) -> "Perspektif":
        a11, a21, a31, a12, a22, a32, a13, a23, a33 = self.a
        return Perspektif(a22 * a33 - a23 * a32, a23 * a31 - a21 * a33, a21 * a32 - a22 * a31,
                          a13 * a32 - a12 * a33, a11 * a33 - a13 * a31, a12 * a31 - a11 * a32,
                          a12 * a23 - a13 * a22, a13 * a21 - a11 * a23, a11 * a22 - a12 * a21)

    def carp(self, o: "Perspektif") -> "Perspektif":
        a, b = self.a, o.a
        a11, a21, a31, a12, a22, a32, a13, a23, a33 = a
        b11, b21, b31, b12, b22, b32, b13, b23, b33 = b
        return Perspektif(
            a11 * b11 + a21 * b12 + a31 * b13, a11 * b21 + a21 * b22 + a31 * b23,
            a11 * b31 + a21 * b32 + a31 * b33, a12 * b11 + a22 * b12 + a32 * b13,
            a12 * b21 + a22 * b22 + a32 * b23, a12 * b31 + a22 * b32 + a32 * b33,
            a13 * b11 + a23 * b12 + a33 * b13, a13 * b21 + a23 * b22 + a33 * b23,
            a13 * b31 + a23 * b32 + a33 * b33)

    @staticmethod
    def dortgenden_dortgene(k, h):
        """k: kaynak 4 nokta (QR modül uzayı), h: hedef 4 nokta (görüntü)."""
        kaynak_kare = Perspektif.kareden_dortgene(*k).ters()
        kare_hedef = Perspektif.kareden_dortgene(*h)
        return kare_hedef.carp(kaynak_kare)

    def donustur(self, x: float, y: float) -> tuple:
        a11, a21, a31, a12, a22, a32, a13, a23, a33 = self.a
        payda = a13 * x + a23 * y + a33
        if abs(payda) < 1e-12:
            payda = 1e-12
        return (a11 * x + a21 * y + a31) / payda, (a12 * x + a22 * y + a32) / payda


# ------------------------------------------------------------------ hizalama deseni
def hizalama_bul(b: bytearray, w: int, h: int, tahmin_x: float, tahmin_y: float,
                 ux: tuple, vy: tuple, yaricap: float) -> tuple | None:
    """Tahmini konum çevresinde 5x5 modüllük hizalama desenini şablon eşleştirmeyle arar.

    ux, vy: bir modüllük adımın görüntüdeki vektörleri (QR'ın x ve y yönünde).
    """
    # 0 = merkez (siyah), halka 1 (beyaz), halka 2 (siyah)
    sablon = []
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            halka = max(abs(dx), abs(dy))
            sablon.append((dx, dy, 1 if halka != 1 else 0))
    adim = max(1.0, math.hypot(*ux) / 3)
    en_iyi, en_iyi_puan = None, 0
    r = int(yaricap / adim)
    for sy in range(-r, r + 1):
        for sx in range(-r, r + 1):
            cx = tahmin_x + sx * adim
            cy = tahmin_y + sy * adim
            puan = 0
            for dx, dy, beklenen in sablon:
                px = int(cx + dx * ux[0] + dy * vy[0])
                py = int(cy + dx * ux[1] + dy * vy[1])
                if 0 <= px < w and 0 <= py < h and b[py * w + px] == beklenen:
                    puan += 1
            if puan > en_iyi_puan or (puan == en_iyi_puan and en_iyi and
                                      math.hypot(sx, sy) < math.hypot(*en_iyi[2])):
                en_iyi_puan, en_iyi = puan, (cx, cy, (sx, sy))
    if en_iyi and en_iyi_puan >= 22:
        return en_iyi[0], en_iyi[1]
    return None


def ornekle(b: bytearray, w: int, h: int, donusum: Perspektif, boyut: int) -> list | None:
    m = []
    disari = 0
    for y in range(boyut):
        satir = []
        for x in range(boyut):
            px, py = donusum.donustur(x + 0.5, y + 0.5)
            ix, iy = int(px), int(py)
            if ix < 0 or iy < 0 or ix >= w or iy >= h:
                disari += 1
                ix, iy = min(max(ix, 0), w - 1), min(max(iy, 0), h - 1)
            satir.append(b[iy * w + ix])
        m.append(satir)
    if disari > boyut * 2:
        return None
    return m


def _bwb_kos(b: bytearray, w: int, h: int, x0: float, y0: float, x1: float, y1: float) -> float:
    """Merkezden hedefe doğru siyah-beyaz-siyah koşusunun uzunluğu (ZXing yöntemi)."""
    dx, dy = x1 - x0, y1 - y0
    uz = math.hypot(dx, dy)
    if uz < 1:
        return float("nan")
    ax, ay = dx / uz, dy / uz
    durum = 0
    t = 0.0
    while t < uz:
        x, y = int(x0 + ax * t), int(y0 + ay * t)
        if x < 0 or y < 0 or x >= w or y >= h:
            return float("nan")
        siyah = b[y * w + x] == 1
        if (durum == 1) == siyah:  # durum 0/2: siyahta, 1: beyazda
            durum += 1
            if durum == 3:
                return t
        t += 0.5
    return float("nan")


def _iki_yon(b, w, h, a, c) -> float:
    ileri = _bwb_kos(b, w, h, a.x, a.y, c.x, c.y)
    geri = _bwb_kos(b, w, h, a.x, a.y, 2 * a.x - c.x, 2 * a.y - c.y)
    if math.isnan(ileri) or math.isnan(geri):
        return float("nan")
    return (ileri + geri) / 7.0


def modul_boyu(b, w, h, a, c) -> float:
    """İki bulucu arasındaki doğrultuda modül boyu (döndürülmüş QR'da yatay koşu yanıltır)."""
    olcumler = [v for v in (_iki_yon(b, w, h, a, c), _iki_yon(b, w, h, c, a)) if not math.isnan(v)]
    if not olcumler:
        return (a.boy + c.boy) / 2
    return sum(olcumler) / len(olcumler)


def boyut_tahmin(sol_alt, sol_ust, sag_ust, b=None, w=0, h=0) -> list:
    if b is not None:
        mx = modul_boyu(b, w, h, sol_ust, sag_ust)
        my = modul_boyu(b, w, h, sol_ust, sol_alt)
    else:
        mx = my = (sol_alt.boy + sol_ust.boy + sag_ust.boy) / 3
    ust = _uzaklik(sol_ust, sag_ust) / mx
    yan = _uzaklik(sol_ust, sol_alt) / my
    ham = (ust + yan) / 2 + 7
    adaylar = []
    taban = int(round((ham - 17) / 4)) * 4 + 17
    for k in (0, 4, -4, 8, -8, 12, -12):
        a = taban + k
        if 21 <= a <= 177 and a not in adaylar:
            adaylar.append(a)
    return adaylar


def matrisler(b: bytearray, w: int, h: int, uclu: tuple):
    """Bir bulucu üçlüsünden olası bit matrislerini üretir (boyut adaylarıyla)."""
    sol_alt, sol_ust, sag_ust = uclu
    for boyut in boyut_tahmin(sol_alt, sol_ust, sag_ust, b, w, h):
        ucta = boyut - 3.5
        modul_say = boyut - 7
        ux = ((sag_ust.x - sol_ust.x) / modul_say, (sag_ust.y - sol_ust.y) / modul_say)
        vy = ((sol_alt.x - sol_ust.x) / modul_say, (sol_alt.y - sol_ust.y) / modul_say)
        sag_alt_x = sag_ust.x - sol_ust.x + sol_alt.x
        sag_alt_y = sag_ust.y - sol_ust.y + sol_alt.y
        hiza = None
        if boyut > 21:
            duzelt = 1.0 - 3.0 / modul_say
            tx = sol_ust.x + duzelt * (sag_alt_x - sol_ust.x)
            ty = sol_ust.y + duzelt * (sag_alt_y - sol_ust.y)
            modul = math.hypot(*ux)
            for genislik in (4, 8, 16):
                hiza = hizalama_bul(b, w, h, tx, ty, ux, vy, genislik * modul)
                if hiza:
                    break
        kaynak = (3.5, 3.5, ucta, 3.5, ucta - (3 if hiza else 0), ucta - (3 if hiza else 0), 3.5, ucta)
        hedef_br = hiza if hiza else (sag_alt_x, sag_alt_y)
        if not hiza:
            kaynak = (3.5, 3.5, ucta, 3.5, ucta, ucta, 3.5, ucta)
        hedef = (sol_ust.x, sol_ust.y, sag_ust.x, sag_ust.y, hedef_br[0], hedef_br[1], sol_alt.x, sol_alt.y)
        d = Perspektif.dortgenden_dortgene(kaynak, hedef)
        m = ornekle(b, w, h, d, boyut)
        if m:
            yield m
        if hiza:  # hizalama yanlış seçilmişse paralelkenar varsayımıyla da dene
            kaynak = (3.5, 3.5, ucta, 3.5, ucta, ucta, 3.5, ucta)
            hedef = (sol_ust.x, sol_ust.y, sag_ust.x, sag_ust.y, sag_alt_x, sag_alt_y, sol_alt.x, sol_alt.y)
            m = ornekle(b, w, h, Perspektif.dortgenden_dortgene(kaynak, hedef), boyut)
            if m:
                yield m
