import json
import os
import re
import sys
import time
from urllib.parse import quote_plus
import google.generativeai as genai

# Bu anahtar doğrudan tanımlanmıştır; istersen ortam değişkeniyle de ezebilirsin
API_KEY = os.getenv("GEMINI_API_KEY") or "AQ.Ab8RN6IpYz6DCn-CUeaDH_SKdqkaixfj1CptyCer3snbH3k3Ag"
genai.configure(api_key=API_KEY)

MODEL_NAME = "gemini-3.5-flash-lite"


def kod_blogu_temizle(metin: str) -> str:
    """Baş ve sondaki ```json, ```html veya ``` işaretlerini temizler."""
    temiz = metin.strip()
    temiz = re.sub(r"^```(?:json|html|javascript|js)?\s*\n", "", temiz, flags=re.IGNORECASE)
    temiz = re.sub(r"\n?```\s*$", "", temiz)
    return temiz.strip()


def anlamli_gorseller_ekle(urunler: list[dict]) -> list[dict]:
    """Her ürün için ürün adına özel placehold.co görsel URL'si üretir."""
    for urun in urunler:
        ad = str(urun.get("ad", f"Urun {urun.get('id', '')}")).strip()
        kisa_ad = " ".join(ad.split()[:4])
        encoded_text = quote_plus(kisa_ad)
        urun["gorsel"] = f"[https://placehold.co/600x400/1a1a2e/00f5d4?text=](https://placehold.co/600x400/1a1a2e/00f5d4?text=){encoded_text}"
    return urunler


def parti_urun_uret(
    model: genai.GenerativeModel,
    magaza_talebi: str,
    baslangic_id: int,
    adet: int,
    mevcut_kategoriler: list[str],
) -> list[dict]:
    """Belirtilen ID aralığında geçerli JSON ürün listesi üretir."""
    prompt = f"""Sen bir e-ticaret veri üreticisisin.
Kullanıcı mağaza talebi: {magaza_talebi}

Sadece geçerli bir JSON dizisi (`[...]`) döndür. Açıklama veya markdown metni yazma.
Tam olarak {adet} adet ürün nesnesi üret ve `id` değerlerini {baslangic_id}'den başlatarak 1'er artır.
Mümkünse şu kategorileri kullan ve çeşitlendir: {", ".join(mevcut_kategoriler)}.
Bazı ürünlerin `stok` değerini bilinçli olarak 1 ile 4 arasında ver (örneğin 2, 3, 4) ki `"Son X ürün!"` uyarısı test edilebilsin; diğerlerinde 5 ile 40 arası değerler kullan.
`eski_fiyat` değeri her zaman `fiyat` değerinden büyük olsun.
`gorsel` alanı mutlaka `[https://placehold.co/600x400/](https://placehold.co/600x400/)...` formatında olsun.

Her nesnenin şeması:
{{
  "id": {baslangic_id},
  "ad": "Özgün Ürün Adı",
  "kategori": "Kategori",
  "fiyat": 2450,
  "eski_fiyat": 2900,
  "stok": 3,
  "puan": 4.7,
  "gorsel": "[https://placehold.co/600x400/1a1a2e/00f5d4?text=Urun](https://placehold.co/600x400/1a1a2e/00f5d4?text=Urun)+{baslangic_id}",
  "kisa_aciklama": "Kısa ve net ürün açıklaması.",
  "ozellikler": ["Özellik 1", "Özellik 2", "Özellik 3"]
}}
"""
    response = model.generate_content(
        prompt,
        generation_config={"temperature": 0.4, "max_output_tokens": 16000},
    )
    ham = kod_blogu_temizle(response.text)
    veri = json.loads(ham)
    if not isinstance(veri, list):
        raise ValueError("Model çıktı olarak JSON dizisi döndürmedi.")
    return veri


def tum_urunleri_uret(model: genai.GenerativeModel, magaza_talebi: str, hedef_adet: int = 52) -> list[dict]:
    """50+ ürünü partiler halinde üretir ve birleştirir."""
    kategoriler = [
        "Klavye",
        "Mouse",
        "Kulaklık",
        "Monitör",
        "Koltuk",
        "Aksesuar",
        "Depolama",
        "Ağ & Donanım",
    ]
    tum_urunler: list[dict] = []
    siradaki_id = 1

    while len(tum_urunler) < hedef_adet:
        kalan = hedef_adet - len(tum_urunler)
        parti_adedi = min(20, kalan)
        print(f"Ürünler üretiliyor: {siradaki_id} - {siradaki_id + parti_adedi - 1} arası...")

        parti = parti_urun_uret(
            model=model,
            magaza_talebi=magaza_talebi,
            baslangic_id=siradaki_id,
            adet=parti_adedi,
            mevcut_kategoriler=kategoriler,
        )

        for urun in parti:
            urun["id"] = siradaki_id
            tum_urunler.append(urun)
            siradaki_id += 1

        time.sleep(1)

    return tum_urunler


def sepet_modali_enjekte_et(html_metni: str) -> str:
    """Üretilen HTML sayfasına çalışan Sepet Modalı HTML + JS kodunu ekler."""
    modal_ve_script = """
<!-- ORTAK SEPET MODALI -->
<div id="ortak-sepet-modal" style="display:none; position:fixed; inset:0; z-index:9999; background:rgba(0,0,0,0.78); backdrop-filter:blur(4px); align-items:center; justify-content:center; padding:16px;">
  <div style="background:#111827; color:#f3f4f6; border:1px solid #374151; border-radius:20px; width:100%; max-width:620px; max-height:85vh; display:flex; flex-direction:column; overflow:hidden; box-shadow:0 25px 50px rgba(0,0,0,0.6); font-family:inherit;">
    <div style="padding:18px 24px; border-bottom:1px solid #1f2937; display:flex; align-items:center; justify-content:space-between;">
      <strong style="font-size:1.2rem;">🛒 Sepetim</strong>
      <button type="button" id="ortak-sepet-kapat" style="background:transparent; border:none; color:#9ca3af; font-size:1.4rem; cursor:pointer;">✕</button>
    </div>
    <div id="ortak-sepet-icerik" style="padding:20px 24px; overflow-y:auto; flex-grow:1; display:flex; flex-direction:column; gap:12px;"></div>
    <div style="padding:18px 24px; border-top:1px solid #1f2937; background:#030712;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
        <span style="color:#9ca3af; font-size:0.95rem;">Genel Toplam</span>
        <strong id="ortak-sepet-toplam" style="font-size:1.35rem; color:#00f5d4;">₺0</strong>
      </div>
      <div id="ortak-sepet-mesaj" style="display:none; margin-bottom:10px; padding:10px 14px; border-radius:10px; background:rgba(16,185,129,0.15); color:#6ee7b7; border:1px solid rgba(16,185,129,0.3); font-size:0.9rem;"></div>
      <div style="display:flex; gap:10px;">
        <button type="button" id="ortak-sepet-temizle" style="padding:10px 16px; border-radius:12px; border:1px solid #374151; background:#1f2937; color:#e5e7eb; font-weight:600; cursor:pointer;">Sepeti Temizle</button>
        <button type="button" id="ortak-sepet-onayla" style="flex-grow:1; padding:10px 18px; border-radius:12px; border:none; background:#00f5d4; color:#030712; font-weight:700; cursor:pointer;">Siparişi Onayla</button>
      </div>
    </div>
  </div>
</div>
<script>
(function() {
  let katalogCache = [];
  fetch('products.json').then(r => r.json()).then(d => { katalogCache = d; }).catch(() => {});

  function sepetOku() {
    try { return JSON.parse(localStorage.getItem('sepet')) || []; } catch { return []; }
  }

  function sayacYenile() {
    const toplam = sepetOku().reduce((acc, item) => acc + (Number(item.adet) || 0), 0);
    const sayac = document.getElementById('sepet-sayac');
    if (sayac) sayac.textContent = toplam;
  }

  function sepetKaydet(yeniSepet) {
    localStorage.setItem('sepet', JSON.stringify(yeniSepet));
    sayacYenile();
    sepetCiz();
  }

  function sepetCiz() {
    const icerik = document.getElementById('ortak-sepet-icerik');
    const toplamEl = document.getElementById('ortak-sepet-toplam');
    if (!icerik || !toplamEl) return;

    const sepet = sepetOku();
    if (sepet.length === 0) {
      icerik.innerHTML = '<div style="text-align:center; padding:36px 12px; color:#9ca3af;">Sepetiniz şu an boş.</div>';
      toplamEl.textContent = '₺0';
      return;
    }

    let toplam = 0;
    icerik.innerHTML = sepet.map(item => {
      const araToplam = (Number(item.fiyat) || 0) * (Number(item.adet) || 1);
      toplam += araToplam;
      const gorsel = item.gorsel || ('[https://placehold.co/120x120/1a1a2e/00f5d4?text=](https://placehold.co/120x120/1a1a2e/00f5d4?text=)' + encodeURIComponent(item.ad || 'Urun'));
      return `
        <div style="display:flex; align-items:center; justify-content:space-between; gap:12px; background:#030712; border:1px solid #1f2937; border-radius:14px; padding:12px;">
          <div style="display:flex; align-items:center; gap:12px; min-width:0;">
            <img src="${gorsel}" alt="${item.ad}" style="width:54px; height:54px; border-radius:10px; object-fit:cover; flex-shrink:0;">
            <div style="min-width:0;">
              <a href="product.html?id=${item.id}" style="color:#fff; font-weight:700; text-decoration:none; display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${item.ad}</a>
              <span style="font-size:0.82rem; color:#9ca3af;">Birim: ₺${item.fiyat} • Ara Toplam: <strong style="color:#00f5d4;">₺${araToplam}</strong></span>
            </div>
          </div>
          <div style="display:flex; align-items:center; gap:6px; flex-shrink:0;">
            <button type="button" onclick="window.__sepetAdet(${item.id}, -1)" style="width:28px; height:28px; border-radius:8px; border:1px solid #374151; background:#1f2937; color:#fff; cursor:pointer;">-</button>
            <span style="min-width:22px; text-align:center; font-weight:700;">${item.adet}</span>
            <button type="button" onclick="window.__sepetAdet(${item.id}, 1)" style="width:28px; height:28px; border-radius:8px; border:1px solid #374151; background:#1f2937; color:#fff; cursor:pointer;">+</button>
            <button type="button" onclick="window.__sepetSil(${item.id})" style="margin-left:4px; width:28px; height:28px; border-radius:8px; border:1px solid rgba(239,68,68,0.3); background:rgba(239,68,68,0.12); color:#f87171; cursor:pointer;" title="Sil">🗑</button>
          </div>
        </div>
      `;
    }).join('');

    toplamEl.textContent = '₺' + toplam;
  }

  window.__sepetAdet = function(id, delta) {
    const sepet = sepetOku();
    const idx = sepet.findIndex(x => x.id === id);
    if (idx === -1) return;
    const urun = katalogCache.find(u => u.id === id);
    const maxStok = urun ? urun.stok : 99;
    const yeniAdet = sepet[idx].adet + delta;
    if (yeniAdet <= 0) {
      sepet.splice(idx, 1);
    } else if (yeniAdet <= maxStok) {
      sepet[idx].adet = yeniAdet;
    } else {
      alert('Stok sınırına ulaştınız!');
      return;
    }
    sepetKaydet(sepet);
  };

  window.__sepetSil = function(id) {
    sepetKaydet(sepetOku().filter(x => x.id !== id));
  };

  document.addEventListener('DOMContentLoaded', function() {
    sayacYenile();
    const modal = document.getElementById('ortak-sepet-modal');
    const mesajEl = document.getElementById('ortak-sepet-mesaj');
    const sayacEl = document.getElementById('sepet-sayac');

    function modalAc(e) {
      if (e) e.preventDefault();
      mesajEl.style.display = 'none';
      sepetCiz();
      modal.style.display = 'flex';
    }

    if (sayacEl) {
      const tetikleyici = sayacEl.closest('button, a, div') || sayacEl;
      tetikleyici.style.cursor = 'pointer';
      tetikleyici.addEventListener('click', modalAc);
    }

    document.querySelectorAll('a, button').forEach(el => {
      if (el.textContent && el.textContent.trim().toLowerCase().startsWith('sepet')) {
        el.style.cursor = 'pointer';
        el.addEventListener('click', modalAc);
      }
    });

    document.getElementById('ortak-sepet-kapat').addEventListener('click', () => { modal.style.display = 'none'; });
    modal.addEventListener('click', (e) => { if (e.target === modal) modal.style.display = 'none'; });
    document.getElementById('ortak-sepet-temizle').addEventListener('click', () => { sepetKaydet([]); });
    document.getElementById('ortak-sepet-onayla').addEventListener('click', () => {
      if (sepetOku().length === 0) {
        mesajEl.textContent = 'Sepetiniz boş olduğu için sipariş oluşturulamadı.';
        mesajEl.style.display = 'block';
        return;
      }
      sepetKaydet([]);
      mesajEl.textContent = 'Siparişiniz başarıyla onaylandı! Teşekkür ederiz.';
      mesajEl.style.display = 'block';
    });
  });
})();
</script>
"""
    if "</body>" in html_metni:
        return html_metni.replace("</body>", modal_ve_script + "\n</body>")
    return html_metni + modal_ve_script


def sayfalari_uret(
    model: genai.GenerativeModel,
    magaza_talebi: str,
    urunler: list[dict],
) -> dict[str, str]:
    """Birbirine bağlı index.html, product.html ve contact.html dosyalarını üretir."""
    ornek_urun = json.dumps(urunler[0], ensure_ascii=False, indent=2)
    kategoriler = sorted({u.get("kategori", "Genel") for u in urunler})

    prompt = f"""Sen kıdemli bir frontend geliştiricisisin.
Aşağıdaki mağaza talebi ve `products.json` verisine göre birbiriyle tamamen bağlantılı 3 HTML sayfası üret:
`index.html`, `product.html` ve `contact.html`.

Mağaza Talebi:
{magaza_talebi}

Toplam Ürün Sayısı: {len(urunler)}
Mevcut Kategoriler: {", ".join(kategoriler)}
Örnek Ürün Şeması (`products.json` içindeki ilk kayıt):
{ornek_urun}

ÇIKTI FORMATI (Başka hiçbir metin yazma):
===INDEX.HTML===
===PRODUCT.HTML===
===CONTACT.HTML===

ORTAK BAĞLANTI VE TASARIM KURALLARI:
1. Üç sayfada da birebir aynı üst menü (navbar) ve alt bilgi (footer) yapısı olsun.
2. Navbar'da marka logosu, "Ana Sayfa" (`index.html`), "İletişim" (`contact.html`) ve "Sepetim" butonu/alanı ile sağ üstte `<span id="sepet-sayac">0</span>` sayacı bulunsun.
3. Sepet durumu `localStorage` (`"sepet"`) içinde saklansın; her öğe `{{ id, ad, fiyat, gorsel, adet }}` yapısında kaydedilsin ve sayfa yüklendiğinde `#sepet-sayac` toplam ürün adedini göstersin.
4. `index.html`:
   - Hero banner, kampanya duyurusu, mağaza sloganı ve ürün gridine kaydıran buton içersin.
   - Canlı arama kutusu (`input` eventi) ve `products.json` içindeki benzersiz kategorilere göre dinamik filtre butonları ("Tümü" + kategoriler) içersin.
   - `fetch('products.json')` ile tüm ürünleri çeksin; indirim oranı rozeti (`Math.round((1 - fiyat/eski_fiyat)*100)`), `stok < 5` ise `"Son X ürün!"` uyarısı, `product.html?id=<id>` linki ve `"Sepete Ekle"` butonu içersin.
5. `product.html`:
   - `new URLSearchParams(window.location.search).get('id')` ile `products.json` içinden ilgili ürünü bulsun.
   - Geçersiz/eksik ID'de `"Ürün bulunamadı"` uyarısı göstersin.
   - Geçerli üründe büyük görsel, kategori etiketi, yıldız puanı, eski/yeni fiyat, `<ul>` teknik özellikler listesi, stok bilgisi, `1` ile `urun.stok` arasında sınırlandırılmış `- / +` adet seçici ve `"Sepete Ekle"` butonu içersin.
6. `contact.html`:
   - Kargo süresi, garanti koşulları ve müşteri memnuniyeti bilgi kartları içersin.
   - En az 4 sorudan oluşan, tıklandığında açılıp kapanan SSS akordeonu içersin.
   - Ad Soyad, E-posta, Konu ve Mesaj alanları bulunan formda boş alan ve e-posta format doğrulamasını JavaScript ile yapsın ve kullanıcıya anlaşılır geri bildirim versin.
"""

    response = model.generate_content(
        prompt,
        generation_config={"temperature": 0.4, "max_output_tokens": 16000},
    )
    ham = response.text or ""

    etiketler = ["===INDEX.HTML===", "===PRODUCT.HTML===", "===CONTACT.HTML==="]
    cikti: dict[str, str] = {}

    for i, etiket in enumerate(etiketler):
        bas = ham.find(etiket)
        if bas == -1:
            raise ValueError(f"Ayıraç bulunamadı: {etiket}")
        icerik_bas = bas + len(etiket)
        if i + 1 < len(etiketler):
            sonraki = ham.find(etiketler[i + 1], icerik_bas)
            if sonraki == -1:
                raise ValueError(f"Sonraki ayıraç bulunamadı: {etiketler[i + 1]}")
            parca = ham[icerik_bas:sonraki]
        else:
            parca = ham[icerik_bas:]
        cikti[etiket] = sepet_modali_enjekte_et(kod_blogu_temizle(parca))

    return cikti


def main() -> None:
    magaza_talebi = input("E-ticaret mağaza konseptinizi tanımlayın: ").strip()
    if not magaza_talebi:
        magaza_talebi = (
            "Modern, fütüristik bir oyuncu ekipmanları ve teknoloji mağazası (CyberGear) oluştur. "
            "Koyu tema (Dark Mode) üzerine neon turkuaz ve mor vurgular kullan. Ana sayfa, ürün detay "
            "ve iletişim sayfaları aynı üst menü (navbar) ve alt bilgi (footer) tasarımını paylaşsın. "
            "Ürünler ortak bir JSON dosyasından çekilsin; kategori filtreleme ve canlı arama çalışsın."
        )

    model = genai.GenerativeModel(model_name=MODEL_NAME)

    # 1. En az 50 ürünlük products.json üret, anlamlı görseller ekle ve doğrula
    urunler = tum_urunleri_uret(model=model, magaza_talebi=magaza_talebi, hedef_adet=52)
    urunler = anlamli_gorseller_ekle(urunler)
    json_metni = json.dumps(urunler, ensure_ascii=False, indent=2)
    dogrulanan = json.loads(json_metni)

    if not isinstance(dogrulanan, list) or len(dogrulanan) < 50:
        print(f"HATA: En az 50 ürün bekleniyordu, {len(dogrulanan)} üretildi.", file=sys.stderr)
        sys.exit(1)

    with open("products.json", "w", encoding="utf-8") as f:
        f.write(json_metni)

    print(f"products.json doğrulandı ve kaydedildi ({len(dogrulanan)} ürün).")

    # 2. Birbirine bağlı 3 HTML sayfasını üret (sepet modalı dahil) ve kaydet
    print("index.html, product.html ve contact.html üretiliyor...")
    sayfalar = sayfalari_uret(model=model, magaza_talebi=magaza_talebi, urunler=dogrulanan)

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(sayfalar["===INDEX.HTML==="])
    with open("product.html", "w", encoding="utf-8") as f:
        f.write(sayfalar["===PRODUCT.HTML==="])
    with open("contact.html", "w", encoding="utf-8") as f:
        f.write(sayfalar["===CONTACT.HTML==="])

    print("Tamamlandı! Oluşturulan dosyalar: products.json, index.html, product.html, contact.html")


if __name__ == "__main__":
    main()