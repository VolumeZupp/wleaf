# 🍃 WHISPERING LEAF (`wleaf`)

* **Author:** VolumeZupp
* **License:** MIT License
* **Note:** A fairly large part of the work was done with a neural network.

🌐 **Language:** [English](#en) | [Русский](#ru)

---

<a id="en"></a>
## 🇬🇧 English

### 1. Requirements
Offline CLI command reference (**15 sections, 726 entries**). Uses only the Python 3 standard library; no third-party packages or root access required.

* **Needs:** Python 3.8+, Bash 4+ or Zsh 5+, UTF-8 terminal.
* **Limitations:** Does not work in minimal container images without Python (such as base Alpine) or standard Windows CMD/PowerShell (use WSL2 or Git Bash — though I have no idea why you would need a Bash cheat-sheet inside Windows).

---

### 2. Install & Remove

**From current folder:**
```bash
tar -xzf wleaf.tar.gz && bash wleaf/install.sh && exec \$SHELL
```

**From `~/Downloads/`:**
```bash
tar -xzf ~/Downloads/wleaf.tar.gz -C ~/Downloads/ && bash ~/Downloads/wleaf/install.sh && exec \$SHELL
```

**Over SSH:**
```bash
scp user@:~/wleaf.tar.gz ~/Downloads/ && tar -xzf ~/Downloads/wleaf.tar.gz -C ~/Downloads/ && bash ~/Downloads/wleaf/install.sh && exec \$SHELL
```

**Remove all files:**
```bash
rm -rf ~/.cli_help.py ~/.cli_help_cache.pkl ~/.help_modules ~/.help_modules_bak ~/.cli_help_ctx ~/.cli_help_page ~/.cli_help_pagesize ~/.cli_help_page_stack.json ~/.cli_help_favs.json ~/.cli_help_search.json ~/.cli_help_from_fav ~/.cli_help_sessions.json ~/.cli_help_keys.json ~/.cli_help_history.log ~/.cli_help_diag.log ~/.local/bin/рудз
```
*(Also remove the `# >>> cli-help-catalog >>> ... # <<< cli-help-catalog <<<` block from `~/.bashrc` or `~/.zshrc`.)*

---

### 3. Controls (No Enter)

* **Run:** `help` or `рудз` (menu), `help <word>` (search), `help <path>` (e.g., `help 9.1.2`).

| Key (EN / RU) | Action |
| :--- | :--- |
| `1..9` / `1..6` | Open item (top number is permanent ID, bottom is page slot) |
| `e` / `у` | Next page |
| `q` / `й` | Previous page |
| `v` / `м` | Switch between 9 and 6 items per page |
| `0` | Go back to previous page (from root -> Favorites) |
| `Backspace` | Jump straight to root |
| `f` / `а` | Add or remove card in Favorites |
| `x` / `ч` | *(In Favorites)* Edit bookmarks: pick `1..9` -> `w`/`ц` up, `s`/`ы` down, `x`/`ч` delete, `0` or `x`/`ч` exit |
| `/` | Search by keyword |
| `Space` | Enter exact path or ID |
| `Tab` | **Menu:** 1) Action log & traces (last 18 runs, details via `1..9`, scroll via `g`/`п`), 2) Key remapping (reset via `k`/`л`) |
| `Esc` / `Ctrl+C` | Quit and restore clean terminal screen |

---

### 4. Editing & Repacking

#### Project Files
* `~/.cli_help.py` — Main script, cache, screen rendering, and tool check
* `~/.cli_help_cache.pkl` — Tree cache (rebuilds automatically when modules change)
* `~/.local/bin/рудз` — Launcher script for Russian keyboard layout
* `~/.help_modules/*.py` — Command modules exporting `MODULE_DATA` dict (`_*` files skipped)
* `~/.cli_help_sessions.json` — Action log and code traces for the last 18 runs
* `~/.cli_help_keys.json` — Custom keybindings

#### Data Layout
`Section ("1".."15") -> Subsection -> Level ("base"|"pro"|"special") -> Group -> Card`

Card fields:
```json
{
  "cmd": "...",
  "short": "...",
  "description": "...",
  "flags": [{"flag": "...", "desc": "..."}],
  "examples": [{"cmd": "...", "desc": "..."}],
  "warnings": []
}
```

#### Check & Pack Archive
```bash
rm -f ~/.cli_help_cache.pkl && python3 -m py_compile ~/.cli_help.py ~/.help_modules/*.py
tar --owner=0 --group=0 --numeric-owner --exclude='__pycache__' --exclude='*.pyc' -czf ~/wleaf.tar.gz -C /parent/dir wleaf
```

---
---

<a id="ru"></a>
## 🇷🇺 Русский

### 1. Требования
Офлайн-справочник консольных команд (**15 разделов, 726 карточек**). Использует только стандартную библиотеку Python 3, не требует сторонних пакетов и прав root.

* **Нужно:** Python 3.8+, Bash 4+ или Zsh 5+, терминал с поддержкой UTF-8.
* **Ограничения:** Не работает в минимальных образах без Python (например, базовый Alpine) и в стандартной консоли Windows (нужен WSL2 или Git Bash) — впрочем, не имею представления, зачем вам понадобилась шпаргалка на Bash внутри Windows.

---

### 2. Установка и удаление

**Из текущей папки:**
```bash
tar -xzf wleaf.tar.gz && bash wleaf/install.sh && exec \$SHELL
```

**Из `~/Downloads/`:**
```bash
tar -xzf ~/Downloads/wleaf.tar.gz -C ~/Downloads/ && bash ~/Downloads/wleaf/install.sh && exec \$SHELL
```

**По SSH:**
```bash
scp user@:~/wleaf.tar.gz ~/Downloads/ && tar -xzf ~/Downloads/wleaf.tar.gz -C ~/Downloads/ && bash ~/Downloads/wleaf/install.sh && exec \$SHELL
```

**Удаление всех файлов:**
```bash
rm -rf ~/.cli_help.py ~/.cli_help_cache.pkl ~/.help_modules ~/.help_modules_bak ~/.cli_help_ctx ~/.cli_help_page ~/.cli_help_pagesize ~/.cli_help_page_stack.json ~/.cli_help_favs.json ~/.cli_help_search.json ~/.cli_help_from_fav ~/.cli_help_sessions.json ~/.cli_help_keys.json ~/.cli_help_history.log ~/.cli_help_diag.log ~/.local/bin/рудз
```
*(Также удалите блок `# >>> cli-help-catalog >>> ... # <<< cli-help-catalog <<<` из `~/.bashrc` или `~/.zshrc`.)*

---

### 3. Управление (без Enter)

* **Запуск:** `help` или `рудз` (меню), `help <слово>` (поиск), `help <путь>` (например, `help 9.1.2`).

| Клавиша (EN / RU) | Действие |
| :--- | :--- |
| `1..9` / `1..6` | Открыть пункт (сверху постоянный номер, снизу кнопка на странице) |
| `e` / `у` | Следующая страница |
| `q` / `й` | Предыдущая страница |
| `v` / `м` | Переключить вывод между 9 и 6 пунктами на странице |
| `0` | Назад с возвратом на исходную страницу (из корня -> Избранное) |
| `Backspace` | Сразу в начало |
| `f` / `а` | Добавить или убрать карточку из Избранного |
| `x` / `ч` | *(В Избранном)* Правка закладок: выбор `1..9` -> `w`/`ц` выше, `s`/`ы` ниже, `x`/`ч` удалить, `0` или `x`/`ч` выход |
| `/` | Поиск по словам |
| `Space` | Ввести точный путь или номер |
| `Tab` | **Меню:** 1) Журнал и логи (18 последних запусков, детали по `1..9`, свиток по `g`/`п`), 2) Перенастройка клавиш (сброс по `k`/`л`) |
| `Esc` / `Ctrl+C` | Выход с очисткой экрана терминала |

---

### 4. Редактирование и сборка

#### Файлы проекта
* `~/.cli_help.py` — Основной скрипт, кэш, отрисовка окна и проверка утилит
* `~/.cli_help_cache.pkl` — Кэш дерева (обновляется автоматически при изменении модулей)
* `~/.local/bin/рудз` — Скрипт запуска для русской раскладки
* `~/.help_modules/*.py` — Модули с командами в словаре `MODULE_DATA` (файлы `_*` игнорируются)
* `~/.cli_help_sessions.json` — Журнал и логи за последние 18 запусков
* `~/.cli_help_keys.json` — Пользовательские настройки клавиш

#### Схема данных
`Раздел ("1".."15") -> Подраздел -> Уровень ("base"|"pro"|"special") -> Группа -> Карточка`

Поля карточки:
```json
{
  "cmd": "...",
  "short": "...",
  "description": "...",
  "flags": [{"flag": "...", "desc": "..."}],
  "examples": [{"cmd": "...", "desc": "..."}],
  "warnings": []
}
```

#### Проверка и сборка архива
```bash
rm -f ~/.cli_help_cache.pkl && python3 -m py_compile ~/.cli_help.py ~/.help_modules/*.py
tar --owner=0 --group=0 --numeric-owner --exclude='__pycache__' --exclude='*.pyc' -czf ~/wleaf.tar.gz -C /путь/к/папке wleaf
```
