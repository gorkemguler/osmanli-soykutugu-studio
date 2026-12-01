# Osmanlı Soykütüğü Stüdyosu (`osmanli-soykutugu-studio`)

[![CI — Test & Privacy Guard](https://github.com/gorkemguler/osmanli-soykutugu-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/gorkemguler/osmanli-soykutugu-studio/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-amber.svg)](LICENSE)
[![Local-First](https://img.shields.io/badge/Gizlilik-%25100%20Yerel%20%28Offline%29-1B6B46.svg)](#gizlilik-ve-kvkk-prensibi)

> **e-Devlet Alt-Üst Soy Bilgisi** belgenizi **%100 kendi bilgisayarınızda** analiz eden; otomatik **Kütük Duvarı** çıkarımı, **interaktif Baba/Anne SVG soy ağaçları**, **3 yönlü Osmanlıca tarih çevirici (Hicrî ↔ Rûmî ↔ Milâdî)**, **1:1 Osmanlıca kanıt levhası kırpıcı**, **1905 (Rûmî 1320) İlçe Nüfus Müdürlüğü dilekçe üreteci**, **lüks A4 PDF rapor motoru** ve **WAF-korumalı Yapay Zekâ Ajan Becerisi (`SKILL.md`)** sunan açık kaynaklı soykütüğü stüdyosu.

---

## Görsel Önizleme (Sentetik Demo Verisiyle)

### 1. Yerel Web Stüdyosu — Kütük Duvarı & İnteraktif SVG Soy Ağacı
![Web Stüdyosu Genel Bakış](docs/screenshots/web_studio_overview.png)
![İnteraktif SVG Soy Ağacı](docs/screenshots/web_studio_pedigree.png)

### 2. Tek Tıkla Üretilen Paylaşılabilir A4 PDF Raporu (Kapak & Dinamik Şecere)
![Sentetik Demo A4 PDF Önizlemesi](docs/screenshots/demo_pdf_preview.png)

---

## Öne Çıkan Özellikler

| Modül | Ne Yapar? |
|---|---|
| **Yerel Web Stüdyosu (`soykutugu serve`)** | Tarayıcıda `http://127.0.0.1:8765` adresinde açılır. e-Devlet `.pdf`, `.json` veya `.csv` sürükle-bırak yükleme, 5 sekmeli arayüz ve tek tıkla A4 PDF indirme. |
| **e-Devlet PDF / JSON / CSV Ayrıştırıcı** | Resmî *Alt-Üst Soy Bilgisi Sorgulama* PDF satırlarını doğrulanmış JSON modeline dönüştürür; Türkçe `İ/I` büyük-küçük harf bozulmalarını önler. |
| **Otomatik Kütük Duvarı & 1905 Dilekçe Üreteci** | En eski kök ataları, eksik anne/baba kayıtlarını, köy/ilçe dağılımını ve her **İlçe Nüfus Müdürlüğü** için hazır **1905 (Rûmî 1320) Esas Defteri** dilekçe metinlerini otomatik çıkarır. |
| **Dinamik SVG Soy Ağacı Motoru** | Herhangi bir aile ağacı için çakışmasız Baba Tarafı ve Anne Tarafı SVG pedigri grafikleri (7 kuşağa kadar + yeşil BOA arşiv uzantı kartları) çizer. |
| **3 Yönlü Osmanlıca Tarih Çevirici** | Hicrî Kamerî ↔ Rûmî Malî ↔ Milâdî Gregoryen dönüşümü; tüm Osmanlıca ay kısaltmaları (`M, S, Ra, R, Ca, C, B, Ş, N, L, Za, Z`), `Gurre / Evâ'il / Evâsıt / Evâhir / Selh` aralıkları ve **1 Mart 1333 (1917) Rûmî Takvim Islahı** desteği. |
| **1:1 Kanıt Levhası Stüdyosu** | Çift varaklı Osmanlıca defter taramalarını sağ/sol varak olarak böler, oransal 2×–3× paleografi kırpmaları yapar ve PDF boyutunu optimize eder. |
| **Lüks A4 PDF Rapor Motoru + Görsel QA** | Bordo–Altın–Parşömen mizanpajlı paylaşılabilir A4 PDF üretir; opsiyonel Ghostscript (`gs`) ile her sayfayı PNG'ye rasterize edip taşma kontrolüne hazırlar. |
| **Yapay Zekâ Ajan Becerisi (`skill/`)** | Antigravity, Claude Code ve Cursor için geliştirilmiş `SKILL.md` ve `>= 3350 ms` sıralı, WAF (`HTTP 418`) korumalı `dab_helpers.js`. |

---

## Osmanlı Kayıtları Nasıl Araştırılır? (Özet Yol Haritası)

e-Devlet *Alt-Üst Soy Bilgisi* belgeniz 1840–1905 arasında kesildiğinde izlenecek **6 adımlık bilimsel Osmanlı Arşivi yöntemi**:

1. **Kütük Duvarını Çıkar (`soykutugu analyze`):** En eski doğum yıllarını, `Cilt-Hâne-BSN` başlangıçlarını (ör. `BSN > 1` ise kapalı kütükte daha eski dedeler vardır) ve köyün/kazanın **eski Osmanlıca adını** tespit et.
2. **1905 (Rûmî 1320) Lakap Köprüsünü Al:** e-Devlet'te gizlenen eski sülâle lakabını (`...oğlu / ...zâde`) ve 1905 öncesi ölen babayı öğrenmek için ilgili **İlçe Nüfus Müdürlüğü**'ne hazır dilekçeyle başvur.
3. **BOA Kataloğunda Doğru Fonu Sıralı Tara (`katalog.devletarsivleri.gov.tr`):** `Özel Arama` ekranında sırayla **`NFS.d`** (1831–1845 nüfus — **kaza adıyla**), **`ML.VRD.TMT.d`** (1844–1845 temettuat — **köy adıyla**), **`C..EV.. / A.}DVN. / MVL`** (ferman & köy mahzarları) ve **`MAD.d / TT.d`** (1500–1700) fonlarını tek sekmede, yavaş ve sıralı (`>= 3.4 sn`, WAF `HTTP 418` korumalı) tara.
4. **Önce Fihrist → İkili Arama → Nokta Atışı Poz (`Mi`):** Tüm defteri taramak yerine önce `Mi=0` (bilgi formu), `Mi=1..2` (fihrist) ve `Mi=son` (toplam & mühür) pozlarına bak; fihrist yoksa ikili bölmeyle 4–5 hamlede köyüne in.
5. **Sağdan Sola 2×–3× Yakınlaştırma & Aritmetik Sağlama:** Çift varaklı defterlerde önce **sağ**, sonra **sol** sayfayı oku (`soykutugu plate --split right|left`); kritik yaş/kuruş rakamlarını (`٢/٦`, `٥/٠`, `٧/٨`) mutlaka 2×–3× kırpıp Temettuat gelir toplamlarını kalem kalem toplayarak doğrula.
6. **Çift-Defter Çapraz Kontrol & Dürüst Etiketleme:** 1840 Nüfus (`NFS.d`) + 1845 Temettuat (`ML.VRD.TMT.d`) + 1905 Esas Defteri üçlüsüyle çapraz doğrula; her bulguyu `[KESİN KANIT]`, `[ÇOK GÜÇLÜ EŞLEŞME]`, `[GÜÇLÜ ADAY]` veya `[1905 KÖPRÜSÜ]` etiketiyle raporla.

> **📖 Eksiksiz Ayrıntılı El Kitabı:** Tüm fon kodları, Osmanlıca defter anatomisi, rakam tablosu, kadın atalar için şer'iyye sicilleri, göçmen/mübadil kaynakları ve en sık yapılan 7 hata için tam kılavuzu okuyun:  
> 👉 **[Osmanlı Kayıtları Nasıl Araştırılır? — Tam Soykütüğü Rehberi (2026 → 1500)](docs/OSMANLI_KAYITLARI_ARASTIRMA_REHBERI.md)**

---

## Yapay Zekâ Ajanları ile Tam Otomasyon (Antigravity · Claude Code · Cursor · Gemini CLI)

Yukarıdaki tüm katalog taramalarını, 1831–1845 defter indirmelerini, 2×–3× Osmanlıca paleografi okumalarını ve A4 PDF rapor üretimini **şifrenizi hiçbir yere vermeden** yapay zekâ ajanınıza uçtan uca otomatize ettirebilirsiniz:

1. **Chrome DevTools MCP'yi bağlayın** (Antigravity'de yerleşik eklenti; Claude Code'da `claude mcp add chrome-devtools -- npx -y chrome-devtools-mcp@latest`; Cursor/VS Code/Gemini CLI/Codex CLI için hazır JSON/TOML ayarları rehberde).
2. **Chrome'da `katalog.devletarsivleri.gov.tr` girişinizi bizzat yapın.**
3. **Ajanınıza e-Devlet PDF'inizi verip `skill/SKILL.md` ile hazır ana promptu yapıştırın** — ajan `>= 3.4 sn` sıralı (WAF `HTTP 418` korumalı) aramayı, fihrist/ikili arama indirmesini, 2×–3× paleografi kırpmasını, aritmetik sağlamayı ve görsel QA'lı A4 PDF üretimini baştan sona otomatik tamamlar!

> **🤖 Kurulum, MCP Yapılandırması ve 4 Hazır Kopyala–Yapıştır Prompt:**  
> 👉 **[Yapay Zekâ Ajanları ile Otomasyon Rehberi (Antigravity · Claude Code · Cursor · Codex · Gemini CLI)](docs/YAPAY_ZEKA_ILE_OTOMASYON_REHBERI.md)**

---

## Gizlilik ve KVKK Prensibi

- **%100 Local-First:** Web Stüdyosu yalnızca `127.0.0.1` üzerinde çalışır; yüklediğiniz e-Devlet PDF'leri, nüfus kayıtları ve arşiv taramaları hiçbir dış sunucuya veya buluta gönderilmez.
- **Sıfır Kişisel Veri (Zero-PII):** Bu depodaki tüm örnek veriler (`examples/sentetik_proje_demo.json` ve `examples/demo_plates/`) tamamen kurgusal/sentetik olup gerçek kişilere ait değildir.
- **Otomatik Gizlilik Koruması:** `.gitignore` kişisel soykütüğü dosyalarını ve filigranlı BOA görsellerini engeller; `tests/test_privacy_guard.py` ise her GitHub Actions CI çalışmasında depoda kişisel veri sızıntısı olmadığını doğrular.
- **Şifre İstenmez:** Devlet Arşivleri (`katalog.devletarsivleri.gov.tr`) veya e-Devlet oturumu daima kullanıcı tarafından bizzat açılır.

---

## Hızlı Başlangıç (30 Saniye)

### Kurulum

```bash
git clone https://github.com/gorkemguler/osmanli-soykutugu-studio.git
cd osmanli-soykutugu-studio

python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

> **Not (PDF Üretimi):** A4 PDF ihracı için sisteminizde **Google Chrome** veya **Chromium** yüklü olması yeterlidir (macOS/Linux otomatik algılanır; özel yol için `CHROME_BIN` ortam değişkeni ayarlanabilir). Chrome yoksa HTML raporu doğrudan tarayıcıdan *"PDF olarak yazdır"* ile kaydedilebilir.

### 1. Yerel Web Stüdyosunu Başlatın

```bash
soykutugu serve
```

Tarayıcıda otomatik açılan `http://127.0.0.1:8765` ekranında **"✨ Örnek Aile (Demo)"** düğmesine tıklayarak tüm özellikleri anında deneyebilir veya kendi e-Devlet PDF'inizi sürükleyip bırakabilirsiniz.

### 2. Komut Satırı (CLI) Kullanımı

```bash
# e-Devlet PDF'ini doğrulanmış JSON'a çevir
soykutugu parse Alt_Ust_Soy.pdf -o calisma/edevlet.json

# Kütük duvarı, BOA arama kelimeleri ve 1905 dilekçe hedeflerini analiz et
soykutugu analyze examples/sentetik_proje_demo.json

# 3 yönlü Osmanlıca tarih çevirici (Hicrî / Rûmî / Milâdî)
soykutugu tarih hicri 29 Z 1256
soykutugu tarih hicri gurre M 1265
soykutugu tarih rumi 1 Mart 1320
soykutugu tarih miladi 1839-07-01

# Çift varaklı defter görselinden 1:1 kanıt levhası kırp
soykutugu plate tarama.jpg -o levhalar/L01.jpg --split right
soykutugu plate tarama.jpg -o levhalar/L02.jpg --crop 0.48,0.50,0.98,0.96

# Tek komutla paylaşılabilir A4 PDF raporu üret (+ opsiyonel Ghostscript görsel QA)
soykutugu build-pdf examples/sentetik_proje_demo.json -o demo_rapor.pdf --qa-dir pdf_qa/
```

---

## Yapay Zekâ Ajan Becerisi (`skill/SKILL.md`)

`skill/` klasörü, doğrudan **Antigravity**, **Claude Code** veya **Cursor** ajanı olarak kullanılmak üzere hazırlanmıştır:
- [skill/SKILL.md](skill/SKILL.md) — 6 aşamalı sıfır halüsinasyonlu Osmanlı Arşivi araştırma protokolü
- [skill/dab_helpers.js](skill/dab_helpers.js) — `katalog.devletarsivleri.gov.tr` için `>= 3350 ms` sıralı, `HTTP 418` korumalı yardımcı kütüphane
- [skill/references/fon-kodlari-ve-paleografya-rehberi.md](skill/references/fon-kodlari-ve-paleografya-rehberi.md) — BOA fon kodları (`NFS.d`, `ML.VRD.TMT.d`, `TT.d`, `MAD.d`, `C..EV..`, `A.}DVN.`) ve temel Osmanlıca paleografi rehberi
- [skill/references/gocmen-ve-mubadil-rehberi.md](skill/references/gocmen-ve-mubadil-rehberi.md) — Balkanlar, Adalar, Girit ve Kafkasya göçmen/mübadil aileleri için ek fon rehberi

---

## Proje Mimarisi

```text
osmanli-soykutugu-studio/
├── src/soykutugu_studio/
│   ├── models.py          # Pydantic şemaları (PersonRow, EvidencePlate, DossierProject)
│   ├── parser.py          # e-Devlet PDF (pypdf) + JSON + CSV ayrıştırıcı
│   ├── analyzer.py        # Kütük Duvarı, bölge analizi & 1905 dilekçe üreteci
│   ├── calendar_conv.py   # Hicrî ↔ Rûmî ↔ Milâdî (1917 takvim ıslahı dâhil)
│   ├── plate_builder.py   # 1:1 kırpma, çift varak bölme, kolaj & güvenli ZIP açıcı
│   ├── svg_pedigree.py    # Dinamik Baba / Anne SVG soy ağacı üreteci
│   ├── pdf_engine.py      # Lüks A4 HTML/CSS + Headless Chrome PDF + Ghostscript QA
│   ├── text_utils.py      # Türkçe İ/I uyumlu metin normalizasyonu
│   ├── cli.py             # Rich + Click CLI (`soykutugu`)
│   └── web/               # FastAPI yerel sunucu + tek dosya modern Web Stüdyosu
├── skill/                 # Ajan becerisi (`SKILL.md`), `dab_helpers.js` ve rehberler
├── examples/              # %100 kurgusal/sentetik demo ailesi ve demo levhaları
├── docs/
│   ├── OSMANLI_KAYITLARI_ARASTIRMA_REHBERI.md  # Adım adım tam Osmanlı arşivi kılavuzu (2026 → 1500)
│   ├── YAPAY_ZEKA_ILE_OTOMASYON_REHBERI.md     # Antigravity, Claude Code, Cursor & CLI tam otomasyon kılavuzu
│   └── screenshots/       # Web Stüdyosu ve PDF önizleme ekran görüntüleri
└── tests/                 # Birim, API, PDF ve otomatik Gizlilik/PII koruma testleri
```

---

## Testleri Çalıştırma

```bash
pytest -v
```

---

## Teşekkür ve Lisans

Bu proje **MIT Lisansı** ile yayınlanmıştır ([LICENSE](LICENSE)).  
Arşiv araştırma metodolojisi, Osmanlıca tarih dönüşüm kuralları ve Devlet Arşivleri katalog yardımcı yaklaşımı; MIT lisanslı [devlet-arsivleri-soykutugu](https://github.com/shnfatih-hash/devlet-arsivleri-soykutugu) projesinden ve **Said Sürücü**'nün Osmanlı Arşivi soykütüğü seminerinden ilham alınarak geliştirilmiş; üzerine tam yığın yerel Web Stüdyosu, dinamik SVG şecere motoru, A4 PDF yayın hattı ve otomatik test/gizlilik altyapısı eklenmiştir.
