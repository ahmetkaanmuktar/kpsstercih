# 🎯 KPSS-2026/2 Ön Lisans Akıllı Tercih Robotu & Puan Yanma Kalkanı

[![Canlı Site](https://img.shields.io/badge/🌐%20Canl%C4%B1%20Site-ahmetkaanmuktar.github.io%2Fkpsstercih-22c983?style=for-the-badge)](https://ahmetkaanmuktar.github.io/kpsstercih/)
![KPSS 2026/2](https://img.shields.io/badge/KPSS-2026%2F2%20%C3%96n%20Lisans-4f86ff?style=for-the-badge)
![Kadro Kapsamı](https://img.shields.io/badge/Tablo--2-873%20B%C3%B6l%C3%BCm%20%7C%20656%20Kadro-7c5cff?style=for-the-badge)
[![Telegram Bot](https://img.shields.io/badge/Telegram-@kpssonlisans__bot-2AABEE?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/kpssonlisans_bot)
![Zero Dependency](https://img.shields.io/badge/Stack-Vanilla%20JS%20%2B%20Python%203.12-f6b93b?style=for-the-badge)

🌐 **Canlı Web Uygulaması:** **[https://ahmetkaanmuktar.github.io/kpsstercih/](https://ahmetkaanmuktar.github.io/kpsstercih/)**  
🤖 **Telegram Tercih Botu:** **[https://t.me/kpssonlisans_bot](https://t.me/kpssonlisans_bot)**

ÖSYM **KPSS-2026/2 Merkezi Yerleştirme Kılavuzu (Tablo-2)** verilerinin tamamını kapsayan; adayların mezuniyet alanı, yaş, cinsiyet, ehliyet eşdeğerliği ve sertifika koşullarına göre **sıfır puan yanma riskiyle** tercih listesi oluşturmasını sağlayan açık kaynaklı **Web Uygulaması**, **Telegram Mini App** ve **Telegram Botu** projesidir.

---

## ✨ Öne Çıkan Özellikler

### 🛡️ 1. Resmi Kılavuz Kural Motoru & Puan Yanma Kalkanı
- **873 Ön Lisans Bölümü & Çift Diploma Desteği:** Yazım hatalarına toleranslı (fuzzy) Türkçe bölüm arama motoru ve aynı anda birden fazla ön lisans diplomasıyla tercih simülasyonu.
- **Sürücü Belgesi Eşdeğerlik Matrisi (Kılavuz Madde 3.7):** Üst sınıf ehliyetlerin (`DE`, `CE`, `D`, `C`, `BE`) alt sınıfları kapsama kuralları ve `6519` 5 yıl deneyim şartı otomatik hesaplanır.
- **6225 Bilgisayar Sertifikası Muafiyeti (Kılavuz Madde 3.9):** Örgün eğitimde bilgisayar dersi alıp transkriptle belgeleyen adaylar için tek tıkla muafiyet desteği.
- **Yaş, Cinsiyet ve Ceza Kalkanı:** `1101`/`1103` cinsiyet ayrımı, `7304` Silahlı ÖGG (21 yaş), `7315`/`7328` (30 yaş) sınırları ile **4/B 1 yıl** ve **KİT 3 yıl** bekleme kuralları otomatik denetlenir.

### ⚡ 2. Kullanıcı Dostu Araçlar
- **⚡ ÖSYM AİS Metniyle 1 Saniyede Otomatik Doldurma:** AİS başvuru/eğitim ekranından kopyalanan metni tamamen tarayıcı içinde (%100 yerel, sunucuya veri göndermeden) çözümleyerek profili otomatik doldurur.
- **🗺️ 7 Coğrafi Bölge & 80 İl Filtresi:** Bölge, şehir, istihdam statüsü (`657 Kadrolu Memur`, `399 KİT Sözleşmeli`, `4/B Sözleşmeli`), tayin yasağı ve vardiya durumuna göre anlık filtreleme.
- **⚖️ Yan Yana Kadro Karşılaştırma:** Seçilen 4 kadroyu statü, zorunlu hizmet süresi, çalışma şartları ve tahmini taban puanlarına göre yan yana kıyaslama.
- **🧠 Akıllı Tercih Koçu & Sürükle-Bırak 30'luk Sepet:** ÖSYM yerleştirme algoritmasına uygun **Strateji Sırası (İdeal → Gerçekçi → Garanti)**, sürükle-bırak sıralama ve AİS kutucuklarına özel adım adım tek-tık kopyalama şeridi.
- **💬 WhatsApp, Telegram, Excel (CSV) ve PDF Çıktısı:**
  - Ad Soyad ve KPSSP93 puanıyla formatlanmış **WhatsApp Tercih Kartı** gönderimi,
  - **ÖSYM Kodları** ve **Tercih Yerleri (Kurum/İl)** için ayrı ayrı kopyalama panelleri,
  - Türkçe karakter uyumlu **Excel (CSV)** indirme ve resmi yazdırma/PDF görünümü.

### 🤖 3. Entegre Telegram Botu (`@kpssonlisans_bot`)
- Ekstra hiçbir kütüphane (`pip install`) gerektirmeyen saf Python 3.12 standart kütüphanesiyle çalışır.
- `/bilgilerim` merkezi üzerinden tüm kişisel bilgileri ekleme/düzenleme, `/kurulum` sihirbazı, `/uygun` sayfalı kadro gezgini ve `/sepet` yönetimi.

---

## 📂 Proje Yapısı

```text
├── index.html                  # GitHub Pages kök yönlendirici
├── tercih-rehberi/             # Sunucusuz Web Uygulaması & Telegram Mini App
│   ├── index.html              # Ana arayüz (5 sekmeli SPA)
│   ├── styles.css              # Koyu/Açık temalı Bento tasarım sistemi
│   ├── app.js                  # Uygunluk motoru, karşılaştırma, WhatsApp & CSV modülleri
│   └── data.js                 # Doğrulanmış KPSS-2026/2 tam veri seti
├── telegram_bot/               # Sıfır bağımlılıklı Telegram Botu
│   ├── bot.py                  # Long-polling Telegram istemcisi ve interaktif menüler
│   ├── engine.py               # Python kural ve olasılık analiz motoru
│   └── config.example.json     # Örnek yapılandırma şablonu
└── data/
    └── kpss_2026_2_db.json     # 873 bölüm, 334 öğrenim kodu, 263 özel koşul, 656 kadro
```

---

## 🚀 Kurulum ve Çalıştırma

### Web Uygulaması (GitHub Pages veya Yerel)
Hiçbir derleme (build) adımı gerektirmez:
- Doğrudan `tercih-rehberi/index.html` dosyasına çift tıklayarak veya `baslat_web_sitesi.bat` ile `http://localhost:8080` üzerinden çalıştırabilirsiniz.
- **GitHub Pages:** Repo ayarlarından **Settings → Pages → Branch: `main` / `(root)`** seçildiğinde otomatik olarak yayınlanır.

### Telegram Botu
1. [@BotFather](https://t.me/BotFather) üzerinden `/newbot` komutuyla bot token'ınızı alın.
2. `baslat_telegram_bot.bat` dosyasını çalıştırın (veya `python telegram_bot/bot.py`) ve token'ı girin.

---

## ⚠️ Yasal Uyarı
Bu yazılım adaylara kolaylık sağlamak amacıyla resmi KPSS-2026/2 Tercih Kılavuzu verileri işlenerek hazırlanmış bağımsız ve açık kaynaklı bir rehberdir. Tahmini taban puan aralıkları geçmiş atama dönemlerine dayalı referans değerlerdir; tercihlerinizi ÖSYM'ye göndermeden önce mutlaka [ais.osym.gov.tr](https://ais.osym.gov.tr) üzerindeki güncel kılavuzdan son kontrolünüzü yapınız.
