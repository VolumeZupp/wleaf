# Customization & Architecture / Настройка и архитектура

[English](#english) | [Русский](#russian)

---

## English

### Files & State Storage
* `~/.cli_help.py` — core engine, raw key reader, table renderer, and runtime detector.
* `~/.help_modules/*.py` — command modules; all `.py` files except those prefixed with `_` are loaded on startup.
* `~/.cli_help_cache.pkl` — pickled catalog tree (rebuilt automatically when any module `mtime` changes).
* `~/.local/bin/рудз` — executable wrapper for the Russian keyboard layout.
* `~/.cli_help_ctx`, `~/.cli_help_page`, `~/.cli_help_pagesize`, `~/.cli_help_page_stack.json` — current path, page index, page density (6 or 9), and navigation back-stack.
* `~/.cli_help_favs.json`, `~/.cli_help_search.json` — saved bookmarks and last search cache.
* `~/.cli_help_sessions.json`, `~/.cli_help_keys.json` — last 18 sessions log and custom keybindings.

### Adding a Custom Section
Create `~/.help_modules/16_custom.py` exporting a `MODULE_DATA` dict. The engine builds a 5-level tree linked via `children`:

```text
Section ("16") -> Subsection ("1") -> Tier ("1".."3") -> Group ("1") -> Card ("1")
```

Minimal working template:

```python
MODULE_DATA = {
    "16": {
        "title": "Local Tools",
        "short": "Custom scripts and commands",
        "children": {
            "1": {
                "title": "Media",
                "short": "Video and audio processing",
                "children": {
                    "1": {
                        "title": "BASE",
                        "tier": "base",
                        "children": {
                            "1": {
                                "title": "Conversion",
                                "children": {
                                    "1": {
                                        "cmd": "ffmpeg -i input.mp4 output.webm",
                                        "short": "Transcode MP4 to WebM",
                                        "description": "Converts video using default codec settings.",
                                        "flags": [
                                            {"flag": "-i <file>", "desc": "Input file"},
                                            {"flag": "-crf <num>", "desc": "Quality factor (lower is better)"}
                                        ],
                                        "examples": [
                                            {"cmd": "ffmpeg -i clip.mp4 -crf 23 out.mp4", "desc": "Compress video"}
                                        ],
                                        "warnings": [
                                            "Passing -y overwrites the output file without prompting."
                                        ]
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
```

* **Node keys:** upper levels use `title`, `short`, and `children`. Tier nodes add `tier` (`"base"`, `"pro"`, or `"special"`).
* **Card keys:** `cmd` and `short` are required; `description`, `flags`, `examples`, and `warnings` can be left empty (`""` or `[]`).
* **Applying changes:** run `help` — the binary cache updates automatically.

### Validation & Packaging
```bash
rm -f ~/.cli_help_cache.pkl && python3 -m py_compile ~/.cli_help.py ~/.help_modules/*.py
tar --owner=0 --group=0 --numeric-owner --exclude='__pycache__' --exclude='*.pyc' -czf ~/wleaf.tar.gz -C /parent/dir wleaf
```

---

## Russian

### Файлы и хранилище состояния
* `~/.cli_help.py` — основной движок, raw-перехват клавиатуры, рендер таблиц и детектор среды выполнения.
* `~/.help_modules/*.py` — модули с командами; при старте импортируются все файлы, кроме начинающихся с `_`.
* `~/.cli_help_cache.pkl` — сериализованное дерево каталога (пересобирается автоматически при изменении `mtime` любого модуля).
* `~/.local/bin/рудз` — исполняемый враппер для запуска в русской раскладке.
* `~/.cli_help_ctx`, `~/.cli_help_page`, `~/.cli_help_pagesize`, `~/.cli_help_page_stack.json` — текущий путь в дереве, номер страницы, плотность вывода (6 или 9) и стек возврата.
* `~/.cli_help_favs.json`, `~/.cli_help_search.json` — сохранённые закладки и кэш последнего поиска.
* `~/.cli_help_sessions.json`, `~/.cli_help_keys.json` — журнал последних 18 сессий и пользовательские привязки клавиш.

### Добавление своего раздела
Создайте файл `~/.help_modules/16_custom.py` со словарём `MODULE_DATA`. Движок строит дерево по 5 уровням вложенности через ключ `children`:

```text
Раздел ("16") -> Подраздел ("1") -> Уровень ("1".."3") -> Группа ("1") -> Карточка ("1")
```

Минимальный рабочий шаблон:

```python
MODULE_DATA = {
    "16": {
        "title": "Локальные утилиты",
        "short": "Свои скрипты и команды",
        "children": {
            "1": {
                "title": "Медиа",
                "short": "Обработка видео и аудио",
                "children": {
                    "1": {
                        "title": "БАЗА",
                        "tier": "base",
                        "children": {
                            "1": {
                                "title": "Конвертация",
                                "children": {
                                    "1": {
                                        "cmd": "ffmpeg -i input.mp4 output.webm",
                                        "short": "Перекодировать MP4 в WebM",
                                        "description": "Конвертация с настройками кодеков по умолчанию.",
                                        "flags": [
                                            {"flag": "-i <файл>", "desc": "Входной файл"},
                                            {"flag": "-crf <число>", "desc": "Качество (меньше — лучше)"}
                                        ],
                                        "examples": [
                                            {"cmd": "ffmpeg -i clip.mp4 -crf 23 out.mp4", "desc": "Сжатие видео"}
                                        ],
                                        "warnings": [
                                            "Флаг -y перезаписывает выходной файл без подтверждения."
                                        ]
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
```

* **Поля узлов:** на верхних уровнях используются `title`, `short` и `children`. На уровне сложности добавляется `tier` (`"base"`, `"pro"` или `"special"`).
* **Поля карточки:** обязательны `cmd` и `short`; `description`, `flags`, `examples` и `warnings` можно оставить пустыми (`""` или `[]`).
* **Применение изменений:** перезапустите `help` — кэш обновится автоматически.

### Проверка и сборка архива
```bash
rm -f ~/.cli_help_cache.pkl && python3 -m py_compile ~/.cli_help.py ~/.help_modules/*.py
tar --owner=0 --group=0 --numeric-owner --exclude='__pycache__' --exclude='*.pyc' -czf ~/wleaf.tar.gz -C /путь/к/папке wleaf
```
