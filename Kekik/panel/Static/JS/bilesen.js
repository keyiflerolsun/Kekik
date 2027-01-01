// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Bileşen: kart, satır listesi, tablo, iskelet. Çıktı Templates/kekik_panel/bilesen.html.j2 makrolarıyla aynı HTML ===
// Metin alanları (baslik, ad, bos) kaçışlanır; HTML alanları (sag, govde, hücre) çağıranındır ve olduğu gibi girer.

import { kacir, sayi, ayracli, yolKir, payCubugu } from "./bicim.js";

const sinifli = (taban, ek) => (ek ? `${taban} ${ek}` : taban);

// Kart, tablo ve gösterge kutusu çıktısında " · " ayracı sonraki birime bağlanır (ayracli): darda satır sonunda yetim "·" kalırdı.
// Ürün kendi katmanında da uygulayabilir: ikinci uygulama değiştirmez
export const kart = ({ baslik, sag = "", govde = "", sinif = "" }) => ayracli(
    `<section class="${sinifli("kp-kart", sinif)}"><div class="kp-kart-bas"><h2>${kacir(baslik)}</h2>${sag ? `<span class="kp-sag">${sag}</span>` : ""}</div>${govde}</section>`);

// ogeler: [{ ad, sag, sinif, pay }]; sinif değer hücresinin durumu (kp-uyari ...); pay satırın listedeki en büyüğe oranı (0–100,
// liste.css .kp-pay: ad ile değer arasında ince çubuk), verilmezse çubuk yok. esner: liste yan sütunla dip farkından satır payı alır (yerlesim.js)
// Öğe { ad, sag, pay, sinif, nokta, kod, alt, bas, orta }: nokta adın önünde durum noktası (yalnız sapan satırda, sınıfı), kod adı eşit
// genişlikli kimlik yazısıyla (uç yolu, IP); yol bölü işaretinden sonra kırılır, parça ortasından değil. alt adın altında ikinci satır,
// bas satır başı yuvasının HTML'i (logo, avatar), orta ad ile değer arasındaki ölçü hücresinin HTML'i (liste kp-uc)
function satirAdi(o) {
    const nokta = o.nokta ? `<span class="kp-nokta ${o.nokta}"></span>` : "";
    const metin = (o.kod ? `<span class="kp-kod">${yolKir(o.ad)}</span>` : kacir(o.ad)) + (o.alt ? `<small class="kp-satir-alt">${kacir(o.alt)}</small>` : "");
    if (o.bas) return `<span class="kp-satir-ad kp-basli"><span class="kp-satir-bas">${o.bas}</span><span>${metin}</span></span>`;
    if (nokta && o.alt) return `<span class="kp-satir-ad kp-noktali">${nokta}<span>${metin}</span></span>`;
    return `<span class="kp-satir-ad${nokta ? " kp-asili" : ""}">${nokta}${metin}</span>`;
}
// sinif listenin düzeni: kp-sutunlu (kabı kp-kap; kp-uzun orta ende iki, kp-cift hep iki sütun), kp-uc (orta hücreli), kp-ayracli
export const satirlar = (ogeler, { esner = false, sinif : ek = "" } = {}) =>
    `<ul class="${sinifli("kp-satirlar", ek)}"${esner ? " data-satir-esner" : ""}>${ogeler.map((o) => `<li class="kp-satir"${o.pay == null ? "" : " data-pay"}>${satirAdi(o)}${
        o.orta == null ? "" : `<span class="kp-satir-orta">${o.orta}</span>`}<span class="${sinifli("kp-satir-sag", o.sinif)}">${o.sag ?? ""}</span>${
        o.pay == null ? "" : payCubugu(o.pay, 100)}</li>`).join("")}</ul>`;

// sutunlar: [{ ad, sayi, eylem, genis }]; satirlarVeri: hücre HTML dizileri; sayi sütunu sağa hizalı, eylem sütunu (satırın simge
// düğmeleri) sağda ve içeriği kadar dar. Geniş ekranda tablo kartı doldurur, artan en sütun aralarına eşit dağılır; ad (ilk sütun) en
// çok --kp-ad-tavan, yer darsa yalnız genis (metin) sütunları kırılır (tablo.css). Kayıt yokken başlık satırı da çizilmez. Ad ve eylem
// dışındaki hücre sütun adını data-etiket'te taşır: telefonda satır kartlaşınca değer etiketiyle çift olur, çıplak değer hangi sütunun
// olduğunu söylemezdi; değeri kendini anlatan sütun ("84 ms") etiket: false ile etiketsiz kalır
// siki: telefonda satır sabit iki satırlık kayıt olur (kayıt günlüğü gibi uzun listeler): üstte alt olmayan sütunlar (durum, ad üç
// noktayla tek satır, sağda sayı), altında { alt : true } sütunlar "·" ayraçla sönük tek satır, eylem sağda iki satırın ortasında.
// Etiketli çift kartı elli kayıtta ekranlarca sürerdi. Boş alt hücre ("" ya da "—") data-bos taşır, telefonda çizilmez
// ikili: az sütunlu tablo geniş kapta iki eşit yarıda (sütun payı ürünün --kp-ikili'si); başlık ikinci yarı için yinelenir, ekran
// okuyucu ilkini okur. En çok 12 sütun (tablo.css [data-sutun])
export function tablo({ sutunlar, satirlar : satirVeri, bos = "Kayıt yok", siki = false, ikili = false }) {
    const sayiMi = (i) => {
        const s = [sutunlar[i].sayi && "kp-sayi", sutunlar[i].eylem && "kp-eylem", sutunlar[i].genis && "kp-genis"].filter(Boolean);
        return s.length ? ` class="${s.join(" ")}"` : "";
    };
    const etiket = (i) => (sutunlar[i].alt ? " data-alt" : "")
        + (i && !sutunlar[i].eylem && sutunlar[i].ad && sutunlar[i].etiket !== false ? ` data-etiket="${kacir(sutunlar[i].ad)}"` : "");
    const bas    = sutunlar.map((s, i) => `<th scope="col"${sayiMi(i)}>${kacir(s.ad)}</th>`).join("");
    if (!satirVeri.length) return `<p class="kp-bos">${kacir(bos)}</p>`;
    const bosMu  = (h, i) => (sutunlar[i].alt && ["", "—"].includes(h) ? " data-bos" : "");
    const hucre  = (h, i) => `<td${sayiMi(i)}${etiket(i)}${bosMu(h, i)}>${i ? h : `<div class="kp-tablo-ad">${h}</div>`}</td>`;
    const govde  = satirVeri.map((r) => `<tr>${r.map(hucre).join("")}</tr>`).join("");
    return ayracli(`<div class="kp-tablo-kap" data-sutun="${sutunlar.length}"><table class="kp-tablo${siki ? " kp-tablo-siki" : ""}${ikili ? " kp-tablo-ikili" : ""}"><thead><tr>${bas}</tr>${
        ikili ? `<tr class="kp-es" aria-hidden="true">${bas}</tr>` : ""}</thead><tbody>${govde}</tbody></table></div>`);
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
// dengeler (liste.css). Sütun sayısı ekrandan alınınca geniş kartta sütunların arası boş kalırdı. hucreler:
// hücre HTML dizisi; hücre sık ad (kp-sik-hucre) ya da satır (kp-satir) olabilir; sütun eni --kp-sik-en ile
export const sikIzgara = (hucreler, sinif = "") => `<div class="${sinifli("kp-sik-izgara", sinif)}">${hucreler.join("")}</div>`;

// esner: dolu liste satır payı alıyorsa ([data-satir-esner]) iskelet de alır, yüklenince boy oynamaz
export const iskeletSatirlar = (n = 5, { esner = false } = {}) =>
    `<div class="kp-isk-satirlar"${esner ? " data-satir-esner" : ""} aria-busy="true" aria-label="Yükleniyor">${'<div class="kp-isk-satir"><i class="kp-isk-parca"></i><b class="kp-isk-parca"></b><em class="kp-isk-parca"></em></div>'.repeat(n)}</div>`;
export const iskeletKart = (baslik, sinif = "", n = 4, { esner = false } = {}) =>
    `<section class="${sinifli("kp-kart", sinif)}" aria-busy="true"><div class="kp-kart-bas"><h2>${kacir(baslik)}</h2><span class="kp-sag">yükleniyor</span></div>${iskeletSatirlar(n, { esner })}</section>`;

// Dağılım şeridi: parçaların toplamdaki payı tek yığılmış şeritte, altında noktalı açıklama ("26 geride · 2 sabit"). Parça durum
// sınıfı taşıyorsa o renkte (Sorunlar'daki satırın karşılığı), taşımıyorsa nötr; sayısı 0 olan parça çizilmez. Durum sayıları
// düz metin satırında zayıf okunurdu
export function dagilim(parcalar) {
    const dolu = parcalar.filter((p) => p.sayi > 0);
    if (!dolu.length) return "";
    const toplam = dolu.reduce((t, p) => t + p.sayi, 0);
    const etiket = dolu.map((p) => `${sayi(p.sayi)} ${p.ad}`).join(", ");
    return `<div class="kp-dagilim"><div class="kp-dagilim-serit" role="img" aria-label="${kacir(etiket)}">${dolu.map((p) => `<svg class="${p.sinif || "kp-dagilim-notr"}" width="${((p.sayi / toplam) * 100).toFixed(1)}%"></svg>`).join("")}</div><div class="kp-dagilim-aciklama" aria-hidden="true">${
        dolu.map((p) => `<span><span class="kp-nokta ${p.sinif || "kp-dagilim-notr"}"></span>${sayi(p.sayi)} ${kacir(p.ad)}</span>`).join("")}</div></div>`;
}
