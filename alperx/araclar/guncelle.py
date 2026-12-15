"""Kendini güncelleme: `alperx guncelle`

AlperX `git clone` ile kurulduysa (kur.sh yöntemi, Termux dahil) depo kökünde
`git pull --ff-only` çalıştırır; yerel değişiklik varsa dokunmaz. pip ile
kurulduysa doğru pip komutunu gösterir.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

from .. import __version__
from ..cekirdek import R

DEPO = "https://github.com/YasuoBey32/AlperX"


def depo_koku(baslangic: str | None = None) -> str | None:
    """alperx paketinin bulunduğu git deposunun kökü (yoksa None)."""
    yol = os.path.abspath(baslangic or os.path.dirname(os.path.dirname(__file__)))
    while True:
        if os.path.isdir(os.path.join(yol, ".git")) or os.path.isfile(os.path.join(yol, ".git")):
            return yol
        ust = os.path.dirname(yol)
        if ust == yol:
            return None
        yol = ust


def _git(kok: str, *arg: str, zaman_asimi: int = 120) -> tuple[int, str]:
    try:
        c = subprocess.run(["git", "-C", kok, *arg], capture_output=True, timeout=zaman_asimi,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError) as h:
        return 1, str(h)
    return c.returncode, (c.stdout + c.stderr).decode("utf-8", errors="replace").strip()


def surum_oku(kok: str) -> str:
    try:
        with open(os.path.join(kok, "alperx", "__init__.py"), encoding="utf-8") as f:
            m = re.search(r'__version__\s*=\s*"([^"]+)"', f.read())
            return m.group(1) if m else "?"
    except OSError:
        return "?"


def pip_komutu() -> str:
    return f"{sys.executable} -m pip install -U git+{DEPO}"


def calistir(sadece_kontrol: bool = False, kok: str | None = None) -> int:
    print(f"\n{R.KALIN}⬆️  ALPERX GÜNCELLEME{R.SIFIRLA}  {R.GRI}kurulu sürüm: v{__version__}{R.SIFIRLA}\n")
    kok = kok or depo_koku()
    if not kok:
        print(f"  {R.SARI}AlperX bir git deposundan çalışmıyor (pip ile kurulmuş olabilir).{R.SIFIRLA}")
        print(f"  Güncellemek için:\n    {pip_komutu()}")
        print(f"  ya da yeniden kur:\n    git clone {DEPO} && cd AlperX && bash kur.sh\n")
        return 1
    if not shutil.which("git"):
        print(f"  {R.KIRMIZI}git bulunamadı.{R.SIFIRLA} Termux: pkg install git · Debian/Kali: sudo apt install git\n")
        return 1
    print(f"  {R.GRI}Depo: {kok}{R.SIFIRLA}")
    kod, dal = _git(kok, "rev-parse", "--abbrev-ref", "HEAD")
    dal = dal if kod == 0 else "main"
    kod, cikti = _git(kok, "fetch", "--quiet", "origin")
    if kod != 0:
        print(f"  {R.KIRMIZI}Uzak depoya ulaşılamadı:{R.SIFIRLA} {cikti[:200]}\n")
        return 1
    kod, sayi = _git(kok, "rev-list", "--count", f"HEAD..origin/{dal}")
    geride = int(sayi) if kod == 0 and sayi.isdigit() else 0
    if geride == 0:
        print(f"  {R.YESIL}✔ Zaten en güncel sürümdesin (v{__version__}).{R.SIFIRLA}\n")
        return 0
    _, gunluk = _git(kok, "log", "--oneline", "--no-decorate", "-n", "15", f"HEAD..origin/{dal}")
    print(f"  {R.SARI}{geride} yeni değişiklik var:{R.SIFIRLA}")
    for satir in gunluk.splitlines():
        print(f"    {R.GRI}•{R.SIFIRLA} {satir}")
    if sadece_kontrol:
        print(f"\n  Güncellemek için: {R.YESIL}alperx guncelle{R.SIFIRLA}\n")
        return 0
    _, durum = _git(kok, "status", "--porcelain", "--untracked-files=no")
    if durum.strip():
        print(f"\n  {R.KIRMIZI}Yerel değişikliklerin var; üzerine yazmamak için güncelleme durduruldu.{R.SIFIRLA}")
        print(f"  Değişiklikleri sakla ve tekrar dene:  git -C {kok} stash && alperx guncelle\n")
        return 1
    eski = surum_oku(kok)
    kod, cikti = _git(kok, "pull", "--ff-only", "--quiet", "origin", dal)
    if kod != 0:
        print(f"\n  {R.KIRMIZI}Güncelleme başarısız:{R.SIFIRLA} {cikti[:300]}\n")
        return 1
    yeni = surum_oku(kok)
    print(f"\n  {R.YESIL}✔ Güncellendi: v{eski} → v{yeni}{R.SIFIRLA}")
    print(f"  {R.GRI}Yeni özellikler için: alperx -h{R.SIFIRLA}\n")
    return 0
