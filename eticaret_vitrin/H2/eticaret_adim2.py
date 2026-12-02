import json
import os
import re
import shutil
import sys
import google.generativeai as genai

API_KEY = os.getenv("GEMINI_API_KEY") or "AQ.Ab8RN6Ir-9Xv76P7-hE_r4vlpoyblc1x6efQyEXfs2lyHMKXPQ"
genai.configure(api_key=API_KEY)

MODEL_NAME = "gemini-3.5-flash-lite"

# Dosya yolu: C:\Users\Marmara\Desktop\FED\eticaret_vitrin\H2\eticaret_adim2.py
ADIM2_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(ADIM2_DIR)
ADIM1_DIR = os.path.join(BASE_DIR, "H1")


def kod_blogu_temizle(metin: str) -> str:
    temiz = metin.strip()
    temiz = re.sub(r"^```(?:javascript|js|html|css)?\s*\n", "", temiz, flags=re.IGNORECASE)
    temiz = re.sub(r"\n?```\s*$", "", temiz)
    return temiz.strip()


def adim1_dosyalarini_h2_ye_aktar() -> None:
    """H1 klasöründeki mevcut vitrin dosyalarını bozmadan H2 klasörüne kopyalar."""
    os.makedirs(ADIM2_DIR, exist_ok=True)
    kaynak_klasor = ADIM1_DIR if os.path.isdir(ADIM1_DIR) else BASE_DIR
    dosyalar = ["products.json", "index.html", "product.html", "contact.html"]

    for dosya in dosyalar:
        kaynak_yol = os.path.join(kaynak_klasor, dosya)
        hedef_yol = os.path.join(ADIM2_DIR, dosya)
        if os.path.exists(kaynak_yol):
            shutil.copy2(kaynak_yol, hedef_yol)
            print(f"{dosya} -> H2 klasörüne kopyalandı.")
        else:
            print(f"Uyarı: {kaynak_yol} bulunamadı.")


def mevcut_vitrin_baglami_oku() -> str:
    """H2 içindeki mevcut Nexus Elektronik vitrininin tasarım ve veri bağlamını okur."""
    parcalar: list[str] = []

    json_yolu = os.path.join(ADIM2_DIR, "products.json")
    if os.path.exists(json_yolu):
        with open(json_yolu, "r", encoding="utf-8") as f:
            urunler = json.load(f)
        if isinstance(urunler, list) and urunler:
            parcalar.append(
                f"Toplam ürün adedi: {len(urunler)}\nÖrnek ürün kaydı:\n"
                + json.dumps(urunler[0], ensure_ascii=False, indent=2)
            )

    for sayfa in ["index.html", "product.html", "contact.html"]:
        sayfa_yolu = os.path.join(ADIM2_DIR, sayfa)
        if os.path.exists(sayfa_yolu):
            with open(sayfa_yolu, "r", encoding="utf-8") as f:
                icerik = f.read()
            parcalar.append(f"--- {sayfa} (tasarım ve navbar bağlamı) ---\n{icerik[:5000]}")

    return "\n\n".join(parcalar)


def adim2_dosyalarini_uret(model: genai.GenerativeModel, baglam: str) -> dict[str, str]:
    """Tek API çağrısında app.js, cart.html ve checkout.html içeriklerini üretir."""
    prompt = rf"""Sen kıdemli bir frontend geliştiricisisin.
1. adımda oluşturulan **Nexus Elektronik** e-ticaret vitrinine (koyu lacivert `#0b1120` navbar/footer, açık gri/beyaz içerik alanı ve turkuaz/cyan `#00f5d4` vurgu rengi) birebir uyumlu 2. adım dosyalarını üret:
`app.js`, `cart.html` ve `checkout.html`.

MEVCUT VİTRİN BAĞLAMI:
{baglam}

ÇIKTI FORMATI (Başka hiçbir açıklama veya markdown metni yazma):
===APP.JS===
===CART.HTML===
===CHECKOUT.HTML===

ZORUNLU KURALLAR:
1. `app.js`:
   - Sepet verilerini `localStorage` üzerinde `'eticaret_sepet'` anahtarı altında `[{{ id, ad, fiyat, gorsel, adet, stok }}]` JSON dizisi olarak sakla ve oku.
   - `window.sepeteEkle = function(urun, adet = 1)`: ürün sepette varsa `adet` değerini artırır ama `urun.stok` sınırını asla aşmaz; yoksa yeni kayıt ekler. Rozeti anlık günceller ve sağ üstte 3 saniye görünüp kaybolan `'Ürün sepete eklendi!'` Toast bildirimi gösterir.
   - `window.adetDegistir = function(id, delta)`: sepetteki ürün adedini `delta` kadar değiştirir (`1` ile `stok` arasında tutar veya `0` ve altına inerse ürünü kaldırır).
   - `window.urunuSil = function(id)`: ilgili ürünü sepetten siler.
   - `window.sepetiTemizle = function()`: `'eticaret_sepet'` anahtarını temizler.
   - Tüm sayfalarda üst menüdeki `#sepet-sayac` elemanını toplam ürün adediyle (`reduce`) anlık güncelle.
   - DİKKAT: `app.js` içinde butonların konumunu, CSS'ini veya DOM yerini değiştiren hiçbir kod yazma! Sadece `#sepet-sayac` metnini güncelle ve toast bildirimi göster.
2. `cart.html`:
   - Mevcut **Nexus Elektronik** navbar (Marka adı: `Nexus Elektronik`, linkler: `Ana Sayfa` -> `index.html`, `İletişim` -> `contact.html`, sağ üstte `Sepetim` -> `cart.html` ve `<span id="sepet-sayac">0</span>`) ve footer yapısını birebir koru.
   - `<script src="app.js"></script>` dahil et.
   - Dinamik sepet tablosu: ürün görseli, adı, birim fiyatı, `-` / `+` adet kontrolü, satır toplamı ve silme butonu. Sepet boşsa `'Sepetiniz şu an boş'` mesajı ve `'Alışverişe Dön'` (`index.html`) butonu göster.
   - İndirim Kuponu Motoru: `'OGRENCI20'` girildiğinde ara toplamdan %20 indirim, `'HOSGELDIN100'` girildiğinde `100` TL sabit indirim uygula; geçersiz kodda kırmızı uyarı mesajı göster.
   - Sipariş Özeti Kartı: Ara Toplam, İndirim Tutarı, Kargo Ücreti (`1500` TL üzeri ücretsiz / `0` TL, `1500` TL altında `75` TL; sepet boşsa `0` TL), KDV (`%20`) ve Genel Toplam dinamik hesaplansın; `'Ödemeye Geç'` butonu `checkout.html` sayfasına yönlendirsin.
3. `checkout.html`:
   - Mevcut **Nexus Elektronik** navbar ve footer yapısını birebir koru; `<script src="app.js"></script>` dahil et.
   - Teslimat Adresi Formu: Ad Soyad, Telefon (`05XX` format kontrolü, örn. `/^05\d{{9}}$/`), İl/İlçe ve Açık Adres alanları + alan doğrulamaları.
   - İnteraktif Sanal Kredi Kartı: Kart Numarası (4'lü gruplar halinde), Kart Sahibi ve Son Kullanma Tarihinin görsel kart üzerinde anlık güncellenmesi; CVV alanına odaklanıldığında/tıklandığında kartın arka yüzünün CSS 3D flip (`transform: rotateY(180deg)`) ile dönmesi.
   - Sipariş Onayı & Takip Kodu: Doğrulamalar geçildikten sonra `'Siparişi Onayla'` butonuna basıldığında `sepetiTemizle()` ile sepeti temizle ve rastgele üretilen Sipariş Numarası (ör. `#SP-2026-4819`) ile sipariş özet fişini göster.
"""

    response = model.generate_content(
        prompt,
        generation_config={"temperature": 0.35, "max_output_tokens": 16000},
    )
    ham = response.text or ""

    etiketler = ["===APP.JS===", "===CART.HTML===", "===CHECKOUT.HTML==="]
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
        cikti[etiket] = kod_blogu_temizle(parca)

    return cikti

def eski_modali_temizle(html: str) -> str:
    """'Alışveriş Sepetiniz' içeren eski modal bloğunu ve eski sepet scriptini kaldırır."""
    # 'Alışveriş Sepetiniz' metnini içeren en yakın kapsayıcı div/modal bloğunu temizle
    idx = html.find("Alışveriş Sepetiniz")
    while idx != -1:
        # 'Alışveriş Sepetiniz' öncesindeki en yakın '<div' başlangıcını bul
        div_bas = html.rfind("<div", 0, idx)
        if div_bas == -1:
            break
        # Eşleşen kapanış </div> etiketini sayarak bul
        pos = div_bas
        derinlik = 0
        bulundu_son = -1
        while pos < len(html):
            acik = html.find("<div", pos)
            kapali = html.find("</div>", pos)
            if kapali == -1:
                break
            if acik != -1 and acik < kapali:
                derinlik += 1
                pos = acik + 4
            else:
                derinlik -= 1
                pos = kapali + 6
                if derinlik == 0:
                    bulundu_son = pos
                    break
        if bulundu_son != -1:
            html = html[:div_bas] + html[bulundu_son:]
        else:
            break
        idx = html.find("Alışveriş Sepetiniz")

    # Eski 'Siparişiniz başarıyla alındı!' alert satırını temizle
    html = re.sub(r'[^;\n]*Siparişiniz başarıyla alındı![^\n]*\n?', '', html)
    return html

def h2_sayfalarini_temizle_ve_bagla() -> None:
    """
    H2 içindeki index.html, product.html ve contact.html dosyalarında:
    1) Sağ üstteki Sepetim butonunu yerinde tutarak doğrudan cart.html'e yönlendirir.
    2) Eski modal açma kodlarını ve 'Siparişiniz başarıyla alındı!' alert'ini temizler.
    3) app.js dosyasını sayfa sonuna bağlar.
    """
    sayfalar = ["index.html", "product.html", "contact.html"]
    for sayfa in sayfalar:
        sayfa_yolu = os.path.join(ADIM2_DIR, sayfa)
        if not os.path.exists(sayfa_yolu):
            print(f"Uyarı: {sayfa_yolu} bulunamadı, atlandı.")
            continue

        with open(sayfa_yolu, "r", encoding="utf-8") as f:
            icerik = f.read()
            icerik = eski_modali_temizle(icerik)

        # 1. Eski modal / sepet tıklama fonksiyonlarını ezmek için Sepetim elemanına doğrudan yönlendirme ver
        icerik = re.sub(
            r'(<(?:a|button)\b[^>]*?(?:id=["\'][^"\']*sepet[^"\']*["\']|class=["\'][^"\']*sepet[^"\']*["\'])[^>]*?)(?:\s+onclick=["\'][^"\']*["\'])?(\s*>)',
            r'\1 onclick="window.location.href=\'cart.html\'; return false;"\2',
            icerik,
            flags=re.IGNORECASE,
        )

        # Eğer Sepetim linki <a href="#"> veya <a href="javascript:..."> şeklindeyse href="cart.html" yap
        icerik = re.sub(
            r'(<a\b[^>]*?)href=["\'](?:#|javascript:[^"\']*)["\']([^>]*?>\s*(?:<[^>]+>\s*)*Sepetim)',
            r'\1href="cart.html"\2',
            icerik,
            flags=re.IGNORECASE,
        )

        # 2. Eski modal açma ve eski 'Siparişiniz başarıyla alındı!' alert çağrılarını etkisizleştir
        icerik = icerik.replace('alert("Siparişiniz başarıyla alındı!")', 'window.location.href = "cart.html"')
        icerik = icerik.replace("alert('Siparişiniz başarıyla alındı!')", 'window.location.href = "cart.html"')

        # 3. app.js bağlantısını ekle
        if "app.js" not in icerik:
            if "</body>" in icerik:
                icerik = icerik.replace("</body>", '<script src="app.js"></script>\n</body>')
            else:
                icerik += '\n<script src="app.js"></script>\n'

        with open(sayfa_yolu, "w", encoding="utf-8") as f:
            f.write(icerik)
        print(f"H2/{sayfa} güncellendi (sağ üst Sepetim -> cart.html & app.js bağlı).")


def main() -> None:
    if not API_KEY or "GEMINI_API_ANAHTARINIZI_BURAYA_YAZIN" in API_KEY:
        print("HATA: Lütfen geçerli bir GEMINI_API_KEY tanımlayın.", file=sys.stderr)
        sys.exit(1)

    adim1_dosyalarini_h2_ye_aktar()

    model = genai.GenerativeModel(model_name=MODEL_NAME)
    baglam = mevcut_vitrin_baglami_oku()

    print("H2 klasöründe app.js, cart.html ve checkout.html üretiliyor...")
    dosyalar = adim2_dosyalarini_uret(model=model, baglam=baglam)

    for ad, etiket in [
        ("app.js", "===APP.JS==="),
        ("cart.html", "===CART.HTML==="),
        ("checkout.html", "===CHECKOUT.HTML==="),
    ]:
        hedef = os.path.join(ADIM2_DIR, ad)
        with open(hedef, "w", encoding="utf-8") as f:
            f.write(dosyalar[etiket])

    print("app.js, cart.html ve checkout.html H2 klasörüne kaydedildi.")
    h2_sayfalarini_temizle_ve_bagla()
    print(f"Tamamlandı! Tüm 2. adım dosyaları '{ADIM2_DIR}' klasöründe hazır.")


if __name__ == "__main__":
    main()