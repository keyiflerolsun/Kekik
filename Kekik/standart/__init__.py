# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kod standardının makine denetimi: dile bağlı genel denetimler, her depoda aynı kod ve eşikle. Depoya özgü yol ve gerekçeli
istisna `standart.toml`'dadır (`ayar`); projeye özgü denetim çağıranın sözlüğüne eklenir (`denetimler`).

    python -m Kekik.standart [depo]     # çiğnenen denetimler, dosya başına; ihlal varsa çıkış 1

Paket yapısı:
- `ayar`: `standart.toml` okuma, varsayılan ve doğrulama;
- `depo`: kök ve ayar bağlamı (`open_project`), izlenen dosyalar, metin ve sözdizimi ağacı önbelleği;
- `python`, `barrel`, `saat`: Python yazımı (dosya ve işlev boyu, satır, içe aktarma, yinelenen sözlük anahtarı, elle binlik
  ayraç), barrel atlama, testte duvar saati eşiği;
- `ice_aktarma`: içe aktarmada takma ad yok, dışarıya istek `Kekik.http` ile (`own_client` serbest);
- `yorum_izi`: yorumda iç süreç izi (kullanıcı etiketi, yılsız gün-ay, göreli zaman, madde kodu, projenin `team_traces`);
- `belge`: belgede depoda olmayan ters tırnaklı yol ve ad, 300 satırı aşan belge;
- `css`, `sablon`, `varlik`: CSS, şablon, JS dinleyicisi, dosya adı, 800 satırı aşan frontend dosyası;
- `kirilim`: ekran kırılımı `@media` sorgusunda listeden, düzen em, yazı boyu piksel sorgusunda;
- `filtre_adi`: reklam engelleyici listelerinin genel kuralına düşen sınıf ve kimlik adları;
- `olu_kod`: hiçbir yerde kullanılmayan CSS sınıfı, JS dışa aktarımı ve Python modül işlevi;
- `tekrar`: üç ya da daha çok kuralda aynı CSS bildirim kümesi, sekiz satırlık kopya blok;
- `dongu`: `async` gövdede ağır senkron işlev (`heavy`) çağrısı;
- `hata_metni`: okura giden ham hata metni (`reader_errors` serbest);
- `sahte`: testte iç katmanın sahtesi;
- `denetimler`: denetim adları."""

from .denetimler  import CHECKS
from .ayar        import projects, archives, FILE
from .depo        import open_project, cached, setting, front, root, all_files, files, file_set, text, tree, nodes, of_type, module_name, module_path
from .python      import oversized, repeated_keys, HARD_LIMIT
from .css         import sheets, plain
from .kirilim     import off_scale, broken_width, media_blocks, breakpoints, scale, WIDTH
from .varlik      import owned, scripts, arguments
from .filtre_adi  import NAMED
from .sablon      import templates, method_keys, visible_text, unescaped
from .saat        import clock_threshold
from .sahte       import internal_fake, loop_envs
from .ice_aktarma import aliased, client_names, HTTP_NAMES
from .yorum_izi   import traces, pattern
from .belge       import dead
from .olu_kod     import vocabulary, unused_classes, unused_exports, unread_functions
from .tekrar      import repeated_sets, copied_blocks
from .dongu       import blocking_calls
from .hata_metni  import raw_errors


def denetle(repo, extra=None, consumers=(), patterns=()):
    """Deponun her projesinde denetimler: `{proje kökü: {ad: sonuç}}`, yalnız ihlali olanlar. `extra(proje kökü)` projeye özgü
    denetim sözlüğünü verir; `consumers` kütüphanenin tüketici depolarıdır (ölü kod denetiminde kullanım sayılır); `patterns`
    deponun ayarına eklenen yorum izi kalıplarıdır (kalıpları deposunda tutulamayan, ör. açık depo, çağıranın listesi)."""
    found   = {}
    outside = [folder for consumer in consumers for folder in archives(consumer)]
    for project, settings in projects(repo):
        merged = {**settings, "team_traces" : [*settings["team_traces"], *patterns], "archived" : [*settings["archived"], *outside]}
        open_project(project, merged, [*settings["consumers"], *consumers])
        checks          = {**CHECKS, **(extra(project) if extra else {})}
        found[project]  = {name : result for name, check in sorted(checks.items()) if (result := check())}

    return found
