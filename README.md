# 🎯 KPSS-2026/2 Ön Lisans & Ortaöğretim Akıllı Tercih Robotu · Puan Yanma Kalkanı

[![Canlı Site](https://img.shields.io/badge/🌐%20Canl%C4%B1%20Site-ahmetkaanmuktar.github.io%2Fkpsstercih-22c983?style=for-the-badge)](https://ahmetkaanmuktar.github.io/kpsstercih/)
![Ön Lisans Tablo-2](https://img.shields.io/badge/Tablo--2%20%C3%96n%20Lisans-873%20B%C3%B6l%C3%BCm%20%7C%20656%20Kadro%20%7C%201.030%20Ki%C5%9Fi-4f86ff?style=for-the-badge)
![Ortaöğretim Tablo-1](https://img.shields.io/badge/Tablo--1%20Orta%C3%B6%C4%9Fretim-126%20Alan%2F671%20Dal%20%7C%20184%20Kadro%20%7C%20568%20Ki%C5%9Fi-10b981?style=for-the-badge)
[![Telegram Bot](https://img.shields.io/badge/Telegram-@kpssonlisans__bot-2AABEE?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/kpssonlisans_bot)
![Zero Dependency](https://img.shields.io/badge/Stack-Vanilla%20JS%20%2B%20Python%203.12-f6b93b?style=for-the-badge)

🌐 **Canlı Web Uygulaması:** **[https://ahmetkaanmuktar.github.io/kpsstercih/](https://ahmetkaanmuktar.github.io/kpsstercih/)**  
🤖 **Telegram Tercih Botu:** **[https://t.me/kpssonlisans_bot](https://t.me/kpssonlisans_bot)**

ÖSYM **KPSS-2026/2 Merkezi Yerleştirme Kılavuzu** kapsamındaki hem **Ön Lisans (Tablo-2 · KPSSP93)** hem de **Ortaöğretim / Lise (Tablo-1 · KPSSP94)** verilerinin tamamını barındıran; adayların mezuniyet alanı/dalı, yaş, cinsiyet, ehliyet eşdeğerliği, Destek Personeli görev tanımı ve sertifika koşullarına göre **sıfır puan yanma riskiyle** tercih listesi oluşturmasını sağlayan mobil uyumlu açık kaynaklı **Web Uygulaması**, **Telegram Mini App** ve **Telegram Botu** projesidir.

---

## ✨ Öne Çıkan Özellikler

### 🎓🏫 1. Çift Öğrenim Düzeyi (Ön Lisans + Ortaöğretim / Lise)
- **🎓 Ön Lisans (Tablo-2 · KPSSP93):** 873 ön lisans bölümü, 334 `3xxx` öğrenim nitelik kodu, 656 kadro satırı ve **1.030 kontenjan**.
- **🏫 Ortaöğretim / Lise (Tablo-1 · KPSSP94):** 126 lise alanı, 671 `Alan › Dal` kombinasyonu, 99 `2xxx` öğrenim nitelik kodu, 184 kadro satırı ve **568 kontenjan**.
  - **2 Aşamalı e-Okul `Alan → Dal` Seçicisi:** Anadolu/Fen/Düz/Açık Öğretim Lisesi mezunları için `9008 - ALANI YOK (2001 Genel)` ve meslek liseleri için tam dal eşleştirmesi (`2086` Raylı Sistemler belirli dal kısıtları dahil).
  - **İmam Hatip (`2049`) Dipnot Kuralı:** Alanı Fen ve Sosyal Bilimler programı olsa dahi tüm İmam Hatip Lisesi mezunları için `2049` uygunluk anahtarı.
  - **Destek Personeli (`7348` / `6262`) Görev Tanımı Rozetleri:** Adayların bilmeden istemedikleri görevleri yazmaması için kartlarda otomatik `🧹 Temizlik Görevi`, `🚗 Şoförlük`, `🍽️ Garsonluk`, `🍳 Aşçılık`, `🌿 Bahçıvanlık`, `🏥 Hastabakıcılık`, `⚰️ Gassallık` ve `🔥 Kalorifercilik` rozetleri.

### 🛡️ 2. Resmi Kılavuz Kural Motoru & Puan Yanma Kalkanı
- **Sürücü Belgesi Eşdeğerlik Matrisi (Kılavuz Madde 3.7):** Üst sınıf ehliyetlerin (`DE`, `CE`, `D`, `C`, `BE`) alt sınıfları kapsama kuralları ve `6519` 5 yıl deneyim şartı otomatik hesaplanır.
- **6225 Bilgisayar & Meslek Lisesi Muafiyetleri (Kılavuz Madde 3.5 & 3.9):** Okulda bilgisayar dersi alıp transkriptle belgeleyenler `6225`'ten; Ortaöğretim `2117` mezunları `6205` Aşçılık'tan; `2111` mezunları `6251/6297` Kalorifer sertifikasından muaf tutulur.
- **Yaş, Cinsiyet ve Ceza Kalkanı:** `1101`/`1103` cinsiyet ayrımı, `7304` Silahlı ÖGG (21 yaş), `7315`/`7328` (30 yaş) sınırları ile **4/B 1 yıl** ve **KİT 3 yıl** bekleme kuralları otomatik denetlenir.

### ⚡ 3. Mobil Öncelikli (Responsive) Araçlar
- **📱 Telefon Uyumlu Kart Arayüzü:** Mobil ekranlarda yatay kaydırma gerektirmeyen yerel uygulama (native card) görünümü, katlanabilir profil/filtre çekmeceleri ve alt yüzen sepet çubuğu.
- **⚡ ÖSYM AİS Metniyle 1 Saniyede Otomatik Doldurma:** AİS ekranından yapıştırılan YÖKSİS (Ön Lisans) ve e-Okul (`Alan + Dal`) metnini %100 tarayıcı içinde (sunucuya veri göndermeden) çözümler.
- **🧠 Akıllı Tercih Koçu & Ayrı Kopyalama Panelleri:** ÖSYM kodlarını tek başına, tercih yerlerini (kodsuz) tek başına veya **Ad Soyad + KPSS Puanı** içeren **WhatsApp Tercih Kartı** ve **Excel (CSV)** olarak dışa aktarma.

### 🤖 4. Entegre Telegram Botu (`@kpssonlisans_bot`)
- Ekstra hiçbir paket (`pip install`) gerektirmeyen saf Python 3.12 standart kütüphanesiyle çalışır.
- `/onlisans` ve `/ortaogretim` komutları (veya menü butonları) ile her iki düzeyi ayrı sepetlerle yönetir; `2020xxxxx` ve `1020xxxxx` kodlarını anında analiz eder.

---

## 📂 Proje Yapısı

```text
├── index.html                        # GitHub Pages kök yönlendirici
├── tercih-rehberi/                   # Sunucusuz Web Uygulaması & Telegram Mini App
│   ├── index.html                    # Çift düzeyli (Ön Lisans + Ortaöğretim) SPA arayüzü
│   ├── styles.css                    # Mobil öncelikli Koyu/Açık Bento tasarım sistemi
│   ├── app.js                        # Çift düzey uygunluk motoru, Alan/Dal, WhatsApp & CSV
│   ├── data.js                       # Doğrulanmış KPSS-2026/2 Ön Lisans (Tablo-2) veri seti
│   └── data_orta.js                  # Doğrulanmış KPSS-2026/2 Ortaöğretim (Tablo-1) veri seti
├── telegram_bot/                     # Sıfır bağımlılıklı çift düzeyli Telegram Botu
│   ├── bot.py                        # Long-polling Telegram istemcisi ve interaktif menüler
│   ├── engine.py                     # Python kural, görev rozeti ve olasılık analiz motoru
│   └── config.example.json           # Örnek yapılandırma şablonu
└── data/
    ├── kpss_2026_2_db.json           # Ön Lisans JSON veritabanı (656 kadro, 1.030 kontenjan)
    └── kpss_2026_2_orta_db.json      # Ortaöğretim JSON veritabanı (184 kadro, 568 kontenjan)
```

---

## 🚀 Kurulum ve Çalıştırma

### Web Uygulaması (GitHub Pages veya Yerel)
Hiçbir derleme (build) adımı gerektirmez:
- Doğrudan `tercih-rehberi/index.html` dosyasına çift tıklayarak veya `baslat_web_sitesi.bat` ile `http://localhost:8080` üzerinden çalıştırabilirsiniz.
- Doğrudan Ortaöğretim sekmesinde açmak için `?lvl=orta` parametresi kullanılabilir: `https://ahmetkaanmuktar.github.io/kpsstercih/tercih-rehberi/?lvl=orta`

### Telegram Botu
1. [@BotFather](https://t.me/BotFather) üzerinden `/newbot` komutuyla bot token'ınızı alın.
2. `baslat_telegram_bot.bat` dosyasını çalıştırın (veya `python telegram_bot/bot.py`) ve token'ı girin.

---

## ⚠️ Yasal Uyarı
Bu yazılım adaylara kolaylık sağlamak amacıyla resmi KPSS-2026/2 Tercih Kılavuzu (Tablo-1 ve Tablo-2) verileri işlenerek hazırlanmış bağımsız ve açık kaynaklı bir rehberdir. Tahmini taban puan aralıkları referans niteliğindedir; tercihlerinizi ÖSYM'ye göndermeden önce mutlaka [ais.osym.gov.tr](https://ais.osym.gov.tr) üzerindeki güncel kılavuzdan son kontrolünüzü yapınız.
