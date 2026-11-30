// Osmanlı Soykütüğü Stüdyosu — WAF (HTTP 418) Korumalı BOA Katalog Yardımcı Kütüphanesi
// T.C. Cumhurbaşkanlığı Devlet Arşivleri Başkanlığı Kataloğu (katalog.devletarsivleri.gov.tr)
// Salt-okunur, tek sekme, strict sequential (>= 3350 ms) hız korumalı yardımcı.
// İlham ve uyarlama: MIT lisanslı devlet-arsivleri-soykutugu projesi.
(() => {
  if (window.__SOYKUTUGU_DAB) return;

  const DEFAULT_DELAY_MS = 3400;
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  function assertSafeResponse(resp, htmlText = '') {
    if (resp.status === 418 || htmlText.includes('Erişim Engellendi')) {
      throw new Error(
        'HTTP 418 (WAF Hız Sınırı): Devlet Arşivleri güvenlik duvarı geçici engel uyguladı. ' +
        'Tüm otomatik istekleri DERHAL durdurun.'
      );
    }
    if (
      resp.redirected &&
      (resp.url.includes('Giris') || resp.url.includes('giris.turkiye.gov.tr'))
    ) {
      throw new Error(
        'Oturum süresi doldu veya e-Devlet girişine yönlendirildi. Kullanıcının bizzat giriş yapmasını bekleyin.'
      );
    }
  }

  /**
   * Arama.aspx üzerinde sıralı ve gecikmeli katalog araması yapar (asla paralel istek atmaz).
   */
  async function sequentialSearch(terms, delayMs = DEFAULT_DELAY_MS) {
    const safeDelay = Math.max(delayMs, 3350);
    const form = document.querySelector('form');
    if (!form) throw new Error('Arama formu bulunamadı. Önce Arama.aspx sayfasını açın.');

    const baseData = new FormData(form);
    const results = [];

    for (let i = 0; i < terms.length; i++) {
      const term = terms[i];
      if (i > 0) await sleep(safeDelay);

      const fd = new URLSearchParams();
      for (const [k, v] of baseData.entries()) {
        if (k === 'ctl00$Content$txtArama') fd.set(k, term);
        else if (!k.includes('btn')) fd.set(k, v);
      }
      fd.set('ctl00$Content$txtArama', term);
      fd.set('ctl00$Content$btnAra', 'Ara');

      const resp = await fetch(window.location.href, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: fd.toString(),
      });
      const html = await resp.text();
      assertSafeResponse(resp, html);

      const doc = new DOMParser().parseFromString(html, 'text/html');
      const totalMatch = doc.body.innerText.match(/Bulunan Kayıt Sayısı\s*:\s*(\d+)/);
      const rows = [...doc.querySelectorAll('table tr')].slice(1).map((tr) => {
        const tds = [...tr.querySelectorAll('td')].map((td) => td.innerText.trim()).filter(Boolean);
        const link = tr.querySelector('a[href*="BelgeGoster"]')?.href || '';
        return { tds, link };
      });
      results.push({
        term,
        total: totalMatch ? Number(totalMatch[1]) : rows.length,
        returnedRows: rows.length,
        rows,
      });
    }
    return results;
  }

  /**
   * BelgeGoster.aspx üzerinden tek bir pozun (Mi) görüntüsünü same-origin canvas ile JPEG DataURL'e çevirir.
   */
  async function fetchFolioDataUrl(belgeUrl, mi = 0, maxWidth = 1600, quality = 0.88) {
    const targetUrl = belgeUrl.replace(/([?&])Mi=\d+/, '$1Mi=' + mi);
    const resp = await fetch(targetUrl);
    const html = await resp.text();
    assertSafeResponse(resp, html);

    const doc = new DOMParser().parseFromString(html, 'text/html');
    const imgCountMatch = doc.body.innerText.match(/Görüntü Sayısı\s*:\s*(\d+)/);
    const src = doc.getElementById('sample_picture')?.src;
    if (!src) throw new Error('Belge görüntüsü (#sample_picture) bulunamadı.');

    const img = new Image();
    img.src = src;
    await img.decode();

    const scale = img.naturalWidth > maxWidth ? maxWidth / img.naturalWidth : 1;
    const w = Math.round(img.naturalWidth * scale);
    const h = Math.round(img.naturalHeight * scale);
    const canvas = document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    canvas.getContext('2d').drawImage(img, 0, 0, w, h);

    return {
      mi,
      imgCount: imgCountMatch ? Number(imgCountMatch[1]) : null,
      width: w,
      height: h,
      naturalWidth: img.naturalWidth,
      naturalHeight: img.naturalHeight,
      dataUrl: canvas.toDataURL('image/jpeg', quality),
    };
  }

  window.__SOYKUTUGU_DAB = {
    DEFAULT_DELAY_MS,
    sleep,
    sequentialSearch,
    fetchFolioDataUrl,
  };
})();
