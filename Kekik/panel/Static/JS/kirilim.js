// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

// Ekran kırılımlarının tek listesi: kit ve tüketicinin CSS `@media` sorguları sayıyı elle yazar (özel özellik @media'da
// çalışmaz), Kekik.standart (css-breakpoint, js-breakpoint) her genişlik değerini bu diziyle karşılaştırır. Sözdizimi yalnız
// aralık: alt sınır `>=`, üst sınır `<`. Birim em: @media'da tarayıcının yazı boyuna göre ölçülür, yazı büyütülünce düzen de dar
// düzene geçer. Değerler 16 px tabanda piksel eşiğinin aynısıdır (43.8125em = 701 px: telefon düzeni 700 px'e dek).
// Yazı boyu düzenden ayrı, o piksel eşiğinin sorgusunda (`width < 701px`): em sorgusunda kalsa büyütülen yazıyı geri küçültürdü.
export const BREAKPOINTS = [22.5, 23.4375, 24.5, 26.3125, 30.0625, 43.8125, 56.3125, 62.5625, 64, 68.8125, 80.0625, 90, 100, 120];
// Telefon düzeni: tek sütun, çekmece alt sayfa boyunda.
export const TELEFON = matchMedia("(width < 43.8125em)");
// Dar ekran (telefon ve tablet): çekmece alttan açılır, baştan sürüklenince kapanır.
export const DAR = matchMedia("(width < 64em)");
// Orta genişlik: geniş ekranın yan sütunları alt alta iner.
export const ORTA = matchMedia("(width < 80.0625em)");
// Geniş ekran: kısa değerli tek liste ya da tablo ikiye bölünür, yanına kart gelir.
export const GENIS = matchMedia("(width >= 100em)");
