"""Saf Python görüntü okuyucular: PNG, JPEG (temel/baseline), PPM/PGM ve BMP.

QR çözücünün tek ihtiyacı gri tonlu bir piksel dizisidir; bu yüzden her biçim
doğrudan 0-255 arası parlaklık değerlerine (bytearray) çevrilir. Hiçbir harici
kütüphane (Pillow vb.) gerekmez; sadece zlib ve struct kullanılır.

Büyük fotoğraflar (ör. 12 MP telefon kamerası) Python'da yavaş çözülür. Bu
yüzden JPEG'de 2 milyon pikselden büyük resimler 1/8 ölçekte (yalnızca DC
katsayılarıyla) çözülür; QR tespiti için bu çözünürlük fazlasıyla yeterlidir.
"""
from __future__ import annotations

import math
import struct
import zlib


class GoruntuHatasi(Exception):
    """Desteklenmeyen ya da bozuk görüntü dosyası."""


class Gri:
    """Gri tonlu görüntü: g[y * gen + x] = parlaklık (0 siyah, 255 beyaz)."""

    __slots__ = ("gen", "yuk", "p")

    def __init__(self, gen: int, yuk: int, p: bytearray):
        if gen <= 0 or yuk <= 0 or len(p) != gen * yuk:
            raise GoruntuHatasi("Geçersiz görüntü boyutu")
        self.gen, self.yuk, self.p = gen, yuk, p

    def kucult(self, en_fazla: int) -> "Gri":
        """Uzun kenar en_fazla pikseli geçmeyecek şekilde kutu ortalamasıyla küçültür."""
        oran = max(self.gen, self.yuk) / en_fazla
        if oran <= 1:
            return self
        k = int(math.ceil(oran))
        ng, ny = self.gen // k, self.yuk // k
        cikti = bytearray(ng * ny)
        p, g = self.p, self.gen
        alan = k * k
        for y in range(ny):
            for x in range(ng):
                t = 0
                for dy in range(k):
                    bas = (y * k + dy) * g + x * k
                    t += sum(p[bas:bas + k])
                cikti[y * ng + x] = t // alan
        return Gri(ng, ny, cikti)


# ------------------------------------------------------------------ PNG
_PNG_IMZA = b"\x89PNG\r\n\x1a\n"


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def _filtre_coz(veri: bytes, gen: int, yuk: int, bpp: int, satir_bayt: int) -> list:
    """PNG satır filtrelerini (None, Sub, Up, Average, Paeth) geri alır."""
    satirlar = []
    onceki = bytearray(satir_bayt)
    konum = 0
    for _ in range(yuk):
        if konum >= len(veri):
            raise GoruntuHatasi("PNG verisi eksik")
        tur = veri[konum]
        satir = bytearray(veri[konum + 1:konum + 1 + satir_bayt])
        konum += 1 + satir_bayt
        if len(satir) < satir_bayt:
            satir.extend(bytes(satir_bayt - len(satir)))
        if tur == 1:
            for i in range(bpp, satir_bayt):
                satir[i] = (satir[i] + satir[i - bpp]) & 255
        elif tur == 2:
            for i in range(satir_bayt):
                satir[i] = (satir[i] + onceki[i]) & 255
        elif tur == 3:
            for i in range(satir_bayt):
                sol = satir[i - bpp] if i >= bpp else 0
                satir[i] = (satir[i] + ((sol + onceki[i]) >> 1)) & 255
        elif tur == 4:
            for i in range(satir_bayt):
                sol = satir[i - bpp] if i >= bpp else 0
                ust_sol = onceki[i - bpp] if i >= bpp else 0
                satir[i] = (satir[i] + _paeth(sol, onceki[i], ust_sol)) & 255
        elif tur != 0:
            raise GoruntuHatasi(f"Bilinmeyen PNG filtresi: {tur}")
        satirlar.append(satir)
        onceki = satir
    return satirlar


def _png_satir_gri(satir: bytearray, gen: int, renk: int, derinlik: int,
                   palet: list | None, saydam: dict) -> list:
    """Tek bir çözülmüş PNG satırını gri değer listesine çevirir (saydamlık beyaza karışır)."""
    if derinlik < 8:
        maske = (1 << derinlik) - 1
        orneklem = []
        for bayt in satir:
            for kay in range(8 - derinlik, -1, -derinlik):
                orneklem.append((bayt >> kay) & maske)
        orneklem = orneklem[:gen]
        if renk == 3:
            return [palet[v] if v < len(palet) else 255 for v in orneklem]
        olcek = 255 // maske
        return [v * olcek for v in orneklem]
    adim = 2 if derinlik == 16 else 1
    kanal = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[renk]
    d = satir[::adim] if adim == 2 else satir  # 16 bitte yüksek bayt yeterli
    cikti = []
    if renk == 0:
        return list(d[:gen])
    if renk == 3:
        return [palet[v] if v < len(palet) else 255 for v in d[:gen]]
    for x in range(gen):
        i = x * kanal
        if renk == 2:
            r, g, b = d[i], d[i + 1], d[i + 2]
            cikti.append((r * 299 + g * 587 + b * 114) // 1000)
        elif renk == 4:
            v, a = d[i], d[i + 1]
            cikti.append((v * a + 255 * (255 - a)) // 255)
        else:  # 6: RGBA
            r, g, b, a = d[i], d[i + 1], d[i + 2], d[i + 3]
            v = (r * 299 + g * 587 + b * 114) // 1000
            cikti.append((v * a + 255 * (255 - a)) // 255)
    return cikti


def png_oku(veri: bytes) -> Gri:
    if not veri.startswith(_PNG_IMZA):
        raise GoruntuHatasi("PNG imzası yok")
    konum = 8
    gen = yuk = derinlik = renk = gecmeli = None
    palet_rgb: list = []
    trns = b""
    idat = []
    while konum + 8 <= len(veri):
        uz, tur = struct.unpack(">I4s", veri[konum:konum + 8])
        govde = veri[konum + 8:konum + 8 + uz]
        konum += 12 + uz
        if tur == b"IHDR":
            gen, yuk, derinlik, renk, _, _, gecmeli = struct.unpack(">IIBBBBB", govde)
        elif tur == b"PLTE":
            palet_rgb = [tuple(govde[i:i + 3]) for i in range(0, len(govde) - 2, 3)]
        elif tur == b"tRNS":
            trns = govde
        elif tur == b"IDAT":
            idat.append(govde)
        elif tur == b"IEND":
            break
    if gen is None or not idat:
        raise GoruntuHatasi("PNG başlığı ya da veri bloğu eksik")
    if renk not in (0, 2, 3, 4, 6) or derinlik not in (1, 2, 4, 8, 16):
        raise GoruntuHatasi("Desteklenmeyen PNG renk türü")
    if gen * yuk > 40_000_000:
        raise GoruntuHatasi("Görüntü çok büyük")
    try:
        ham = zlib.decompress(b"".join(idat))
    except zlib.error as h:
        raise GoruntuHatasi(f"PNG sıkıştırması bozuk: {h}")
    palet = None
    if renk == 3:
        palet = []
        for i, (r, g, b) in enumerate(palet_rgb):
            a = trns[i] if i < len(trns) else 255
            v = (r * 299 + g * 587 + b * 114) // 1000
            palet.append((v * a + 255 * (255 - a)) // 255)
    kanal = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[renk]
    bit_piksel = kanal * derinlik
    bpp = max(1, bit_piksel // 8)
    p = bytearray(gen * yuk)

    def satir_bayt(g: int) -> int:
        return (g * bit_piksel + 7) // 8

    if not gecmeli:
        satirlar = _filtre_coz(ham, gen, yuk, bpp, satir_bayt(gen))
        for y, s in enumerate(satirlar):
            p[y * gen:(y + 1) * gen] = bytes(_png_satir_gri(s, gen, renk, derinlik, palet, {}))
        return Gri(gen, yuk, p)
    # Adam7 geçmeli PNG
    gecisler = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
    konum = 0
    for x0, y0, dx, dy in gecisler:
        gg = (gen - x0 + dx - 1) // dx
        yy = (yuk - y0 + dy - 1) // dy
        if gg <= 0 or yy <= 0:
            continue
        sb = satir_bayt(gg)
        parca = ham[konum:konum + yy * (sb + 1)]
        konum += yy * (sb + 1)
        for j, s in enumerate(_filtre_coz(parca, gg, yy, bpp, sb)):
            degerler = _png_satir_gri(s, gg, renk, derinlik, palet, {})
            y = y0 + j * dy
            for i, v in enumerate(degerler):
                p[y * gen + x0 + i * dx] = v
    return Gri(gen, yuk, p)


# ------------------------------------------------------------------ PPM / PGM / BMP
def pnm_oku(veri: bytes) -> Gri:
    """P5 (PGM) ve P6 (PPM) ikili biçimleri."""
    parcalar = []
    i = 0
    while len(parcalar) < 4:
        while i < len(veri) and veri[i:i + 1].isspace():
            i += 1
        if veri[i:i + 1] == b"#":
            while i < len(veri) and veri[i:i + 1] != b"\n":
                i += 1
            continue
        j = i
        while j < len(veri) and not veri[j:j + 1].isspace():
            j += 1
        parcalar.append(veri[i:j])
        i = j
    i += 1
    tur, gen, yuk, en_buyuk = parcalar[0], int(parcalar[1]), int(parcalar[2]), int(parcalar[3])
    if en_buyuk > 255:
        raise GoruntuHatasi("16 bit PNM desteklenmiyor")
    if tur == b"P5":
        return Gri(gen, yuk, bytearray(veri[i:i + gen * yuk]))
    if tur == b"P6":
        d = veri[i:i + gen * yuk * 3]
        return Gri(gen, yuk, bytearray((d[k] * 299 + d[k + 1] * 587 + d[k + 2] * 114) // 1000
                                       for k in range(0, len(d), 3)))
    raise GoruntuHatasi("Desteklenmeyen PNM türü")


def bmp_oku(veri: bytes) -> Gri:
    """Sıkıştırılmamış 24/32 bit ve paletli 8 bit BMP."""
    if veri[:2] != b"BM":
        raise GoruntuHatasi("BMP imzası yok")
    ofset = struct.unpack("<I", veri[10:14])[0]
    bas_uz = struct.unpack("<I", veri[14:18])[0]
    gen, yuk = struct.unpack("<ii", veri[18:26])
    bit = struct.unpack("<H", veri[28:30])[0]
    sikistirma = struct.unpack("<I", veri[30:34])[0]
    if sikistirma not in (0, 3) or bit not in (8, 24, 32):
        raise GoruntuHatasi("Desteklenmeyen BMP türü")
    asagidan = yuk > 0
    yuk = abs(yuk)
    palet = []
    if bit == 8:
        pb = 14 + bas_uz
        for k in range(256):
            b, g, r = veri[pb + 4 * k:pb + 4 * k + 3] or (0, 0, 0)
            palet.append((r * 299 + g * 587 + b * 114) // 1000)
    satir = ((gen * bit + 31) // 32) * 4
    p = bytearray(gen * yuk)
    adim = bit // 8
    for y in range(yuk):
        kaynak = ofset + (yuk - 1 - y if asagidan else y) * satir
        for x in range(gen):
            i = kaynak + x * adim
            if bit == 8:
                p[y * gen + x] = palet[veri[i]]
            else:
                b, g, r = veri[i], veri[i + 1], veri[i + 2]
                p[y * gen + x] = (r * 299 + g * 587 + b * 114) // 1000
    return Gri(gen, yuk, p)


# ------------------------------------------------------------------ JPEG (baseline)
_ZIGZAG = (0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48,
           41, 34, 27, 20, 13, 6, 7, 14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22,
           15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63)

# IDCT kosinüs tablosu: _COS[x][u] = C(u)/2 * cos((2x+1)uπ/16)
_COS = [[(math.sqrt(0.5) if u == 0 else 1.0) * 0.5 * math.cos((2 * x + 1) * u * math.pi / 16)
         for u in range(8)] for x in range(8)]


def _idct_blok(k: list) -> list:
    """8x8 ters ayrık kosinüs dönüşümü (satır-sütun ayrık). k: doğal sırada 64 katsayı."""
    ara = [0.0] * 64
    cos = _COS
    for v in range(8):  # her satırdaki (v) katsayılar üzerinden x yönünde
        satir = k[v * 8:v * 8 + 8]
        if not any(satir[1:]):
            dc = satir[0] * cos[0][0]
            for x in range(8):
                ara[v * 8 + x] = dc
            continue
        for x in range(8):
            c = cos[x]
            ara[v * 8 + x] = (satir[0] * c[0] + satir[1] * c[1] + satir[2] * c[2] + satir[3] * c[3] +
                              satir[4] * c[4] + satir[5] * c[5] + satir[6] * c[6] + satir[7] * c[7])
    cikti = [0] * 64
    for x in range(8):
        s0, s1, s2, s3, s4, s5, s6, s7 = (ara[x], ara[8 + x], ara[16 + x], ara[24 + x],
                                          ara[32 + x], ara[40 + x], ara[48 + x], ara[56 + x])
        for y in range(8):
            c = cos[y]
            v = (s0 * c[0] + s1 * c[1] + s2 * c[2] + s3 * c[3] + s4 * c[4] + s5 * c[5] +
                 s6 * c[6] + s7 * c[7]) + 128
            cikti[y * 8 + x] = 0 if v < 0 else 255 if v > 255 else int(v + 0.5)
    return cikti


class _Bitler:
    """Bayt doldurması (0xFF00) temizlenmiş tarama verisi için bit okuyucu."""

    __slots__ = ("d", "i", "acc", "n")

    def __init__(self, d: bytes):
        self.d, self.i, self.acc, self.n = d, 0, 0, 0

    def bak16(self) -> int:
        while self.n < 16:
            b = self.d[self.i] if self.i < len(self.d) else 0
            self.i += 1
            self.acc = (self.acc << 8) | b
            self.n += 8
        return (self.acc >> (self.n - 16)) & 0xFFFF

    def at(self, k: int) -> None:
        self.n -= k
        self.acc &= (1 << self.n) - 1

    def oku(self, k: int) -> int:
        if k == 0:
            return 0
        v = self.bak16() >> (16 - k)
        self.at(k)
        return v


def _huffman_tablo(sayilar: bytes, semboller: bytes) -> tuple:
    """16 bitlik doğrudan erişim tablosu: tablo[kod16] = (sembol, uzunluk)."""
    tablo = [None] * 65536
    kod = 0
    k = 0
    for uz in range(1, 17):
        for _ in range(sayilar[uz - 1]):
            if k >= len(semboller):
                break
            bas = kod << (16 - uz)
            bit = (semboller[k], uz)
            for j in range(bas, bas + (1 << (16 - uz))):
                tablo[j] = bit
            kod += 1
            k += 1
        kod <<= 1
    return tuple(tablo)


def _ext(v: int, s: int) -> int:
    return v - (1 << s) + 1 if v < (1 << (s - 1)) else v


def jpeg_oku(veri: bytes, sadece_dc: bool | None = None) -> Gri:
    if veri[:2] != b"\xff\xd8":
        raise GoruntuHatasi("JPEG imzası yok")
    nicem: dict = {}
    huff_dc: dict = {}
    huff_ac: dict = {}
    bilesenler: list = []
    gen = yuk = 0
    dri = 0
    i = 2
    cikti = None
    while i < len(veri):
        if veri[i] != 0xFF:
            i += 1
            continue
        isaret = veri[i + 1]
        i += 2
        if isaret in (0xD8, 0x01) or 0xD0 <= isaret <= 0xD7:
            continue
        if isaret == 0xD9:
            break
        uz = struct.unpack(">H", veri[i:i + 2])[0]
        seg = veri[i + 2:i + uz]
        i += uz
        if isaret == 0xDB:
            j = 0
            while j < len(seg):
                pq, tq = seg[j] >> 4, seg[j] & 15
                if pq:
                    tab = struct.unpack(">64H", seg[j + 1:j + 129])
                    j += 129
                else:
                    tab = tuple(seg[j + 1:j + 65])
                    j += 65
                dogal = [0] * 64
                for z in range(64):
                    dogal[_ZIGZAG[z]] = tab[z]
                nicem[tq] = dogal
        elif isaret in (0xC0, 0xC1):
            yuk, gen = struct.unpack(">HH", seg[1:5])
            n = seg[5]
            for k in range(n):
                kid, hv, tq = seg[6 + 3 * k], seg[7 + 3 * k], seg[8 + 3 * k]
                bilesenler.append({"id": kid, "h": hv >> 4, "v": hv & 15, "tq": tq})
        elif isaret in (0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            raise GoruntuHatasi("Progresif/kayıpsız JPEG desteklenmiyor (ekran görüntüsü PNG'si "
                                "kullan ya da zbarimg kur)")
        elif isaret == 0xC4:
            j = 0
            while j < len(seg):
                tc, th = seg[j] >> 4, seg[j] & 15
                sayilar = seg[j + 1:j + 17]
                toplam = sum(sayilar)
                semboller = seg[j + 17:j + 17 + toplam]
                (huff_ac if tc else huff_dc)[th] = _huffman_tablo(sayilar, semboller)
                j += 17 + toplam
        elif isaret == 0xDD:
            dri = struct.unpack(">H", seg[:2])[0]
        elif isaret == 0xDA:
            if not bilesenler:
                raise GoruntuHatasi("JPEG çerçeve başlığı yok")
            ns = seg[0]
            tarama = []
            for k in range(ns):
                cid, t = seg[1 + 2 * k], seg[2 + 2 * k]
                b = next(b for b in bilesenler if b["id"] == cid)
                tarama.append((b, t >> 4, t & 15))
            # Tarama verisini RST işaretlerine göre parçala, bayt doldurmasını kaldır
            parcalar = []
            simdiki = bytearray()
            j = i
            while j < len(veri):
                b = veri[j]
                if b == 0xFF:
                    s = veri[j + 1] if j + 1 < len(veri) else 0xD9
                    if s == 0x00:
                        simdiki.append(0xFF)
                        j += 2
                        continue
                    if 0xD0 <= s <= 0xD7:
                        parcalar.append(bytes(simdiki))
                        simdiki = bytearray()
                        j += 2
                        continue
                    if s == 0xFF:
                        j += 1
                        continue
                    break
                simdiki.append(b)
                j += 1
            parcalar.append(bytes(simdiki))
            i = j
            cikti = _jpeg_tarama(gen, yuk, bilesenler, tarama, parcalar, dri, nicem,
                                 huff_dc, huff_ac, sadece_dc)
            break  # temel JPEG'de tek tarama vardır; parlaklık için yeterli
    if cikti is None:
        raise GoruntuHatasi("JPEG görüntü verisi bulunamadı")
    return cikti


def _jpeg_tarama(gen, yuk, bilesenler, tarama, parcalar, dri, nicem, huff_dc, huff_ac, sadece_dc):
    hmax = max(b["h"] for b in bilesenler)
    vmax = max(b["v"] for b in bilesenler)
    mcu_x = (gen + 8 * hmax - 1) // (8 * hmax)
    mcu_y = (yuk + 8 * vmax - 1) // (8 * vmax)
    if sadece_dc is None:
        sadece_dc = gen * yuk > 2_000_000
    yb = bilesenler[0]  # parlaklık (Y)
    if len(tarama) != len(bilesenler) and tarama[0][0] is not yb:
        raise GoruntuHatasi("Bileşen ayrık tarama desteklenmiyor")
    olcek = 1 if sadece_dc else 8
    yb_gen = mcu_x * yb["h"] * olcek
    yb_yuk = mcu_y * yb["v"] * olcek
    tampon = bytearray(yb_gen * yb_yuk)
    tek = len(tarama) == 1
    if tek:  # ayrık (non-interleaved) tek bileşen: blok sırası doğrudan
        bx_say = (gen * yb["h"] // hmax + 7) // 8
        by_say = (yuk * yb["v"] // vmax + 7) // 8
    toplam_mcu = (bx_say * by_say) if tek else mcu_x * mcu_y
    parca_i = 0
    bit = _Bitler(parcalar[0])
    onceki_dc = {id(b): 0 for b, _, _ in tarama}
    for m in range(toplam_mcu):
        if dri and m and m % dri == 0:
            parca_i += 1
            bit = _Bitler(parcalar[parca_i] if parca_i < len(parcalar) else b"")
            for k in onceki_dc:
                onceki_dc[k] = 0
        for b, td, ta in tarama:
            q = nicem.get(b["tq"]) or [1] * 64
            dc_t, ac_t = huff_dc.get(td), huff_ac.get(ta)
            if dc_t is None or ac_t is None:
                raise GoruntuHatasi("JPEG Huffman tablosu eksik")
            bloklar = 1 if tek else b["h"] * b["v"]
            for blk in range(bloklar):
                # DC
                g = dc_t[bit.bak16()]
                if g is None:
                    raise GoruntuHatasi("JPEG verisi bozuk (DC)")
                bit.at(g[1])
                s = g[0]
                fark = _ext(bit.oku(s), s) if s else 0
                dc = onceki_dc[id(b)] + fark
                onceki_dc[id(b)] = dc
                y_mi = b is yb
                katsayi = [0] * 64 if (y_mi and not sadece_dc) else None
                if katsayi is not None:
                    katsayi[0] = dc * q[0]
                # AC
                k = 1
                while k < 64:
                    g = ac_t[bit.bak16()]
                    if g is None:
                        raise GoruntuHatasi("JPEG verisi bozuk (AC)")
                    bit.at(g[1])
                    rs = g[0]
                    r, s = rs >> 4, rs & 15
                    if s == 0:
                        if r == 15:
                            k += 16
                            continue
                        break
                    k += r
                    v = _ext(bit.oku(s), s)
                    if katsayi is not None and k < 64:
                        z = _ZIGZAG[k]
                        katsayi[z] = v * q[z]
                    k += 1
                if not y_mi:
                    continue
                if tek:
                    bx, by = m % bx_say, m // bx_say
                else:
                    bx = (m % mcu_x) * b["h"] + blk % b["h"]
                    by = (m // mcu_x) * b["v"] + blk // b["h"]
                if sadece_dc:
                    v = int(dc * q[0] / 8 + 128.5)
                    tampon[by * yb_gen + bx] = 0 if v < 0 else 255 if v > 255 else v
                else:
                    piks = _idct_blok(katsayi)
                    for yy in range(8):
                        bas = (by * 8 + yy) * yb_gen + bx * 8
                        tampon[bas:bas + 8] = bytes(piks[yy * 8:yy * 8 + 8])
    # Y bileşeninin gerçek boyutuna kırp
    gercek_g = (gen * yb["h"] // hmax + olcek - 1) // olcek if sadece_dc else gen * yb["h"] // hmax
    gercek_y = (yuk * yb["v"] // vmax + olcek - 1) // olcek if sadece_dc else yuk * yb["v"] // vmax
    gercek_g, gercek_y = max(1, min(gercek_g, yb_gen)), max(1, min(gercek_y, yb_yuk))
    p = bytearray(gercek_g * gercek_y)
    for y in range(gercek_y):
        p[y * gercek_g:(y + 1) * gercek_g] = tampon[y * yb_gen:y * yb_gen + gercek_g]
    return Gri(gercek_g, gercek_y, p)


# ------------------------------------------------------------------ giriş noktası
def oku(veri: bytes) -> Gri:
    """Biçimi imzasından tanıyıp gri görüntü döndürür."""
    if veri.startswith(_PNG_IMZA):
        return png_oku(veri)
    if veri[:2] == b"\xff\xd8":
        return jpeg_oku(veri)
    if veri[:2] in (b"P5", b"P6"):
        return pnm_oku(veri)
    if veri[:2] == b"BM":
        return bmp_oku(veri)
    if veri[:4] == b"RIFF" and veri[8:12] == b"WEBP":
        raise GoruntuHatasi("WEBP desteklenmiyor; PNG ya da JPEG olarak kaydet")
    if veri[4:12] in (b"ftypheic", b"ftypmif1", b"ftypheix"):
        raise GoruntuHatasi("HEIC desteklenmiyor; PNG ya da JPEG olarak kaydet")
    raise GoruntuHatasi("Tanınmayan görüntü biçimi (PNG, JPEG, BMP, PPM/PGM desteklenir)")


def dosya_oku(yol: str) -> Gri:
    with open(yol, "rb") as f:
        return oku(f.read())
