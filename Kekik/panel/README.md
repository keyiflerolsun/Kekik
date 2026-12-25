# Kekik.panel

Yönetim paneli kiti: token (koyu ve açık tema), kabuk ve birleştirilebilir temel bileşenler; CSS, JS ve Jinja makroları.

## Ne nerede

| Yer | Ne |
|---|---|
| `Static/CSS`, `Static/JS` | Token, tema, kabuk ve bileşenlerin CSS'i ve JS'i |
| `Static/Fonts`, `Static/Images` | Gömülü yazı tipi, logo |
| `Templates/kekik_panel` | Jinja makroları: `kabuk`, `bilesen` (kart, liste, tablo, grup), `gosterge`, `sorun`, `suzgec`, `cubuk`, `form`, `cekmece`, `palet`, `tema`, `giris` |
| `simge.py`, `simge_uret.py` | Kaynakta geçen Font Awesome simgeleri: denetim (`kullanilan`, `eksik`) ve yerel alt küme üretimi |

## Ne yapmak istiyorsan

| Amaç | Nerede |
|---|---|
| Kiti ürüne bağla | "Ürünün alma yolu" |
| Ürüne özgü bileşen yaz | "Genişletme" |
| Kitin vermediği bir şey gerekti | Önce "Ne eklenmez", sonra kite değişken ya da makro yuvası |

## İlkeler

1. **Kit dayatmaz, birleştirilir.** Kit token, kabuk ve temel bileşen verir. Sayfa hiyerarşisini, gezinti öğelerini, bölümleri ve
   önceliği ürün kurar.
2. **Genişleme kodla.** Ürün kitin makrosunu ya da JS işlevini içe aktarır, kendi bileşenini kitin token'ı ve kart/satır iskeletiyle
   yazar. Ayar API'si, tema değişkeni API'si, eklenti kaydı yok.
3. **Kit yolsuz ve ürünsüz.** Bağlantı, form action ve API ucu ürünün verdiği parametredir; örnek gerekiyorsa nötr yer tutucu
   (`/ornek`).
4. **Kit veri taşımaz.** Canlı akışın (SSE) yalnız bağlantısını yönetir (`akis.js`); veri çekme, oturum, veritabanı yok. Bileşen eline
   verilen veriyi çizer.
5. **Tek kaynak.** Kitin bir parçası ürüne kopyalanmaz; ürün kitten alır. Eski sınıf adlarına takma ad yok.

## Paneller tek aile

Kiti kullanan bütün paneller aynı düzeni kurar:

- **Tamam hâlde yazı yok:** sağlıklı kart ve satırda açıklama kalkar; neden yalnız sapan öğede, tek satır.
- **Telefonda özet önce:** durum, sorunlar ve değerler, sonra bölümler. Uzun kart ilk beş öğe ve "tümü" ile kısalır.
- **Zaman serisi çizgi ya da alan.** Az değerli ayrık sayım (dakikaya düşen kayıt) sütun da olabilir: çizgi, ölçülmemiş ara değer
  varmış gibi okunur. Kategorik karşılaştırma çubuktur ve incedir. Durum noktası yalnız eşikli değerde.
- **Yan yana kartlar** aynı satır sayısında ya da içerik boyunda: kısa listenin altı ve kartın yarısı kör kalmaz.
- **Alt durum çubuğu** oturumlu her sayfada durur, düzeni bütün panellerde aynıdır: marka, ölçüler, sorun sayısı, tarih ve saat, bağlantı.
  Ölçü yoksa yalnız ölçü bölmesi boştur. Sığmayan bölme kesilmez, bütün düşer. Akış yoksa "canlı" denmez, verinin saati yazılır.
- **Boş hâl** kart başlığının altında tek satır metindir; sütun başlığı, eksen ya da boş çerçeve çizilmez.

## Kit neyi sabit tutar, neyi ürüne bırakır

| Sabit (kit) | Ürünün |
|---|---|
| Renk token'ları (zemin, yüzey 1–3, kenar, metin 1–3, vurgu, seri, odak), iki tema; metin ve durum renkleri beyazda ve ikinci yüzeyde ≥ 4,5 kontrast | Yeni renk yok; yalnız vurgu ezilebilir (marka), grafik onu okumaz: çizgi, sütun ve pay çubuğu `--kp-seri` |
| Durum renkleri ve anlamı: iyi, uyari, kritik, gri | Hangi verinin hangi duruma düştüğü (eşik ürünün) |
| Aralık ölçeği (`--kp-bosluk` ve katları), köşe ölçeği (`--kp-r-1..5`), gölge, geçiş | Izgaranın sütun dağılımı, kartların sırası |
| Tipografi: boyut ölçeği (`--kp-boy-1`…`7`: 12/12/13/15/18/22/28 px; bileşen boyu yalnız buradan, taban 12 px) — boylar px'tir, tarayıcının yazı boyu ayarıyla büyümez; `rem` yapılırsa ürünlerin px sütunları ve sabit kutuları da birlikte `rem` olmalıdır, yoksa 20 px'te metin taşar, ağırlık, tabular rakam; varsayılan aile Plus Jakarta Sans (gömülü woff2) | Yazı ailesi (`--kp-yazi`, `--kp-mono`), başlık metinleri, dil |
| Kabuk: üst çubuk, sekme gezintisi, alt durum çubuğunun düzeni, saati ve bağlantı bölmesi, odak ve klavye davranışı; varsayılan Kekik logosu | Logo (`kabuk(logo=...)`), sekmelerin listesi ve sırası, alt çubuğun markası, ölçüleri ve sorun sayısı |
| Erişilebilirlik: odak halkası, `prefers-reduced-motion`, aria kalıpları | Bileşenin aria metni |

## Bileşenler

- **Token ve tema:** `tokens.css`, `temel.css`, `hareket.css`; renk token'ı iki değerlidir (`light-dark(açık, koyu)`). Kök
  `color-scheme` yazmaz, sayfanın `<meta name="color-scheme">`'ini okur: `dark light` bildiren sayfa betiksiz de sistemin temasında, yalnız
  `dark` bildiren hep koyu; `[data-tema]` sayfanınkini ezer. Kullanıcı tercihi
  `tema.html.j2`: `tema_betigi()` `<head>`'de ilk çizimden önce (kayıtlı tercih, yoksa sistem), `tema_dugmesi()` üst çubukta;
  JS `temaBaglan({ koyu, acik }, depo)` düğmeyi bağlar ve `theme-color`'ı ürünün iki zemin rengine çeker. `depo` tercihin durduğu
  yerdir (`{ oku, yaz }`; `oku` `acik`, `koyu` ya da boş döner); verilmezse `localStorage.tema`. Tercihi sitesiyle ortak ürün kendi
  çiftini verir, `[data-tema]` her üründe aynıdır.
- **Satır içi stil ve betik kapalı sayfa** (`style-src 'self'; script-src 'self'`): ürün kitin HTML'ini `innerHTML` yerine `htmlYaz(kap, html)`
  (`stil.js`) ile yazar, bileşenin ölçüleri CSSOM'dan verilir; `tema_betigi()` yerine head'de CSS'ten önce, ertelenmeyen kendi betiğinde
  `temaIlk(depo)` (`tema.js`) çağırır.
- **Betiksiz sayfa:** Jinja makroları JS işlevleriyle aynı HTML'i yazar ve satır içi stil kullanmaz (`satirlar`ın `pay` çubuğu dışında): sunucuda
  çizilen sayfa betik kapalıyken de tamdır. JS yalnız etkileşim ekler (grafikte sütun seçimi, dip eşitleme). Makronun HTML alanları
  `Markup` ister, düz metin kaçışlanır.
- **Kabuk:** `kabuk` makrosu, `sekmeSeridi()`, `kp-s-1..12`. Üst çubuğun sağı `eylem` (HTML): tema düğmesi (iki temada aynı yarım daire simgesi, geçerli
  tema `aria-pressed`) ve ürünün düğmeleri
  (çıkış, palet) `kp-ust-dugme` (40 px kare). İçerik eni `--kp-ana-en` (en az 1680 px, ~1950 px'ten sonra ekranın
  %86'sı, en çok 2240 px); metin son satırda tek sözcük bırakmaz (`text-wrap: pretty`). `baslik` sayfanın görünmez h1'i (`kp-gorunmez`: gözle
  görünmeyen, ekran okuyucunun okuduğu metin).
  - Canlı akış `akis.js`: `akisAc({ adres, olaylar, degisti, bitti, nabizSn })` → `{ hal, yenidenBaglan }`. Yeniden bağlanma, nabız,
    çevrimdışı ve asılı bağlantı kitte; adres, olayların işlevleri ve çizim ürünün. `degisti` her hâl değişiminde ve nabızda çağrılır,
    `hal()` `{ durum, kopukSn }` döner (`baglaniyor`, `canli`, `kopuk`, `bitti`). Oturumlu ürün oturum bitince ve oturumsuz istekte
    200 ile tek `bitti` olayı yollar: akış bir daha açılmaz. Sunucu kapanırken `bitti` yollamaz. Sunucu yanı `Kekik.api.event_stream`.
  - Alt durum çubuğu `alt.html.j2`, `alt.css`, `alt.js`: `kabuk(alt=alt_bolmeler("MARKA"))`. Ölçüyü sunucuda çizen ürün `olcu` ve `sorun`
    HTML'ini makroya, betikle çizen `altOlcu(html)` (null: yükleniyor) ve `altSorun({ kritik, uyari })` ile verir; her doğrudan çocuk bir
    bölmedir, en önemlisi başta. `altBaglanti({ durum, kopukSn, veriAn, baglan })` her saniye ve akışın `degisti`sinde çağrılır: `akis.js`
    `hal()`'i, ya da akışı olmayan sayfada `durum : "veri"`. Çağrılmayan sayfada zaman ve bağlantı çizilmez.
    Çok sayfalı ürün `an=sunucu_ani()` verir (`Kekik.panel`): tarih ve saat ilk çizimde yazılıdır, betik o anın üstüne sayar; sayfa
    önbelleğe alınmaz. Akışı olmayan sayfa ayrıca `veri=sunucu_ani(verinin_ani)` verir ("Veri 12:35"; veri yoksa `false`). "bağlanıyor…" bağlantı 1 sn'yi aşınca yazılır, o zamana dek bölme "canlı"nın yerini tutar.
    Düşme sırası: 1280 altında tarih; telefonda saat ve sıfır sorun sayısı; kalan yere sığmayan ölçü sondan başa. Kopma 30 sn'yi
    geçince "Şimdi bağlan" çıkar ve kök `kp-kopuk` olur; `kopukYazisi` aynı hâlin cümlesi (çekmecenin başı).
  - Sekme şeridi telefonda da tek satır, yatay kayar; taşan kenar maskeyle saydamlaşır (36 px; dış kap `.kp-sekmeler`, kayan
    şerit `.kp-sekme-akis`). Taşan kenarda çerçevenin içinde ince kaydırma gölgesi de durur (`--kp-kaydirma-golge`): şerit uca
    dayanınca kesik sekmenin harfi görünmeyebilir, gölge yine taşmayı söyler. Etkin sekme şeridin ortasına kaydırılır; telefonda
    sekme 40 px, taşmayan şeritte sekmeler boş yeri paylaşır.
  - Marka kutusu (`.kp-marka img`) 34 px; `--kp-marka-boy` kutuyu orantılı büyütür. Kendi zeminini taşıyan logoda `cerceve=false`
    (`kabuk`, `giris_kabugu`): kutunun çerçevesi, zemini ve iç boşluğu düşer.
  - Ürünün kayan kutusu aynı maskeyi `tasma.js` `tasmaIzle(kutu)` ile alır: yatayda `.kp-yatay-solma`, dikeyde `.kp-dikey-solma`
    (palet listesi); içerik değişince yeniden çağrılır. Klavyeyle odaklanan öğe kutuda bütünüyle görünür: `tasmaIzle` onu solan
    kenarın dışına kaydırır.
- **Düğme** (`dugme.css`): `kp-birincil` (vurgu dolu, satırda tek), `kp-ikincil` (çerçeveli), `kp-simge-dugme` (32 px kare;
  `kp-sessiz` ile çerçevesiz, tablo satırında). `kp-yikici` sessiz ve ikincil düğmede kırmızıyı yalnız üzerine gelince ve basılıyken
  gösterir, onaydaki birincilde dolu kırmızıdır. Sürüyor hâli `aria-busy="true"` (dönen halka; `kp-simge-dugme`de simge soluk ve hareket açıkken döner), pasif `disabled`. Eylem satırı
  `kp-eylemler`: birincil en sağda, `kp-sol` sınıflı öğe (yıkıcı simge düğmesi) solda. Dokunma alanı görünmez katmanla 44 px.
- **Form** (`form.js`, `form.html.j2`): `alan({ id, etiket, tur, deger, ozellik, yardim, hata, secenekler, istegeBagli })` (makro
  `alan(id, etiket, ...)`; `tur` input türü, `secim` ya da `metin-alani`; parola alanı "Göster" düğmesiyle), `secenek({ id, etiket,
  aciklama, secili, anahtar, ozellik })` (onay kutusu ya da `role="switch"` anahtar; kapalı anahtar çerçeveli gri topuz, açık dolu vurgu), `formIletisi(metin,
  sinif)` (formun üstündeki ileti;
  kritik `role="alert"`). `ozellik` öznitelik sözlüğüdür (`{ required : true, min : 0 }`), HTML değil. Yardım ve hata denetime
  `aria-describedby` ile bağlıdır; sunucunun alan hatası `alanHatasi(denetim, metin)` ile yazılır, yazınca kalkar (`formBagla()`
  belgede bir kez: parolayı göster ve hata temizliği). Yan yana alanlar `kp-form-satir`; gönder ve vazgeç `kp-eylemler`.
- **Onay penceresi** (`onay.js`): `onayIste({ baslik, metin, eylem, vazgec, yikici })` → `Promise<boolean>`. Yerel `<dialog>`;
  Esc, perde ve Vazgeç hayır döner, odak açan denetime döner; yıkıcıda ilk odak Vazgeç'te. Düzenleme formu pencere değil
  çekmecededir.
- **Bildirim** (`bildirim.js`): `bildir(metin, { sinif, eylem: [metin, işlev], sure })` eylemin sonucunu sağ altta kısa satırla söyler;
  `eylem` satırda tek düğme (Geri al; 8 sn kalır). Süre: (kritik 8 sn,
  öbürleri 4 sn; imleç ya da odak üstündeyken bekler; en çok üç). Kapatan işlevi döner. Sayfanın kalıcı durumu bildirimle
  verilmez.
- **Çubuk grafiği** (`cubuk.js`): `cubukGrafigi({ etiketler, adlar, seriler: [{ ad, degerler, sinif }], etiket, birim, ozet, sinir, sinirAdi, sondan })`
  (`etiketler` eksendeki kısa ad, `adlar` başlıkta okunan uzun ad; verilmezse `etiketler`),
  `cubukIskelet()`, `cubukBaglan()` (belgede bir kez). Sabit kategoriler (saat, gün) üstünde sütun; çok seri yığılır, açıklama
  başlıkta. Eksen zaman grafiğinin dilinde, üstü yuvarlak değer (1, 1,5, 2, 2,5, 5 × 10ⁿ); seçim (imleç, dokunma, ←/→) başlığa o sütunun
  değerini yazar. Sütun SVG'dir. `sinir` (günlük kota) verilince eksen yuvarlanmaz: sınırda ya da onu aşan sütunda biter, sınır iki
  hâlde de aynı kesikli çizgi ve sayısıyla durur, `sinirAdi` ("günlük sınır") açıklamada yazılır; `sondan` etiketleri son sütundan
  geriye sayar (son gün hep yazılı). Makro
  `cubuk_grafigi(etiketler, seriler, etiket, birim, ozet, adlar, sinir, sondan, sinir_adi)` (`cubuk.html.j2`). Sıralı karşılaştırma
  (en çok çağrılan uç) grafik değil `payIsareti` satırıdır; zamana yayılan seri `zamanGrafigi`.
- **Giriş kabuğu** (`giris.html.j2`): `giris_kabugu(statik, baslik, marka, logo, alt)`; kabuksuz tek kart sayfası (giriş, oturum
  düştü, sayfa yok, bakım), içerik `caller()`.
- **Kart, satır listesi, tablo:** `kart(baslik, sag, sinif)`, `satirlar(ogeler, esner, sinif)`, `tablo(sutunlar, satirlar, bos, siki, ikili)`,
  `sik_izgara(hucreler, sinif)`, `sik_hucre({ ad, nokta, kod, sag })` (`bilesen.html.j2`). Listesi ya da tablosu kendi enine göre sütunlanan
  kart `kp-kap` alır. Kart başlığında `.kp-sag` içindeki `kp-uyari`/`kp-kritik` metni kendi
  rengini alır; kartın tek çocuğu başlıksa altında pay yok. Boş hâl (`kp-bos`) `p` ya da `div`
  olsun kendi dış payı yoktur, kartın altı dolu karttaki kadardır. Sık ızgara `sikIzgara(hucreler, sinif)`: CSS çok sütunu, sütun sayısı
  kabın eninden (en az `--kp-sik-en`, varsayılan 160 px).
  Ad (`.kp-satir-ad`, sık hücrede `.kp-isim`) kesilmez: sığmayınca alt satıra iner; ürün de adı üç noktayla kısaltmaz.
  Satır dolgusu `--satir-ek` kadar büyür (listeye verilir): ürün yan sütunla dip farkını satırlara dağıtabilir.
  Tablo sütunu `{ ad, sayi }` sağa hizalı sayı, `{ ad, eylem }` satırın simge düğmeleri. Telefonda satır kartlaşır: ad satırında
  sağda rozet, `etiket: false` sütun (değeri kendini anlatan, etiketsiz) ve eylemler, ad kırılsa da yerleri sabit; altında öteki
  hücreler etiket+değer çifti, satır başına iki (etiket üstte, yarımlarla satırlar arasında hizalı, çiftler üstten hizalı; yalnız
  sığmayan sözcük kırılır), eğri en altta tam genişlik;
  `tablo({ siki: true })` kayıt listesi: telefonda etiketsiz iki satır (üstte `alt` olmayan hücreler, sayı sağda; altta `{ ad, alt: true }`
  sütunlar sönük; zaman, sayı ve yalnız kimlik yazısı (`kp-kod`, IP) olan hücre kısalmaz, öteki alt hücreler üç noktayla; 360 px altında kısalmaz, sarılır), eylem
  sağda ortada. Yol ve kimlik yazısı `yolKir` (bicim.js) ile yalnız baştaki dışındaki bölüden kırılır. Geniş ekranda tablo kartı
  doldurur: sütunlar içeriği kadar, artan en sütun aralarına eşit dağılır. Ad (ilk sütun) en çok `--kp-ad-tavan` (360 px ve kabın %42'si;
  ürün listeye verir), uzun ad sarar; sayı, eylem ve kısa sütunlar kırılmaz, yer darsa `{ genis: true }` metin sütunları kırılır.
  Komşu iki değer arası 1920'de 240 px'i geçiyorsa sütun şişirilmez: tablo ikiye bölünür, yanına kart gelir ya da boyu en çok değişen
  metin (yol) eylemden önceki son sütun olur. Kayıt yokken başlık satırı çizilmez, yalnız
  `bos` metni. Telefonda tablo blok düzenindedir (hücre içeriğinin en dar eni tabloyu kartın dışına itmez).
  Satır içi durum `kp-durum` (nokta + kısa metin: iyi ve gri sessiz, uyarı ve kritik renkli kalın), kod metni `kp-kod`, seçili satır
  `--kp-secim` (tam çerçeve; renkli sol çizgi yok). Kart başında not ve birincil eylem birlikteyse birincil sağda.
  sayfalama `kp-sayfalama` bağlantı ya da düğmeyle. `satirlar` öğesi `nokta` (durum sınıfı; ad asılı girintili `kp-asili`,
  kırılan ad noktanın değil adın hizasında), `kod` (ad `kp-kod`, yol bölü işaretinde kırılır) ve `pay` (0–100) alırsa ad ile değer
  arasında ayrı sütunda ince pay çubuğu çizilir. `alt` adın altında ikinci satır, `bas` satır başı yuvası (logo, avatar; HTML), `orta` ad ile
  değer arasındaki ölçü hücresi (HTML; liste `kp-uc`), `sinif` değerin durum sınıfı. Listenin sütunları ortaktır ve son sütun kartın iç sağ kenarında biter: değer
  listenin en uzun değeri kadar, çubuk ad ile değer arasını doldurur (değerler ve çubuklar tek hizada). Ad–değer arası 240 px'i geçen
  liste bölünür (aşağıda "Yerleşim"); `satirlar(ogeler, { esner : true })` (Jinja
  `satirlar(ogeler, true)`) listeyi `yerlesim.js` satır payına açar.
  `ikili` az sütunlu tabloyu 960 px'lik kapta iki eşit yarıya dizer (kart `kp-kap`; sütun payı `--kp-ikili`), tek kayıtta bölünmez.
  Boş alt hücre (`""` ya da `—`) telefonda çizilmez. Tablo en çok 12 sütundur.
  Tıklanır satır: satırın ayrıntı düğmesi `data-satir-bag` taşır, `satirTik(kap)` satırın boş yerine tıkı o düğmeye verir (düğme klavye
  için yerinde kalır). Tablonun ad sütunu boşluksuz uzun adda da kırılır. Kayan kap (`.kp-tablo-kap`) yanlarda 10, altta 4 px taşar ve
  bunu dolguyla geri alır: satır başındaki bağlantının ve son satırdaki düğmenin odak halkası kesilmez, ürün kaba ayrıca pay vermez.
- **Listenin düzeni** (`satirlar`ın `sinif`i): `kp-ayracli` satırlar arasına çizgi, `kp-uc` ortadaki ölçüye ortak sütun (`--kp-son-en`: son
  hücrenin en az eni), `kp-sutunlu` betiksiz eşit sütunlar (kart `kp-kap`; sıra soldan sağa, aralık `--kp-sutun-ara`). Sütunlu liste 960 px'ten
  itibaren üç sütundur; altında tek sütun.
  - `kp-uzun`: çok satırlı liste; 600–960 px arasında iki sütun.
  - `kp-cift`: az ve sabit sayıda satırı olan, yan yana duran eş kartlar; 560 px'ten itibaren iki sütun, üçe çıkmaz.
- **Açılır ve bağlantılı satır:** `grup_satir(oge, acik, sinif)` açılır satır (`<details>`), içerik `caller()`; içindeki kimlikli öğeye giden
  bağlantı kapalı grubu betiksiz açar. Kimlik taşıyan ızgara içerikte `kp-duz` ile girintisiz, ölçüsüz hücrede `kp-yalin` ile daha sık.
  `bag_satir(oge, adres)` başka sayfaya giden tek satır. Açılır satır, bağlantı satırı ve sorun satırının zemini ve odak halkası metinden
  aynı uzaklıkta (halkanın dışı 10 px) biter; pay satırın dışına taşar, metin kartın hizasında kalır.
- **Durum:** nokta ve `sinif()`; durum sınıfı metne ve noktaya `--kp-d`, dolguya `--kp-dd` verir (açık temada `--kp-uyari-dolgu`).
  - Sapma bildiren satırda nokta kalkmaz; sabitlenmiş sürüm nokta taşımaz.
  - Grup (`kp-grup-satir`) içi başlığın metin sütunundan başlar (noktalı başlıkta 38 px, noktasızda 22 px).
  - Durum sözcüğü üründe veri olarak kalır, sınıfa yalnız çizimde `sinif()` ile çevrilir.
- **Gösterge kutusu** (`kpi.js`, `gosterge.html.j2`): `kpiKart({ ad, deger, alt, seviye, ek, nitelik, dugme, href })` (`dugme: false` ayrıntısı
  olmayan kutu, `div`; `href` ayrıntısı başka yerde olan kutu, bağlantı; `seviye: null` durum taşımayan bilgi, noktasız),
  `kpiIzgara(kutular, { etiket, sinif })`, `kpiIskelet(adlar, { sinif, egri })` (`egri` kutunun eğri seçeneği: `yukseklik`, `imlec`). Makrolar
  `kpi_kart(kutu)`, `kpi_izgara(kutular, etiket, sinif)`.
  Şerit geniş ekranda tek satır, 1280 altında ve telefonda 2×2. `ad` metin; `deger`, `alt`, `ek`
  HTML. `alt` null ise satır çıkmaz (tamam hâlde açıklama yok); ek (eğri, şerit) kutunun son çocuğu, tabanda durur.
- **Kahraman** (`kahraman.js`, `halka.js`): sayfanın ilk kartı, durum ilk bakışta okunur.
  - `durumHalkasi(dilimler, { ust, alt, etiket })`: dilim `{ sayi, seviye }`, tepeden saat yönünde çağıranın sırasıyla; sıfır dilim
    çizilmez, hepsi sıfırsa (ısınma) yalnız iz. Boy `--kp-halka` (kahramanda geniş 140, tablet 120, telefon 96 px).
  - `kahraman({ halka, baslik, cumle, lejant, bilgi, ekMetin, sagBaslik, satirlar, olculuyor, sinif })` (`ekMetin` bilgiden sonra HTML:
    dağılım şeridi, eylemler; bölüm satırının `alt`ı adın altında ayrıntı): başlık h2 (sayfanın h1'i görünmez
    başlık); `lejant` `[{ seviye, metin }]` halkanın renk anahtarı, `bilgi` `[[ad, deger]]`; `satirlar` sağ yarının bölüm satırları,
    yoksa kart tek sütun; tek bölüm satırı iki sütunu birden alır. Geniş ekranda 5:6, 1101 px altında özet halkanın altına iner.
  - `olculuyor: true` ilk tur bitmeden: halka gri iz, başlık "Ölçülüyor", satırlar adlarıyla yerinde ve değer yerinde sönük
    "ölçülüyor"; yerleşim dolu hâlle aynı. Ürün ayrı iskelet kurmaz, `cumle` ürünün.
  - `kahramanIskelet({ sagBaslik, satir, lejant, bilgi, halka, sinif })`: veri istekle gelen üründe yükleniyor hâli; halka izi
    (`halka: false` halkasız kahramanda yok), başlık, cümle ve bilgi listesi (`lejant` + `bilgi` öğe) yerinde parça, sağda `satir`
    kadar bölüm satırı; sayılar gerçeğe yakın verilir.
    Liste iskeleti (`iskeletKart`) kahramanın yerine konmaz.
  - `bolumSatirlari([{ ad, seviye, deger, olcu, neden, href, nitelik }], { etiket, olculuyor })`: iki sütun, tek kalan son satır da
    tek sütun eninde (ızgaranın son hücresi boş kalır), telefonda tek sütun. `neden` yalnız sapan satırda durum renginde, kesilmeden sarılır; `href` bağlantı, `nitelik` düğme.
- **Eğri** (`egri.js`): `egri(seri, { seviye, esik, yukseklik, imlec, birim, donem, sayim })` küçük zaman serisi
  (`[[unix, değer], …]`); değer kartında `kpiKart({ ek : egri(...) })`, ayrı değer kartı bileşeni yok. `egilim(degerler, { sinif })`
  satır içi 48×14 eğilim çizgisi (eksensiz; listede sayının yanında).
  - Sağlıklı eğri seri renginde (`--kp-seri`), sorunlu eğri durum renginde; eşik çizgisi yalnız sorunlu seviyede ölçeğe girer.
  - Ölçüm olmayan aralık (ortalama adımın 2,5 katı) zaman grafiğindeki gibi boş kalır, sonrasındaki tek ölçüm noktadır.
  - `imlec`: altta en düşük ve en yüksek, imleçte noktanın saati ve değeri (`egriBaglan()` belgede bir kez). Uç etiketi sığmazsa sırayla dönem
    düşer, etiketler alt alta iner (aynı hizadaki komşuyla birlikte), birim düşer: ürün çizimden sonra `egriSigdir(kok)` çağırır.
  - `EN_AZ`'dan az noktada eğri alanının ortasında sönük tek satır: kartta "Eğri birikiyor · 3/7 ölçüm" (dolu hâlin boyunda),
    tablo hücresinde "Birikiyor · 3/7" (hiç nokta yoksa "0/7"); darda sarılır. Tabloda eğri uç noktası için iki yanda 4 px pay.
- **Neden rozeti ve yüzde:** `kp-neden` adın yanında sapmanın kısa nedeni ("4 OOM", satırın durum renginde); `kp-yz` çubuğun
  yanındaki sabit genişlikli yüzde; sarmalayan `kp-uyari`/`kp-kritik` ise değer durum renginde ve kalın (sapmada renklenir).
- **Sorun kartı** (`sorun.js`, `sorun.html.j2`): `sorunKarti(satirlar, { secili, bos, dip, sinif, liste, enCok })`, `sorunSimgesi(seviye)`. Satır
  `{ seviye, mesaj, alt, basladi, alanlar: [[ad, html]], susturuldu, nitelik, ac, href, son }`.
  - `alanlar` satırı açılır yapar, `href` bağlantı; ikisi de yoksa düz satırdır, açılmaz. `son` satırın sağ ucu (HTML). Seviye `kritik`,
    `uyari` ya da `gri` (bilgi).
  - Makrolar `sorun_satiri(satir)` (`caller()` verilirse satırın altında hep açık ayrıntı), `sorun_simgesi`, `sorun_meta(alanlar)` ve
    `sorun_sutunlari(satirlar)`: 960 px'te iki bağımsız sütun, açılan satır komşu sütunu itmez. Kartı `kart(..., sinif="kp-sorun-kart")`, sırayı
    ve süzgeci ürün kurar.
  - Yaş mesajın altında, `alt` ile aynı satırda ("güncelleme · 5 dk önce"). Kritik önce, susturulan sonda.
  - `enCok` ilk N satırı yazar, kalanı "tümü · N" düğmesinde: tık `data-sorun-tumu` ile ürüne döner, ürün `enCok`'suz çizer.
  - Ortak yaş başlıkta bir kez: görünen 3+ satırın hepsinde aynıysa ("hepsi 2 sa önce"), satırda yazılmaz.
  - Süzgeç yalnız ikiden çok grupta (Hepsi, Kritik, Uyarı, Susturulan); sayı bir kez, süzgeç varsa onda, yoksa başlıkta türüyle.
  - Sorunsuz hâl başlığın sağında tek satır: `bos.tur` iyi, gri (doğrulanıyor), olculuyor (nedeni `bos.ipucu`), yukleniyor.
  - Ayrıntı yalnız satırda olmayanı gösterir; hangi alanın gireceği (eşik, bayat ölçüm, susturma) ürünün kararı.
  - Kart 960 px'ten genişse liste sütunlu; son sırada tek kalacak sayıda en çok iki sütun. Ayraç satırın altında, aynı sıranın
    hücreleri eşit boyda; son sırada ayraç yok.
- **Süzgeç çipleri** (`suzgec.js`): `suzgec({ ad, etiket, secenekler: [[değer, metin, sayı, sınıf]], secili })`; tık `data-<ad>` ile
  ürüne döner; sayı çipin içinde, sınıf sayının rengi. Süzgecini adreste taşıyan sayfa makroyla bağlantılı çip çizer:
  `bag_suzgec(etiket, [{ ad, adres, say, sinif, etkin }])` (`suzgec.html.j2`). `suzgecCubugu({ cipler, arama, panel, id, etkin, acik })` kayıt listesinin
  çubuğu: hızlı çipler, arama, "Süzgeçler" düğmesiyle açılan panel, etkin süzgeç etiketleri (`[[anahtar, metin]]`, kaldırılır);
  `suzgecCubuguBagla(kap, kaldir)` panel ve etiketleri bağlar. Çubuğun dışındaki arama girdisini ürün `<label class="kp-ara">` içine
  yazar: dokunma alanı görünmez katmanla 44 px. Form `secenek({ ..., gizli: true })` adı görünmez (satır içi anahtar).
- **Komut paleti** (`palet.js`, `palet.html.j2`): makrolar `palet_dugmesi()`, `palet(etiket, yer_tutucu)`; JS
  `paletKur({ bloklar, onizle, sec, hazir, ipucu })`, `paletAc`, `paletTazele`, `paletOnizlemeTazele`, `ara(ogeler, sorgu)`,
  `normal`, `sonlar()`.
  - Arama Türkçe büyük/küçük ve aksan duyarsız; sıra adın başı, adın içi, öbür alanlar. Öğenin samanlığını ürün `normal` ile kurar.
  - Klavye ↑ ↓ Enter (Esc ve odak dönüşü diyaloğun); seçili satırın önizlemesi geniş ekranda yanda, telefonda yok.
  - Son seçilen beş öğe (`palet-son`). Öğenin `nokta`'sı (durumu olmayan öğe, ör. sayfa) ve `alt`'ı isteğe bağlı: grup başlığını yineleyen
    alt yazı verilmez.
- **Klavye kısayolları** (`kabuk.js`): `kisayolBagla({ git })` sayfada palet varsa `/` ve Ctrl/Cmd+K ile açar; 1–9 sekmeye sırasıyla
  gider (yazı alanında, değiştirici tuşla, çekmece ya da pencere açıkken değil). Sekmenin `kisayol` alanı `<kbd>` işaretini
  çizer, ürün sırayla verir. `git(adres)` tek sayfalı ürünün gezinmesi, verilmezse sayfa yüklenir.
- **Yerleşim:** `yerlesim.js` yan yana sütunların dibini eşitler: `yerlesimSifirla(kok)` çizimden ve boy değişiminden önce,
  `dipEsitle(kok)` ürünün kendi düzenlemelerinden sonra (kök sayfa ızgarası). Fark önce zaman grafiği ve eğrilere (en çok kendi
  boyunun iki katı), sonra `[data-satir-esner]` listelerine satır başı ≤8 px pay (`--satir-ek`; grafikli kartın listesi grafik tavana
  dayanınca); `grafikPayi`, `satirPayi` kart akışı
  kuran ürüne kalan farkı ölçtürür.
- **Liste sütunları:** `yerlesimSifirla` içindeki `listeKipi(kok)` her `kp-satirlar` listesini ölçer; kartı başka sütuna taşıyan ürün
  taşımadan sonra yeniden çağırır. Ad ile değer arası (değersiz satırda satırın sağı) 240 px'i geçen liste yan yana sütunlara bölünür
  (`[data-sutun]`, yukarıdan aşağı akar): 2–3 satır tek satıra iner, uzun liste boşluğu kapatan en az sütunu alır; boşluk
  yine kalıyorsa ya da içerik yarıya sığmıyorsa değer adın altına geçer. Tek satırlık ve araya ölçü giren liste (pay çubuğu, eğri,
  `egilim`, ürünün kendi çubuğu için `data-olcu`) bölünmez; `egilim` ad ile değer arasında kalan ene uzar.
- **Pay satırı ve dağılım:** `payIsareti(deger, enBuyuk)` → `[data-pay]` (en büyüğe oranlı çubuk: satır listesinde ad ile değer
  arasında, ad iki satıra inince kartın bütün listelerinde satırın altında; sık ızgara ve tabloda ilk değerin altında, 8 px'ten kısası çizilmez);
  `payCubugu(deger, enBuyuk)` aynı çubuk, kendi sütununu kuran ürün satırı için hücre; `dagilim([{ad, sayi, sinif}])` yığılmış şerit + noktalı açıklama, sıfır parça çizilmez.
- **İskelet ve biçim:** `iskeletSatirlar(n, { esner })`, `iskeletKart(baslik, sinif, n, { esner })` (`esner` dolu listeyle aynı satır payı);
  `bicim.js` (`kisaSayi`, `modelKaydet`; bölünmez boşluk yalnız `bitisik`,
  `bolunmez` ve `ayracli`'de, elle ` ` yazılmaz; `ayracli` " · " ayracını sonraki birime bağlar; metin içindeki adres `adresKir` ile bölüden ve alan adının noktasından sonra kırılır). Bilgi kartı `ipucu.js`: kit
  zamanlamayı, yerleşimi ve odağı yürütür, içerik ve hedef ürünün.
- **Kırılım** (`kirilim.js`: `BREAKPOINTS`, `TELEFON`, `DAR`, `ORTA`, `GENIS`): ekran genişliğinin tek listesi, kit ve ürün `@media`
  sorguları yalnız bu değerleri aralık sözdizimiyle yazar (`width < 43.8125em`, `width >= 64em`); JS genişlik sorgusu buradan alınır.
  Yazı boyu düzenden ayrı, aynı eşiğin piksel sorgusunda (`width < 701px`): em sorgusu büyütülen yazıyı geri küçültürdü.
  Ürünün `standart.toml`'u `breakpoints = "Kekik.panel:Static/JS/kirilim.js"` der.
- **Zaman grafiği** (`zaman.js`: `zamanGrafigi`, `zamanBaglan`, `zamanBos`, `zamanIskelet`, `iskeletBekle`, `EN_AZ`, `ortakOlcek`):
  - Kardeş grafikler `ortakOlcek` ile aynı eksende (seri `olcek`); eşik her birinde aynı yerde.
  - Ölçek içindeki eşik kesikli çizgi ve eksende kendi değeriyle etiketli (süre `esikEk` ipucunda); ölçek dışı eşik başlıkta okla.
  - Eksendeki eşik etiketi çizgisine ortalanır, alanın dışına taşmaz (ölçeğin tepesindeki eşikte başlığa binmez).
  - Tepe yazısı yalnız sapan seride başlıkta; tepe şu anki değerse yazılmaz (başlık aynı değeri yazar).
  - Çizgi hep seri renginde (`--kp-seri`); eşiği aşan parça durum renginde (`kp-zg-asim`), tepe noktası `kp-asim`.
  - Veri alanına katman (etiket zemini, gölge) binmez.
  - Negatif olmayan veride eksen sıfırdan başlar; alan dolgusu yalnız sıfır tabanlı eksende.
  - Eksende yalnız sayı, birim başlıktaki değerde. Etiket soldaki 50 px olukta (`--kp-zg-oluk`), sağda 5 px işaret payı. Zaman etiketleri yerel saatin yuvarlak katlarında (dörde yakın
    aralık; yan yana kartlar aynı saatleri yazar); tahminli grafikte çeyreklerde.
  - Başlık değeri ve farkı ilk HTML'de son ölçümle yazılır: ürünün yerleşim ölçümü ilk çizimde kartın gerçek boyunu görür.
  - Önceki dönemin adı (`karsi`) ve akış kopukluğu (kökte `kp-kopuk`) üründen gelir. Kopukta yalnız grafiğin çizimi solar; eksen
    yazısı, durum rengi ve metin olduğu gibi kalır.
- **Çekmece kabuğu:** makro `cekmece(id)` (perde ve boş yan panel; kimlikler `<id>-perde`, `<id>-icerik`, `<id>-baslik`); JS
  `cekmeceKabugu`, `cekmeceDugmesi`, `cekmeceBasi`, `cekmeceBolum`, `cekmeceDibi`, `cekmeceHata`; içerik ürünün.
  Kayıt ayrıntısı `cekmeceTanim([[ad, html]])` (telefonda tek sütun), ham veri `cekmeceKod(metin)` (kaydırılan, en çok 320 px).
  Birincil eylem her genişlikte dolu; dipteki kısayol ipucu yalnız fareli cihazda. Kitte hover yalnız
  `(hover: hover) and (pointer: fine)` içinde.
- **Simge alt kümesi:** `Kekik.panel.simge_uret.uret(kaynaklar, css, font)` kaynakta geçen `fa-*` simgelerini Font Awesome Free solid'den
  yerel woff2 ve CSS'e çıkarır; ürün testi `Kekik.panel.simge.eksik(kaynaklar, css)` (fontTools gerektirmez). Çıktı ürünün kaynaklarına göre üründe kalır.
- Konsol imzası, logo.

## Ürünün alma yolu

- **Python:** `from Kekik.panel import STATIC, TEMPLATES`. Ürün `TEMPLATES`'i Jinja yükleyicisine ekler, `STATIC`'i kendi seçtiği
  adrese bağlar; kit adres seçmez.
- **JS ve CSS:** `import { kart } from "kekik-panel/JS/bilesen.js"`, `@import "kekik-panel/CSS/panel.css"`. `Kekik.paket` derlemede
  esbuild'e `--alias:kekik-panel=<kitin klasörü>` verir; ürün yol ve package.json yazmaz. `#panel` takma adı kullanılmaz: JS'te
  çözülür ama CSS `@import`'ta sessizce düşer (esbuild 0.28.2).
- **Derleme:** `Kekik.paket` kitin modüllerini ürünün paketine ortak parça olarak katar, ürüne kopya düşmez; sürüm (`?v=`) aynı
  `paket.surum`.

## Genişletme

Kitin bütün sınıfları ve CSS değişkenleri `kp-` öneklidir: öneksiz `.kart`, `.liste`, `.tablo` ürünün CSS'iyle çakışırdı. Ürüne özgü
bileşen kitin kart/satır iskeletini ve token'larını kullanır, ürünün kendi önekiyle yazılır. Kit sınıflarının içi ürün CSS'inde
ezilmez; gerekiyorsa kite yeni değişken ya da makro yuvası eklenir.

Örnek: bir ölçü kartı `kart` makrosuyla kurulur (başlıkta ad, sağ metinde süre); gövde ürünün bloğudur, çubuklar kitin durum
sınıflarıyla, eğri `zamanGrafigi(..., { mini: true })` ile çizilir. Kartın veri modeli üründe kalır.

## Ne eklenmez

- Tema seçici bileşeni (seçim ürünün ilk çizim betiği).
- Genel modal pencere (düzenleme çekmecede, soru onay penceresinde), tarih seçici, çok seçimli açılır kutu.
- Yeni grafik kütüphanesi, CDN yazı tipi ya da ikon.
- React, Vue ya da `Kekik.paket` dışı derleyici.
- Ürüne özgü bileşen, ürün adı, adres ya da uç yolu.
- Sekmeli grafik bileşeni (telefonda sekme `suzgec` çipiyle), ayrı değer kartı bileşeni, zaman seçici.
- Yapılandırma katmanı, tema değişkeni API'si, eklenti kaydı.
- Eski sınıf adlarına takma ad.
- Kit içinde veri çekme ya da oturum; akış istemcisinde olay verisini okuma ve çizim.
