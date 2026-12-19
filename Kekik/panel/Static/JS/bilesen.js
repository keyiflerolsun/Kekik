// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Bileşen: kart, satır listesi, tablo, iskelet. Çıktı Templates/kekik_panel/bilesen.html.j2 makrolarıyla aynı HTML ===
// Metin alanları (baslik, ad, bos) kaçışlanır; HTML alanları (sag, govde, hücre) çağıranındır ve olduğu gibi girer.

import { kacir, sayi, ayracli, yolKir } from "./bicim.js";

const sinifli = (taban, ek) => (ek ? `${taban} ${ek}` : taban);

// Kart, tablo ve gösterge kutusu çıktısında " · " ayracı sonraki birime bağlanır (ayracli): darda satır sonunda yetim "·" kalıyordu.
// Ürün kendi katmanında da uygulayabilir: ikinci uygulama değiştirmez
export const kart = ({ baslik, sag = "", govde = "", sinif = "" }) => ayracli(
    `<section class="${sinifli("kp-kart", sinif)}"><div class="kp-kart-bas"><h2>${kacir(baslik)}</h2>${sag ? `<span class="kp-sag">${sag}</span>` : ""}</div>${govde}</section>`);

// ogeler: [{ ad, sag, sinif, pay }]; sinif değer hücresinin durumu (kp-uyari ...); pay satırın listedeki en büyüğe oranı (0–100,
// liste.css [data-pay]: ad ile değer arasında ince çubuk), verilmezse çubuk yok. esner: liste yan sütunla dip farkından satır payı alır (yerlesim.js)
const payNitelik = (pay) => (pay == null ? "" : ` data-pay style="--pay:${Math.min(100, pay).toFixed(1)}%"`);
// Öğe { ad, sag, pay, sinif, nokta, kod }: nokta adın önünde durum noktası (yalnız sapan satırda, sınıfı), kod adı eşit genişlikli
// kimlik yazısıyla (uç yolu, IP); yol bölü işaretinden sonra kırılır, parça ortasından değil
export const satirlar = (ogeler, { esner = false } = {}) =>
    `<ul class="kp-satirlar"${esner ? " data-satir-esner" : ""}>${ogeler.map((o) => `<li class="kp-satir"${payNitelik(o.pay)}><span class="kp-satir-ad${o.nokta ? " kp-asili" : ""}">${
        o.nokta ? `<span class="kp-nokta ${o.nokta}"></span>` : ""}${o.kod ? `<span class="kp-kod">${yolKir(o.ad)}</span>` : kacir(o.ad)}</span><span class="${sinifli("kp-satir-sag", o.sinif)}">${o.sag ?? ""}</span></li>`).join("")}</ul>`;

// sutunlar: [{ ad, sayi, eylem, genis }]; satirlarVeri: hücre HTML dizileri; sayi sütunu sağa hizalı, eylem sütunu (satırın simge
// düğmeleri) sağda ve içeriği kadar dar; genis sütun geniş ekranda kalan eni alır, öteki sütunlar içerik eninde kalır
// (eni paylaşınca 1920'de komşu sütunlar arasında 250-1050 px boşluk açılıyordu): ad sütunu ya da adla sayısı yan yana kalsın diye
// sondaki metin sütunu. Ad ve eylem dışındaki hücre sütun adını data-etiket'te taşır: telefonda satır kartlaşınca
// değer etiketiyle çift olur, çıplak değer hangi sütunun olduğunu söylemiyordu; değeri kendini anlatan sütun ("84 ms") etiket: false
// ile etiketsiz kalır
// siki: telefonda satır sabit iki satırlık kayıt olur (kayıt günlüğü gibi uzun listeler): üstte alt olmayan sütunlar (durum, ad üç
// noktayla tek satır, sağda sayı), altında { alt : true } sütunlar "·" ayraçla sönük tek satır, eylem sağda iki satırın ortasında.
// Etiketli çift kartı elli kayıtta ekranlarca sürüyordu
export function tablo({ sutunlar, satirlar : satirVeri, bos = "Kayıt yok", siki = false }) {
    const sayiMi = (i) => {
        const s = [sutunlar[i].sayi && "kp-sayi", sutunlar[i].eylem && "kp-eylem", sutunlar[i].genis && "kp-genis"].filter(Boolean);
        return s.length ? ` class="${s.join(" ")}"` : "";
    };
    const etiket = (i) => (sutunlar[i].alt ? " data-alt" : "")
        + (i && !sutunlar[i].eylem && sutunlar[i].ad && sutunlar[i].etiket !== false ? ` data-etiket="${kacir(sutunlar[i].ad)}"` : "");
    const bas    = sutunlar.map((s, i) => `<th scope="col"${sayiMi(i)}>${kacir(s.ad)}</th>`).join("");
    const govde  = satirVeri.length
        ? satirVeri.map((r) => `<tr>${r.map((h, i) => `<td${sayiMi(i)}${etiket(i)}>${h}</td>`).join("")}</tr>`).join("")
        : `<tr class="kp-tablo-bos"><td colspan="${sutunlar.length}">${kacir(bos)}</td></tr>`;
    return ayracli(`<div class="kp-tablo-kap"><table class="kp-tablo${siki ? " kp-tablo-siki" : ""}"><thead><tr>${bas}</tr></thead><tbody>${govde}</tbody></table></div>`);
}

// Satırın tamamı ayrıntı düğmesi gibi çalışır: [data-satir-bag] taşıyan satırda boş yere tık o düğmeye gider. Düğme klavye ve ekran
// okuyucu için yerinde kalır; satırdaki başka denetim ve metin seçimi kendi işini görür. kap: tabloyu (yeniden) çizen kap
export function satirTik(kap) {
    kap.addEventListener("click", (e) => {
        const tr = e.target.closest(".kp-tablo tbody tr");
        const bag = tr?.querySelector("[data-satir-bag]");
        if (!bag || e.target.closest("a, button, input, select, textarea, label") || getSelection().toString()) return;
        bag.click();
    });
}

// Sıkı ad ızgarası sütun sırasıyla okunur (yukarıdan aşağı, sonra sağa); sütunları CSS çok sütunu kabın genişliğinden kurar ve
// dengeler (liste.css). Sütun sayısı ekrandan alınınca 1920'de 1600 px kartta 3 sütun arası ~400 px boş kalıyordu. hucreler:
// hücre HTML dizisi; hücre sık ad (kp-sik-hucre) ya da satır (kp-satir) olabilir; sütun eni --kp-sik-en ile
export const sikIzgara = (hucreler, sinif = "") => `<div class="${sinifli("kp-sik-izgara", sinif)}">${hucreler.join("")}</div>`;

// İskelet satırı genişlikleri: satırlar aynı boyda görünmesin
const ISK_EN = [58, 74, 46, 68, 52, 64, 44, 72];
// esner: dolu liste satır payı alıyorsa ([data-satir-esner]) iskelet de alır, yüklenince boy oynamaz
export const iskeletSatirlar = (n = 5, { esner = false } = {}) =>
    `<div class="kp-isk-satirlar"${esner ? " data-satir-esner" : ""} aria-busy="true" aria-label="Yükleniyor">${Array.from({ length : n }, (_, i) => `<div class="kp-isk-satir"><i class="kp-isk-parca"></i><b class="kp-isk-parca" style="--kp-en:${ISK_EN[i % ISK_EN.length]}%"></b><em class="kp-isk-parca"></em></div>`).join("")}</div>`;
export const iskeletKart = (baslik, sinif = "", n = 4, { esner = false } = {}) =>
    `<section class="${sinifli("kp-kart", sinif)}" aria-busy="true"><div class="kp-kart-bas"><h2>${kacir(baslik)}</h2><span class="kp-sag">yükleniyor</span></div>${iskeletSatirlar(n, { esner })}</section>`;

// Dağılım şeridi: parçaların toplamdaki payı tek yığılmış şeritte, altında noktalı açıklama ("26 geride · 2 sabit"). Parça durum
// sınıfı taşıyorsa o renkte (Sorunlar'daki satırın karşılığı), taşımıyorsa nötr; sayısı 0 olan parça çizilmez. Durum sayıları
// düz metin satırında zayıf okunuyordu
export function dagilim(parcalar) {
    const dolu = parcalar.filter((p) => p.sayi > 0);
    if (!dolu.length) return "";
    const etiket = dolu.map((p) => `${sayi(p.sayi)} ${p.ad}`).join(", ");
    return `<div class="kp-dagilim"><div class="kp-dagilim-serit" role="img" aria-label="${kacir(etiket)}">${dolu.map((p) => `<i class="${p.sinif || "kp-dagilim-notr"}" style="flex-grow:${p.sayi}"></i>`).join("")}</div>
        <div class="kp-dagilim-aciklama" aria-hidden="true">${dolu.map((p) => `<span><span class="kp-nokta ${p.sinif || "kp-dagilim-notr"}"></span>${sayi(p.sayi)} ${kacir(p.ad)}</span>`).join("")}</div></div>`;
}
