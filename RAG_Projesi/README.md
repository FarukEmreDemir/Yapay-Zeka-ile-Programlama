# Yapay Zekâ Destekli Kurumsal RAG Bilgi Sistemi

Bu proje, kurum içi belge üzerinde çalışan, önce soruyla en ilgili parçaları seçen (Retrieval) ve yalnızca seçilen bağlama dayanarak yanıt üreten (Generation) Python tabanlı bir RAG (Retrieval-Augmented Generation) soru-cevap uygulamasıdır.

## Kullanılan Teknolojiler ve Model Bilgisi
- **Programlama Dili:** Python 3
- **Kullanılan Kütüphane:** `google-genai` (Sürüm: `1.x.x` — kendi ortamındaki sürümü `python -m pip show google-genai` komutuyla kontrol edebilirsin)
- **Kullanılan Gemini Modeli:** `gemini-3.5-flash-lite` (`temperature=0` ayarı ile çalıştırılmaktadır)

## Ortam Değişkeni Tanımlama
Güvenlik gereği API anahtarı kaynak kod içinde yer almamaktadır. Çalıştırmadan önce ortam değişkeni olarak tanımlanmalıdır:

**Windows PowerShell:**
```powershell
