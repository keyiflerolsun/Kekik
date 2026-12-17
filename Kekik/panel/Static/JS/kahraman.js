// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Kahraman: sayfanın ilk kartı. Solda halka, başlık cümlesi, lejant ve kısa bilgiler; sağda ürünün özeti (bölüm satırları,
//     ret nedenleri). baslik, cumle ve bilgi değerleri HTML'dir (çağıran kaçışlar); ad ve metinler düz metindir ===

import { kacir, sinif } from "./bicim.js";
import { durumHalkasi } from "./halka.js";

// lejant: [{ seviye, metin }] halkanın renk anahtarı; bilgi: [[ad, deger]] ("Proxmox 3/3"). İkisi aynı listede, lejant üst satırda
const bilgiListesi = (lejant, bilgi) => {
    const anahtar = lejant.map((l) => `<li class="kp-lejant ${sinif(l.seviye)}"><span class="kp-nokta"></span>${kacir(l.metin)}</li>`);
    const kisa    = bilgi.map(([ad, deger]) => `<li>${kacir(ad)} <b>${deger}</b></li>`);
    const parca   = anahtar.length && kisa.length ? [...anahtar, '<li class="kp-kir" aria-hidden="true"></li>', ...kisa] : [...anahtar, ...kisa];
    return parca.length ? `<ul class="kp-kahraman-bilgi">${parca.join("")}</ul>` : "";
};

// satirlar: sağ yarının bölüm satırları (bolumSatirlari, liste etiketi sagBaslik); yoksa kart tek sütun: boş sağ yarı kör bant olurdu.
// olculuyor: ilk ölçüm turu bitmedi. Halka gri iz, başlık "Ölçülüyor"; satırlar adlarıyla yerinde durur, değerin yerinde sönük
// "ölçülüyor" yazar. Kart dolu hâlin yerleşiminde kalır: yalnız halka ve cümleyle 1440'ta sağda ~1000 px boş bant kalıyordu
export const kahraman = ({ halka = "", baslik = "", cumle = "", lejant = [], bilgi = [], sagBaslik = "", satirlar = [], olculuyor = false, sinif : ek = "" }) => {
    const sag = bolumSatirlari(satirlar, { etiket : sagBaslik || "Bölümler", olculuyor });
    return `<section class="kp-kart kp-kahraman${ek ? ` ${ek}` : ""}"${olculuyor ? ' aria-busy="true"' : ""}>
        <div class="kp-kahraman-sol">${olculuyor ? durumHalkasi([], { ust : "—", alt : "ölçülüyor" }) : halka}<div class="kp-kahraman-metin"><h2 class="kp-kahraman-baslik">${
            olculuyor ? "Ölçülüyor" : baslik}</h2>${cumle ? `<p class="kp-kahraman-cumle">${cumle}</p>` : ""}${bilgiListesi(lejant, bilgi)}</div></div>${sag ? `
        <div class="kp-kahraman-sag">${sagBaslik ? `<h3 class="kp-alt-baslik">${kacir(sagBaslik)}</h3>` : ""}${sag}</div>` : ""}
    </section>`;
};

// Bölüm satırları: iki sütun, tek kalan son satır da tek sütun eninde (tam satırda 2560'ta ad ile değer ~1000 px ayrı düşüyordu).
// Satır { ad, seviye, deger, olcu, neden, href, nitelik }: deger HTML; neden yalnız sapan satırda, durum renginde tek satır (tamam
// hâlde açıklama yok). href ya da nitelik (ürünün data-*) satırı tıklanır yapar. olculuyor: değer yerinde sönük "ölçülüyor", nokta gri
export function bolumSatirlari(ogeler, { etiket = "Bölümler", olculuyor = false } = {}) {
    const satir = (o) => {
        const etik  = o.href ? "a" : o.nitelik ? "button" : "div";
        const ozn   = `${o.href ? ` href="${kacir(o.href)}"` : ""}${o.nitelik ? ` ${o.nitelik}` : ""}${etik === "button" ? ' type="button"' : ""}`;
        const deger = olculuyor
            ? '<b class="kp-bolum-deger kp-bolum-olculuyor">ölçülüyor</b>'
            : `<b class="kp-bolum-deger">${o.deger ?? "—"}${o.olcu ? `<small>${kacir(o.olcu)}</small>` : ""}</b>${
                o.neden ? `<small class="kp-bolum-neden">${kacir(o.neden)}</small>` : ""}`;
        return `<li class="kp-bolum ${sinif(olculuyor ? "gri" : o.seviye)}"><${etik} class="kp-bolum-ic"${ozn}><span class="kp-bolum-ad"><span class="kp-nokta"></span>${
            kacir(o.ad)}</span>${deger}</${etik}></li>`;
    };
    return ogeler.length ? `<ul class="kp-bolumler" aria-label="${kacir(etiket)}">${ogeler.map(satir).join("")}</ul>` : "";
}
