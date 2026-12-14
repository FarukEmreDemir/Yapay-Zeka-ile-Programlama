import ast
from datetime import datetime
import os
import re
import subprocess
import sys

from google import genai
from google.genai import types
from google.genai.errors import APIError

VARSAYILAN_API_KEY = "AQ.Ab8RN6L5icLAdpe-lfSBMYXerQDdHubm8L8FpLhn9tMKIBS0iw"
VARSAYILAN_MODEL = "gemini-3.5-flash-lite"
URETILEN_TEST_DOSYASI = "test_uretilen.py"
RAPOR_DOSYASI = "rapor.txt"


def baslik_yaz() -> None:
    """Program basligini ve ana menuyu duzenli bicimde gosterir."""
    print("\n" + "=" * 62)
    print("  YAPAY ZEKA DESTEKLI OTOMATIK BIRIM TEST VE HATA ANALIZI")
    print("=" * 62)
    print("1 - Kaynak kodu goster")
    print("2 - Kaynak kodu sozdizimi kontrolu yap")
    print("3 - Yapay zeka ile test uret")
    print("4 - Uretilen testleri goster")
    print("5 - Testleri calistir")
    print("6 - Test sonuclarini analiz et")
    print("7 - Yapay zeka ile hata analizi yap")
    print("8 - Rapor olustur / goster")
    print("9 - Tum islemleri sirayla otomatik calistir")
    print("0 - Cikis")
    print("-" * 62)


def kaynak_kodu_oku(dosya_adi: str = "hedef.py") -> str | None:
    """Belirtilen Python dosyasini varlik kontrolu yaparak UTF-8 ile okur."""
    if not os.path.exists(dosya_adi):
        print(f"[HATA] '{dosya_adi}' dosyasi bulunamadi.")
        return None

    if not os.path.isfile(dosya_adi):
        print(f"[HATA] '{dosya_adi}' gecerli bir dosya degil.")
        return None

    try:
        with open(dosya_adi, "r", encoding="utf-8") as dosya:
            icerik = dosya.read()
        if not icerik.strip():
            print(f"[UYARI] '{dosya_adi}' dosyasi bos.")
            return None
        print(f"[OK] '{dosya_adi}' basariyla okundu.")
        return icerik
    except UnicodeDecodeError:
        print(f"[HATA] '{dosya_adi}' UTF-8 formatinda okunamadi.")
        return None
    except OSError as hata:
        print(f"[HATA] Dosya okuma hatasi: {hata}")
        return None


def kod_kontrol(kaynak_kod: str, dosya_adi: str = "hedef.py") -> bool:
    """ast.parse() kullanarak Python sozdizimini kontrol eder."""
    if not kaynak_kod or not kaynak_kod.strip():
        print("[HATA] Kontrol edilecek kaynak kod bos.")
        return False

    try:
        ast.parse(kaynak_kod, filename=dosya_adi)
        print(f"[OK] '{dosya_adi}' Python sozdizimi gecerli.")
        return True
    except SyntaxError as hata:
        satir = hata.lineno if hata.lineno is not None else "?"
        sutun = hata.offset if hata.offset is not None else "?"
        print(f"[HATA] '{dosya_adi}' dosyasinda sozdizimi hatasi tespit edildi!")
        print(f"       Satir: {satir}, Sutun: {sutun} -> {hata.msg}")
        return False


def _kod_metnini_temizle(yanit_metni: str) -> str:
    """Model yanitindaki olasi Markdown kod bloklarini temizler."""
    temiz = yanit_metni.strip()
    temiz = re.sub(r"^```(?:python)?\s*\n?", "", temiz, flags=re.IGNORECASE)
    temiz = re.sub(r"\n?```\s*\$", "", temiz)
    return temiz.strip()


def _istemci_olustur() -> genai.Client | None:
    """Ortam degiskeni veya varsayilan anahtar ile Gemini istemcisi olusturur."""
    api_key = (os.getenv("GEMINI_API_KEY") or VARSAYILAN_API_KEY).strip()
    if not api_key:
        print("[HATA] API anahtari bulunamadi.")
        return None
    try:
        return genai.Client(api_key=api_key)
    except Exception as hata:
        print(f"[HATA] Yapay zeka istemcisi olusturulamadi: {hata}")
        return None


def test_kodu_uret(
    kaynak_kod: str,
    hedef_dosya_adi: str = "hedef.py",
    model: str = VARSAYILAN_MODEL,
) -> str | None:
    """Kaynak kodu analiz ederek unittest tabanli Python test kodu uretir."""
    istemci = _istemci_olustur()
    if istemci is None:
        return None

    modul_adi = os.path.splitext(os.path.basename(hedef_dosya_adi))[0]

    sistem_mesaji = (
        "Sen deneyimli bir Python QA ve Test Otomasyon muhendisisin. "
        "Verilen Python kaynak kodu icin yalnizca standart kutuphane `unittest` kullanan "
        "calistirilabilir bir test dosyasi uret. "
        "Yanitinda kesinlikle Markdown kod blogu (```), aciklama veya ek metin kullanma; "
        "yalnizca dogrudan calistirilabilir saf Python kodu dondur. "
        "En az 8 anlamli `test_*` metodu yaz. "
        "Su senaryolari kapsa: normal durum (pozitif fiyat, adet ve gecerli indirim), "
        "sinir deger (%0, %100, 999 ve 1000 gibi esikler), hatali girdi (negatif fiyat, "
        "adet=0, negatif adet), gecersiz indirim orani (<0 veya >100), ondalikli deger (99.90 gibi), "
        "ValueError istisna testi, kargo kurali (ucretsiz kargo esiginin alti/ustu) ve buyuk degerler."
    )

    kullanici_mesaji = (
        f"Hedef modul adi: `{modul_adi}` (icinde `from {modul_adi} import ...` seklinde ice aktar). "
        f"Asagidaki kaynak kod icin kapsamli unittest test sinifi yaz:\n\n{kaynak_kod}"
    )

    print(f"[AI] ({model}) Kaynak kod analiz ediliyor ve unittest kodlari uretiliyor...")

    try:
        yanit = istemci.models.generate_content(
            model=model,
            contents=kullanici_mesaji,
            config=types.GenerateContentConfig(
                system_instruction=sistem_mesaji,
                temperature=0.2,
            ),
        )
        ham_kod = yanit.text or ""
        uretilen_kod = _kod_metnini_temizle(ham_kod)

        if not uretilen_kod:
            print("[HATA] Yapay zeka bos test kodu dondurdu.")
            return None

        try:
            ast.parse(uretilen_kod)
            print("[OK] Yapay zeka test kodu basariyla uretildi ve sozdizimi dogrulandi.")
            return uretilen_kod
        except SyntaxError as ilk_hata:
            print(
                f"[UYARI] Uretilen test kodunda sozdizimi hatasi bulundu "
                f"(satir {ilk_hata.lineno}: {ilk_hata.msg}). Tek seferlik otomatik duzeltme isteniyor..."
            )
            duzeltme_mesaji = (
                f"Asagidaki test kodunda SyntaxError var: {ilk_hata.msg} (satir {ilk_hata.lineno}). "
                f"Yalnizca duzeltilmis saf Python unittest kodunu dondur, Markdown veya aciklama yazma:\n\n{uretilen_kod}"
            )
            duzeltme_yanit = istemci.models.generate_content(
                model=model,
                contents=duzeltme_mesaji,
                config=types.GenerateContentConfig(
                    system_instruction=sistem_mesaji,
                    temperature=0.1,
                ),
            )
            duzeltilmis_kod = _kod_metnini_temizle(duzeltme_yanit.text or "")
            if not duzeltilmis_kod:
                print("[HATA] Otomatik duzeltme yaniti bos geldi.")
                return None
            ast.parse(duzeltilmis_kod)
            print("[OK] Bozuk test kodu tek seferlik duzeltme ile gecerli hale getirildi.")
            return duzeltilmis_kod

    except SyntaxError as ikinci_hata:
        print(f"[HATA] Duzeltme sonrasi bile sozdizimi hatasi suruyor: {ikinci_hata.msg}")
        return None
    except APIError as api_hata:
        print(f"[HATA] Yapay zeka API hatasi: {api_hata}")
        return None
    except Exception as beklenmeyen_hata:
        print(f"[HATA] Test uretimi sirasinda beklenmeyen hata: {beklenmeyen_hata}")
        return None


def test_dosyasini_kaydet(
    test_kodu: str,
    cikti_dosyasi: str = URETILEN_TEST_DOSYASI,
) -> bool:
    """Uretilen test kodunu bos olmadigini dogrulayarak dosyaya kaydeder."""
    if not test_kodu or not test_kodu.strip():
        print(f"[HATA] Kaydedilecek test kodu bos. '{cikti_dosyasi}' olusturulmayacak.")
        return False

    try:
        with open(cikti_dosyasi, "w", encoding="utf-8") as dosya:
            dosya.write(test_kodu.strip() + "\n")

        if not os.path.exists(cikti_dosyasi) or os.path.getsize(cikti_dosyasi) == 0:
            print(f"[HATA] '{cikti_dosyasi}' dosyasi bos olustu veya kaydedilemedi.")
            return False

        print(f"[OK] Test kodlari '{cikti_dosyasi}' dosyasina kaydedildi.")
        return True
    except OSError as hata:
        print(f"[HATA] Test dosyasi kaydedilirken hata olustu: {hata}")
        return False


def testleri_calistir(test_dosyasi: str = URETILEN_TEST_DOSYASI) -> dict | None:
    """Uretilen unittest dosyasini subprocess ile calistirip ciktilari dondurur."""
    if not os.path.exists(test_dosyasi):
        print(f"[HATA] '{test_dosyasi}' bulunamadi. Once test uretip kaydedin.")
        return None

    if os.path.getsize(test_dosyasi) == 0:
        print(f"[HATA] '{test_dosyasi}' bos. Test calistirilamiyor.")
        return None

    print(f"[AŞAMA] '{test_dosyasi}' subprocess ile calistiriliyor...")

    proje_dizini = os.path.dirname(os.path.abspath(test_dosyasi)) or os.getcwd()
    env = os.environ.copy()
    mevcut_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = (
        f"{proje_dizini}{os.pathsep}{mevcut_pythonpath}"
        if mevcut_pythonpath
        else proje_dizini
    )

    try:
        sonuc = subprocess.run(
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                proje_dizini,
                "-p",
                os.path.basename(test_dosyasi),
                "-v",
            ],
            cwd=proje_dizini,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )

        stdout = sonuc.stdout or ""
        stderr = sonuc.stderr or ""
        birlesik_cikti = f"{stdout}\n{stderr}".strip()

        if birlesik_cikti:
            print(birlesik_cikti)

        basarili_mi = sonuc.returncode == 0
        if basarili_mi:
            print("[OK] Tum birim testleri basariyla gecti.")
        else:
            print(
                f"[UYARI] Test calistirma tamamlandi ancak basarisizlik/hata var "
                f"(returncode={sonuc.returncode})."
            )

        return {
            "test_dosyasi": test_dosyasi,
            "returncode": sonuc.returncode,
            "basarili_mi": basarili_mi,
            "stdout": stdout,
            "stderr": stderr,
            "cikti": birlesik_cikti,
        }
    except subprocess.TimeoutExpired:
        print("[HATA] Test calistirma zaman asimina ugradi (60 sn).")
        return None
    except OSError as hata:
        print(f"[HATA] Subprocess baslatilirken hata olustu: {hata}")
        return None


def test_sonucu_analiz_et(calistirma_sonucu: dict | None) -> dict | None:
    """Test ciktisindan toplam, gecen, basarisiz ve hata veren test sayilarini cikarir."""
    if not calistirma_sonucu:
        print("[UYARI] Analiz edilecek test sonucu bulunamadi. Once testleri calistirin.")
        return None

    cikti = calistirma_sonucu.get("cikti", "")
    returncode = calistirma_sonucu.get("returncode", 1)

    ran_eslesme = re.search(r"Ran\s+(\d+)\s+test", cikti)
    toplam_test = int(ran_eslesme.group(1)) if ran_eslesme else 0

    fail_eslesme = re.search(r"failures=(\d+)", cikti)
    error_eslesme = re.search(r"errors=(\d+)", cikti)

    basarisiz_sayisi = int(fail_eslesme.group(1)) if fail_eslesme else 0
    hata_sayisi = int(error_eslesme.group(1)) if error_eslesme else 0

    gecen_sayisi = max(0, toplam_test - basarisiz_sayisi - hata_sayisi) if toplam_test > 0 else 0

    if toplam_test == 0 and returncode != 0 and hata_sayisi == 0:
        hata_sayisi = 1

    ozet = (
        f"{toplam_test} testin {gecen_sayisi}'i gecti, "
        f"{basarisiz_sayisi} basarisiz, {hata_sayisi} hata verdi."
    )

    analiz = {
        "toplam": toplam_test,
        "gecen": gecen_sayisi,
        "basarisiz": basarisiz_sayisi,
        "hata": hata_sayisi,
        "basarili_mi": (
            returncode == 0
            and basarisiz_sayisi == 0
            and hata_sayisi == 0
            and toplam_test > 0
        ),
        "ozet": ozet,
        "cikti": cikti,
    }

    if analiz["basarili_mi"]:
        print(f"[OK] {ozet}")
    else:
        print(f"[UYARI] {ozet}")

    return analiz


def hata_analizi(
    kaynak_kod: str,
    test_kodu: str,
    analiz_sonucu: dict | None,
    hedef_dosya_adi: str = "hedef.py",
    model: str = VARSAYILAN_MODEL,
) -> str:
    """Basarisiz test ciktisini kaynak kod ve test koduyla birlikte AI'a gonderir."""
    if not analiz_sonucu:
        return "Analiz edilecek test sonucu bulunamadi."

    if analiz_sonucu.get("basarili_mi"):
        mesaj = "Tum testler basarili oldugu icin ek hata analizi gerekmedi."
        print(f"[OK] {mesaj}")
        return mesaj

    istemci = _istemci_olustur()
    if istemci is None:
        return "API istemcisi olusturulamadigi icin hata analizi yapilamadi."

    test_ozeti = analiz_sonucu.get("ozet", "Ozet bilgisi yok.")
    test_ciktisi = analiz_sonucu.get("cikti", "")

    sistem_mesaji = (
        "Sen kidemli bir Python QA ve Test Otomasyon muhendisisin. "
        "Verilen kaynak kod, uretilen unittest kodu ve test ciktisini inceleyerek "
        "hatalari net ve kisa maddelerle acikla. "
        "Ozellikle su soruyu acikca yanitla: 'Hata kaynak kodda mi, testte mi?' "
        "Gerekirse kisa bir duzeltme onerisi sun. Turkce yaz."
    )

    kullanici_mesaji = (
        f"Hedef Dosya: {hedef_dosya_adi}\n"
        f"Test Ozeti: {test_ozeti}\n\n"
        f"--- TEST CIKTISI ---\n{test_ciktisi}\n\n"
        f"--- KAYNAK KOD ({hedef_dosya_adi}) ---\n{kaynak_kod}\n\n"
        f"--- URETILEN TEST KODU ---\n{test_kodu}"
    )

    print(f"[AI] ({model}) Basarisiz test ciktilari ve kaynak kod analiz ediliyor...")

    try:
        yanit = istemci.models.generate_content(
            model=model,
            contents=kullanici_mesaji,
            config=types.GenerateContentConfig(
                system_instruction=sistem_mesaji,
                temperature=0.2,
            ),
        )
        ai_analiz_metni = (yanit.text or "").strip()
        if not ai_analiz_metni:
            return "Yapay zeka hata analizi icin bos yanit dondurdu."

        print("[AI] Hata analizi tamamlandi:")
        print("-" * 62)
        print(ai_analiz_metni)
        print("-" * 62)
        return ai_analiz_metni
    except APIError as api_hata:
        hata_metni = f"Yapay zeka hata analizi sirasinda API hatasi olustu: {api_hata}"
        print(f"[HATA] {hata_metni}")
        return hata_metni
    except Exception as beklenmeyen_hata:
        hata_metni = f"Yapay zeka hata analizi sirasinda beklenmeyen hata: {beklenmeyen_hata}"
        print(f"[HATA] {hata_metni}")
        return hata_metni


def rapor_olustur(
    hedef_dosya_adi: str,
    analiz_sonucu: dict | None,
    ai_analizi_metni: str = "",
    rapor_dosyasi: str = RAPOR_DOSYASI,
    gecmisi_koru: bool = True,
) -> bool:
    """Tarih-saat, test ozeti, test ciktisi ve AI analizini rapor.txt dosyasina yazar."""
    if not analiz_sonucu:
        print("[UYARI] Rapor olusturmak icin once testleri calistirip analiz etmelisiniz.")
        return False

    zaman_damgasi = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ozet = analiz_sonucu.get("ozet", "Ozet yok.")
    cikti = analiz_sonucu.get("cikti", "").strip() or "(Cikti yok)"
    ai_bolumu = ai_analizi_metni.strip() or "(Hata analizi calistirilmadi veya gerekmedi.)"

    bolum = (
        "=" * 70 + "\n"
        f"CALISTIRMA TARIH / SAAT : {zaman_damgasi}\n"
        f"HEDEF DOSYA           : {hedef_dosya_adi}\n"
        f"TEST OZETI            : {ozet}\n"
        + "-" * 70 + "\n"
        "TEST CIKTISI:\n"
        f"{cikti}\n"
        + "-" * 70 + "\n"
        "YAPAY ZEKA HATA ANALIZI:\n"
        f"{ai_bolumu}\n"
        + "=" * 70 + "\n\n"
    )

    mod = "a" if gecmisi_koru else "w"
    try:
        with open(rapor_dosyasi, mod, encoding="utf-8") as dosya:
            dosya.write(bolum)
        print(f"[OK] Rapor '{rapor_dosyasi}' dosyasina kaydedildi ({zaman_damgasi}).")
        return True
    except OSError as hata:
        print(f"[HATA] Rapor dosyasi yazilirken hata olustu: {hata}")
        return False


def hedef_dosya_sec(varsayilan: str = "hedef.py") -> str:
    """Klasordeki .py dosyalarini listeler ve klavyeden secim yaptirir."""
    mevcut_py_dosyalari = sorted(
        f
        for f in os.listdir(".")
        if os.path.isfile(f)
        and f.endswith(".py")
        and f not in {"main.py", URETILEN_TEST_DOSYASI}
    )

    if not mevcut_py_dosyalari:
        print(f"[UYARI] Listelenecek hedef .py dosyasi bulunamadi. '{varsayilan}' kullanilacak.")
        return varsayilan

    print("\nMevcut Hedef Python Dosyalari:")
    for idx, dosya in enumerate(mevcut_py_dosyalari, start=1):
        etiket = " (varsayilan)" if dosya == varsayilan else ""
        print(f"  {idx}) {dosya}{etiket}")

    secim = input(f"Dosya numarasini veya adini girin (Enter = '{varsayilan}'): ").strip()
    if not secim:
        return varsayilan

    if secim.isdigit():
        sira = int(secim)
        if 1 <= sira <= len(mevcut_py_dosyalari):
            return mevcut_py_dosyalari[sira - 1]
        print(f"[UYARI] Gecersiz sira numarasi. '{varsayilan}' secili kaldi.")
        return varsayilan

    if not secim.endswith(".py"):
        secim = f"{secim}.py"

    if os.path.exists(secim):
        return secim

    print(f"[UYARI] '{secim}' bulunamadi. '{varsayilan}' secili kaldi.")
    return varsayilan


def tum_islemleri_otomatik_calistir(hedef_dosya: str, durum: dict) -> None:
    """9 numarali secenek: tum asamalari dogru sirada otomatik calistirir."""
    print("\n[AŞAMA 1] Kaynak kod okunuyor...")
    kaynak_kod = kaynak_kodu_oku(hedef_dosya)
    if not kaynak_kod:
        print("[DURDURULDU] Kaynak kod okunamadigi icin sonraki asamalara gecilmedi.")
        return
    durum["kaynak_kod"] = kaynak_kod

    print("[AŞAMA 2] Python sozdizimi kontrol ediliyor...")
    sozdizimi_tamam = kod_kontrol(kaynak_kod, hedef_dosya)
    durum["sozdizimi_tamam"] = sozdizimi_tamam
    if not sozdizimi_tamam:
        print("[DURDURULDU] Sozdizimi hatali kaynak kod yapay zekaya gonderilmedi.")
        return

    print("[AŞAMA 3] Yapay zeka testleri uretiyor...")
    uretilen_kod = test_kodu_uret(kaynak_kod, hedef_dosya)
    if not uretilen_kod:
        print("[DURDURULDU] Test kodu uretilemedigi icin sonraki asamalara gecilmedi.")
        return
    durum["test_kodu"] = uretilen_kod

    print(f"[AŞAMA 4] {URETILEN_TEST_DOSYASI} kaydediliyor...")
    if not test_dosyasini_kaydet(uretilen_kod, URETILEN_TEST_DOSYASI):
        print("[DURDURULDU] Test dosyasi kaydedilemedigi icin test calistirma durduruldu.")
        return

    print("[AŞAMA 5] Testler calistiriliyor...")
    calistirma_sonucu = testleri_calistir(URETILEN_TEST_DOSYASI)
    if not calistirma_sonucu:
        print("[DURDURULDU] Testler calistirilamadi.")
        return
    durum["calistirma_sonucu"] = calistirma_sonucu

    print("[AŞAMA 6] Test sonuclari analiz ediliyor...")
    analiz_sonucu = test_sonucu_analiz_et(calistirma_sonucu)
    if not analiz_sonucu:
        print("[DURDURULDU] Test sonucu analiz edilemedi.")
        return
    durum["analiz_sonucu"] = analiz_sonucu

    if not analiz_sonucu.get("basarili_mi"):
        print("[AŞAMA 7] Yapay zeka hata analizi yapiyor...")
        durum["ai_analizi"] = hata_analizi(kaynak_kod, uretilen_kod, analiz_sonucu, hedef_dosya)
    else:
        durum["ai_analizi"] = "Tum testler basarili oldugu icin ek hata analizi gerekmedi."

    print(f"[AŞAMA 8] {RAPOR_DOSYASI} olusturuluyor...")
    rapor_olustur(hedef_dosya, analiz_sonucu, durum["ai_analizi"], RAPOR_DOSYASI, gecmisi_koru=True)


def menu() -> None:
    """Ana menuyu ve kullanici secimlerini yonetir."""
    hedef_dosya = "hedef.py"
    durum = {
        "kaynak_kod": None,
        "sozdizimi_tamam": False,
        "test_kodu": None,
        "calistirma_sonucu": None,
        "analiz_sonucu": None,
        "ai_analizi": "",
    }

    while True:
        baslik_yaz()
        sozdizimi_durumu = "OK" if durum["sozdizimi_tamam"] else "Kontrol Edilmedi"
        print(f"Aktif Hedef Dosya: {hedef_dosya}  |  Sozdizimi: {sozdizimi_durumu}")
        secim = input("Seciminiz (0-9, 'd' = dosya sec): ").strip().lower()

        if secim == "0":
            print("[OK] Programdan cikiliyor.")
            break

        elif secim == "d":
            yeni_dosya = hedef_dosya_sec(hedef_dosya)
            if yeni_dosya != hedef_dosya:
                hedef_dosya = yeni_dosya
                durum = {
                    "kaynak_kod": None,
                    "sozdizimi_tamam": False,
                    "test_kodu": None,
                    "calistirma_sonucu": None,
                    "analiz_sonucu": None,
                    "ai_analizi": "",
                }
                print(f"[OK] Aktif hedef dosya '{hedef_dosya}' olarak guncellendi.")

        elif secim == "1":
            kod = kaynak_kodu_oku(hedef_dosya)
            if kod:
                durum["kaynak_kod"] = kod
                print("\n--- KAYNAK KOD ---")
                print(kod)
                print("--------------------")

        elif secim == "2":
            kod = durum["kaynak_kod"] or kaynak_kodu_oku(hedef_dosya)
            if kod:
                durum["kaynak_kod"] = kod
                durum["sozdizimi_tamam"] = kod_kontrol(kod, hedef_dosya)

        elif secim == "3":
            kod = durum["kaynak_kod"] or kaynak_kodu_oku(hedef_dosya)
            if not kod:
                continue
            durum["kaynak_kod"] = kod

            if not durum["sozdizimi_tamam"]:
                durum["sozdizimi_tamam"] = kod_kontrol(kod, hedef_dosya)

            if not durum["sozdizimi_tamam"]:
                print("[UYARI] Sozdizimi hatali kaynak kod yapay zekaya gonderilmez.")
                continue

            uretilen = test_kodu_uret(kod, hedef_dosya)
            if uretilen and test_dosyasini_kaydet(uretilen, URETILEN_TEST_DOSYASI):
                durum["test_kodu"] = uretilen

        elif secim == "4":
            if not os.path.exists(URETILEN_TEST_DOSYASI) or os.path.getsize(URETILEN_TEST_DOSYASI) == 0:
                print(
                    f"[UYARI] Henuz '{URETILEN_TEST_DOSYASI}' olusturulmamis. "
                    "Once 3 numarali secenekle test uretin."
                )
                continue
            with open(URETILEN_TEST_DOSYASI, "r", encoding="utf-8") as f:
                print(f"\n--- URETILEN TEST KODU ({URETILEN_TEST_DOSYASI}) ---")
                print(f.read())
                print("----------------------------------------------")

        elif secim == "5":
            if not os.path.exists(URETILEN_TEST_DOSYASI) or os.path.getsize(URETILEN_TEST_DOSYASI) == 0:
                print(
                    "[UYARI] Test uretilmeden testler calistirilamaz. "
                    "Once 3 numarali secenekle test uretin."
                )
                continue
            sonuc = testleri_calistir(URETILEN_TEST_DOSYASI)
            if sonuc:
                durum["calistirma_sonucu"] = sonuc
                durum["analiz_sonucu"] = None

        elif secim == "6":
            if not durum["calistirma_sonucu"]:
                print("[UYARI] Once 5 numarali secenekle testleri calistirmalisiniz.")
                continue
            durum["analiz_sonucu"] = test_sonucu_analiz_et(durum["calistirma_sonucu"])

        elif secim == "7":
            if not durum["calistirma_sonucu"]:
                print("[UYARI] Hata analizi icin once 5 numarali secenekle testleri calistirin.")
                continue
            if not durum["analiz_sonucu"]:
                durum["analiz_sonucu"] = test_sonucu_analiz_et(durum["calistirma_sonucu"])
            kod = durum["kaynak_kod"] or kaynak_kodu_oku(hedef_dosya) or ""
            test_kod = durum["test_kodu"]
            if not test_kod and os.path.exists(URETILEN_TEST_DOSYASI):
                with open(URETILEN_TEST_DOSYASI, "r", encoding="utf-8") as f:
                    test_kod = f.read()
            durum["ai_analizi"] = hata_analizi(
                kod, test_kod or "", durum["analiz_sonucu"], hedef_dosya
            )

        elif secim == "8":
            if durum["analiz_sonucu"]:
                rapor_olustur(
                    hedef_dosya,
                    durum["analiz_sonucu"],
                    durum["ai_analizi"],
                    RAPOR_DOSYASI,
                    gecmisi_koru=True,
                )
            if os.path.exists(RAPOR_DOSYASI):
                with open(RAPOR_DOSYASI, "r", encoding="utf-8") as f:
                    print(f"\n--- {RAPOR_DOSYASI.upper()} ICERIGI ---")
                    print(f.read())
                    print("-------------------------")
            else:
                print("[UYARI] Henuz rapor olusturulmamis. Once testleri calistirip analiz edin.")

        elif secim == "9":
            tum_islemleri_otomatik_calistir(hedef_dosya, durum)

        else:
            print("[UYARI] Gecersiz secim! Lutfen 0-9 arasinda bir deger girin.")


def main() -> None:
    """Uygulama giris noktasi."""
    menu()


if __name__ == "__main__":
    main()