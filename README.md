<div align="center">

```
 █████╗ ██╗     ██████╗ ███████╗██████╗ ██╗  ██╗
██╔══██╗██║     ██╔══██╗██╔════╝██╔══██╗╚██╗██╔╝
███████║██║     ██████╔╝█████╗  ██████╔╝ ╚███╔╝
██╔══██║██║     ██╔═══╝ ██╔══╝  ██╔══██╗ ██╔██╗
██║  ██║███████╗██║     ███████╗██║  ██║██╔╝ ██╗
╚═╝  ╚═╝╚══════╝╚═╝     ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝
```

### Saldırı yüzeyini saldırgandan önce gör.

**Türkçe saldırı yüzeyi keşif ve güvenlik karnesi aracı**

![Python](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)
![Termux](https://img.shields.io/badge/Termux-destekli-000000?logo=android&logoColor=white)
![Kali](https://img.shields.io/badge/Kali%20Linux-destekli-557C94?logo=kalilinux&logoColor=white)
![Bağımlılık](https://img.shields.io/badge/bağımlılık-sıfır-22c55e)
![Lisans](https://img.shields.io/badge/lisans-MIT-blue)

</div>

---

## 🛡️ AlperX nedir?

**AlperX**, bir alan adının internete açık yüzünü bir saldırganın gözüyle tarayan ve sonucu
**AA'dan FF'ye harf notlu bir Güvenlik Karnesi** olarak veren, tamamen Türkçe bir keşif aracıdır.

Bir saldırgan hedefe girmeden önce hep aynı şeylere bakar: unutulmuş `dev.` alt alan adları,
herkese açık kalmış `.git` klasörü, eksik güvenlik başlıkları, sahte e-posta gönderilebilen DNS ayarları,
süresi dolmak üzere olan sertifikalar... AlperX bunların hepsini **saniyeler içinde** bulur,
**neden tehlikeli olduğunu** Türkçe açıklar ve **nasıl düzelteceğini** tek satırda söyler.

> "Alp Er" eski Türkçede *cesur savaşçı* demektir. AlperX, sistemini savunan Alp Er'in keşif kulesidir.

## ✨ Onu farklı yapan ne?

| Özellik | Açıklama |
|---|---|
| 🎓 **Güvenlik Karnesi** | Bulgular 100 üzerinden puanlanır, üniversite harf notuna (AA–FF) çevrilir. Patronuna, müşterine, hocana tek bakışta anlatırsın. |
| 👻 **Hayalet Mod** | `--hayalet` ile hedefe **tek paket bile gitmez**. Her şey DNS-over-HTTPS ve Sertifika Şeffaflık kayıtlarından okunur. |
| ⏳ **Zaman Makinesi** | İki taramayı karşılaştırır: ne düzeldi, ne yeni çıktı, hangi alt alan adı yeni doğdu. |
| 📱 **Sıfır bağımlılık** | Sadece Python standart kütüphanesi. `pip install` yok, derleme yok. Termux'ta 10 saniyede kurulur. |
| 🧾 **Hacker temalı HTML rapor** | Tek dosya, telefonda da açılan karanlık temalı karne. Müşteriye doğrudan gönderilebilir. |
| 🤖 **CI dostu** | `--esik BB` ile karne düşerse çıkış kodu `2` döner; GitHub Actions'ta güvenlik kapısı olur. |
| 🇹🇷 **Tamamen Türkçe** | Bulgular, açıklamalar, çözümler, menü. Türkiye'deki güvenlik topluluğu için yazıldı. |

## 🔍 Modüller

| Kod | Modül | Tür | Ne yapar? |
|---|---|---|---|
| `dns` | DNS & E-posta Güvenliği | pasif | A/AAAA/MX/NS/TXT/CAA, **SPF**, **DMARC**, **DNSSEC** analizi. Sahte e-posta riskini bulur. |
| `alt` | Alt Alan Adı Keşfi | pasif | Sertifika Şeffaflık kayıtlarından alt alan adlarını çıkarır, `dev`, `admin`, `staging` gibi hassasları işaretler. |
| `tls` | TLS Kalkanı | hafif | Sertifika geçerliliği, kalan gün, eski TLS 1.0/1.1 desteği. |
| `http` | HTTP Zırhı | hafif | HSTS, CSP, clickjacking, çerez bayrakları, sürüm sızıntısı, tehlikeli CORS, HTTPS yönlendirmesi. |
| `ifsa` | İfşa Avcısı | aktif | `.git`, `.env`, `backup.sql`, `.htpasswd` gibi açık bırakılmış dosyalar. İçerik imzasıyla doğrular, sahte alarm vermez. |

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

### Kurulumsuz çalıştırma
```bash
python3 -m alperx
```

## 🚀 Kullanım

```bash
alperx                                   # etkileşimli hacker menüsü
alperx tara ornek.com --onay             # tam tarama + HTML/JSON karne
alperx tara ornek.com --onay --hayalet   # sadece pasif, hedefe paket gitmez
alperx tara ornek.com --onay -m dns http # sadece seçili modüller
alperx tara ornek.com --onay --esik BB   # karne BB altındaysa çıkış kodu 2
alperx zaman eski.json yeni.json         # zaman makinesi
```

Raporlar `~/alperx-raporlar/` klasörüne kaydedilir. Termux'ta tarayıcıda açmak için:
```bash
termux-open ~/alperx-raporlar/ornek.com_*.html
```

Örnek çıktı için [`ornekler/`](ornekler/) klasörüne bak.

### Örnek terminal çıktısı
```
━━ HTTP Zırhı (başlıklar, çerezler) [hafif] ━━━━━━━━━━
  · HTTPS yanıtı: 200  ·  https://example.com/
  [YÜKSEK ] HTTP trafiği HTTPS'e yönlendirilmiyor
            ↳ Tüm HTTP isteklerini 301 ile HTTPS'e yönlendir.
  [YÜKSEK ] HSTS başlığı yok
            ↳ Strict-Transport-Security: max-age=31536000; includeSubDomains

━━ GÜVENLİK KARNESİ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
         DC     62/100  ·  Zayıf. Ciddi eksikler var.
      KRİTİK:0  YÜKSEK:2  ORTA:3  DÜŞÜK:4  BİLGİ:1
```

## 🎓 Karne nasıl hesaplanır?

Her bulgu seviyesine göre puan düşürür (Kritik 25, Yüksek 12, Orta 6, Düşük 2). Aynı seviyeden
çok bulgu azalan oranda düşürür. **Tek bir kritik bulgu bile notu en fazla DC'ye sınırlar**,
çünkü açık bir `.git` klasörü, kusursuz başlıkların hepsinden daha önemlidir.

| Not | Puan | Anlamı |
|---|---|---|
| AA | 90+ | Pekiyi. Saldırgan burada pek bir şey bulamaz. |
| BA / BB | 80–89 | İyi. Temel savunma yerinde. |
| CB / CC | 70–79 | Orta. Kolay düzeltilecek açıklar var. |
| DC / DD | 50–69 | Zayıf. Hızla müdahale edilmeli. |
| FF | <50 | Kaldı. Kapı ardına kadar açık. |

## 🗺️ Yol haritası

- [ ] `takeover` modülü: sahipsiz CNAME'lerle **alt alan adı ele geçirme** tespiti
- [ ] `js` modülü: JavaScript dosyalarında sızdırılmış API anahtarı avı
- [ ] Telegram botu: zaman makinesi değişiklikleri telefona bildirim olarak düşsün
- [ ] KVKK uyum kontrol listesi (çerez bandı, aydınlatma metni)
- [ ] Çoklu hedef: `alperx tara -l hedefler.txt`

Katkı yapmak istersen [CONTRIBUTING.md](CONTRIBUTING.md) dosyasına göz at.

## ⚠️ Yasal uyarı

AlperX **yalnızca sahibi olduğunuz veya yazılı izin aldığınız** sistemlerde kullanılmak üzere,
savunma ve eğitim amacıyla geliştirilmiştir. İzinsiz tarama **5237 sayılı TCK m.243–244**
kapsamında suç teşkil edebilir. Bu nedenle her tarama `--onay` ile açık yetki beyanı ister.
Aracın kötüye kullanımından doğan tüm sorumluluk kullanıcıya aittir.

## 👨‍💻 Geliştirici

**Eren Yılmaz** · [@YasuoBey32](https://github.com/YasuoBey32)

Beğendiysen ⭐ bırakmayı unutma, Alp Er!

## 📄 Lisans

[MIT](LICENSE) © 2026 Eren Yılmaz
