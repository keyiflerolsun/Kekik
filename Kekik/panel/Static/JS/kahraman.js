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
// ekMetin: bilginin altına ürünün HTML'i (dağılım şeridi, eylem satırı); halka verilmezse metin sütunu kartın sol yarısını alır
export const kahraman = ({ halka = "", baslik = "", cumle = "", lejant = [], bilgi = [], ekMetin = "", sagBaslik = "", satirlar = [], olculuyor = false, sinif : ek = "" }) => {
    const sag = bolumSatirlari(satirlar, { etiket : sagBaslik || "Bölümler", olculuyor });
    return `<section class="kp-kart kp-kahraman${ek ? ` ${ek}` : ""}"${olculuyor ? ' aria-busy="true"' : ""}>
        <div class="kp-kahraman-sol">${olculuyor ? durumHalkasi([], { ust : "—", alt : "ölçülüyor" }) : halka}<div class="kp-kahraman-metin"><h2 class="kp-kahraman-baslik">${
            olculuyor ? "Ölçülüyor" : baslik}</h2>${cumle ? `<p class="kp-kahraman-cumle">${cumle}</p>` : ""}${bilgiListesi(lejant, bilgi)}${olculuyor ? "" : ekMetin}</div></div>${sag ? `
        <div class="kp-kahraman-sag">${sagBaslik ? `<h3 class="kp-alt-baslik">${kacir(sagBaslik)}</h3>` : ""}${sag}</div>` : ""}
    </section>`;
};

// Yükleniyor: dolu kahramanın kalıbı, satır satır aynı öğelerle (halka izi, başlık, cümle ve bilgi satırı; sağda bölüm satırları):
// iskeletten veriye geçerken kart boyu oynamaz. Liste iskeleti (iskeletKart) halka ve başlık yerine satır listesi çiziyordu.
// Sayılar gerçeğe yakın verilir: lejant ve bilgi bilgi listesinin öğe sayısı (dar ekranda dolu hâli gibi sarılır), satir sağdaki
// bölüm satırı; satir 0 ya da sagBaslik yoksa kart tek sütun, dolu hâli gibi
const isk = (en) => `<i class="kp-isk-parca kp-isk-metin" style="--kp-en:${en}"></i>`;
// halka false: halkasız kahramanın iskeleti (yüklenince sol sütun kaymaz)
export const kahramanIskelet = ({ sagBaslik = "", satir = 0, lejant = 0, bilgi = 1, halka = true, sinif : ek = "" } = {}) => {
    const oge  = (n, en) => Array.from({ length : n }, (_, i) => `<li>${isk(`${en[i % en.length]}ch`)}</li>`);
    const liste = lejant && bilgi ? [...oge(lejant, [8, 9, 7]), '<li class="kp-kir" aria-hidden="true"></li>', ...oge(bilgi, [10, 15])] : oge(lejant + bilgi, [10, 15]);
    const satirlar = Array.from({ length : satir }, (_, i) => `<li class="kp-bolum kp-gri"><div class="kp-bolum-ic"><span class="kp-bolum-ad"><span class="kp-nokta"></span>${
        isk(`${[9, 12, 8, 11][i % 4]}ch`)}</span><b class="kp-bolum-deger">${isk("3ch")}</b></div></li>`).join("");
    return `<section class="kp-kart kp-kahraman kp-kahraman-iskelet${ek ? ` ${ek}` : ""}" aria-busy="true" aria-label="Yükleniyor">
        <div class="kp-kahraman-sol">${halka ? durumHalkasi([], { ust : "", alt : "" }) : ""}<div class="kp-kahraman-metin"><h2 class="kp-kahraman-baslik">${isk("13ch")}</h2>
        <p class="kp-kahraman-cumle">${isk("20ch")}</p><ul class="kp-kahraman-bilgi">${liste.join("")}</ul></div></div>${sagBaslik && satir ? `
        <div class="kp-kahraman-sag"><h3 class="kp-alt-baslik">${kacir(sagBaslik)}</h3><ul class="kp-bolumler" aria-hidden="true">${satirlar}</ul></div>` : ""}
    </section>`;
};

// Bölüm satırları: iki sütun, tek kalan son satır da tek sütun eninde (tam satırda 2560'ta ad ile değer ~1000 px ayrı düşüyordu).
// Satır { ad, seviye, deger, olcu, neden, alt, href, nitelik }: deger ve alt HTML (alt sönük ayrıntı satırı, kesilmez); neden yalnız
// sapan satırda, durum renginde, kesilmeden sarılır (tamam hâlde açıklama yok).
// href ya da nitelik (ürünün data-*) satırı tıklanır yapar. olculuyor: değer yerinde sönük "ölçülüyor", nokta gri
export function bolumSatirlari(ogeler, { etiket = "Bölümler", olculuyor = false } = {}) {
    const satir = (o) => {
        const etik  = o.href ? "a" : o.nitelik ? "button" : "div";
        const ozn   = `${o.href ? ` href="${kacir(o.href)}"` : ""}${o.nitelik ? ` ${o.nitelik}` : ""}${etik === "button" ? ' type="button"' : ""}`;
        const deger = olculuyor
            ? '<b class="kp-bolum-deger kp-bolum-olculuyor">ölçülüyor</b>'
            : `<b class="kp-bolum-deger">${o.deger ?? "—"}${o.olcu ? `<small>${kacir(o.olcu)}</small>` : ""}</b>${
                o.neden ? `<small class="kp-bolum-neden">${kacir(o.neden)}</small>` : ""}${o.alt ? `<small class="kp-bolum-alt">${o.alt}</small>` : ""}`;
        return `<li class="kp-bolum ${sinif(olculuyor ? "gri" : o.seviye)}"><${etik} class="kp-bolum-ic"${ozn}><span class="kp-bolum-ad"><span class="kp-nokta"></span>${
            kacir(o.ad)}</span>${deger}</${etik}></li>`;
    };
    return ogeler.length ? `<ul class="kp-bolumler" aria-label="${kacir(etiket)}">${ogeler.map(satir).join("")}</ul>` : "";
}
