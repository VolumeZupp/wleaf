# wleaf (Whispering Leaf)

Offline CLI command reference (**15 sections, 726 entries**) written in pure Python 3. Zero external dependencies, instant keystrokes without `Enter`, and automatic Russian keyboard layout support.

* **Author:** VolumeZupp
* **License:** MIT
* **Note:** A significant part of the content and code was generated with an AI assistant.

[English](#english) | [Русский](#russian)

---

## English

### Requirements
* Python 3.8+ (standard library only)
* Bash 4+ or Zsh 5+
* UTF-8 terminal
* *Not supported:* minimal containers without Python (e.g., base Alpine) and native Windows CMD/PowerShell (use WSL2 or Git Bash).

### Installation

**From current directory:**
~~~bash
tar -xzf wleaf.tar.gz && bash wleaf/install.sh && exec $SHELL
~~~

**From `~/Downloads/`:**
~~~bash
tar -xzf ~/Downloads/wleaf.tar.gz -C ~/Downloads/ && bash ~/Downloads/wleaf/install.sh && exec $SHELL
~~~

**Over SSH:**
~~~bash
scp user@host:~/wleaf.tar.gz ~/Downloads/ && tar -xzf ~/Downloads/wleaf.tar.gz -C ~/Downloads/ && bash ~/Downloads/wleaf/install.sh && exec $SHELL
~~~

### Usage
* `help` — open interactive menu
* `help <query>` — search by keyword
* `help <path>` — jump to item directly (e.g., `help 9.1.2`)

All hotkeys and the `help` command work automatically on both EN and RU keyboard layouts without switching.

| Key | Action |
| :--- | :--- |
| `1..9` / `1..6` | Open item (top: permanent ID, bottom: page slot) |
| `e` / `q` | Next / previous page |
| `v` | Toggle 9 or 6 items per page |
| `0` | Go back (from root -> Favorites) |
| `Backspace` | Jump to root |
| `f` | Add/remove current card in Favorites |
| `x` | *(In Favorites)* Edit mode: pick `1..9`, then `w` (up), `s` (down), `x` (delete), `0` or `x` (exit) |
| `/` | Search by keyword |
| `Space` | Enter exact path or ID |
| `Tab` | Menu: `1` — session logs & traces (`1..9` details, `g` scroll), `2` — remap keys (`k` reset) |
| `Esc` / `Ctrl+C` | Exit and restore terminal screen |

### Project Structure & Repacking
* `~/.cli_help.py` — main script, renderer, and cache manager
* `~/.cli_help_cache.pkl` — tree cache (rebuilds automatically on module changes)
* `~/.help_modules/*.py` — command modules exporting `MODULE_DATA` (`_*` files ignored)
* `~/.cli_help_sessions.json` — logs for the last 18 sessions
* `~/.cli_help_keys.json` — custom keybindings

Data hierarchy: `Section ("1".."15") -> Subsection -> Level ("base"|"pro"|"special") -> Group -> Card`

~~~json
{
  "cmd": "...",
  "short": "...",
  "description": "...",
  "flags": [{"flag": "...", "desc": "..."}],
  "examples": [{"cmd": "...", "desc": "..."}],
  "warnings": []
}
~~~

Validate syntax and pack archive:
~~~bash
rm -f ~/.cli_help_cache.pkl && python3 -m py_compile ~/.cli_help.py ~/.help_modules/*.py
tar --owner=0 --group=0 --numeric-owner --exclude='__pycache__' --exclude='*.pyc' -czf ~/wleaf.tar.gz -C /parent/dir wleaf
~~~

### Uninstall
~~~bash
rm -rf ~/.cli_help.py ~/.cli_help_cache.pkl ~/.help_modules ~/.help_modules_bak \
  ~/.cli_help_ctx ~/.cli_help_page ~/.cli_help_pagesize ~/.cli_help_page_stack.json \
  ~/.cli_help_favs.json ~/.cli_help_search.json ~/.cli_help_from_fav \
  ~/.cli_help_sessions.json ~/.cli_help_keys.json ~/.cli_help_history.log \
  ~/.cli_help_diag.log ~/.local/bin/рудз
~~~
Remove the `# >>> cli-help-catalog >>> ... # <<< cli-help-catalog <<<` block from `~/.bashrc` or `~/.zshrc`.

---

## Russian

### Требования
* Python 3.8+ (только стандартная библиотека)
* Bash 4+ или Zsh 5+
* Терминал с поддержкой UTF-8
* *Ограничения:* не работает в минимальных контейнерах без Python (базовый Alpine) и в стандартных CMD/PowerShell Windows (используйте WSL2 или Git Bash).

### Установка

**Из текущей директории:**
~~~bash
tar -xzf wleaf.tar.gz && bash wleaf/install.sh && exec $SHELL
~~~

**Из `~/Downloads/`:**
~~~bash
tar -xzf ~/Downloads/wleaf.tar.gz -C ~/Downloads/ && bash ~/Downloads/wleaf/install.sh && exec $SHELL
~~~

**По SSH:**
~~~bash
scp user@host:~/wleaf.tar.gz ~/Downloads/ && tar -xzf ~/Downloads/wleaf.tar.gz -C ~/Downloads/ && bash ~/Downloads/wleaf/install.sh && exec $SHELL
~~~

### Использование
* `help` — открыть интерактивное меню
* `help <слово>` — поиск по ключевому слову
* `help <путь>` — прямой переход к карточке (например, `help 9.1.2`)

Все горячие клавиши и команда запуска автоматически срабатывают как на английской, так и на русской раскладке без переключения языка.

| Клавиша | Действие |
| :--- | :--- |
| `1..9` / `1..6` | Открыть пункт (сверху постоянный ID, снизу номер на странице) |
| `e` / `q` | Следующая / предыдущая страница |
| `v` | Переключить вывод между 9 и 6 пунктами |
| `0` | Назад (из корня -> Избранное) |
| `Backspace` | Перейти в корень |
| `f` | Добавить/удалить карточку в Избранном |
| `x` | *(В Избранном)* Правка: выбор `1..9`, далее `w` (выше), `s` (ниже), `x` (удалить), `0` или `x` (выход) |
| `/` | Поиск по словам |
| `Space` | Ввести точный путь или ID |
| `Tab` | Меню: `1` — журнал последних 18 сессий (`1..9` детали, `g` прокрутка), `2` — переназначение клавиш (`k` сброс) |
| `Esc` / `Ctrl+C` | Выход с восстановлением экрана терминала |

### Структура и сборка
* `~/.cli_help.py` — основной скрипт, рендер и управление кэшем
* `~/.cli_help_cache.pkl` — кэш дерева (пересобирается автоматически при изменении модулей)
* `~/.help_modules/*.py` — модули команд со словарём `MODULE_DATA` (файлы `_*` игнорируются)
* `~/.cli_help_sessions.json` — логи последних 18 запусков
* `~/.cli_help_keys.json` — пользовательские привязки клавиш

Иерархия данных: `Раздел ("1".."15") -> Подраздел -> Уровень ("base"|"pro"|"special") -> Группа -> Карточка`

~~~json
{
  "cmd": "...",
  "short": "...",
  "description": "...",
  "flags": [{"flag": "...", "desc": "..."}],
  "examples": [{"cmd": "...", "desc": "..."}],
  "warnings": []
}
~~~

Проверка синтаксиса и упаковка архива:
~~~bash
rm -f ~/.cli_help_cache.pkl && python3 -m py_compile ~/.cli_help.py ~/.help_modules/*.py
tar --owner=0 --group=0 --numeric-owner --exclude='__pycache__' --exclude='*.pyc' -czf ~/wleaf.tar.gz -C /путь/к/папке wleaf
~~~

### Удаление
~~~bash
rm -rf ~/.cli_help.py ~/.cli_help_cache.pkl ~/.help_modules ~/.help_modules_bak \
  ~/.cli_help_ctx ~/.cli_help_page ~/.cli_help_pagesize ~/.cli_help_page_stack.json \
  ~/.cli_help_favs.json ~/.cli_help_search.json ~/.cli_help_from_fav \
  ~/.cli_help_sessions.json ~/.cli_help_keys.json ~/.cli_help_history.log \
  ~/.cli_help_diag.log ~/.local/bin/рудз
~~~
Удалите блок `# >>> cli-help-catalog >>> ... # <<< cli-help-catalog <<<` из `~/.bashrc` или `~/.zshrc`.
