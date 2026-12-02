const SEPET_KEY = "eticaret_sepet";

function sepetiOku() {
  try {
    const ham = JSON.parse(localStorage.getItem(SEPET_KEY));
    return Array.isArray(ham) ? ham : [];
  } catch (e) {
    return [];
  }
}

function sepetiYaz(sepet) {
  localStorage.setItem(SEPET_KEY, JSON.stringify(sepet));
  sayaciGuncelle(sepet);
  window.dispatchEvent(new CustomEvent("sepet-guncellendi", { detail: sepet }));
}

function sayaciGuncelle(sepet = sepetiOku()) {
  const toplamAdet = sepet.reduce((acc, item) => acc + (parseInt(item.adet, 10) || 0), 0);
  document.querySelectorAll("#sepet-sayac, .sepet-sayac").forEach((el) => {
    el.textContent = toplamAdet;
  });
}

function toastGoster(mesaj = "Ürün sepete eklendi!") {
  let toast = document.getElementById("nexus-sepet-toast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "nexus-sepet-toast";
    toast.style.cssText =
      "position:fixed;top:20px;right:20px;z-index:99999;background:#0f172a;color:#00f5d4;border:1px solid #00f5d4;padding:12px 18px;border-radius:10px;font-weight:600;box-shadow:0 8px 24px rgba(0,0,0,0.25);transition:opacity 0.25s ease;opacity:0;pointer-events:none;";
    document.body.appendChild(toast);
  }
  toast.textContent = mesaj;
  toast.style.opacity = "1";
  clearTimeout(window.__nexusToastTimer);
  window.__nexusToastTimer = setTimeout(() => {
    toast.style.opacity = "0";
  }, 3000);
}

window.sepeteEkle = function (urun, adet = 1) {
  if (!urun) return;
  const sepet = sepetiOku();
  const ekAdet = Math.max(1, parseInt(adet, 10) || 1);
  const stokLimit = parseInt(urun.stok, 10);
  const gecerliStok = Number.isFinite(stokLimit) && stokLimit > 0 ? stokLimit : 99;

  const mevcutIndex = sepet.findIndex((item) => String(item.id) === String(urun.id));
  if (mevcutIndex !== -1) {
    const yeniAdet = (parseInt(sepet[mevcutIndex].adet, 10) || 1) + ekAdet;
    sepet[mevcutIndex].adet = Math.min(yeniAdet, gecerliStok);
    if (Number.isFinite(stokLimit) && stokLimit > 0) {
      sepet[mevcutIndex].stok = gecerliStok;
    }
  } else {
    sepet.push({
      id: urun.id ?? urun.ad,
      ad: urun.ad || "Ürün",
      fiyat: Number(urun.fiyat) || 0,
      gorsel: urun.gorsel || "",
      adet: Math.min(ekAdet, gecerliStok),
      stok: gecerliStok,
    });
  }

  sepetiYaz(sepet);
  toastGoster("Ürün sepete eklendi!");
};

window.adetDegistir = function (id, delta) {
  const sepet = sepetiOku();
  const idx = sepet.findIndex((item) => String(item.id) === String(id));
  if (idx === -1) return;

  const stokLimit = parseInt(sepet[idx].stok, 10);
  const gecerliStok = Number.isFinite(stokLimit) && stokLimit > 0 ? stokLimit : 99;
  const yeniAdet = (parseInt(sepet[idx].adet, 10) || 1) + (parseInt(delta, 10) || 0);

  if (yeniAdet <= 0) {
    sepet.splice(idx, 1);
  } else {
    sepet[idx].adet = Math.min(yeniAdet, gecerliStok);
  }

  sepetiYaz(sepet);
};

window.urunuSil = function (id) {
  const sepet = sepetiOku().filter((item) => String(item.id) !== String(id));
  sepetiYaz(sepet);
};

window.sepetiTemizle = function () {
  sepetiYaz([]);
};

document.addEventListener("DOMContentLoaded", () => {
  sayaciGuncelle();
});
