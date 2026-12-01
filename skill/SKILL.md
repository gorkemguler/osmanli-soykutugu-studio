---
name: osmanli-soykutugu-studio
description: >
  T.C. Cumhurbaşkanlığı Devlet Arşivleri Başkanlığı (BOA) kataloğu ve e-Devlet Alt-Üst Soy Bilgisi PDF'i üzerinden
  sıfır halüsinasyonlu, WAF (HTTP 418) korumalı, 1:1 Osmanlıca paleografi doğrulamalı soykütüğü araştırması yapar;
  interaktif SVG soy ağacı, 1905 Nüfus Müdürlüğü dilekçesi ve paylaşılabilir A4 PDF raporu üretir.
---

# Osmanlı Soykütüğü Stüdyosu — Yapay Zekâ Ajan Becerisi (`SKILL.md`)

> Bu beceri; **Antigravity**, **Claude Code**, **Cursor** ve benzeri ajanlı kodlama ortamlarının,
> kullanıcının **e-Devlet Alt-Üst Soy Bilgisi** belgesini ve **Devlet Arşivleri Başkanlığı Kataloğu (`katalog.devletarsivleri.gov.tr`)**
> kayıtlarını en yüksek paleografi ve gizlilik disipliniyle işlemesi için tasarlanmıştır.

## 1. Kırmızı Çizgiler (Gizlilik, WAF ve Doğruluk Kuralları)

1. **Şifre ve T.C. Kimlik No Asla İstenmez:** Kullanıcı tarayıcıda e-Devlet / Devlet Arşivleri oturumunu **bizzat** açar. Ajan parola veya T.C. kimlik numarası istemez.
2. **Sıfır Kişisel Veri Sızıntısı:** Kişisel soykütüğü dosyaları (`*Alt-Ust-Soy*`, `arastirma*/`, filigranlı BOA görselleri) asla kamuya açık Git depolarına eklenmez.
3. **WAF / HTTP 418 Koruması (Sıralı İstek Disiplini):**
   - `katalog.devletarsivleri.gov.tr` üzerindeki tüm aramalar ve varak indirmeleri **tek sekmede, strictly sequential (sıralı)** yürütülür.
   - İstekler arası bekleme süresi **en az `3350 ms`** olmalıdır (`Promise.all` kesinlikle yasaktır).
   - `HTTP 418`, `CAPTCHA` veya oturum düşmesi anında otomasyon **derhâl durdurulur**.
4. **Sıfır Halüsinasyon & 2×–3× Yakınlaştırma Kuralı:**
   - e-Devlet'teki her isim, tarih ve `Cilt-Hâne-BSN` önce `soykutugu parse` ile doğrulanmış JSON'a kilitlenir; rapordaki tüm tablolar bu JSON'dan programatik okunur.
   - Osmanlıca defterdeki hiçbir rakam (yaş, kuruş, nefer) uzak görünümden tahmin edilmez: kritik her hâne **2×–3× kırpılıp** okunur ve Temettuat toplamları **aritmetik sağlamayla** doğrulanır.
5. **Dürüst Kanıt Etiketleri:** 1905 (Rûmî 1320) Esas Nüfus Defteri görülmeden hiçbir 1840/1845 adayı "kesin" ilan edilmez:
   - `[KESİN KANIT]` — Ferman, köy mührü, vergi toplamı gibi 1:1 sabitlenen tarihsel olgu.
   - `[ÇOK GÜÇLÜ EŞLEŞME]` — Tüm köy sayımı okunarak baba–oğul adı ve doğum yılı 1–2 hâneye daralan eşleşme.
   - `[GÜÇLÜ ADAY]` — Yaş ve isim uyumuyla daraltılmış aday listesi.
   - `[1905 KÖPRÜSÜ]` — İlçe Nüfus Müdürlüğü kapalı kütük / lakap sorgusuyla kesinleşecek hâne.

## 2. Uçtan Uca 6 Aşamalı Araştırma Akışı

### Aşama 1 — e-Devlet Ayrıştırma ve Kütük Duvarı Analizi
```bash
soykutugu parse Alt_Ust_Soy.pdf -o calisma/01_edevlet.json
soykutugu analyze calisma/01_edevlet.json
```
- Baba ve anne tarafındaki en eski doğum yıllarını, köy/kaza değişimlerini ve 1905 Nüfus Müdürlüğü hedeflerini çıkar.

### Aşama 2 — Tarihî Yer Adı Doğrulaması
- Cumhuriyet sonrası değişen köy/ilçe adlarını (ör. *İstanos → Korkuteli*, *Pazaravdanı → Kızılkaya*, *Şirnes → Bademağacı*) Osmanlı idari teşkilâtına eşle.

### Aşama 3 — Önce Fihrist, Sonra Nokta Atışı İndirme (BOA)
- Kullanıcının açık tarayıcı sekmesinde `skill/dab_helpers.js` üzerinden sıralı (`>= 3350 ms`) katalog araması yap.
- Öncelik sırası: `NFS.d` (1831–1845) → `ML.VRD.TMT.d` (1844–1845) → `C..EV.. / A.}DVN. / MVL` (ferman & köy mahzarları) → `TT.d / MAD.d` (16.–17. yy).
- Önce kapak/fihrist (`Mi=0, 1, 2`) ve kapanış mührünü (`Mi=imgCount-1`) indir; ardından yalnızca ilgili köy sayfalarını çek.

### Aşama 4 — 2×–3× Paleografi Yakınlaştırma & Levha Kırpma
```bash
soykutugu plate defter_mi3.jpg -o levhalar/L01.jpg --split right
soykutugu plate defter_mi8.jpg -o levhalar/L02.jpg --crop 0.49,0.52,0.98,0.96
```

### Aşama 5 — 3 Yönlü Tarih Doğrulaması
```bash
soykutugu tarih hicri 29 Z 1256
soykutugu tarih rumi 1 Mart 1320
```

### Aşama 6 — Paylaşılabilir A4 PDF Üretimi & Görsel QA
```bash
soykutugu build-pdf calisma/proje.json -o calisma/Aile_Soykutugu_Raporu.pdf --qa-dir calisma/pdf_qa/
```
- `pdf_qa/page_*.png` içindeki **tüm sayfaları** tek tek görsel olarak kontrol et; sayfa taşması veya kırpılma varsa düzeltip yeniden üret.

## 3. Başvuru Rehberleri
- [Osmanlı Kayıtları Nasıl Araştırılır? — Tam Rehber (2026 → 1500)](../docs/OSMANLI_KAYITLARI_ARASTIRMA_REHBERI.md)
- [Yapay Zekâ Ajanları ile Otomasyon Rehberi (Antigravity · Claude Code · Cursor · CLI)](../docs/YAPAY_ZEKA_ILE_OTOMASYON_REHBERI.md)
- [Fon Kodları, Takvim ve Paleografi Rehberi](references/fon-kodlari-ve-paleografya-rehberi.md)
- [Göçmen ve Mübadil Aileler İçin Rehber](references/gocmen-ve-mubadil-rehberi.md)
