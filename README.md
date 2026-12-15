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

**Dolandırıcı linki yakala · QR tuzağını çöz · Şifren sızdı mı öğren · Cihazını denetle · Siteni saldırgandan önce tara**

![Sürüm](https://img.shields.io/badge/sürüm-3.0.0-22c55e)
![Python](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)
![Termux](https://img.shields.io/badge/Termux-destekli-000000?logo=android&logoColor=white)
![Kali](https://img.shields.io/badge/Kali%20Linux-destekli-557C94?logo=kalilinux&logoColor=white)
![Bağımlılık](https://img.shields.io/badge/bağımlılık-sıfır-22c55e)
![Testler](https://github.com/YasuoBey32/AlperX/actions/workflows/test.yml/badge.svg)
![Telegram](https://img.shields.io/badge/Telegram-bot-26A5E4?logo=telegram&logoColor=white)
![CVE](https://img.shields.io/badge/CVE-OSV.dev-ef4444)
![Lisans](https://img.shields.io/badge/lisans-MIT-blue)

</div>

---

## 🛡️ AlperX nedir?

**AlperX**, hem sıradan kullanıcının hem de güvenlik uzmanının işine yarayan, tamamen **Türkçe**,
**sıfır bağımlılıklı** bir siber güvenlik aracıdır. Telefonunda (Termux) da, Kali'de de aynı şekilde çalışır.

| Kimin için? | Ne yapar? |
|---|---|
| 👵 **Herkes** | "PTT'de kargonuz bekliyor" SMS'indeki link dolandırıcı mı? Otoparktaki QR sahte mi? Şifrem sızdırılmış mı? Telefonum güvende mi? Hepsi **Telegram botundan** da. |
| 🧑‍💼 **Site sahipleri** | Siteni 9 modülle tarar, eski kütüphanelerin **CVE'lerini** listeler, açıkları Türkçe açıklar, **AA–FF harf notlu güvenlik karnesi** verir. |
| 🕵️ **Güvenlikçiler & bug bounty** | Alt alan keşfi, ele geçirme radarı, JS'te sızmış anahtar avı, port gözcüsü, SARIF/Markdown rapor, 7/24 nöbet. |

> "Alp Er" eski Türkçede *cesur savaşçı* demektir. AlperX, dijital hayatını savunan Alp Er'in keşif kulesidir.

## ✨ v3.0.0'da neler yeni?

| Yenilik | Komut | Ne işe yarar? |
|---|---|---|
| 🤖 **Telegram botu** | `alperx bot` | Bota link ya da QR fotoğrafı at, analiz gelsin. Sunucu/alan adı gerekmez (long-polling), Termux'ta çalışır. |
| 📷 **QR dolandırıcılığı (quishing)** | `alperx qr foto.jpg` | **Saf Python QR çözücü** (Pillow/zbar/OpenCV gerekmez): PNG, JPEG, BMP, PPM/PGM; sürüm 1–40, eğik fotoğraf, ters renkli QR. |
| 🧬 **CVE eşleştirme** | `alperx tara` (tekno) | Sürümü tespit edilen 15 bileşen (jQuery, Bootstrap, AngularJS, nginx, PHP, WordPress, OpenSSL…) OSV.dev'de sorgulanır; CVE + düzeltilmiş sürüm. |
| 🛡️ **USOM yeni API + OpenPhish** | `alperx link` | Siber Güvenlik Başkanlığı'nın (eski USOM) yeni JSON API'si canlı sorgulanır, OpenPhish beslemesiyle birlikte çevrimdışı önbelleğe alınır. |
| 🔎 **Filtreli HTML rapor** | — | Seviye düğmeleri, anlık arama, tümünü aç/kapat; CSP uyumlu, dış kaynak yok. |
| 🕘 **Link geçmişi** | `alperx link --gecmis` | Son 100 analiz cihazında (`~/.alperx/`, 0600 izinli) saklanır. |
| ⬆️ **Kendini güncelleme** | `alperx guncelle` | `git pull --ff-only`; yerel değişikliğe dokunmaz, pip kurulumunda doğru komutu söyler. |

## 🧰 Araçlar

### 🔗 Link Dedektifi — `alperx link`
SMS, WhatsApp veya e-postayla gelen linki **tıklamadan** analiz eder. Türkiye'deki dolandırıcılık
kalıplarına göre eğitildi: sahte **e-Devlet**, sahte **PTT/Yurtiçi/Aras kargo**, sahte **banka**
(Ziraat, Garanti, İş Bankası…), sahte **HGS/OGS cezası**, sahte **Trendyol/Hepsiburada** kampanyası.

- 30+ marka (e-Devlet, kargo, banka, e-ticaret, operatör) için taklit tespiti (yazım hatası, `turkiye-gov-tr` gibi tireli taklitler)
- **Punycode / homograf** saldırıları (`trendyìl.com` gibi görünmez taklitler)
- Alan adı yaşı (RDAP): 3 günlük alan adı = kırmızı bayrak
- **USOM zararlı bağlantı listesi** (siberguvenlik.gov.tr yeni API, 480 binden fazla kayıt canlı sorgu) ve **OpenPhish** beslemesi; 24 saat önbellek, ağ yokken de eşleşir
- Riskli uzantılar (`.xyz`, `.top`, `.icu`…), link kısaltıcılar, IP adresli linkler, `@` hilesi
- Tuzak kelimeler: *ödeme, iade, kargo, gümrük, doğrula, askıda, çekiliş…*
- `--takip` ile yönlendirme zincirini izler, `--cevrimdisi` ile ağa hiç çıkmaz, `--gecmis` ile son analizleri listeler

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

USOM listesindeki gerçek bir oltalama alanıyla (canlı çıktı):

```
$ alperx link "https://turkiye-gov.sbs/giris"

🔗 LİNK DEDEKTİFİ  https://turkiye-gov.sbs/giris
  Risk: ████████████████████ 100/100
  Karar: DOLANDIRICI OLABİLİR

  ! Dolandırıcıların sık kullandığı uzantı: .sbs
  ✘ 'turkiye.gov.tr' markasını taklit ediyor ama resmi alan adı değil
  ! Tuzak kelimeler: giris
  ! Marka taklidi + tuzak kelime: klasik oltalama (phishing) kalıbı
  ✘ USOM zararlı bağlantı listesinde: Bankacılık oltalaması (turkiye-gov.sbs, 2026-09-22)

  Zararlı bağlantı listeleri (USOM, OpenPhish): LİSTEDE!
```

### 📷 QR Analizi — `alperx qr`
Otopark makinesine yapıştırılmış sahte ödeme QR'ı, "kargonuz teslim edilemedi" QR'ı, sahte menü QR'ı…
Fotoğrafı ver, AlperX QR'ı çözer, içeriğin türünü açıklar, içindeki linki Link Dedektifi'ne gönderir.

- **Sıfır bağımlılık**: AlperX'in kendi QR çözücüsü (`alperx/qrcoz/`): PNG, JPEG (temel), BMP, PPM/PGM okuyucu,
  uyarlamalı + Otsu eşikleme, bulucu desen arama, perspektif düzeltme, Reed–Solomon hata düzeltme,
  sürüm 1–40, tüm hata düzeltme seviyeleri, sayısal/alfasayısal/bayt/kanji kipleri, ECI (UTF-8)
- Sistemde `zbarimg` varsa önce o denenir (`--dahili` ile doğrudan saf Python çözücü)
- İçerik türleri: web linki, Wi-Fi ağı, telefon/SMS başlatan QR, e-posta, kartvizit, 2FA anahtarı,
  kripto cüzdan adresi, **TR Karekod / EMV ödeme QR'ı** (alıcı, tutar, para birimi)
- Fotoğraf yoksa içeriği `--metin` ile ver

```
$ alperx qr ornekler/ornek-qr.png --cevrimdisi

📷 QR ANALİZİ  AlperX dahili çözücü
  İçerik : https://ptt-kargo-teslimat.top/odeme
  Tür    : Web bağlantısı

🔗 LİNK DEDEKTİFİ  https://ptt-kargo-teslimat.top/odeme
  Risk: █████████████████░░░ 88/100
  Karar: DOLANDIRICI OLABİLİR
```

### 🤖 Telegram Botu — `alperx bot`
Aileni de koru: bot'u bir kez kur, annen babası şüpheli SMS'i bota iletsin.

```bash
export ALPERX_TG_TOKEN="123456:ABC..."   # @BotFather'dan
export ALPERX_TG_IZINLI="123456789"      # /tara kullanabilecek sohbetler (isteğe bağlı)
termux-wake-lock                          # Termux: telefon kilitliyken de çalışsın
alperx bot --kontrol                      # token doğru mu?
alperx bot
```

| Bota gönder | Ne olur? |
|---|---|
| Link içeren herhangi bir mesaj | Link Dedektifi analizi (linke girilmez, önizleme kapalı, mesaj başına en fazla 3 link) |
| QR fotoğrafı | QR çözülür, içerik ve link analizi gelir |
| `/link <url>` · `/uret [n]` | Link analizi · n kelimeli güçlü şifre |
| `/tara alan.com` | **Sadece izinli sohbetlerde**, sadece hayalet (pasif) modda tarama, sohbet başına 10 dakikada 1 |
| `/kimlik` · `/yardim` | Sohbet kimliği (izin listesi için) · komutlar |
| `/sifre` | **Bilerek kapalı**: şifre hiçbir bota yazılmaz, kullanıcı cihazdaki `alperx sifre`'ye yönlendirilir |

Sohbet başına hız sınırı (jeton kovası) ve 8 MB fotoğraf sınırı vardır.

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
| `takeover` | **Ele Geçirme Radarı** | pasif | Sahipsiz CNAME'ler (GitHub Pages, Heroku, S3, Azure, Vercel… 21 servis). |
| `tls` | TLS Kalkanı | hafif | Sertifika geçerliliği, kalan gün, TLS 1.0/1.1. |
| `http` | HTTP Zırhı | hafif | HSTS, CSP, clickjacking, çerez bayrakları, sürüm sızıntısı, CORS. |
| `tekno` | Teknoloji Parmak İzi + **CVE** | hafif | 40 teknoloji imzası (CMS, framework, CDN/WAF, Türk e-ticaret altyapıları), 20 sürüm deseni; sürümü bilinen bileşenler **OSV.dev**'de CVE'ye eşlenir. |
| `js` | **JS Sır Avcısı** | hafif | 16 desen: AWS, Stripe, GitHub, OpenAI, Telegram, Slack, veritabanı bağlantı dizesi… (maskeli raporlanır). |
| `port` | Port Gözcüsü | aktif | 28 kritik port paralel yoklanır: Redis, MongoDB, Elasticsearch, Docker API, RDP… |
| `ifsa` | İfşa Avcısı | aktif | 12 hassas yol: `.git`, `.env`, `backup.sql`, `.htpasswd`…; içerik imzasıyla doğrular, sahte alarm vermez. |

#### 🧬 CVE eşleştirme (OSV.dev)
Teknoloji modülü sayfada `jquery-1.12.4.min.js`, `Server: nginx/1.18.0` gibi sürüm izleri bulursa bunları
Google'ın ücretsiz açık veritabanı [OSV.dev](https://osv.dev)'de sorgular (anahtar gerekmez, 24 saat önbellek):

- **JS kütüphaneleri** (jQuery, jQuery UI, Bootstrap, AngularJS, Lodash, Moment.js, Vue.js, Underscore.js, Handlebars, DOMPurify) → npm / GitHub Security Advisory
- **Sunucu yazılımları** (nginx, Apache, PHP, WordPress, OpenSSL) → Debian güvenlik izleyicisi (geri taşınmış yama ihtimali bulguda belirtilir)
- Her bulgu: CVE kimlikleri, kısa açıklama, **hangi sürümde düzeltildiği** ve yükseltme önerisi. Ağ yoksa yerleşik eski sürüm kontrolüne düşer.

```
[  ORTA  ] jQuery 1.12.4: 4 bilinen açık (CVE-2020-11023, CVE-2020-11022, CVE-2019-11358…)
           ↳ jQuery kütüphanesini en az 3.5.0 sürümüne (tercihen en güncel kararlı sürüme) yükselt.
[  ORTA  ] Bootstrap 3.3.7: 7 bilinen açık (CVE-2024-6485, CVE-2019-8331, CVE-2018-20677…)
```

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

### ⬆️ Güncelleme — `alperx guncelle`
`git clone` ile kurduysan (Termux dahil) tek komutla güncellenir; `--kontrol` sadece yeni değişiklikleri listeler.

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

Raporlar: **HTML** (hacker temalı, telefonda açılır, seviye filtresi + arama + CVE tablosu), **JSON**, **Markdown** (`-c md`), **SARIF** (`-c sarif`, GitHub Code Scanning).

### 📂 Örnekler — [`ornekler/`](ornekler/)

| Dosya | İçerik |
|---|---|
| `ornek-karne.html` / `.json` / `.md` / `.sarif` | Kasıtlı zayıf yapılandırılmış yerel demo sitesine (`demo-magaza.example`) `http`, `tekno`, `js`, `ifsa` modülleri gerçekten çalıştırılarak üretilmiş karne: **FF (27/100)**, 1 kritik (`.env` açık), 4 CVE bulgusu (nginx 1.18.0, PHP 7.4.3, jQuery 1.12.4, Bootstrap 3.3.7; OSV.dev canlı verisi), JS'te maskeli Google API anahtarı |
| `ornek-qr.png` + `ornek-qr-analiz.json` | Sahte PTT kargo QR'ı ve `alperx qr --json` çıktısı (risk 88/100) |
| `ornek-link-usom.json` | USOM listesindeki gerçek bir e-Devlet taklidinin `alperx link --json` çıktısı (risk 100/100) |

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
alperx link <url> [--takip] [--json]          # şüpheli link analizi (+ USOM / OpenPhish)
alperx link <url> --cevrimdisi                # ağa hiç çıkmadan sadece adresi incele
alperx link --gecmis                          # son link analizleri
alperx qr foto.jpg [--json] [--dahili]        # QR fotoğrafını çöz + analiz et
alperx qr --metin "https://..."               # QR içeriğini metin olarak ver
alperx bot [--izinli 123,456] [--kontrol]     # Telegram botu
alperx guncelle [--kontrol]                   # AlperX'i güncelle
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

Çıkış kodları: `link` / `qr` risk ≥ 60 ise **3**, `tara --esik` altında kalırsa **2**, hata **1**.

### GitHub Actions'ta güvenlik kapısı
```yaml
- run: pip install git+https://github.com/YasuoBey32/AlperX
- run: alperx tara ${{ vars.SITE }} --onay --hayalet -c sarif --esik BB
```

## 🧩 Mimari

```
alperx/
├── cli.py              komut satırı (argparse alt komutlar) + etkileşimli menü
├── cekirdek.py         HTTP, DNS-over-HTTPS, renkler, Bulgu modeli
├── karne.py            AA–FF puanlama
├── rapor.py            JSON + filtreli HTML karne
├── cikti.py            Markdown + SARIF
├── osv.py              OSV.dev CVE eşleştirme (npm + Debian, önbellek)
├── zaman.py            zaman makinesi
├── moduller/           9 web keşif modülü (eklenti mantığı)
│   ├── dns_kesif.py    alt_alan.py    takeover.py
│   ├── tls_kalkan.py   http_zirh.py   teknoloji.py
│   └── js_sir.py       port.py        ifsa.py
├── araclar/
│   ├── link.py         Link Dedektifi + link geçmişi
│   ├── tehdit.py       USOM (siberguvenlik.gov.tr API) + OpenPhish
│   ├── qr.py           QR içerik türleri, EMV/TR Karekod, zbar köprüsü
│   ├── bot.py          Telegram botu (long-polling, hız sınırı)
│   ├── sifre.py        HIBP k-anonimlik + Türkçe zayıf kalıplar
│   ├── kalkan.py       cihaz denetimi
│   ├── panel.py        web paneli (CSRF + CSP)
│   ├── nobet.py        7/24 izleme
│   └── guncelle.py     kendini güncelleme
└── qrcoz/              saf Python QR çözücü
    ├── goruntu.py      PNG / JPEG / BMP / PPM okuyucu
    ├── algila.py       eşikleme, bulucu/hizalama deseni, perspektif
    ├── coz.py          biçim/sürüm bilgisi, maske, Reed–Solomon, veri kipleri
    └── tablolar.py     ISO/IEC 18004 blok ve hizalama tabloları
testler/                57 birim testi (ağ gerektirmez) + veri/ altında gerçek QR görüntüleri
```

Yeni modül yazmak 20 satır sürer, bkz. [CONTRIBUTING.md](CONTRIBUTING.md).

## 🗺️ Yol haritası

- [x] Telegram botu olarak çalışma: bota link at, analiz gelsin (v3.0.0)
- [x] CVE eşleştirme (OSV.dev) ile tespit edilen sürümlere açık listesi (v3.0.0)
- [x] QR kod dolandırıcılığı: fotoğraftaki QR'ın linkini analiz et (v3.0.0)
- [x] USOM'un yeni API'sine geçiş + OpenPhish beslemesi (v3.0.0)
- [ ] Bot üzerinden nöbetçi aboneliği: `/izle alan.com`
- [ ] SMS metninin tamamından dolandırıcılık senaryosu tespiti
- [ ] KVKK denetimi → [AlperKVKK](https://github.com/YasuoBey32/AlperKVKK), APK analizi → [AlperDroid](https://github.com/YasuoBey32/AlperDroid) olarak ayrı projelere taşındı

## 🤝 Kardeş projeler

Alper ailesi: her biri tek bir işi iyi yapan, Türkçe, sıfır bağımlılıklı savunma araçları.

| Proje | Ne yapar? |
|---|---|
| [AlperGizli](https://github.com/YasuoBey32/AlperGizli) | 🔑 Sır / anahtar sızıntı avcısı: kaynak kod, yapılandırma, git geçmişi ve herkese açık GitHub depolarında unutulmuş API anahtarları, parolalar, TC kimlik no / IBAN / kart numarası |
| [AlperBekci](https://github.com/YasuoBey32/AlperBekci) | 🛡️ Sunucu/cihaz saldırı tespit sistemi (HIDS) ve mini SOC: log analizi, dosya bütünlüğü, kalıcılık avı, süreç ve ağ denetimi |
| [AlperKVKK](https://github.com/YasuoBey32/AlperKVKK) | ⚖️ Türk web siteleri için KVKK (6698) + GDPR + e-ticaret mevzuatı uyum ve gizlilik denetçisi |
| [AlperRadar](https://github.com/YasuoBey32/AlperRadar) | 📡 Ev/ofis ağ bekçisi: Wi-Fi'ma kim bağlı, modemim ve akıllı cihazlarım güvenli mi? |
| [AlperDroid](https://github.com/YasuoBey32/AlperDroid) | 🤖 Android uygulama (APK) güvenlik ve gizlilik analizörü: bu uygulama casus mu? |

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
