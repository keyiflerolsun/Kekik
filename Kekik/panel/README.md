# Kekik.panel

Yönetim paneli kiti: token (koyu ve açık tema), kabuk ve birleştirilebilir temel bileşenler; CSS, JS ve Jinja makroları.

## Ne nerede

| Yer | Ne |
|---|---|
| `Static/CSS`, `Static/JS` | Token, tema, kabuk ve bileşenlerin CSS'i ve JS'i |
| `Static/Fonts`, `Static/Images` | Gömülü yazı tipi, logo |
| `Templates/kekik_panel` | Jinja makroları (`kabuk`, `kart`, `satirlar`, `tablo` …) |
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
4. **Kit veri taşımaz.** Veri çekme, SSE, oturum, veritabanı yok. Bileşen eline verilen veriyi çizer.
5. **Tek kaynak.** Kitin bir parçası ürüne kopyalanmaz; ürün kitten alır. Eski sınıf adlarına takma ad yok.

## Kit neyi sabit tutar, neyi ürüne bırakır

| Sabit (kit) | Ürünün |
|---|---|
| Renk token'ları (zemin, yüzey 1–3, kenar, metin 1–3, vurgu, odak), iki tema; metin ve durum renkleri beyazda ve ikinci yüzeyde ≥ 4,5 kontrast | Vurgu rengi dışında yeni renk yok; vurgu ürün değişkeni olarak ezilebilir (marka) |
| Durum renkleri ve anlamı: iyi, uyari, kritik, gri | Hangi verinin hangi duruma düştüğü (eşik ürünün) |
| Aralık ölçeği (`--kp-bosluk` ve katları), köşe ölçeği (`--kp-r-1..5`), gölge, geçiş | Izgaranın sütun dağılımı, kartların sırası |
| Tipografi: boyut ölçeği (`--kp-boy-1`…`7`: 12/12/13/15/18/22/28 px; bileşen boyu yalnız buradan, taban 12 px), ağırlık, tabular rakam; varsayılan aile Plus Jakarta Sans (gömülü woff2) | Yazı ailesi (`--kp-yazi`, `--kp-mono`), başlık metinleri, dil |
| Kabuk: üst çubuk, sekme gezintisi, alt durum çubuğu iskeleti, odak ve klavye davranışı; varsayılan Kekik logosu | Logo (`kabuk(logo=...)`), sekmelerin listesi ve sırası, alt çubuktaki ölçüler |
| Erişilebilirlik: odak halkası, `prefers-reduced-motion`, aria kalıpları | Bileşenin aria metni |

## Bileşenler

- **Token ve tema:** `tokens.css`, `temel.css`, `hareket.css`; kit iki temanın token'ını `[data-tema]` ile verir. Kullanıcı tercihi
  `tema.html.j2`: `tema_betigi()` `<head>`'de ilk çizimden önce (kayıtlı tercih, yoksa sistem), `tema_dugmesi()` üst çubukta;
  JS `temaBaglan({ koyu, acik })` düğmeyi bağlar ve `theme-color`'ı ürünün iki zemin rengine çeker.
- **Kabuk:** `kabuk` makrosu, `sekmeSeridi()`, `kp-s-1..12`. Üst çubuğun sağı `eylem` (HTML): tema düğmesi (iki temada aynı yarım daire simgesi, geçerli
  tema `aria-pressed`) ve ürünün düğmeleri
  (çıkış, palet) `kp-ust-dugme` (40 px kare). İçerik eni `--kp-ana-en` (en az 1680 px, ~1950 px'ten sonra ekranın
  %86'sı, en çok 2240 px); metin son satırda tek sözcük bırakmaz (`text-wrap: pretty`). `baslik` sayfanın görünmez h1'i (`kp-gorunmez`: gözle
  görünmeyen, ekran okuyucunun okuduğu metin).
  - Kopuk akış şeridi `kopukSeridi`, `kopukYazisi`, `KOPUK_SERIT_SN`: alt çubuğun üstünde sabit, içeriği itmez.
  - Sekme şeridi telefonda da tek satır, yatay kayar; taşan kenar maskeyle saydamlaşır (36 px; dış kap `.kp-sekmeler`, kayan
    şerit `.kp-sekme-akis`). Taşan kenarda çerçevenin içinde ince kaydırma gölgesi de durur (`--kp-kaydirma-golge`): şerit uca
    dayanınca kesik sekmenin harfi görünmeyebilir, gölge yine taşmayı söyler. Etkin sekme şeridin ortasına kaydırılır; telefonda
    sekme 40 px.
  - Ürünün kayan kutusu aynı maskeyi `tasma.js` `tasmaIzle(kutu)` ile alır: yatayda `.kp-yatay-solma`, dikeyde `.kp-dikey-solma`
    (palet listesi); içerik değişince yeniden çağrılır.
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
- **Çubuk grafiği** (`cubuk.js`): `cubukGrafigi({ etiketler, adlar, seriler: [{ ad, degerler, sinif }], etiket, birim, ozet })`
  (`etiketler` eksendeki kısa ad, `adlar` başlıkta okunan uzun ad; verilmezse `etiketler`),
  `cubukIskelet()`, `cubukBaglan()` (belgede bir kez). Sabit kategoriler (saat, gün) üstünde sütun; çok seri yığılır, açıklama
  başlıkta. Eksen zaman grafiğinin dilinde; seçim (imleç, dokunma, ←/→) başlığa o sütunun değerini yazar. Sıralı karşılaştırma
  (en çok çağrılan uç) grafik değil `payIsareti` satırıdır; zamana yayılan seri `zamanGrafigi`.
- **Giriş kabuğu** (`giris.html.j2`): `giris_kabugu(statik, baslik, marka, logo, alt)`; kabuksuz tek kart sayfası (giriş, oturum
  düştü, sayfa yok, bakım), içerik `caller()`.
- **Kart, satır listesi, tablo:** `kart`, `satirlar`, `tablo`. Kart başlığında `.kp-sag` içindeki `kp-uyari`/`kp-kritik` metni kendi
  rengini alır; kartın tek çocuğu başlıksa altında pay yok. Sık ızgara `sikIzgara(hucreler, sinif)`: CSS çok sütunu, sütun sayısı
  kabın eninden (en az `--kp-sik-en`, varsayılan 160 px).
  Ad (`.kp-satir-ad`, sık hücrede `.kp-isim`) kesilmez: sığmayınca alt satıra iner; ürün de adı üç noktayla kısaltmaz.
  Satır dolgusu `--satir-ek` kadar büyür (listeye verilir): ürün yan sütunla dip farkını satırlara dağıtabilir.
  Tablo sütunu `{ ad, sayi }` sağa hizalı sayı, `{ ad, eylem }` satırın simge düğmeleri. Telefonda satır kartlaşır: ad satırında
  sağda rozet, `etiket: false` sütun (değeri kendini anlatan, etiketsiz) ve eylemler, ad kırılsa da yerleri sabit; altında öteki
  hücreler etiket+değer çifti, satır başına iki (etiket üstte, yarımlarla satırlar arasında hizalı, çiftler üstten hizalı; yalnız
  sığmayan sözcük kırılır), eğri en altta tam genişlik;
  `tablo({ siki: true })` kayıt listesi: telefonda etiketsiz iki satır (üstte `alt` olmayan hücreler, sayı sağda; altta `{ ad, alt: true }`
  sütunlar sönük; zaman, sayı ve yalnız kimlik yazısı (`kp-kod`, IP) olan hücre kısalmaz, öteki alt hücreler üç noktayla; 360 px altında kısalmaz, sarılır), eylem
  sağda ortada. Yol ve kimlik yazısı `yolKir` (bicim.js) ile yalnız baştaki dışındaki bölüden kırılır. `{ genis: true }` sütun geniş ekranda
  kalan eni alır, öteki hücreler kırılmaz (komşu sütunlar arasında açılan boşluk yerine). Telefonda tablo blok düzenindedir (hücre içeriğinin en dar eni
  tabloyu kartın dışına itmez).
  Satır içi durum `kp-durum` (nokta + kısa metin: iyi ve gri sessiz, uyarı ve kritik renkli kalın), kod metni `kp-kod`, seçili satır
  `--kp-secim` (tam çerçeve; renkli sol çizgi yok). Kart başında not ve birincil eylem birlikteyse birincil sağda.
  sayfalama `kp-sayfalama` bağlantı ya da düğmeyle. `satirlar` öğesi `nokta` (durum sınıfı; ad asılı girintili `kp-asili`,
  kırılan ad noktanın değil adın hizasında), `kod` (ad `kp-kod`, yol bölü işaretinde kırılır) ve `pay` (0–100) alırsa ad ile değer
  arasında ayrı sütunda ince pay çubuğu çizilir (değerler tek hizada); `satirlar(ogeler, { esner : true })` (Jinja
  `satirlar(ogeler, true)`) listeyi `yerlesim.js` satır payına açar.
  Tıklanır satır: satırın ayrıntı düğmesi `data-satir-bag` taşır, `satirTik(kap)` satırın boş yerine tıkı o düğmeye verir (düğme klavye
  için yerinde kalır). Tablonun ad sütunu boşluksuz uzun adda da kırılır.
- **Durum:** nokta ve `sinif()`; durum sınıfı metne ve noktaya `--kp-d`, dolguya `--kp-dd` verir (açık temada `--kp-uyari-dolgu`).
  - Sapma bildiren satırda nokta kalkmaz; sabitlenmiş sürüm nokta taşımaz.
  - Grup (`kp-grup-satir`) içi başlığın metin sütunundan başlar (noktalı başlıkta 38 px, noktasızda 22 px).
  - Durum sözcüğü üründe veri olarak kalır, sınıfa yalnız çizimde `sinif()` ile çevrilir.
- **Gösterge kutusu** (`kpi.js`): `kpiKart({ ad, deger, alt, seviye, ek, nitelik, dugme })` (`dugme: false` ayrıntısı olmayan kutu, `div`; `seviye: null` durum taşımayan bilgi, noktasız), `kpiIzgara(kutular, { etiket, sinif })`,
  `kpiIskelet(adlar, { sinif, egri })` (`egri` kutunun eğri seçeneği: `yukseklik`, `imlec`).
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
    tek sütun eninde (ızgaranın son hücresi boş kalır), telefonda tek sütun. `neden` yalnız sapan satırda durum renginde tek satır; `href` bağlantı, `nitelik` düğme.
- **Eğri** (`egri.js`): `egri(seri, { seviye, esik, yukseklik, imlec, birim, donem, sayim })` küçük zaman serisi
  (`[[unix, değer], …]`); değer kartında `kpiKart({ ek : egri(...) })`, ayrı değer kartı bileşeni yok. `egilim(degerler, { sinif })`
  satır içi 48×14 eğilim çizgisi (eksensiz; listede sayının yanında).
  - Sağlıklı eğri vurgu renginde, sorunlu eğri durum renginde; eşik çizgisi yalnız sorunlu seviyede ölçeğe girer.
  - `imlec`: altta en düşük ve en yüksek, imleçte noktanın saati ve değeri (`egriBaglan()` belgede bir kez). Uç etiketi sığmazsa ad,
    sonra birim düşer: ürün çizimden sonra `egriSigdir(kok)` çağırır.
  - `EN_AZ`'dan az noktada eğri alanının ortasında sönük tek satır: kartta "Eğri birikiyor · 3/7 ölçüm" (dolu hâlin boyunda),
    tablo hücresinde "Birikiyor · 3/7" (hiç nokta yoksa "0/7"); darda sarılır. Tabloda eğri uç noktası için iki yanda 4 px pay.
- **Neden rozeti ve yüzde:** `kp-neden` adın yanında sapmanın kısa nedeni ("4 OOM", satırın durum renginde); `kp-yz` çubuğun
  yanındaki sabit genişlikli yüzde; sarmalayan `kp-uyari`/`kp-kritik` ise değer durum renginde ve kalın (sapmada renklenir).
- **Sorun kartı** (`sorun.js`): `sorunKarti(satirlar, { secili, bos, dip, sinif, liste })`, `sorunSimgesi(seviye)`. Satır
  `{ seviye, mesaj, alt, basladi, alanlar: [[ad, html]], susturuldu, nitelik, ac }`.
  - Ortak yaş başlıkta bir kez: görünen 3+ satırın hepsinde aynıysa ("hepsi 2 sa önce"), satırda yazılmaz.
  - Süzgeç yalnız ikiden çok grupta (Hepsi, Kritik, Uyarı, Susturulan); sayı bir kez, süzgeç varsa onda, yoksa başlıkta türüyle.
  - Sorunsuz hâl başlığın sağında tek satır: `bos.tur` iyi, gri (doğrulanıyor), olculuyor (nedeni `bos.ipucu`), yukleniyor.
  - Ayrıntı yalnız satırda olmayanı gösterir; hangi alanın gireceği (eşik, bayat ölçüm, susturma) ürünün kararı.
  - Kart 960 px'ten genişse liste sütunlu; son sırada tek kalacak sayıda en çok iki sütun. Ayraç satırın altında, aynı sıranın
    hücreleri eşit boyda; son sırada ayraç yok.
- **Süzgeç çipleri** (`suzgec.js`): `suzgec({ ad, etiket, secenekler: [[değer, metin, sayı, sınıf]], secili })`; tık `data-<ad>` ile
  ürüne döner; sayı çipin içinde, sınıf sayının rengi. `suzgecCubugu({ cipler, arama, panel, id, etkin, acik })` kayıt listesinin
  çubuğu: hızlı çipler, arama, "Süzgeçler" düğmesiyle açılan panel, etkin süzgeç etiketleri (`[[anahtar, metin]]`, kaldırılır);
  `suzgecCubuguBagla(kap, kaldir)` panel ve etiketleri bağlar. Form `secenek({ ..., gizli: true })` adı görünmez (satır içi anahtar).
- **Komut paleti** (`palet.js`, `palet.html.j2`): makrolar `palet_dugmesi()`, `palet(etiket, yer_tutucu)`; JS
  `paletKur({ bloklar, onizle, sec, hazir, ipucu })`, `paletAc`, `paletTazele`, `paletOnizlemeTazele`, `ara(ogeler, sorgu)`,
  `normal`, `sonlar()`.
  - Arama Türkçe büyük/küçük ve aksan duyarsız; sıra adın başı, adın içi, öbür alanlar. Öğenin samanlığını ürün `normal` ile kurar.
  - Klavye ↑ ↓ Enter (Esc ve odak dönüşü diyaloğun); seçili satırın önizlemesi geniş ekranda yanda, telefonda yok.
  - Son seçilen beş öğe (`palet-son`). Öğenin `nokta`'sı isteğe bağlı (durumu olmayan öğe, ör. sayfa).
- **Klavye kısayolları** (`kabuk.js`): `kisayolBagla({ git })` sayfada palet varsa `/` ve Ctrl/Cmd+K ile açar; 1–9 sekmeye sırasıyla
  gider (yazı alanında, değiştirici tuşla, çekmece ya da pencere açıkken değil). Sekmenin `kisayol` alanı `<kbd>` işaretini
  çizer, ürün sırayla verir. `git(adres)` tek sayfalı ürünün gezinmesi, verilmezse sayfa yüklenir.
- **Yerleşim:** `yerlesim.js` yan yana sütunların dibini eşitler: `yerlesimSifirla(kok)` çizimden ve boy değişiminden önce,
  `dipEsitle(kok)` ürünün kendi düzenlemelerinden sonra (kök sayfa ızgarası). Fark önce zaman grafiği ve eğrilere (en çok kendi
  boyunun iki katı), sonra `[data-satir-esner]` listelerine satır başı ≤8 px pay (`--satir-ek`; grafikli kartın listesi grafik tavana
  dayanınca); `grafikPayi`, `satirPayi` kart akışı
  kuran ürüne kalan farkı ölçtürür.
- **Pay satırı ve dağılım:** `payIsareti(deger, enBuyuk)` → `[data-pay]` (ad hücresinin arkasında en büyüğe oranlı zemin; değer
  sütunları zeminin dışında); `dagilim([{ad, sayi, sinif}])` yığılmış şerit + noktalı açıklama, sıfır parça çizilmez.
- **İskelet ve biçim:** `iskeletSatirlar(n, { esner })`, `iskeletKart(baslik, sinif, n, { esner })` (`esner` dolu listeyle aynı satır payı);
  `bicim.js` (`kisaSayi`, `modelKaydet`; bölünmez boşluk yalnız `bitisik`,
  `bolunmez` ve `ayracli`'de, elle ` ` yazılmaz; `ayracli` " · " ayracını sonraki birime bağlar). Bilgi kartı `ipucu.js`: kit
  zamanlamayı, yerleşimi ve odağı yürütür, içerik ve hedef ürünün.
- **Kırılım** (`kirilim.js`: `BREAKPOINTS`, `TELEFON`, `DAR`, `ORTA`): ekran genişliğinin tek listesi, kit ve ürün `@media`
  sorguları yalnız bu değerleri aralık sözdizimiyle yazar (`width < 43.8125em`, `width >= 64em`); JS genişlik sorgusu buradan alınır.
  Ürünün `standart.toml`'u `breakpoints = "Kekik.panel:Static/JS/kirilim.js"` der.
- **Zaman grafiği** (`zaman.js`: `zamanGrafigi`, `zamanBaglan`, `zamanBos`, `zamanIskelet`, `iskeletBekle`, `EN_AZ`, `ortakOlcek`):
  - Kardeş grafikler `ortakOlcek` ile aynı eksende (seri `olcek`); eşik her birinde aynı yerde.
  - Ölçek içindeki eşik kesikli çizgi ve eksende kendi değeriyle etiketli (süre `esikEk` ipucunda); ölçek dışı eşik başlıkta okla.
  - Eksendeki eşik etiketi çizgisine ortalanır, alanın dışına taşmaz (ölçeğin tepesindeki eşikte başlığa binmez).
  - Tepe yazısı yalnız sapan seride başlıkta; tepe şu anki değerse "en yüksek %48 · şimdi".
  - Çizgi hep seri renginde (`--kp-vurgu`); eşiği aşan parça durum renginde (`kp-zg-asim`), tepe noktası `kp-asim`.
  - Veri alanına katman (etiket zemini, gölge) binmez.
  - Negatif olmayan veride eksen sıfırdan başlar; alan dolgusu yalnız sıfır tabanlı eksende.
  - Eksen etiketi soldaki 50 px olukta (`--kp-zg-oluk`), sağda 5 px işaret payı. Zaman etiketleri yerel saatin yuvarlak katlarında (dörde yakın
    aralık; yan yana kartlar aynı saatleri yazar); tahminli grafikte çeyreklerde.
  - Başlık değeri ve farkı ilk HTML'de son ölçümle yazılır: ürünün yerleşim ölçümü ilk çizimde kartın gerçek boyunu görür.
  - Önceki dönemin adı (`karsi`) ve akış kopukluğu (kökte `kp-kopuk`) üründen gelir. Kopukta yalnız grafik alanı solar; durum
    rengi ve metin olduğu gibi kalır.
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
- Kit içinde veri çekme, SSE ya da oturum.
