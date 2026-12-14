YAPAY ZEKA DESTEKLI OTOMATIK BIRIM TEST VE HATA ANALIZ SISTEMI

Kurulum ve Calistirma:
1. Gerekli kutuphaneyi kurun:
   pip install google-genai
2. main.py icindeki API anahtari ve model ayari (varsayilan olarak verilen anahtar ve lite model) ile
   hedef.py dosyasinin ayni klasorde (AI_Test_Projesi/) bulundugundan emin olun.
3. Uygulamayi baslatin:
   python main.py

Menu Ozeti:
- 1 : Kaynak kodu goster
- 2 : Kaynak kodu sozdizimi kontrolu yap (ast.parse)
- 3 : Yapay zeka ile unittest kodlari uret ve test_uretilen.py olarak kaydet
- 4 : Uretilen testleri goster
- 5 : Testleri subprocess ile calistir
- 6 : Test sonuclarini analiz et
- 7 : Yapay zeka ile hata analizi yap
- 8 : Rapor olustur (rapor.txt) ve goster
- 9 : Tum islemleri sirayla otomatik calistir
- 0 : Cikis

Uretilen Dosyalar:
- test_uretilen.py : Yapay zeka tarafindan uretilen unittest kodlari
- rapor.txt        : Tarih/saat, test ozeti ve yapay zeka hata analizi kayitlaris