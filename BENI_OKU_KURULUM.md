# KPSS-2026/2 Ön Lisans Evrensel Tercih Robotu (Web Sitesi + Telegram Botu + Mini App)

Bu proje, KPSS-2026/2 resmi tercih kılavuzundaki **873 ön lisans mezuniyet alanını**, **334 öğrenim nitelik kodunu**, **263 özel koşul kodunu** ve **656 kadro satırını (1.030 kontenjan)** eksiksiz içeren evrensel tercih ve puan yanma kalkanı sistemidir.

---

## 1. Web Sitesini Çalıştırma (2 Kolay Yol)

### Yol A — Hiçbir sunucu kurmadan doğrudan aç:
- `tercih-rehberi/index.html` dosyasına çift tıkla. Tarayıcıda anında çalışır!

### Yol B — Yerel sunucu ile aç:
- `baslat_web_sitesi.bat` dosyasına çift tıkla (`http://localhost:8080` otomatik açılır).

### Web Sitesini Herkese Açık Yayınlama (Ücretsiz — 1 Dakika):
Herkesin internetten ve Telegram Mini App içinden girebilmesi için **`tercih-rehberi`** klasörünü (içindeki `index.html`, `styles.css`, `app.js`, `data.js` ile birlikte):
- **Netlify Drop** (`app.netlify.com/drop`), **Cloudflare Pages** veya **Vercel / GitHub Pages** üzerine sürükleyip bırakman yeterlidir. Sana ücretsiz bir `https://...` adresi verir.

---

## 2. Telegram Botunu Çalıştırma

Ekstra hiçbir Python kütüphanesi (`pip install`) gerektirmez!

1. Telegram'da **@BotFather** hesabına git ve `/newbot` yaz.
2. Botuna bir ad (ör: `KPSS 2026 Tercih Robotu`) ve kullanıcı adı (ör: `kpss2026_tercih_bot`) ver.
3. BotFather'ın verdiği **Token** kodunu kopyala.
4. Klasördeki **`baslat_telegram_bot.bat`** dosyasına çift tıkla ve Token'ı yapıştır (Token `telegram_bot/config.json` içine kaydedilir, bir daha sormaz).

### Telegram Mini App (Görsel Siteyi Telegram İçinde Açma — İsteğe Bağlı)
Web siteni yukarıdaki gibi ücretsiz bir `https://...` adresine yüklediysen:
1. `telegram_bot/config.json` dosyasındaki `"webapp_url"` kısmına bu `https://...` adresini yaz.
2. Botun ana menüsünde otomatik olarak **"🌐 Görsel Tercih Robotunu Aç (Mini App)"** butonu belirecektir ve kullanıcıların sitede hazırladığı 30'luk tercih sepeti doğrudan Telegram sohbetine gönderilebilecektir!

---

## 3. Telegram Botunda Neler Yapılabilir?
- `/start` — Kişisel profil özeti ve butonlu ana menü
- Sohbete **bölüm adı** yazma (ör: `Bilgisayar`, `Tapu`, `Adalet`, `Muhasebe`, yazım hatalarını bile anlar!) — Tek dokunuşla bölüm seçimi
- Sohbete **şehir adı** yazma (ör: `Ankara`, `Hatay`, `İzmir`) — O ildeki uygun kadroları filtreleme
- Sohbete **9 haneli ÖSYM kodu** yazma (ör: `202012474`) — Kadronun tüm özel şartlarını ve sana uygunluğunu inceleme
- Sohbete **4 haneli nitelik kodu** yazma (ör: `3249`, `6225`, `7368`) — Resmi nitelik ve özel şart sözlüğü
- Sohbete **puan** yazma (ör: `76.98`) — Tahmini yerleşme ihtimallerini ve strateji sırasını güncelleme
- `/sepet` — 30'luk tercih sepeti, strateji sıralaması, sıfır belge riski kontrolü ve tek dokunuşla AİS kod kopyalama
