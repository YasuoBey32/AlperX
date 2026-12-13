<div align="center">

```
 █████╗ ██╗     ██████╗ ███████╗██████╗ ██╗  ██╗
██╔══██╗██║     ██╔══██╗██╔════╝██╔══██╗╚██╗██╔╝
███████║██║     ██████╔╝█████╗  ██████╔╝ ╚███╔╝
██╔══██║██║     ██╔═══╝ ██╔══╝  ██╔══██╗ ██╔██╗
██║  ██║███████╗██║     ███████╗██║  ██║██╔╝ ██╗
╚═╝  ╚═╝╚══════╝╚═╝     ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝
```

### Türkiye'nin siber güvenlik çakısı

**Dolandırıcı linki yakala · Şifren sızdı mı öğren · Cihazını denetle · Siteni saldırgandan önce tara**

![Sürüm](https://img.shields.io/badge/sürüm-2.0.0-22c55e)
![Python](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)
![Termux](https://img.shields.io/badge/Termux-destekli-000000?logo=android&logoColor=white)
![Kali](https://img.shields.io/badge/Kali%20Linux-destekli-557C94?logo=kalilinux&logoColor=white)
![Bağımlılık](https://img.shields.io/badge/bağımlılık-sıfır-22c55e)
![Testler](https://github.com/YasuoBey32/AlperX/actions/workflows/test.yml/badge.svg)
![Lisans](https://img.shields.io/badge/lisans-MIT-blue)

</div>

---

## 🛡️ AlperX nedir?

**AlperX**, hem sıradan kullanıcının hem de güvenlik uzmanının işine yarayan, tamamen **Türkçe**,
**sıfır bağımlılıklı** bir siber güvenlik aracıdır. Telefonunda (Termux) da, Kali'de de aynı şekilde çalışır.

| Kimin için? | Ne yapar? |
|---|---|
| 👵 **Herkes** | "PTT'de kargonuz bekliyor" SMS'indeki link dolandırıcı mı? Şifrem sızdırılmış mı? Telefonum güvende mi? |
| 🧑‍💼 **Site sahipleri** | Siteni 9 modülle tarar, açıkları Türkçe açıklar, **AA–FF harf notlu güvenlik karnesi** verir. |
| 🕵️ **Güvenlikçiler & bug bounty** | Alt alan keşfi, ele geçirme radarı, JS'te sızmış anahtar avı, port gözcüsü, SARIF/Markdown rapor, 7/24 nöbet. |

> "Alp Er" eski Türkçede *cesur savaşçı* demektir. AlperX, dijital hayatını savunan Alp Er'in keşif kulesidir.

## 🧰 Araçlar

### 🔗 Link Dedektifi — `alperx link`
SMS, WhatsApp veya e-postayla gelen linki **tıklamadan** analiz eder. Türkiye'deki dolandırıcılık
kalıplarına göre eğitildi: sahte **e-Devlet**, sahte **PTT/Yurtiçi/Aras kargo**, sahte **banka**
(Ziraat, Garanti, İş Bankası…), sahte **HGS/OGS cezası**, sahte **Trendyol/Hepsiburada** kampanyası.

- 30+ marka (e-Devlet, kargo, banka, e-ticaret, operatör) için taklit tespiti (yazım hatası, `turkiye-gov-tr` gibi tireli taklitler)
- **Punycode / homograf** saldırıları (`trendyìl.com` gibi görünmez taklitler)
- Alan adı yaşı (RDAP): 3 günlük alan adı = kırmızı bayrak
- Riskli uzantılar (`.xyz`, `.top`, `.icu`…), link kısaltıcılar, IP adresli linkler, `@` hilesi
- Tuzak kelimeler: *ödeme, iade, kargo, gümrük, doğrula, askıda, çekiliş…*
- `--takip` ile yönlendirme zincirini izler

```
$ alperx link "http://ptt-kargo-teslimat.top/odeme"

🔗 LİNK DEDEKTİFİ  http://ptt-kargo-teslimat.top/odeme
  Risk: ███████████████████░ 98/100
  Karar: DOLANDIRICI OLABİLİR

  ! Şifresiz bağlantı (HTTPS değil)
  ! Dolandırıcıların sık kullandığı uzantı: .top
  ✘ 'ptt.gov.tr' markasını taklit ediyor ama resmi alan adı değil
  ! Tuzak kelimeler: kargo, odeme, teslimat
  ! Marka taklidi + tuzak kelime: klasik oltalama (phishing) kalıbı
```

### 🔐 Şifre Kalkanı — `alperx sifre`
Şifren **asla internete gönderilmez**. Have I Been Pwned'ın *k-anonimlik* yöntemiyle sadece
SHA-1 özetinin ilk 5 karakteri gider; eşleşme senin cihazında yapılır.

- Kaç kez sızdırıldığını gösterir (milyarlarca şifrelik veri seti)
- Türkiye'ye özel zayıf kalıpları yakalar: *galatasaray, fenerbahce, 1905, 1907, askim, sifre…*
- Gerçekçi kırılma süresi tahmini
- `alperx sifre --uret --kelime 4` → `Kartal-Yakut-Pusula-Bozkurt-42` gibi güçlü ama akılda kalan şifre

### 🛡️ Sistem Kalkanı — `alperx kalkan`
Kendi cihazını (Termux, Kali, Linux) denetler ve karne verir. Hiçbir şeyi değiştirmez.

- Tüm ağa açık dinleyen portlar (`/proc/net/tcp`, root gerekmez)
- SSH: root girişi, parola girişi, özel anahtar izinleri, parolasız anahtarlar
- `.bash_history` içinde unutulmuş **API anahtarları ve parolalar**
- Güvenlik duvarı, `sudo NOPASSWD`, herkesin yazabildiği PATH dizinleri
- Termux'ta açık kalmış `sshd`, bilinen sahte/zararlı Python paketleri

### 🎯 Saldırı Yüzeyi Taraması — `alperx tara`
Bir saldırganın hedefe girmeden önce baktığı her şey, 9 modülde, saniyeler içinde:

| Kod | Modül | Tür | Ne yapar? |
|---|---|---|---|
| `dns` | DNS & E-posta | pasif | SPF, DMARC, DNSSEC, CAA. Sahte e-posta riskini bulur. |
| `alt` | Alt Alan Keşfi | pasif | Sertifika Şeffaflık kayıtlarından alt alanlar; `dev`, `admin`, `staging` işaretlenir. |
| `takeover` | **Ele Geçirme Radarı** | pasif | Sahipsiz CNAME'ler (GitHub Pages, Heroku, S3, Azure, Vercel… 20+ servis). |
| `tls` | TLS Kalkanı | hafif | Sertifika geçerliliği, kalan gün, TLS 1.0/1.1. |
| `http` | HTTP Zırhı | hafif | HSTS, CSP, clickjacking, çerez bayrakları, sürüm sızıntısı, CORS. |
| `tekno` | Teknoloji Parmak İzi | hafif | 35+ imza: CMS, framework, CDN/WAF, Türk e-ticaret altyapıları; eski jQuery/WordPress uyarısı. |
| `js` | **JS Sır Avcısı** | hafif | JavaScript dosyalarında AWS, Stripe, GitHub, OpenAI, Telegram anahtarları (maskeli raporlanır). |
| `port` | Port Gözcüsü | aktif | 28 kritik port paralel yoklanır: Redis, MongoDB, Elasticsearch, Docker API, RDP… |
| `ifsa` | İfşa Avcısı | aktif | `.git`, `.env`, `backup.sql`, `.htpasswd`; içerik imzasıyla doğrular, sahte alarm vermez. |

### 🖥️ Web Paneli — `alperx panel`
Komut satırı sevmeyenler için. Telefonun tarayıcısında `http://127.0.0.1:8484`:
tarama başlat, tüm hedeflerin **not geçmişini grafikle** gör, link ve şifre kontrol et.
CSRF korumalı, sadece cihazın kendisinden erişilir.

### 📡 Nöbetçi — `alperx nobet`
Siteni 7/24 izler. Yeni bir açık, yeni bir alt alan adı ya da karne değişikliği olursa **Telegram'dan** haber verir.

```bash
export ALPERX_TG_TOKEN="123456:ABC..."   # @BotFather'dan
export ALPERX_TG_CHAT="123456789"
termux-wake-lock                          # Termux: telefon kilitliyken de çalışsın
alperx nobet ornek.com --onay --aralik 6s
```

### ⏳ Zaman Makinesi — `alperx zaman`
İki taramayı karşılaştırır: ne düzeldi, ne yeni çıktı, hangi alt alan adı yeni doğdu.

## 🎓 Güvenlik Karnesi

Her bulgu seviyesine göre puan düşürür (Kritik 25, Yüksek 12, Orta 6, Düşük 2), aynı seviyeden çok bulgu
azalan oranda düşürür. **Tek bir kritik bulgu bile notu en fazla DC'ye sınırlar.**

| Not | Puan | Anlamı |
|---|---|---|
| AA | 90+ | Pekiyi. Saldırgan burada pek bir şey bulamaz. |
| BA / BB | 80–89 | İyi. Temel savunma yerinde. |
| CB / CC | 70–79 | Orta. Kolay düzeltilecek açıklar var. |
| DC / DD | 50–69 | Zayıf. Hızla müdahale edilmeli. |
| FF | <50 | Kaldı. Kapı ardına kadar açık. |

Raporlar: **HTML** (hacker temalı, telefonda açılır), **JSON**, **Markdown** (`-c md`), **SARIF** (`-c sarif`, GitHub Code Scanning).
Örnekler [`ornekler/`](ornekler/) klasöründe.

## 📦 Kurulum

### Termux (Android)
```bash
pkg install git python -y
git clone https://github.com/YasuoBey32/AlperX
cd AlperX && bash kur.sh
alperx
```

### Kali Linux / Debian / Ubuntu
```bash
git clone https://github.com/YasuoBey32/AlperX
cd AlperX && sudo bash kur.sh
alperx
```

### pip ile
```bash
pip install git+https://github.com/YasuoBey32/AlperX
```

## 🚀 Komutlar

```bash
alperx                                        # etkileşimli hacker menüsü
alperx link <url> [--takip] [--json]          # şüpheli link analizi
alperx sifre                                  # şifre sızıntı + güç kontrolü
alperx sifre --uret [--kelime 4]              # güçlü şifre üret
alperx kalkan                                 # bu cihazın güvenlik denetimi
alperx tara ornek.com --onay                  # 9 modüllü tam tarama
alperx tara ornek.com --onay --hayalet        # sadece pasif, hedefe paket gitmez
alperx tara -l hedefler.txt --onay            # toplu tarama + sıralı sonuç tablosu
alperx tara ornek.com --onay -c md sarif      # ek rapor biçimleri
alperx tara ornek.com --onay --esik BB        # CI: karne BB altındaysa çıkış kodu 2
alperx panel                                  # web paneli (127.0.0.1:8484)
alperx nobet ornek.com --onay --aralik 6s     # 7/24 izleme + Telegram
alperx zaman eski.json yeni.json              # iki taramayı karşılaştır
```

### GitHub Actions'ta güvenlik kapısı
```yaml
- run: pip install git+https://github.com/YasuoBey32/AlperX
- run: alperx tara ${{ vars.SITE }} --onay --hayalet -c sarif --esik BB
```

## 🧩 Mimari

```
alperx/
├── cli.py            komut satırı + etkileşimli menü
├── cekirdek.py       HTTP, DNS-over-HTTPS, renkler, Bulgu modeli
├── karne.py          AA–FF puanlama
├── rapor.py          HTML + JSON karne
├── cikti.py          Markdown + SARIF
├── zaman.py          zaman makinesi
├── moduller/         9 web keşif modülü (eklenti mantığı)
└── araclar/          link · sifre · kalkan · panel · nobet
```

Yeni modül yazmak 20 satır sürer, bkz. [CONTRIBUTING.md](CONTRIBUTING.md).

## 🗺️ Yol haritası

- [ ] Telegram botu olarak çalışma: bota link at, analiz gelsin
- [ ] KVKK uyum denetimi (çerez bandı, aydınlatma metni, yurt dışı aktarım)
- [ ] CVE eşleştirme (OSV.dev) ile tespit edilen sürümlere açık listesi
- [ ] QR kod dolandırıcılığı: fotoğraftaki QR'ın linkini analiz et
- [ ] APK analizi: Android uygulamasının izinleri ve gömülü anahtarları

## ⚠️ Yasal uyarı

Web tarama özellikleri **yalnızca sahibi olduğunuz veya yazılı izin aldığınız** sistemlerde
kullanılmak üzere, savunma ve eğitim amacıyla geliştirilmiştir. İzinsiz tarama **5237 sayılı
TCK m.243–244** kapsamında suç teşkil edebilir; bu yüzden her tarama `--onay` ile açık yetki beyanı ister.
Link Dedektifi ve Şifre Kalkanı herkes tarafından serbestçe kullanılabilir.

## 👨‍💻 Geliştirici

**Eren Yılmaz** · [@YasuoBey32](https://github.com/YasuoBey32)

Beğendiysen ⭐ bırak, dolandırıcılıktan korunması gereken birine gönder.

## 📄 Lisans

[MIT](LICENSE) © 2026 Eren Yılmaz
