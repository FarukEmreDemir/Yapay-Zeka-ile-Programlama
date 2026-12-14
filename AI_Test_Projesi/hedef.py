def siparis_tutari_hesapla(
    birim_fiyat: float,
    adet: int,
    indirim_orani: float = 0.0,
    ucretsiz_kargo_esigi: float = 1000.0,
    kargo_ucreti: float = 49.90,
) -> float:
    """
    Birim fiyat, adet ve indirim oranina gore toplam siparis tutarini hesaplar.
    Gecersiz girdilerde ValueError firlatir.
    """
    if isinstance(birim_fiyat, bool) or not isinstance(birim_fiyat, (int, float)):
        raise ValueError("Birim fiyat sayisal bir deger olmalidir.")
    if birim_fiyat <= 0:
        raise ValueError("Birim fiyat sifirdan buyuk olmalidir.")

    if isinstance(adet, bool) or not isinstance(adet, int) or adet <= 0:
        raise ValueError("Adet pozitif bir tam sayi olmalidir.")

    if isinstance(indirim_orani, bool) or not isinstance(indirim_orani, (int, float)):
        raise ValueError("Indirim orani sayisal bir deger olmalidir.")
    if indirim_orani < 0 or indirim_orani > 100:
        raise ValueError("Indirim orani 0 ile 100 arasinda olmalidir.")

    if (
        isinstance(ucretsiz_kargo_esigi, bool)
        or not isinstance(ucretsiz_kargo_esigi, (int, float))
        or ucretsiz_kargo_esigi < 0
    ):
        raise ValueError("Ucretsiz kargo esigi negatif olmayan bir sayi olmalidir.")

    if (
        isinstance(kargo_ucreti, bool)
        or not isinstance(kargo_ucreti, (int, float))
        or kargo_ucreti < 0
    ):
        raise ValueError("Kargo ucreti negatif olmayan bir sayi olmalidir.")

    ara_toplam = birim_fiyat * adet
    indirimli_tutar = round(ara_toplam * (1.0 - (indirim_orani / 100.0)), 2)

    if indirimli_tutar >= ucretsiz_kargo_esigi:
        toplam = indirimli_tutar
    else:
        toplam = indirimli_tutar + kargo_ucreti

    return round(toplam, 2)