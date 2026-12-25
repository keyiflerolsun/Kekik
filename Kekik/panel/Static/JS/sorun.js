// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Sorun kartı: başlıkta sayım ya da sorunsuz hâl, süzgeç çipleri, satır açılınca ayrıntı. Satır:
//     { seviye, mesaj, alt, basladi, alanlar: [[ad, html]], susturuldu, nitelik, ac, href, son }; mesaj ve alt metin, alanların değeri
//     ve son HTML (çağıran kaçışlar). Alanlı satır açılır, href'li satır bağlantıdır, ikisi de yoksa düz satır; son satırın sağ ucu. Ayrıntı yalnız satırda olmayanı taşır: hangi alanın gireceği ürünün kararıdır ===

import { kacir, once, tarih, sinif, bolunmez, adresKir } from "./bicim.js";
import { suzgec as cipler } from "./suzgec.js";

const kritikMi = (s) => s.seviye === "kritik";

// Seviye simgesi: kritik daire, uyarı üçgen, gri (bilgi) i harfli daire; metin "!" / "▲" yazı tipine göre kayıyordu. Simge sınıfı tam yazılır: ürünün yerel
// alt kümesi kaynaktaki adları tarar
const SIMGE = { kritik : ["Kritik", "fa-circle-exclamation"], uyari : ["Uyarı", "fa-triangle-exclamation"], gri : ["Bilgi", "fa-circle-info"] };
export const sorunSimgesi = (seviye) => {
    const [ad, simge] = SIMGE[seviye] || SIMGE.uyari;
    return `<span class="kp-sorun-simge" role="img" aria-label="${ad}" title="${ad}"><i class="fa-solid ${simge}" aria-hidden="true"></i></span>`;
};

// Yaş mesajın altında, alt metinle aynı satırda: kendi sütunundayken geniş kartta mesajdan 1.840 px uzağa düşüyordu. Başlıkta
// ortaksa satırda yazılmaz; açılış saati yaşın ipucunda
function sorunSatiri(s, ortakYas) {
    const yas = s.basladi ? once(s.basladi) : "";
    const alt = [s.alt && kacir(s.alt), yas && yas !== ortakYas && `<span class="kp-sorun-zaman" title="Açıldı ${kacir(tarih(s.basladi))}">${yas}</span>`]
        .filter(Boolean).join(" · ");
    const ic = `${sorunSimgesi(s.seviye)}<span><div class="kp-sorun-mesaj">${adresKir(bolunmez(s.mesaj))}</div>${
        alt ? `<div class="kp-sorun-alt">${alt}</div>` : ""}</span>${s.son ? `<span class="kp-sorun-son">${s.son}</span>` : ""}`;
    const satir = s.alanlar?.length
        ? `<details${s.ac ? ` data-ac="${kacir(s.ac)}"` : ""}><summary>${ic}</summary><div class="kp-sorun-ayrinti"><dl class="kp-sorun-meta">${
            s.alanlar.map(([a, d]) => `<dt>${kacir(a)}</dt><dd>${d}</dd>`).join("")}</dl></div></details>`
        : s.href ? `<a class="kp-sorun-satir" href="${kacir(s.href)}">${ic}</a>` : `<div class="kp-sorun-satir">${ic}</div>`;
    return `<li class="kp-sorun ${s.susturuldu ? "kp-gri kp-susturuldu" : sinif(s.seviye)}" data-seviye="${kacir(s.seviye)}"${s.nitelik ? ` ${s.nitelik}` : ""}>${satir}</li>`;
}

// Sorunsuz hâl başlığın sağında tek satır (gövdedeki tek cümle tam genişlikte boş bant çiziyordu). bos.tur: iyi (yeşil nokta ve
// metin), gri (sorun doğrulanıyor: nokta ve metin), olculuyor (gri rozet, nedeni ipucunda), yukleniyor (iskelet sayılır)
const BOS = {
    iyi        : (b) => `<span class="kp-sag kp-sorun-yok kp-iyi"><span class="kp-nokta"></span>${kacir(b.metin)}</span>`,
    gri        : (b) => `<span class="kp-sag kp-sorun-gri"><span class="kp-nokta kp-gri"></span>${kacir(b.metin)}</span>`,
    olculuyor  : (b) => `<span class="kp-sag"><span class="kp-rozet kp-gri"${b.ipucu ? ` title="${kacir(b.ipucu)}"` : ""}>ölçülüyor</span></span>`,
    yukleniyor : () => `<span class="kp-sag">yükleniyor</span>`,
};

// secili: süzgecin seçili değeri (ürünün durumu; çip tıkı data-suzgec ile ürüne döner). dip: listenin altındaki satır, sinif kartın
// ürüne özgü yerleşimi, liste listenin ek öznitelikleri (ürünün yerleşim kancası). enCok: ilk bu kadar satır yazılır, kalanı "tümü"
// düğmesinin ardında (data-sorun-tumu tıkı ürüne döner, ürün enCok'suz yeniden çizer); 0 sınırsız
export function sorunKarti(satirlar, { secili = "hepsi", bos = { tur : "iyi", metin : "açık sorun yok" }, dip = "", sinif : ek = "", liste = "", enCok = 0 } = {}) {
    const acik    = satirlar.filter((s) => !s.susturuldu);
    const sus     = satirlar.length - acik.length;
    const kritik  = acik.filter(kritikMi).length;
    // Süzgeç yalnız birden çok grup varken: tek grupta "Hepsi N" ile "Uyarı N" aynı sayıyı yineliyordu. Sayı bir kez yazılır:
    // süzgeç varsa "Hepsi N"de, yoksa başlıkta
    const secenek = [["hepsi", `Hepsi ${satirlar.length}`], ["kritik", `Kritik ${kritik}`], ["uyari", `Uyarı ${acik.length - kritik}`], ["sus", `Susturulan ${sus}`]]
        .filter((_, i) => i === 0 || [0, kritik, acik.length - kritik, sus][i] > 0);
    const suzgecli = secenek.length > 2;
    const f        = suzgecli && secenek.some(([a]) => a === secili) ? secili : "hepsi";
    const uyan     = { hepsi : () => true, sus : (s) => s.susturuldu, kritik : (s) => !s.susturuldu && kritikMi(s), uyari : (s) => !s.susturuldu && !kritikMi(s) }[f];
    // Kritik önce, susturulan sonda: sınır listeyi kesince kritik satır düğmenin ardında kalmaz (eşitlikte ürünün sırası)
    const agirlik  = (s) => (s.susturuldu ? 2 : kritikMi(s) ? 0 : 1);
    const gorunen  = satirlar.filter(uyan).sort((a, b) => agirlik(a) - agirlik(b));
    const yazilan  = enCok ? gorunen.slice(0, enCok) : gorunen;
    // Görünen 3+ satırın hepsinde aynı yaş başlıkta bir kez. Kısmi paylaşım başlığa çıkmaz: satırların bir kısmında zaman hücresi
    // boş kalıyor, hangisinin o yaşta olduğu okunmuyordu
    const yaslar   = gorunen.map((s) => (s.basladi ? once(s.basladi) : ""));
    const ortakYas = yaslar.length >= 3 && yaslar[0] && yaslar.every((y) => y === yaslar[0]) ? yaslar[0] : "";
    const mesgul   = !satirlar.length && (bos.tur === "yukleniyor" || bos.tur === "olculuyor");
    let govde = "", sag;
    if (!satirlar.length) sag = BOS[bos.tur](bos);
    else govde = `<ul class="kp-sorunlar${yazilan.length > 1 && yazilan.length % 3 === 1 ? " kp-iki-sutun" : ""}"${liste ? ` ${liste}` : ""}>${yazilan.map((s) => sorunSatiri(s, ortakYas)).join("") || `<li class="kp-bos">Bu süzgeçte sorun yok.</li>`}</ul>${
        yazilan.length < gorunen.length ? `<button type="button" class="kp-sorun-tumu" data-sorun-tumu>tümü · ${gorunen.length}</button>` : ""}`;
    const suz   = suzgecli ? cipler({ ad : "suzgec", etiket : "Süzgeç", secenekler : secenek, secili : f }) : "";
    // Sayı türüyle yazılır ("1 uyarı"): başlık sağındaki çıplak "1" neyin sayısı olduğunu söylemiyordu
    const meta  = [...(suzgecli ? [] : [kritik && `${kritik} kritik`, acik.length - kritik && `${acik.length - kritik} uyarı`]), ortakYas && `hepsi ${ortakYas}`].filter(Boolean);
    sag ??= meta.length ? `<span class="kp-sag">${kacir(meta.join(" · "))}</span>` : "";
    // kp-sorun-bos: açık sorunsuz kart; ürün yerleşimde başa almaz
    return `<section class="kp-kart kp-sorun-kart${ek ? ` ${ek}` : ""}${acik.length ? "" : " kp-sorun-bos"}"${mesgul ? ' aria-busy="true"' : ""}><div class="kp-kart-bas"><h2>Sorunlar</h2>${sag}</div>${suz}${govde}${dip}</section>`;
}
