import unittest
from hedef import siparis_tutari_hesapla

class TestSiparisTutariHesapla(unittest.TestCase):

    def test_normal_durum_kargo_haric(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=200.0, adet=6, indirim_orani=10.0, ucretsiz_kargo_esigi=1000.0, kargo_ucreti=49.90)
        self.assertEqual(sonuc, 1080.0)

    def test_normal_durum_kargo_dahil(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=100.0, adet=5, indirim_orani=0.0, ucretsiz_kargo_esigi=1000.0, kargo_ucreti=49.90)
        self.assertEqual(sonuc, 549.90)

    def test_sinir_deger_indirim_yok(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=50.0, adet=2, indirim_orani=0.0)
        self.assertEqual(sonuc, 149.90)

    def test_sinir_deger_tam_indirim(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=100.0, adet=5, indirim_orani=100.0, ucretsiz_kargo_esigi=1000.0)
        self.assertEqual(sonuc, 49.90)

    def test_sinir_deger_kargo_esigi_tam(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=1000.0, adet=1, indirim_orani=0.0, ucretsiz_kargo_esigi=1000.0)
        self.assertEqual(sonuc, 1000.0)

    def test_sinir_deger_kargo_esigi_alti(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=999.0, adet=1, indirim_orani=0.0, ucretsiz_kargo_esigi=1000.0, kargo_ucreti=49.90)
        self.assertEqual(sonuc, 1048.90)

    def test_hatali_girdi_negatif_fiyat(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(birim_fiyat=-10.0, adet=2)

    def test_hatali_girdi_sifir_fiyat(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(birim_fiyat=0.0, adet=2)

    def test_hatali_girdi_sifir_adet(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(birim_fiyat=100.0, adet=0)

    def test_hatali_girdi_negatif_adet(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(birim_fiyat=100.0, adet=-5)

    def test_gecersiz_indirim_orani_negatif(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(birim_fiyat=100.0, adet=1, indirim_orani=-0.1)

    def test_gecersiz_indirim_orani_fazla(self):
        with self.assertRaises(ValueError):
            siparis_tutari_hesapla(birim_fiyat=100.0, adet=1, indirim_orani=100.1)

    def test_ondalikli_degerler(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=99.90, adet=3, indirim_orani=10.0, ucretsiz_kargo_esigi=500.0, kargo_ucreti=15.50)
        self.assertEqual(sonuc, 285.23)

    def test_buyuk_degerler(self):
        sonuc = siparis_tutari_hesapla(birim_fiyat=1000000.0, adet=50, indirim_orani=5.0)
        self.assertEqual(sonuc, 47500000.0)

if __name__ == '__main__':
    unittest.main()
