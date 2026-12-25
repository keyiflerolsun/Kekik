// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Canlı akış bağlantısı (SSE): açma, kopma, nabız, bekçi ve bitiş; veriyi okumak ve çizmek ürünün ===

import { sunucuSaati } from "./bicim.js";

const BEKCI_MS = 5000;

// akisAc({ adres, olaylar : { ad : (metin) => … }, degisti, bitti, nabizSn }) -> { hal, yenidenBaglan }
// - olaylar: ürünün olayları, veri ham metin. Sunucunun `nabiz` olayı (unix sn) sunucu saatini de ayarlar
// - degisti: bağlantı hâli değişince ve her nabızda çağrılır; ürün hal()'i okuyup çizer
// - bitti: sunucunun `bitti` olayı (oturum sonu). Bağlantı kapanır, bir daha açılmaz. EventSource yanıt kodunu vermediği için oturum
//   sonu 502'den ayırt edilemez; sunucu bunu olayla söyler
// - hal(): { durum : "baglaniyor" | "canli" | "kopuk" | "bitti", kopukSn }; kopukSn yalnız kopukken sayı. Süre geçtikçe de değişir
//   (nabzı kesilen bağlantı), ürün saatiyle birlikte okur
export function akisAc({ adres, olaylar, degisti, bitti, nabizSn = 20 }) {
    // İki nabız kaçınca bağlantı kopuk sayılır
    const kopukMs = (nabizSn * 2 + 5) * 1000;
    let kaynak, nabiz = 0, baglandi = false, koptu = null, durdu = false;

    // Kopmanın anı: bağlantı düştüğü an, açık görünüp nabzı kesilende sınırın dolduğu an
    const kopmaAni = () => (koptu ?? (baglandi && Date.now() - nabiz > kopukMs ? nabiz + kopukMs : null));

    function hal() {
        const an = kopmaAni();
        return {
            durum   : durdu ? "bitti" : an != null ? "kopuk" : baglandi ? "canli" : "baglaniyor",
            kopukSn : durdu || an == null ? null : (Date.now() - an) / 1000,
        };
    }

    function dustu() {
        koptu    = kopmaAni() ?? Date.now();
        baglandi = false;
        degisti();
    }

    function ac() {
        // Ağ hatasında EventSource kendisi yeniden bağlanır. Açılış sunucuya ulaşıldığını gösterir: nabız saati de yenilenir, yoksa
        // bekçi ilk nabızdan önce bağlantıyı asılı sayardı
        kaynak         = new EventSource(adres);
        kaynak.onopen  = () => {
            baglandi = true;
            nabiz    = Date.now();
            koptu    = null;
            degisti();
        };
        // Hiç açılmadan düşen akış (açılışta 500) da kopukluktur: yoksa ürün sonsuza dek "bağlanıyor" derdi
        kaynak.onerror = dustu;
        for (const [ad, isle] of Object.entries(olaylar)) kaynak.addEventListener(ad, (e) => isle(e.data));
        kaynak.addEventListener("nabiz", (e) => {
            nabiz = Date.now();
            sunucuSaati(Number(e.data));
            degisti();
        });
        kaynak.addEventListener("bitti", () => {
            durdu = true;
            // Yalnız sunucu kapatırsa EventSource yeniden bağlanır
            kaynak.close();
            clearInterval(bekci);
            degisti();
            bitti?.();
        });
    }

    // Bekçinin ve ürünün "Şimdi bağlan" düğmesinin yolu
    function yenidenBaglan() {
        if (durdu) return;
        kaynak.close();
        dustu();
        ac();
    }

    // EventSource 200 dışı yanıtta (yeniden başlarken ters vekilin 502'si) CLOSED'a geçer ve bir daha denemez; açık görünüp nabzı
    // kesilen bağlantı (asılı ters vekil) da kendiliğinden düşmez. İkisinde de kapatılıp yeniden açılır
    const bekci = setInterval(() => {
        const asili = kaynak.readyState === EventSource.OPEN && Date.now() - nabiz > kopukMs;
        if (navigator.onLine && (kaynak.readyState === EventSource.CLOSED || asili)) yenidenBaglan();
    }, BEKCI_MS);

    // Ağ düşünce açık bağlantı hemen hata vermez, nabız süresi dolana kadar canlı görünürdü
    addEventListener("offline", () => {
        if (durdu) return;
        kaynak.close();
        dustu();
    });
    addEventListener("online", yenidenBaglan);
    ac();
    return { hal, yenidenBaglan };
}
