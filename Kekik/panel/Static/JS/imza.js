// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Konsol imzası: geliştirici araçlarında ürünün adı, kitin damgası ve ürünün verdiği satırlar ===

// Renkler Kekik'in marka renkleri, ürün temasından bağımsız (turuncu EF7F1A, koyu 2B2A29). İmza kendi zeminini taşır: konsolun
// açık ve koyu temasında da okunur; alt satırlar iki zeminde de okunan soluk gri. Yazı ailesi sayfanın (--kp-yazi), yoksa sistem yazısı
const [TURUNCU, KOYU, SOLUK] = ["#EF7F1A", "#2B2A29", "#968e84"];

// ad: ürünün adı; satirlar: altına soluk yazılan satırlar (sürüm, iletişim adresi: kit adres seçmez, ürün verir)
export function konsolImzasi({ ad = "Kekik", satirlar = [] } = {}) {
    const yazi  = getComputedStyle(document.documentElement).getPropertyValue("--kp-yazi").trim() || "system-ui, sans-serif";
    // Parçalar aynı yazı boyunda: konsol satır içi kutuları taban çizgisine hizalar, küçük yazılı parça 1 px aşağı kayıyordu.
    // nowrap: dar konsolda iki parça arasından alt satıra kırılıyordu
    const kutu  = `font-family: ${yazi}; font-size: 14px; line-height: 20px; white-space: nowrap; padding: 7px 14px; border: 1px solid ${TURUNCU};`;
    console.log(
        `%c🌿 ${ad}%c@keyiflerolsun`,
        `${kutu} background: ${TURUNCU}; color: ${KOYU}; font-weight: 800; letter-spacing: -0.01em; border-radius: 8px 0 0 8px;`,
        `${kutu} background: ${KOYU}; color: ${TURUNCU}; font-weight: 600; border-left: 0; border-radius: 0 8px 8px 0;`,
    );
    for (const satir of satirlar) console.log(`%c${satir}`, `font-family: ${yazi}; color: ${SOLUK}; font-size: 11.5px; padding-left: 4px;`);
}
