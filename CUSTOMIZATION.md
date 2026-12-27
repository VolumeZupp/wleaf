# Customization & Architecture / Настройка и архитектура

[English](#english) | [Русский](#russian)

---

## English

### Project Files
* `~/.cli_help.py` — main script, renderer, and cache manager
* `~/.cli_help_cache.pkl` — tree cache (rebuilds automatically when modules change)
* `~/.help_modules/*.py` — command modules exporting `MODULE_DATA` (`_*` files are ignored)
* `~/.cli_help_sessions.json` — action logs and traces for the last 18 sessions
* `~/.cli_help_keys.json` — custom keybindings

### Data Schema
Hierarchy: `Section ("1".."15") -> Subsection -> Level ("base"|"pro"|"special") -> Group -> Card`

~~~json
{
  "cmd": "command syntax",
  "short": "one-line summary",
  "description": "detailed explanation",
  "flags": [{"flag": "-x", "desc": "flag description"}],
  "examples": [{"cmd": "example", "desc": "what it does"}],
  "warnings": ["important caveats"]
}
~~~

### Validation & Packaging
Check Python syntax and pack a clean release archive:
~~~bash
rm -f ~/.cli_help_cache.pkl && python3 -m py_compile ~/.cli_help.py ~/.help_modules/*.py
tar --owner=0 --group=0 --numeric-owner --exclude='__pycache__' --exclude='*.pyc' -czf ~/wleaf.tar.gz -C /parent/dir wleaf
~~~

---

## Russian

### Файлы проекта
* `~/.cli_help.py` — основной скрипт, рендер и управление кэшем
* `~/.cli_help_cache.pkl` — кэш дерева (пересобирается автоматически при изменении модулей)
* `~/.help_modules/*.py` — модули команд со словарём `MODULE_DATA` (файлы `_*` игнорируются)
* `~/.cli_help_sessions.json` — журнал и логи последних 18 сессий
* `~/.cli_help_keys.json` — пользовательские привязки клавиш

### Схема данных
Иерархия: `Раздел ("1".."15") -> Подраздел -> Уровень ("base"|"pro"|"special") -> Группа -> Карточка`

~~~json
{
  "cmd": "синтаксис команды",
  "short": "краткое описание в одну строку",
  "description": "подробное объяснение",
  "flags": [{"flag": "-x", "desc": "описание флага"}],
  "examples": [{"cmd": "пример", "desc": "что делает"}],
  "warnings": ["важные предупреждения"]
}
~~~

### Проверка и сборка архива
Проверка синтаксиса Python и упаковка чистого архива:
~~~bash
rm -f ~/.cli_help_cache.pkl && python3 -m py_compile ~/.cli_help.py ~/.help_modules/*.py
tar --owner=0 --group=0 --numeric-owner --exclude='__pycache__' --exclude='*.pyc' -czf ~/wleaf.tar.gz -C /путь/к/папке wleaf
~~~
