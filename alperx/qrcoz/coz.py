"""QR bit matrisini metne çevirir: biçim/sürüm bilgisi, maske, Reed-Solomon düzeltme
ve veri kipleri (sayısal, alfasayısal, bayt, kanji, ECI).

Bu dosya ISO/IEC 18004 standardının çözme tarafının saf Python uygulamasıdır.
Bit matrisi m[y][x] biçimindedir: 1 = koyu modül.
"""
from __future__ import annotations

from .tablolar import BLOKLAR, HIZALAMA


class CozmeHatasi(Exception):
    """QR matrisi çözülemedi (bozuk, eksik ya da QR değil)."""


# ------------------------------------------------------------------ GF(256) ve Reed-Solomon
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _carp(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def _bol(a: int, b: int) -> int:
    if b == 0:
        raise ZeroDivisionError
    if a == 0:
        return 0
    return _EXP[(_LOG[a] - _LOG[b]) % 255]


def _poly_deger(p: list, x: int) -> int:
    """p[0] en yüksek dereceli katsayı."""
    y = 0
    for c in p:
        y = _carp(y, x) ^ c
    return y


def rs_duzelt(kelimeler: list, ec_sayisi: int) -> tuple[list, int]:
    """Reed-Solomon (QR: üreteç kökleri α^0..α^(n-1)) hata düzeltme.

    Berlekamp-Massey + Chien araması + Forney algoritması.
    (düzeltilmiş kelimeler, düzeltilen hata sayısı) döner; düzeltilemezse CozmeHatasi.
    """
    n = len(kelimeler)
    sendrom = [_poly_deger(kelimeler, _EXP[i]) for i in range(ec_sayisi)]
    if not any(sendrom):
        return list(kelimeler), 0
    # Berlekamp-Massey: hata yer polinomu (düşük dereceden yükseğe)
    C = [1] + [0] * ec_sayisi
    B = [1] + [0] * ec_sayisi
    L, m, b = 0, 1, 1
    for r in range(ec_sayisi):
        d = sendrom[r]
        for i in range(1, L + 1):
            d ^= _carp(C[i], sendrom[r - i])
        if d == 0:
            m += 1
        elif 2 * L <= r:
            T = C[:]
            katsayi = _bol(d, b)
            for i in range(m, ec_sayisi + 1):
                C[i] ^= _carp(katsayi, B[i - m])
            L, B, b, m = r + 1 - L, T, d, 1
        else:
            katsayi = _bol(d, b)
            for i in range(m, ec_sayisi + 1):
                C[i] ^= _carp(katsayi, B[i - m])
            m += 1
    C = C[:L + 1]
    if L == 0 or 2 * L > ec_sayisi:
        raise CozmeHatasi("Reed-Solomon: hata sayısı düzeltme kapasitesini aşıyor")
    # Chien araması: konum j (sondan) için X = α^j, C(X^-1) = 0
    konumlar = []
    for j in range(n):
        xinv = _EXP[(255 - j) % 255]
        t = 0
        for i in range(len(C) - 1, -1, -1):
            t = _carp(t, xinv) ^ C[i]
        if t == 0:
            konumlar.append(j)
    if len(konumlar) != L:
        raise CozmeHatasi("Reed-Solomon: hata konumları bulunamadı")
    # Hata değerlendirici Ω(x) = S(x) C(x) mod x^ec
    omega = [0] * ec_sayisi
    for i in range(ec_sayisi):
        t = 0
        for k in range(min(i, L) + 1):
            t ^= _carp(C[k], sendrom[i - k])
        omega[i] = t
    # C'(x) türevi (GF(2)'de sadece tek dereceli terimler kalır)
    duzelt = list(kelimeler)
    for j in konumlar:
        X = _EXP[j]
        xinv = _EXP[(255 - j) % 255]
        pay = 0
        for i in range(len(omega) - 1, -1, -1):
            pay = _carp(pay, xinv) ^ omega[i]
        payda = 0
        for i in range(1, len(C), 2):
            payda ^= _carp(C[i], _EXP[(_LOG[xinv] * (i - 1)) % 255]) if xinv else 0
        if payda == 0:
            raise CozmeHatasi("Reed-Solomon: Forney paydası sıfır")
        # b=0 kök tabanı için e = X * Ω(X^-1) / C'(X^-1)
        deger = _carp(X, _bol(pay, payda))
        duzelt[n - 1 - j] ^= deger
    if any(_poly_deger(duzelt, _EXP[i]) for i in range(ec_sayisi)):
        raise CozmeHatasi("Reed-Solomon: düzeltme doğrulanamadı")
    return duzelt, L


def rs_kodla(veri: list, ec_sayisi: int) -> list:
    """Test ve doğrulama için RS hata düzeltme kod kelimeleri üretir."""
    uretec = [1]
    for i in range(ec_sayisi):
        yeni = [0] * (len(uretec) + 1)
        for j, c in enumerate(uretec):
            yeni[j] ^= c
            yeni[j + 1] ^= _carp(c, _EXP[i])
        uretec = yeni
    kalan = list(veri) + [0] * ec_sayisi
    for i in range(len(veri)):
        c = kalan[i]
        if c:
            for j in range(1, len(uretec)):
                kalan[i + j] ^= _carp(uretec[j], c)
    return kalan[len(veri):]


# ------------------------------------------------------------------ biçim ve sürüm bilgisi
def _bch(deger: int, uretec: int) -> int:
    ust = uretec.bit_length() - 1
    d = deger << ust
    while d.bit_length() > ust:
        d ^= uretec << (d.bit_length() - uretec.bit_length())
    return d


BICIM_KODLARI = [(((d << 10) | _bch(d, 0x537)) ^ 0x5412, d) for d in range(32)]
SURUM_KODLARI = [((v << 12) | _bch(v, 0x1F25), v) for v in range(7, 41)]
SEVIYE_BIT = {1: "L", 0: "M", 3: "Q", 2: "H"}
SEVIYE_SIRA = "LMQH"


def _en_yakin(okunan: list, kodlar: list, sinir: int) -> int | None:
    en_iyi, en_iyi_mesafe = None, sinir + 1
    for oku in okunan:
        for kod, deger in kodlar:
            m = bin(oku ^ kod).count("1")
            if m < en_iyi_mesafe:
                en_iyi, en_iyi_mesafe = deger, m
    return en_iyi


class Matris:
    def __init__(self, m: list):
        self.m = m
        self.boyut = len(m)

    def al(self, x: int, y: int) -> int:
        return self.m[y][x]

    def bicim_oku(self) -> tuple[str, int]:
        b = self.boyut
        bit1 = 0
        for x in range(6):
            bit1 = (bit1 << 1) | self.al(x, 8)
        for x, y in ((7, 8), (8, 8), (8, 7)):
            bit1 = (bit1 << 1) | self.al(x, y)
        for y in range(5, -1, -1):
            bit1 = (bit1 << 1) | self.al(8, y)
        bit2 = 0
        for y in range(b - 1, b - 8, -1):
            bit2 = (bit2 << 1) | self.al(8, y)
        for x in range(b - 8, b):
            bit2 = (bit2 << 1) | self.al(x, 8)
        d = _en_yakin([bit1, bit2], BICIM_KODLARI, 3)
        if d is None:
            raise CozmeHatasi("Biçim bilgisi okunamadı")
        return SEVIYE_BIT[d >> 3], d & 7

    def surum_oku(self) -> int:
        b = self.boyut
        tahmin = (b - 17) // 4
        if tahmin <= 6:
            return tahmin
        v1 = 0
        for y in range(5, -1, -1):
            for x in range(b - 9, b - 12, -1):
                v1 = (v1 << 1) | self.al(x, y)
        v2 = 0
        for x in range(5, -1, -1):
            for y in range(b - 9, b - 12, -1):
                v2 = (v2 << 1) | self.al(x, y)
        v = _en_yakin([v1, v2], SURUM_KODLARI, 3)
        if v is not None and 17 + 4 * v == b:
            return v
        return tahmin


def islev_maskesi(surum: int) -> list:
    """Veri taşımayan modüller (bulucu, zamanlama, hizalama, biçim, sürüm) için maske."""
    b = 17 + 4 * surum
    f = [[0] * b for _ in range(b)]

    def alan(x0, y0, g, y):
        for yy in range(y0, y0 + y):
            for xx in range(x0, x0 + g):
                f[yy][xx] = 1

    alan(0, 0, 9, 9)
    alan(b - 8, 0, 8, 9)
    alan(0, b - 8, 9, 8)
    merkezler = HIZALAMA[surum - 1]
    for cy in merkezler:
        for cx in merkezler:
            if (cx <= 8 and cy <= 8) or (cx >= b - 9 and cy <= 8) or (cx <= 8 and cy >= b - 9):
                continue
            alan(cx - 2, cy - 2, 5, 5)
    alan(6, 9, 1, b - 17)
    alan(9, 6, b - 17, 1)
    if surum >= 7:
        alan(b - 11, 0, 3, 6)
        alan(0, b - 11, 6, 3)
    return f


_MASKELER = (
    lambda i, j: (i + j) % 2 == 0,
    lambda i, j: i % 2 == 0,
    lambda i, j: j % 3 == 0,
    lambda i, j: (i + j) % 3 == 0,
    lambda i, j: (i // 2 + j // 3) % 2 == 0,
    lambda i, j: (i * j) % 2 + (i * j) % 3 == 0,
    lambda i, j: ((i * j) % 2 + (i * j) % 3) % 2 == 0,
    lambda i, j: ((i + j) % 2 + (i * j) % 3) % 2 == 0,
)


def kod_kelimeleri(mat: Matris, surum: int, maske: int) -> list:
    b = mat.boyut
    islev = islev_maskesi(surum)
    mfn = _MASKELER[maske]
    sonuc = []
    bayt = bitler = 0
    yukari = True
    j = b - 1
    while j > 0:
        if j == 6:
            j -= 1
        for sayac in range(b):
            i = b - 1 - sayac if yukari else sayac
            for c in range(2):
                x = j - c
                if not islev[i][x]:
                    bit = mat.m[i][x] ^ (1 if mfn(i, x) else 0)
                    bayt = (bayt << 1) | bit
                    bitler += 1
                    if bitler == 8:
                        sonuc.append(bayt)
                        bayt = bitler = 0
        yukari = not yukari
        j -= 2
    return sonuc


def blok_ayir(kelimeler: list, surum: int, seviye: str) -> list:
    ec, gruplar = BLOKLAR[surum - 1][SEVIYE_SIRA.index(seviye)]
    bloklar = []
    for adet, veri in gruplar:
        for _ in range(adet):
            bloklar.append([veri, []])
    toplam = sum(v + ec for v, _ in bloklar)
    if len(kelimeler) < toplam:
        raise CozmeHatasi("Kod kelimesi sayısı eksik")
    en_kisa = min(v for v, _ in bloklar)
    k = 0
    for i in range(en_kisa):
        for bl in bloklar:
            bl[1].append(kelimeler[k])
            k += 1
    for bl in bloklar:
        if bl[0] > en_kisa:
            bl[1].append(kelimeler[k])
            k += 1
    for i in range(ec):
        for bl in bloklar:
            bl[1].append(kelimeler[k])
            k += 1
    return [(v, kw, ec) for v, kw in bloklar]


# ------------------------------------------------------------------ bit akışı
_ALFA = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
_ECI_KOD = {1: "latin-1", 3: "latin-1", 4: "iso8859-2", 5: "iso8859-3", 6: "iso8859-4",
            7: "iso8859-5", 8: "iso8859-6", 9: "iso8859-7", 10: "iso8859-8", 11: "iso8859-9",
            13: "iso8859-11", 15: "iso8859-13", 17: "iso8859-15", 20: "shift_jis",
            21: "cp1250", 22: "cp1251", 23: "cp1252", 24: "cp1256", 25: "utf-16-be",
            26: "utf-8", 27: "ascii", 28: "big5", 29: "gb18030", 30: "euc-kr"}


class _BitAkisi:
    def __init__(self, veri: list):
        self.v, self.k = veri, 0

    def kalan(self) -> int:
        return len(self.v) * 8 - self.k

    def oku(self, n: int) -> int:
        if n > self.kalan():
            raise CozmeHatasi("Bit akışı beklenenden kısa")
        s = 0
        for _ in range(n):
            s = (s << 1) | ((self.v[self.k >> 3] >> (7 - (self.k & 7))) & 1)
            self.k += 1
        return s


def _bayt_coz(b: bytes, kodlama: str | None) -> str:
    if kodlama:
        try:
            return b.decode(kodlama)
        except (UnicodeDecodeError, LookupError):
            pass
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        pass
    try:
        return b.decode("shift_jis") if any(x >= 0x80 for x in b) and b.decode("shift_jis") else b.decode("latin-1")
    except UnicodeDecodeError:
        return b.decode("latin-1")


def veri_coz(veri: list, surum: int) -> str:
    akis = _BitAkisi(veri)
    sinif = 0 if surum <= 9 else 1 if surum <= 26 else 2
    parcalar: list[str] = []
    bayt_tampon = bytearray()
    kodlama = None

    def bayt_bosalt():
        nonlocal bayt_tampon
        if bayt_tampon:
            parcalar.append(_bayt_coz(bytes(bayt_tampon), kodlama))
            bayt_tampon = bytearray()

    while akis.kalan() >= 4:
        kip = akis.oku(4)
        if kip == 0:
            break
        if kip == 1:  # sayısal
            bayt_bosalt()
            n = akis.oku((10, 12, 14)[sinif])
            s = []
            while n >= 3:
                d = akis.oku(10)
                if d > 999:
                    raise CozmeHatasi("Geçersiz sayısal veri")
                s.append(f"{d:03d}")
                n -= 3
            if n == 2:
                d = akis.oku(7)
                s.append(f"{d:02d}")
            elif n == 1:
                s.append(str(akis.oku(4)))
            parcalar.append("".join(s))
        elif kip == 2:  # alfasayısal
            bayt_bosalt()
            n = akis.oku((9, 11, 13)[sinif])
            s = []
            while n >= 2:
                d = akis.oku(11)
                if d >= 45 * 45:
                    raise CozmeHatasi("Geçersiz alfasayısal veri")
                s.append(_ALFA[d // 45] + _ALFA[d % 45])
                n -= 2
            if n:
                d = akis.oku(6)
                if d >= 45:
                    raise CozmeHatasi("Geçersiz alfasayısal veri")
                s.append(_ALFA[d])
            parcalar.append("".join(s))
        elif kip == 4:  # bayt
            n = akis.oku((8, 16, 16)[sinif])
            for _ in range(n):
                bayt_tampon.append(akis.oku(8))
        elif kip == 8:  # kanji
            bayt_bosalt()
            n = akis.oku((8, 10, 12)[sinif])
            sj = bytearray()
            for _ in range(n):
                d = akis.oku(13)
                deger = (d // 0xC0) << 8 | (d % 0xC0)
                deger += 0x8140 if deger < 0x1F00 else 0xC140
                sj += bytes((deger >> 8, deger & 0xFF))
            parcalar.append(sj.decode("shift_jis", errors="replace"))
        elif kip == 7:  # ECI
            bayt_bosalt()
            ilk = akis.oku(8)
            if ilk & 0x80 == 0:
                eci = ilk
            elif ilk & 0xC0 == 0x80:
                eci = ((ilk & 0x3F) << 8) | akis.oku(8)
            else:
                eci = ((ilk & 0x1F) << 16) | akis.oku(16)
            kodlama = _ECI_KOD.get(eci)
        elif kip == 3:  # yapısal ekleme (çok parçalı QR): başlığı atla
            akis.oku(16)
        elif kip == 5:  # FNC1 birinci konum
            continue
        elif kip == 9:  # FNC1 ikinci konum
            akis.oku(8)
        else:
            raise CozmeHatasi(f"Bilinmeyen QR veri kipi: {kip}")
    bayt_bosalt()
    return "".join(parcalar)


def matris_coz(m: list) -> dict:
    """Bit matrisini çözer. {"metin", "surum", "seviye", "duzeltilen"} döner."""
    mat = Matris(m)
    if mat.boyut < 21 or (mat.boyut - 17) % 4:
        raise CozmeHatasi("Geçersiz QR boyutu")
    seviye, maske = mat.bicim_oku()
    surum = mat.surum_oku()
    if not 1 <= surum <= 40:
        raise CozmeHatasi("Geçersiz QR sürümü")
    kelimeler = kod_kelimeleri(mat, surum, maske)
    veri = []
    duzeltilen = 0
    for v, kw, ec in blok_ayir(kelimeler, surum, seviye):
        d, h = rs_duzelt(kw, ec)
        duzeltilen += h
        veri.extend(d[:v])
    return {"metin": veri_coz(veri, surum), "surum": surum, "seviye": seviye,
            "duzeltilen": duzeltilen}


def ayna(m: list) -> list:
    return [list(s) for s in zip(*m)]
