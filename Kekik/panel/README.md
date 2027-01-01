# Kekik.panel

Yönetim paneli arayüz kiti: koyu ve açık tema, sayfa kabuğu ve hazır bileşenler (CSS, JS, Jinja makroları).

## Bağlama

```python
from Kekik.panel import STATIC, TEMPLATES

app.mount("/static/kit", StaticFiles(directory=STATIC))
templates = Jinja2Templates(directory=["templates", TEMPLATES])
```

```css
@import "kekik-panel/CSS/panel.css";
```

```js
import { kart } from "kekik-panel/JS/bilesen.js";
```

`kekik-panel` adını `Kekik.paket` derlemede çözer.

<!-- {% raw %} -->
```jinja
{% from "kekik_panel/bilesen.html.j2" import kart, satirlar %}

{% call kart("Kayıtlar", "bugün") %}
  {{ satirlar([{"ad" : "Örnek", "sag" : "12"}]) }}
{% endcall %}
```
<!-- {% endraw %} -->

## Makrolar

| Şablon | Makro |
|---|---|
| `kabuk` | `kabuk`, `sekmeler` |
| `alt` | `alt_bolmeler` |
| `bilesen` | `kart`, `satirlar`, `dagilim`, `bag_satir`, `grup_satir`, `tablo`, `sik_izgara`, `iskelet_kart` |
| `gosterge` | `kpi_kart`, `kpi_izgara` |
| `sorun` | `sorun_satiri`, `sorun_sutunlari` |
| `suzgec` | `bag_suzgec` |
| `cubuk` | `cubuk_grafigi` |
| `egri` | `egilim` |
| `form` | `alan`, `secenek`, `form_iletisi` |
| `cekmece`, `palet` | `cekmece`, `palet`, `palet_dugmesi` |
| `tema`, `giris` | `tema_betigi`, `tema_dugmesi`, `giris_kabugu` |
