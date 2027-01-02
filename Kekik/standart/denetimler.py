# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Denetim adı → kuralı çiğneyen dosyalar (küme) ya da dosya başına ihlal sayısı (sözlük). Borç listesi yoktur: her denetim boş
döner. Projeye özgü denetimler çağıranın sözlüğüne eklenir."""

from .python      import oversized, lazy_imports, multiline_imports, long_functions, long_lines, duplicate_keys, hand_thousands, SOFT_LIMIT
from .barrel      import barrel_bypasses
from .saat        import clock_thresholds
from .css         import raw_colours, importants, raw_font_sizes, raw_spacing, raw_radii, raw_ems, raw_mixes, repeated_ems, repeated_mixes, raw_layers, raw_line_heights
from .kirilim     import media_breakpoints
from .sablon      import inline_styles, inline_scripts, state_comparisons, string_methods, slice_bounds, number_thresholds, visible_texts, dict_method_keys, unescaped_environments
from .varlik      import unsignalled_listeners, long_fronts, file_names, js_breakpoints
from .filtre_adi  import filtered_names
from .sahte       import internal_fakes
from .ice_aktarma import import_aliases, direct_client_names, other_http_clients
from .yorum_izi   import comment_traces
from .belge       import dead_references, long_documents
from .olu_kod     import dead_classes, dead_exports, dead_functions
from .tekrar      import css_sets, copied_code
from .dongu       import heavy_calls
from .hata_metni  import raw_error_texts

CHECKS    = {
       "file-over-250"             : lambda: oversized(SOFT_LIMIT),
       "function-import"           : lazy_imports,
       "multiline-import"          : multiline_imports,
       "barrel-bypass"             : barrel_bypasses,
       "long-function"             : long_functions,
       "line-length"               : long_lines,
       "manual-thousands"          : hand_thousands,
       "clock-threshold"           : clock_thresholds,
       "duplicate-key"             : duplicate_keys,
       "import-alias"              : import_aliases,
       "direct-http-name"          : direct_client_names,
       "other-http-client"         : other_http_clients,
       "comment-trace"             : comment_traces,
       "internal-fake"             : internal_fakes,
       "css-raw-color"             : raw_colours,
       "css-important"             : importants,
       "css-raw-font-size"         : raw_font_sizes,
       "css-raw-spacing"           : raw_spacing,
       "css-raw-radius"            : raw_radii,
       "css-raw-layer"             : raw_layers,
       "css-raw-em"                : raw_ems,
       "css-raw-mix"               : raw_mixes,
       "css-repeated-em"           : repeated_ems,
       "css-repeated-mix"          : repeated_mixes,
       "css-breakpoint"            : media_breakpoints,
       "css-raw-line-height"       : raw_line_heights,
       "template-inline-style"     : inline_styles,
       "template-inline-script"    : inline_scripts,
       "template-state-comparison" : state_comparisons,
       "template-string-method"    : string_methods,
       "template-slice-bound"      : slice_bounds,
       "template-number-threshold" : number_thresholds,
       "template-visible-text"     : visible_texts,
       "template-dict-method"      : dict_method_keys,
       "template-autoescape"       : unescaped_environments,
       "js-listener-signal"        : unsignalled_listeners,
       "js-breakpoint"             : js_breakpoints,
       "file-name"                 : file_names,
       "frontend-over-800"         : long_fronts,
       "ad-filter-name"            : filtered_names,
       "doc-dead-reference"        : dead_references,
       "doc-over-300"              : long_documents,
       "dead-css-class"            : dead_classes,
       "dead-js-export"            : dead_exports,
       "dead-py-function"          : dead_functions,
       "css-declaration-set"       : css_sets,
       "copied-block"              : copied_code,
       "loop-heavy-call"           : heavy_calls,
       "raw-error-text"            : raw_error_texts,
   }
