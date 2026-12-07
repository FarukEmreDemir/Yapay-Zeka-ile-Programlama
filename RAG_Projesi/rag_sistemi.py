import os
import re
from datetime import datetime
from google import genai
from google.genai import types

BELGE_DOSYASI = "kurum_belgesi.txt"
LOG_DOSYASI = "rag_log.txt"
MODEL_ADI = "gemini-3.5-flash-lite"


def belgeyi_parcala(metin: str) -> list[str]:
    """Kurum belgesini boş olmayan satırlara/parçalara ayırır."""
    parcalar = []
    for satir in metin.splitlines():
        temiz_satir = satir.strip()
        if temiz_satir:
            parcalar.append(temiz_satir)
    return parcalar


def kelimelere_ayir(metin: str) -> list[str]:
    """Metni Türkçe kurallarına uygun küçük harfe çevirir, noktalama işaretlerini
    temizler ve anlamlı kelimelere böler."""
    kucuk_metin = metin.replace("İ", "i").replace("I", "ı").lower()
    temiz_metin = re.sub(r"[^a-zçğıöşü0-9\s]", " ", kucuk_metin)
    kelimeler = temiz_metin.split()

    etkisiz_kelimeler = {"ve", "ile", "da", "de", "bir", "bu", "şu", "o", "için", "en"}
    return [k for k in kelimeler if k not in etkisiz_kelimeler]


def benzerlik_hesapla(soru: str, parca: str) -> float:
    """Soru ile bir belge parçası arasındaki ortak kelimelere göre benzerlik puanı üretir."""
    soru_kelimeleri = set(kelimelere_ayir(soru))
    parca_kelimeleri = set(kelimelere_ayir(parca))

    if not soru_kelimeleri or not parca_kelimeleri:
        return 0.0

    ortak_kelimeler = soru_kelimeleri & parca_kelimeleri
    puan = len(ortak_kelimeler) / len(soru_kelimeleri)
    return round(puan, 4)


def ilgili_parcalari_getir(
    soru: str, parcalar: list[str], en_fazla: int = 3
) -> list[tuple[int, str, float]]:
    """Tüm parçaları puanlar, puanı 0 olanları eler, sıralar ve en iyi 3 parçayı döndürür."""
    puanli_parcalar = []

    for indeks, parca in enumerate(parcalar, start=1):
        puan = benzerlik_hesapla(soru, parca)
        if puan > 0:
            puanli_parcalar.append((indeks, parca, puan))

    puanli_parcalar.sort(key=lambda x: x[2], reverse=True)
    return puanli_parcalar[:en_fazla]


def geminiye_sor(soru: str, secilen_parcalar: list[tuple[int, str, float]]) -> str:
    """Seçilen bağlam parçaları ve soruyu Gemini API'ye gönderip cevabı döndürür."""
    if not secilen_parcalar:
        return "Bu bilgi kurum belgesinde bulunmamaktadır."

    baglam_satirlari = [
        f"[Parça {parca_no} | Benzerlik: {puan}] {parca_metni}"
        for parca_no, parca_metni, puan in secilen_parcalar
    ]
    baglam = "\n".join(baglam_satirlari)

    sistem_kurali = (
        "Sen yalnızca verilen KURUM BELGESİ bağlamına göre cevap veren bir kurumsal asistansın. "
        "Bağlamda açıkça bulunmayan hiçbir bilgiyi kendi genel bilginle tamamlama, yorumlama veya uydurma. "
        "Soru için verilen bağlamda yeterli/doğrudan bilgi yoksa tam olarak şu cevabı ver: "
        "'Bu bilgi kurum belgesinde bulunmamaktadır.'"
    )

    kullanici_mesaji = f"KURUM BELGESİ BAĞLAMI:\n{baglam}\n\nKULLANICI SORUSU:\n{soru}"

    client = genai.Client()  # GEMINI_API_KEY ortam değişkeninden otomatik okunur
    response = client.models.generate_content(
        model=MODEL_ADI,
        contents=kullanici_mesaji,
        config=types.GenerateContentConfig(
            system_instruction=sistem_kurali,
            temperature=0,
        ),
    )

    cevap = (response.text or "").strip()
    return cevap if cevap else "Bu bilgi kurum belgesinde bulunmamaktadır."


def sorguyu_kaydet(
    soru: str,
    cevap: str,
    secilen_parcalar: list[tuple[int, str, float]],
    log_yolu: str = LOG_DOSYASI,
) -> None:
    """Soru, cevap, kullanılan kaynak parçalar ve tarih/saat bilgisini rag_log.txt dosyasına yazar."""
    zaman_damgasi = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if secilen_parcalar:
        kaynaklar_metni = "\n".join(
            f"  - Parça {parca_no} (Puan: {puan}): {parca_metni}"
            for parca_no, parca_metni, puan in secilen_parcalar
        )
    else:
        kaynaklar_metni = "  - İlgili parça bulunamadı."

    kayit_blogu = (
        f"========================================\n"
        f"Tarih/Saat : {zaman_damgasi}\n"
        f"Soru       : {soru}\n"
        f"Kaynaklar  :\n{kaynaklar_metni}\n"
        f"Cevap      : {cevap}\n"
        f"========================================\n\n"
    )

    with open(log_yolu, "a", encoding="utf-8") as dosya:
        dosya.write(kayit_blogu)


def rag_sistemi_calistir() -> None:
    """Tüm RAG sürecini yönetir, sonuçları ekrana basar ve hataları kontrol eder."""
    print("=" * 60)
    print("   YAPAY ZEKÂ DESTEKLİ KURUMSAL RAG BİLGİ SİSTEMİ")
    print("=" * 60)

    # API anahtarı kontrolü
    if not os.environ.get("GEMINI_API_KEY"):
        print("HATA: GEMINI_API_KEY ortam değişkeni tanımlı değil!")
        print('Lütfen terminalde şu komutu çalıştırın: $env:GEMINI_API_KEY="ANAHTARINIZ"')
        return

    # Kurum belgesini okuma ve parçalama
    try:
        with open(BELGE_DOSYASI, "r", encoding="utf-8") as dosya:
            belge_metni = dosya.read()
    except FileNotFoundError:
        print(f"HATA: '{BELGE_DOSYASI}' dosyası bulunamadı. Lütfen dosyanın aynı klasörde olduğundan emin olun.")
        return
    except Exception as hata:
        print(f"HATA: Belge okunurken beklenmeyen bir sorun oluştu: {hata}")
        return

    parcalar = belgeyi_parcala(belge_metni)
    if not parcalar:
        print("HATA: Kurum belgesi boş görünüyor.")
        return

    print(f"Belge başarıyla yüklendi. Toplam parça sayısı: {len(parcalar)}")
    print("Çıkmak için 'q' yazıp Enter'a basın.\n")

    # Soru-cevap döngüsü
    while True:
        try:
            soru = input("Sorunuzu girin (Çıkış için 'q'): ").strip()
            if not soru:
                print("Lütfen boş olmayan bir soru girin.\n")
                continue

            if soru.lower() == "q":
                print("Sistem kapatılıyor. İyi çalışmalar!")
                break

            secilen_parcalar = ilgili_parcalari_getir(soru, parcalar, en_fazla=3)

            print("\n" + "-" * 60)
            print(f"Soru                 : {soru}")
            print(f"Toplam Parça Sayısı  : {len(parcalar)}")
            print("Bulunan İlgili Parçalar:")

            if secilen_parcalar:
                for parca_no, parca_metni, puan in secilen_parcalar:
                    print(f"  * [Parça {parca_no} | Puan: {puan}] {parca_metni}")
            else:
                print("  * Eşleşen ilgili belge parçası bulunamadı.")

            cevap = geminiye_sor(soru, secilen_parcalar)

            print(f"\nGemini Cevabı:\n  {cevap}")
            print("-" * 60 + "\n")

            sorguyu_kaydet(soru, cevap, secilen_parcalar)

        except Exception as hata:
            print(f"\nHATA: İşlem sırasında bir hata oluştu (API bağlantısı veya sistem hatası): {hata}\n")


if __name__ == "__main__":
    rag_sistemi_calistir()