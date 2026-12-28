# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kaynak biçimleyiciler: `py_format`, `go_format` ve `sh_format` komutları.

Paket yapısı:
- python.py: Python dosyasının adımları, `--check` ve komut satırı
- blocks.py, imports.py, assignments.py, mappings.py, brackets.py: Python adımları
- lint.py: biçimle düzelmeyen bulgular (kullanılmayan import, pyflakes, uzun dosya)
- go.py, shell.py: goimports/gofmt ile shfmt/shellcheck üstündeki ev düzeni
- text.py, files.py: satır okuma ve dosya toplama"""
