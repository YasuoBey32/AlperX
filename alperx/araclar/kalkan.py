"""Sistem Kalkanı: kendi cihazını (Termux, Kali, Linux, macOS) denetler.

Hiçbir şeyi değiştirmez, sadece okur ve öneri verir. Sonuç aynı AA–FF karnesiyle puanlanır.
"""
from __future__ import annotations

import glob
import os
import platform
import re
import shutil
import stat
import subprocess

from ..cekirdek import Bulgu, TaramaSonucu, bilgi
from ..moduller.js_sir import DERLI, maskele

MODUL = "SİSTEM"
EV = os.path.expanduser("~")


def ortam() -> str:
    if os.path.isdir("/data/data/com.termux") or "com.termux" in os.environ.get("PREFIX", ""):
        return "Termux"
    if os.path.exists("/etc/os-release"):
        with open("/etc/os-release", encoding="utf-8", errors="ignore") as f:
            m = re.search(r'^PRETTY_NAME="?([^"\n]+)', f.read(), re.M)
            if m:
                return m.group(1)
    return platform.system()


def _komut(*a: str) -> str:
    if not shutil.which(a[0]):
        return ""
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=8).stdout
    except Exception:
        return ""


def dinleyen_portlar() -> list[tuple[str, int]]:
    """/proc/net/tcp(6) üzerinden dinlemedeki portlar (root gerekmez)."""
    sonuc = []
    for dosya in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            with open(dosya) as f:
                next(f)
                for satir in f:
                    p = satir.split()
                    if p[3] != "0A":  # LISTEN
                        continue
                    adres, port = p[1].rsplit(":", 1)
                    herkes = set(adres) == {"0"}
                    sonuc.append(("0.0.0.0" if herkes else "yerel", int(port, 16)))
        except (OSError, StopIteration):
            continue
    return sorted(set(sonuc))


def calistir(sonuc: TaramaSonucu) -> None:
    os_ad = ortam()
    termux = os_ad == "Termux"
    sonuc.veriler["sistem"] = {"ortam": os_ad, "cekirdek": platform.release(),
                               "python": platform.python_version()}
    bilgi(f"Ortam: {os_ad}  ·  Çekirdek: {platform.release()}  ·  Python {platform.python_version()}")

    # 1) Root ile çalışma
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        sonuc.ekle(Bulgu(MODUL, "ORTA", "Root kullanıcısı olarak çalışıyorsun",
                         "Root ile günlük kullanım, bir hatanın veya zararlının tüm sistemi ele geçirmesi demek.",
                         "Normal kullanıcı aç, gerektiğinde sudo kullan."))

    # 2) Dinleyen portlar
    portlar = dinleyen_portlar()
    disari = sorted({p for a, p in portlar if a == "0.0.0.0"})
    sonuc.veriler["sistem"]["dinleyen"] = portlar
    if portlar:
        bilgi(f"Dinlemedeki portlar: {', '.join(f'{p}({a})' for a, p in portlar[:12])}")
    for p in disari:
        sev = "YÜKSEK" if p in (21, 23, 3306, 5432, 6379, 27017, 9200, 5900, 3389) else "DÜŞÜK"
        sonuc.ekle(Bulgu(MODUL, sev, f"{p} portu tüm ağ arayüzlerinde dinliyor",
                         "Aynı Wi-Fi'daki herkes bu servise bağlanmayı deneyebilir.",
                         "Servisi sadece 127.0.0.1'e bağla veya güvenlik duvarıyla kısıtla."))

    # 3) SSH sunucu yapılandırması
    for yol in ("/etc/ssh/sshd_config", os.path.join(os.environ.get("PREFIX", "/usr"), "etc/ssh/sshd_config")):
        if not os.path.isfile(yol):
            continue
        try:
            with open(yol, encoding="utf-8", errors="ignore") as f:
                conf = f.read()
        except OSError:
            continue
        aktif = "\n".join(s for s in conf.splitlines() if s.strip() and not s.strip().startswith("#"))
        if re.search(r"^\s*PermitRootLogin\s+yes", aktif, re.I | re.M):
            sonuc.ekle(Bulgu(MODUL, "YÜKSEK", "SSH ile root girişi açık", oneri="PermitRootLogin no", kanit=yol))
        if not re.search(r"^\s*PasswordAuthentication\s+no", aktif, re.I | re.M):
            sonuc.ekle(Bulgu(MODUL, "ORTA", "SSH parola ile girişe izin veriyor",
                             "Parola girişi kaba kuvvet saldırılarına açıktır.",
                             "Anahtar tabanlı girişe geç: PasswordAuthentication no", kanit=yol))
        break

    # 4) ~/.ssh izinleri
    ssh = os.path.join(EV, ".ssh")
    if os.path.isdir(ssh):
        for anahtar in glob.glob(os.path.join(ssh, "id_*")):
            if anahtar.endswith(".pub"):
                continue
            mod = stat.S_IMODE(os.stat(anahtar).st_mode)
            if mod & 0o077:
                sonuc.ekle(Bulgu(MODUL, "YÜKSEK", f"Özel SSH anahtarının izinleri çok açık ({oct(mod)})",
                                 "Diğer kullanıcılar/uygulamalar özel anahtarını okuyabilir.",
                                 f"chmod 600 {anahtar}", anahtar))
            try:
                with open(anahtar, encoding="utf-8", errors="ignore") as f:
                    icerik = f.read(4000)
                if "ENCRYPTED" not in icerik and "bcrypt" not in icerik and "aes" not in icerik.lower():
                    sonuc.ekle(Bulgu(MODUL, "DÜŞÜK", "SSH anahtarı parola ile korunmuyor",
                                     "Cihaz çalınırsa anahtar doğrudan kullanılabilir.",
                                     f"ssh-keygen -p -f {anahtar}", anahtar))
            except OSError:
                pass

    # 5) Kabuk geçmişinde sızmış sırlar
    for g in (".bash_history", ".zsh_history", ".python_history", ".mysql_history", ".psql_history"):
        yol = os.path.join(EV, g)
        if not os.path.isfile(yol):
            continue
        try:
            with open(yol, encoding="utf-8", errors="ignore") as f:
                metin = f.read(5_000_000)
        except OSError:
            continue
        say = 0
        for ad, seviye, desen in DERLI:
            for m in desen.finditer(metin):
                say += 1
                sonuc.ekle(Bulgu(MODUL, seviye, f"Kabuk geçmişinde {ad}",
                                 "Komut geçmişi düz metin saklanır; telefona/PC'ye erişen herkes görür.",
                                 f"Anahtarı yenile ve {g} dosyasından sil.", f"{g} → {maskele(m.group(0))}"))
        parola = re.findall(r"(?:-p\s?\S{4,}|--password[= ]\S+|sshpass -p \S+|PASSWORD=\S+)", metin)
        if parola:
            sonuc.ekle(Bulgu(MODUL, "ORTA", f"{g} içinde komut satırına yazılmış {len(parola)} parola",
                             "Parolalar geçmiş dosyasında açık metin duruyor.",
                             "İlgili satırları sil; parolaları komut satırına yazmak yerine sorulmasını sağla.", g))

    # 6) .env ve anahtar dosyaları ev dizininde açıkta mı?
    for yol in glob.glob(os.path.join(EV, "**", ".env"), recursive=True)[:50]:
        if "/node_modules/" in yol or "/.git/" in yol:
            continue
        mod = stat.S_IMODE(os.stat(yol).st_mode)
        if mod & 0o004:
            sonuc.ekle(Bulgu(MODUL, "DÜŞÜK", ".env dosyası herkes tarafından okunabilir",
                             oneri=f"chmod 600 {yol}", kanit=yol))

    # 7) Termux'a özel
    if termux:
        if os.path.isdir(os.path.join(EV, "storage")):
            bilgi("Termux depolama izni açık (~/storage).")
        if _komut("pgrep", "sshd").strip():
            sonuc.ekle(Bulgu(MODUL, "ORTA", "Termux'ta SSH sunucusu (sshd) çalışıyor",
                             "Aynı ağdaki herkes 8022 portuna bağlanmayı deneyebilir.",
                             "İşin bitince 'pkill sshd' ile kapat; parola yerine anahtar kullan."))
    else:
        # 8) Güvenlik duvarı
        ufw = _komut("ufw", "status")
        if shutil.which("ufw") and "inactive" in ufw.lower():
            sonuc.ekle(Bulgu(MODUL, "ORTA", "UFW güvenlik duvarı kapalı",
                             oneri="sudo ufw default deny incoming && sudo ufw enable"))
        elif not shutil.which("ufw") and not shutil.which("firewalld") and not shutil.which("nft") \
                and platform.system() == "Linux":
            sonuc.ekle(Bulgu(MODUL, "DÜŞÜK", "Güvenlik duvarı aracı bulunamadı",
                             oneri="sudo apt install ufw && sudo ufw enable"))
        # 9) sudo NOPASSWD
        try:
            for yol in ["/etc/sudoers"] + glob.glob("/etc/sudoers.d/*"):
                with open(yol, encoding="utf-8", errors="ignore") as f:
                    if re.search(r"^[^#].*NOPASSWD:\s*ALL", f.read(), re.M):
                        sonuc.ekle(Bulgu(MODUL, "ORTA", "Parolasız sudo (NOPASSWD: ALL) tanımlı",
                                         "Kullanıcı hesabını ele geçiren, sistemi de ele geçirir.",
                                         "NOPASSWD satırını kaldır veya belirli komutlarla sınırla.", yol))
                        break
        except OSError:
            pass
        # 10) Kali varsayılan parola uyarısı / otomatik güncellemeler
        if "kali" in os_ad.lower() and os.path.isdir("/home/kali"):
            sonuc.ekle(Bulgu(MODUL, "BİLGİ", "Varsayılan 'kali' kullanıcısı mevcut",
                             "Varsayılan kali/kali parolasını değiştirdiğinden emin ol.", "passwd"))
        # 11) Herkese yazılabilir PATH dizinleri
        for d in os.environ.get("PATH", "").split(":"):
            if d and os.path.isdir(d) and stat.S_IMODE(os.stat(d).st_mode) & 0o002:
                sonuc.ekle(Bulgu(MODUL, "YÜKSEK", f"PATH içinde herkesin yazabildiği dizin: {d}",
                                 "Herhangi bir kullanıcı buraya sahte 'ls', 'sudo' koyabilir.",
                                 f"chmod o-w {d}"))

    # 12) Python paketleri: bilinen typosquat/zararlı adlar
    sahte = {"python3-dateutil", "jeIlyfish", "request", "urllib", "colourama", "python-sqlite",
             "openai-official", "discordpy-self", "pyautogui-lite"}
    try:
        from importlib import metadata
        kurulu = {d.metadata["Name"] for d in metadata.distributions() if d.metadata["Name"]}
        for ad in sorted(kurulu & sahte):
            sonuc.ekle(Bulgu(MODUL, "KRİTİK", f"Bilinen sahte/zararlı Python paketi kurulu: {ad}",
                             "Bu ad daha önce PyPI'da zararlı yazılım dağıtmak için kullanıldı.",
                             f"pip uninstall {ad} && şifrelerini değiştir."))
    except Exception:
        pass
