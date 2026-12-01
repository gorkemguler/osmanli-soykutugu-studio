# Yapay Zekâ Ajanları ile Osmanlı Arşivi Araştırmasını Otomatize Etme Rehberi

> **Antigravity · Claude Code · Cursor · Windsurf · Gemini CLI · Codex CLI**  
> Bu rehber; e-Devlet *Alt-Üst Soy Bilgisi* PDF'inizi verip, **şifrenizi hiçbir yere paylaşmadan** açık tarayıcı oturumunuz üzerinden
> Devlet Arşivleri Kataloğu (`katalog.devletarsivleri.gov.tr`) taramasını, 1831–1845 defter incelemesini, 2×–3× Osmanlıca
> paleografi okumasını, 1:1 kanıt levhası kırpmasını ve paylaşılabilir **A4 PDF raporu** üretimini yapay zekâ ajanlarına
> **uçtan uca otomatize ettirmenin** eksiksiz kurulum ve prompt kılavuzudur.

---

## İçindekiler

1. [Mimari Nasıl Çalışır? (Şifresiz, Yerel & WAF Korumalı)](#1-mimari-nasıl-çalışır-şifresiz-yerel--waf-korumalı)
2. [Platform Bazlı Kurulum (5 Dakikada Hazır)](#2-platform-bazlı-kurulum-5-dakikada-hazır)
   - [A. Google Antigravity ile Kurulum](#a-google-antigravity-ile-kurulum)
   - [B. Claude Code ile Kurulum](#b-claude-code-ile-kurulum)
   - [C. Cursor / Windsurf / VS Code ile Kurulum](#c-cursor--windsurf--vs-code-ile-kurulum)
   - [D. Gemini CLI & OpenAI Codex CLI ile Kurulum](#d-gemini-cli--openai-codex-cli-ile-kurulum)
3. [Ajanın Arka Planda Otomatik Yürüttüğü 6 Aşama](#3-ajanın-arka-planda-otomatik-yürüttüğü-6-aşama)
4. [Hazır Kopyala–Yapıştır Prompt Paketi (4 Senaryo)](#4-hazır-kopyalayapıştır-prompt-paketi-4-senaryo)
5. [WAF (`HTTP 418`), Oturum ve CAPTCHA Altın Kuralları](#5-waf-http-418-oturum-ve-captcha-altın-kuralları)
6. [Sık Karşılaşılan Sorunlar ve Çözümleri](#6-sık-karşılaşılan-sorunlar-ve-çözümleri)

---

## 1. Mimari Nasıl Çalışır? (Şifresiz, Yerel & WAF Korumalı)

Bir yapay zekâ ajanının Osmanlı Arşivi araştırmasını baştan sona otomatik yapabilmesi için yalnızca **3 parça** gerekir:

```text
┌─────────────────────────────────────────────────────────────────────────┐
│  1. SİZİN TARAYICINIZ (Chrome)                                          │
│     • katalog.devletarsivleri.gov.tr adresine e-Devlet ile BİZZAT       │
│       giriş yaparsınız (şifre & T.C. Kimlik No asla ajana verilmez).    │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │  Chrome DevTools MCP (yalnızca açık sekme)
                                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  2. YAPAY ZEKÂ AJANI (Antigravity / Claude Code / Cursor / Gemini CLI)  │
│     • skill/SKILL.md kurallarını okur                                   │
│     • skill/dab_helpers.js ile sıralı (>= 3.4 sn) katalog araması yapar │
│     • Fihrist (Mi=0,1,2,son) → ikili arama → paket paket varak indirir  │
│     • Vizyon (görsel okuma) yeteneğiyle 2×–3× kırpılmış Osmanlıcayı okur│
└───────────────────────────────┬─────────────────────────────────────────┘
                                │  Yerel Python Araçları (127.0.0.1 / CLI)
                                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  3. OSMANLI SOYKÜTÜĞÜ STÜDYOSU (soykutugu CLI & Web Stüdyosu)           │
│     • soykutugu parse     → e-Devlet PDF'ini sıfır hata JSON'a kilitler │
│     • soykutugu plate     → 1:1 kanıt levhalarını kırpar & optimize eder│
│     • soykutugu tarih     → Hicrî ↔ Rûmî ↔ Milâdî kesin çeviri yapar    │
│     • soykutugu build-pdf → SVG soy ağacı + A4 PDF + Ghostscript QA     │
└─────────────────────────────────────────────────────────────────────────┘
```

> **Neden Güvenli?**
> - Parola veya T.C. kimlik numaranızı ajana yazmazsınız; oturumu normal Chrome'da bizzat açarsınız.
> - Ajan yalnızca açık olan **Devlet Arşivleri** sekmesinden salt-okunur katalog araması ve görüntü okuma yapar.
> - Tüm PDF/JSON/görsel dosyaları **kendi bilgisayarınızda** (`.gitignore` ile korunan çalışma klasöründe) kalır.

---

## 2. Platform Bazlı Kurulum (5 Dakikada Hazır)

Önce bu projeyi bilgisayarınıza indirin ve kurun (tüm platformlar için ortak):

```bash
git clone https://github.com/gorkemguler/osmanli-soykutugu-studio.git
cd osmanli-soykutugu-studio
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

> **Ön Koşul (MCP için):** Bilgisayarınızda **Node.js 20+** (`npx` komutu) ve **Google Chrome** kurulu olmalıdır.

---

### A. Google Antigravity ile Kurulum

Google Antigravity, çoklu ajan (`subagent`) yapısı ve yerleşik **Chrome DevTools MCP** eklentisiyle bu iş akışı için en pürüzsüz ortamı sunar:

1. **Chrome DevTools Eklentisini Etkinleştirin:**
   - Antigravity **Plugins Manager** üzerinden `chrome-devtools-plugin` (Chrome DevTools MCP) eklentisinin aktif olduğundan emin olun.
2. **Beceriyi (`SKILL.md`) Antigravity'ye Tanıtın:**
   - Bu depoyu çalışma alanı (**Workspace**) olarak açın *veya* `skill/` klasörünü global beceri dizininize kopyalayın:
     ```bash
     mkdir -p ~/.gemini/antigravity/skills/osmanli-soykutugu-studio
     cp -R skill/* ~/.gemini/antigravity/skills/osmanli-soykutugu-studio/
     ```
3. **Tarayıcıda Giriş Yapın:**
   - Chrome'u açıp `https://katalog.devletarsivleri.gov.tr` adresine gidin ve e-Devlet/üyelik girişinizi **bizzat** yapın.
4. **Sohbeti Başlatın:**
   - e-Devlet *Alt-Üst Soy Bilgisi* PDF dosyanızı Antigravity sohbetine sürükleyip bırakın ve aşağıdaki [Ana Prompt](#prompt-1--tam-otomatik-uçtan-uca-araştırma--a4-pdf-raporu)'u yapıştırın!

> **Antigravity İpucu:** Antigravity'nin katalog taramasını ayrı bir alt ajana (`subagent`) devredip, ana ajanda 2×–3× paleografi okuma ve PDF üretimi yapması bağlam penceresini temiz tutar ve 80–150 varaklık büyük aile araştırmalarını tek oturumda bitirmenizi sağlar.

---

### B. Claude Code ile Kurulum

**Claude Code** (Anthropic CLI) üzerinden birebir aynı otomasyonu 2 komutta kurabilirsiniz:

1. **Chrome DevTools MCP Sunucusunu Ekleyin:**
   ```bash
   claude mcp add chrome-devtools -- npx -y chrome-devtools-mcp@latest
   ```
   *(Var olan, e-Devlet girişi yaptığınız Chrome penceresine bağlanmak için Chrome'u uzak hata ayıklama portuyla başlatıp `--browser-url=http://127.0.0.1:9222` parametresi ekleyebilirsiniz:)*
   ```bash
   # macOS — Ayrı profilde güvenli Chrome başlatma:
   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
     --remote-debugging-port=9222 \
     --user-data-dir="$HOME/.soykutugu-chrome-profile" &

   # Claude Code'a o Chrome'u bağla:
   claude mcp add chrome-devtools -- npx -y chrome-devtools-mcp@latest --browser-url=http://127.0.0.1:9222
   ```
2. **Beceriyi (`.claude/skills/`) Kopyalayın:**
   ```bash
   mkdir -p .claude/skills/osmanli-soykutugu-studio
   cp -R skill/* .claude/skills/osmanli-soykutugu-studio/
   ```
3. **Çalıştırın:**
   - Açılan Chrome'da `https://katalog.devletarsivleri.gov.tr` girişini yapın.
   - Terminalde `claude` komutunu çalıştırıp e-Devlet PDF yolunuzla birlikte [Ana Prompt](#prompt-1--tam-otomatik-uçtan-uca-araştırma--a4-pdf-raporu)'u gönderin.

---

### C. Cursor / Windsurf / VS Code ile Kurulum

**Cursor** (`.cursor/mcp.json`), **Windsurf** veya **VS Code** (`.vscode/mcp.json`) içinde aynı `chrome-devtools-mcp` yapılandırması kullanılır:

```json
{
  "mcpServers": {
    "chrome-devtools": {
      "command": "npx",
      "args": [
        "-y",
        "chrome-devtools-mcp@latest",
        "--browser-url=http://127.0.0.1:9222"
      ]
    }
  }
}
```

1. Yukarıdaki bloğu projenizdeki `.cursor/mcp.json` (veya `.vscode/mcp.json`) dosyasına kaydedin ve editörü yeniden başlatın.
2. Chrome'u `--remote-debugging-port=9222` ile başlatıp `katalog.devletarsivleri.gov.tr` girişini bizzat yapın.
3. Sohbette `@skill/SKILL.md` dosyasını etiketleyerek e-Devlet PDF'inizle birlikte [Ana Prompt](#prompt-1--tam-otomatik-uçtan-uca-araştırma--a4-pdf-raporu)'u çalıştırın.

---

### D. Gemini CLI & OpenAI Codex CLI ile Kurulum

- **Gemini CLI (`~/.gemini/settings.json`):**
  ```json
  {
    "mcpServers": {
      "chrome-devtools": {
        "command": "npx",
        "args": ["-y", "chrome-devtools-mcp@latest", "--browser-url=http://127.0.0.1:9222"]
      }
    }
  }
  ```
- **OpenAI Codex CLI (`~/.codex/config.toml`):**
  ```toml
  [mcp_servers.chrome-devtools]
  command = "npx"
  args = ["-y", "chrome-devtools-mcp@latest", "--browser-url=http://127.0.0.1:9222"]
  ```

Ardından komut satırında `skill/SKILL.md` dosyasını okuyarak başlamasını söylemeniz yeterlidir.

---

## 3. Ajanın Arka Planda Otomatik Yürüttüğü 6 Aşama

Doğru prompt ve `skill/SKILL.md` verildiğinde yapay zekâ ajanı tüm süreci **insan eliyle haftalar sürecek işten dakikalar içinde tamamlanan disiplinli bir boru hattına** dönüştürür:

| Aşama | Ajanın Otomatik Yaptığı İş | Kullandığı Araç / Komut |
|---|---|---|
| **1. JSON Kilitleme** | e-Devlet PDF'indeki her satırı (ad, baba, ana, tarih, C-H-B) eksiksiz JSON'a aktarır; raporda uydurma isim/tarih riskini sıfırlar. | `soykutugu parse` & `soykutugu analyze` |
| **2. Tarihî Yer Adı Eşleştirme** | Modern köy/ilçelerin 18.–19. yüzyıl Osmanlıca adlarını ve eski kaza/sancak bağlılıklarını doğrular. | Web araştırması + `SKILL.md` kuralları |
| **3. Sıralı Katalog Taraması** | Açık `katalog.devletarsivleri.gov.tr` sekmesine `skill/dab_helpers.js` enjekte eder; her istek arasında **≥ 3.4 saniye** bekleyerek `NFS.d`, `ML.VRD.TMT.d`, `C..EV..`, `A.}DVN.`, `MVL`, `TT.d` fonlarını tarar. | Chrome DevTools MCP (`evaluate_script`) |
| **4. Fihrist → İkili Arama → Paket İndirme** | Önce `Mi=0, 1, 2` (kapak/fihrist) ve `Mi=son` (toplam/mühür) pozlarını çeker; fihrist yoksa ikili aramayla köy başlangıcını bulup 15–22 varaklık güvenli paketler hâlinde indirir. | `window.__SOYKUTUGU_DAB.fetchFolioDataUrl` |
| **5. 2×–3× Paleografi & Aritmetik Sağlama** | Çift varakları sağ/sol böler, hedef hâneleri 2×–3× yakınlaştırıp Osmanlıca metni okur; Temettuat kuruş toplamlarını kalem kalem toplayarak kendi okumasını matematiksel test eder. | `soykutugu plate --split` / `--crop` + Vizyon Okuma |
| **6. SVG Şecere, A4 PDF & Görsel QA** | Baba/Anne SVG soy ağaçlarını, 1:1 kanıt levhalarını, e-Satış `Mi` tablosunu ve 1905 dilekçelerini A4 PDF'e basar; Ghostscript ile her sayfayı PNG'ye çevirip taşma/kırpılma kontrolü yapar! | `soykutugu build-pdf --qa-dir` |

---

## 4. Hazır Kopyala–Yapıştır Prompt Paketi (4 Senaryo)

### Prompt 1 — Tam Otomatik Uçtan Uca Araştırma + A4 PDF Raporu
*(En sık kullanılan ana prompt — Antigravity, Claude Code, Cursor ve Gemini CLI'da birebir çalışır)*

```text
skill/SKILL.md ve docs/OSMANLI_KAYITLARI_ARASTIRMA_REHBERI.md dosyalarını okuyup kurallara harfiyen uy.

1. Eklediğim e-Devlet Alt-Üst Soy Bilgisi PDF dosyasını (`./calisma/Alt_Ust_Soy.pdf`) `soykutugu parse` ile
   `./calisma/01_edevlet_parsed.json` dosyasına kilitle ve `soykutugu analyze` ile hem baba hem anne tarafının
   Kütük Duvarını çıkar. Raporda bu JSON dışına tek bir isim veya tarih bile çıkma.
2. Tüm köy ve ilçelerin eski Osmanlıca adlarını ve 19. yüzyıl sancak/kaza bağlılıklarını doğrula.
3. Chrome'da halihazırda giriş yaptığım `katalog.devletarsivleri.gov.tr` sekmesinde `skill/dab_helpers.js`
   kullanarak STRICTLY SEQUENTIAL (>= 3400 ms bekleme, sıfır Promise.all; HTTP 418 veya CAPTCHA görürsen
   derhâl dur!) kuralıyla şu fonları tara: `NFS.d` (1831–1845), `ML.VRD.TMT.d` (1844–1845), `C..EV..`,
   `A.}DVN.`, `MVL`, `DH.MKT.` ve varsa `TT.d`.
4. Önce fihrist (`Mi=0, 1, 2`) ve kapanış mührü (`Mi=son`) pozlarını çek; ardından baba ve anne köylerimin
   1840 Nüfus ve 1845 Temettuat sayfalarını 15–20 varaklık paketler hâlinde indir.
5. Çift varakları sağ/sol bölerek köydeki tüm erkekleri oku; en eski atalarımın eşleşmelerini 2×–3×
   yakınlaştırmayla (`soykutugu plate`) doğrula ve Temettuat kuruş toplamlarının aritmetik sağlamasını yap.
   1905 Nüfus Defteri görülmeden hiçbir adaya "kesin" deme; dürüst kanıt etiketleri kullan.
6. En net 1:1 Osmanlıca kanıt levhalarını kırp, dinamik Baba/Anne SVG soy ağaçları, bütçeli BOA e-Satış `Mi`
   listesi ve ilgili İlçe Nüfus Müdürlükleri için hazır 1905 dilekçeleriyle birlikte paylaşılabilir A4 PDF
   raporunu üret (`soykutugu build-pdf --qa-dir`).
7. Ghostscript ile ürettiğin tüm PDF sayfalarını görsel olarak tek tek kontrol et; taşma veya kırpılma varsa
   düzeltip son hâlini teslim et.
```

---

### Prompt 2 — "Biz Buralara Nerelerden Geldik?" (Köken & Göç Hikâyesi Ekleme)

```text
Mevcut arşiv bulgularımıza ek olarak hem baba hem anne tarafımın köylerinin ve bağlı oldukları aşiret/cemaatlerin
13.–19. yüzyıl tarihî kökenini (Selçuklu/Beylikler, 16. yy Tapu Tahrir, Yörük/Türkmen iskânı veya göç/mübadele
izleri) akademik kaynaklar ve `NFS.d` aşiret defterleriyle çapraz doğrula; rapora "Biz Buralara Nerelerden
Geldik?" başlıklı ayrı bir Köken & Göç Atlası bölümü ekle ve PDF'i güncelle.
```

---

### Prompt 3 — İki Ailenin Ortak Köken & Göç Kitapçığı (Eş / Nişanlı Aileleri İçin)

```text
`./calisma_aile1/` ve `./calisma_aile2/` klasörlerindeki doğrulanmış e-Devlet JSON ve BOA arşiv bulgularını
karşılaştır:
1. İki aile arasında 1831–1905 kayıtlarında doğrudan akrabalık, aynı köy/aşiret veya ekonomik ortaklık izi
   var mı? Kanıtlı biçimde test et.
2. Her iki ailenin Anadolu/Rumeli köken ve göç hikâyesini karşılaştırmalı zaman çizelgesi ve görsel haritayla
   tek bir paylaşılabilir "İki Ailenin Köken ve Göç Atlası" A4 PDF kitapçığına dönüştür.
```

---

### Prompt 4 — Yarıda Kalan Araştırmayı Devam Ettirme / WAF Kurtarma

```text
Önceki oturumda `./calisma/` klasörüne indirdiğimiz mevcut JPEG varaklarını ve `02_katalog_taramasi.json`
dosyasını yeniden indirmeden oku. Kalan okunmamış varakları incele; yalnızca eksik kalan hedef köyün
`Mi` pozlarını >= 3500 ms sıralı gecikmeyle çekip 2×–3× paleografi doğrulamasıyla raporu tamamla.
```

---

## 5. WAF (`HTTP 418`), Oturum ve CAPTCHA Altın Kuralları

Devlet Arşivleri altyapısını yormamak ve hesabınızın geçici engelle karşılaşmaması için ajanınıza şu sınırları her zaman hatırlatın (`skill/SKILL.md` içinde yerleşiktir):

1. **Asla Paralel İstek Atmayın:** `Promise.all` veya aynı anda birden fazla sekme açmak saniyeler içinde `HTTP 418` tetikler. Her zaman **tek sekme + sıralı (`>= 3350 ms`)** çalışın.
2. **Paket Limiti:** Tek bir indirme turunda **15–22 varak** indirin, önce bunları okuyup analiz edin; gerçekten gerekliyse bir sonraki pakete geçin.
3. **CAPTCHA veya Yeniden Giriş Çıkarsa:** Ajan asla CAPTCHA aşmaya çalışmaz; durur ve size haber verir. Siz tarayıcıda doğrulamayı yapıp *"devam et"* dediğinizde kaldığı yerden sürer.
4. **Kişisel Verileri Koru:** Ajanın oluşturduğu `./calisma/` veya `./arastirma*/` klasörlerini asla kamuya açık Git deposuna `git add` ile eklemeyin (`.gitignore` bunları otomatik engeller).

---

## 6. Sık Karşılaşılan Sorunlar ve Çözümleri

| Sorun | Nedeni | Çözüm |
|---|---|---|
| **Ajan `katalog.devletarsivleri.gov.tr` oturumunu göremiyor** | MCP yeni/boş bir Chrome profili açmıştır. | Chrome'u `--remote-debugging-port=9222` ile başlatın ve MCP ayarında `--browser-url=http://127.0.0.1:9222` kullanın; girişi o pencerede yapın. |
| **`HTTP 418` (Erişim Engellendi) hatası** | İstek aralığı çok kısadır veya paralel istek atılmıştır. | Otomasyonu hemen durdurun, 5–10 dakika bekleyin, bekleme süresini `>= 3500 ms` yapıp yalnızca eksik `Mi` pozlarını çekin. |
| **Osmanlıca yaş veya kuruş rakamı şüpheli görünüyor** | Tam sayfa (uzak) görüntüden okunmaya çalışılmıştır. | Ajanın ilgili hâneyi `soykutugu plate --crop` ile 2×–3× kırpmasını ve Temettuat kalemlerini toplayarak aritmetik sağlama yapmasını isteyin. |
| **PDF üretilirken Chrome bulunamadı hatası** | Sistemde Chrome özel bir dizinde kuruludur. | `export CHROME_BIN="/yol/Google Chrome"` tanımlayın veya Web Stüdyosu'ndan HTML indirip tarayıcıda *PDF Olarak Yazdır* kullanın. |
