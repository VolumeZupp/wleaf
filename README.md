# wleaf (Whispering Leaf)

Offline CLI command reference (**15 sections, 726 entries**) written in pure Python 3. Zero external dependencies, instant navigation without `Enter`, and automatic Russian keyboard layout support.

[English](#english) | [Русский](#russian)

---
<img width="846" height="915" alt="изображение" src="https://github.com/user-attachments/assets/820b7c56-eba4-4683-860e-1e4c56dc716e" />
---

## English

### Requirements
* Python 3.8+ (standard library only)
* Bash 4+ or Zsh 5+ with UTF-8 terminal
* *Not supported:* minimal containers without Python (e.g., base Alpine) and native Windows CMD/PowerShell (use WSL2 or Git Bash).

### Installation
Quick installation via terminal using the command below:

curl -fsSL https://raw.githubusercontent.com/VolumeZupp/wleaf/main/install.sh | bash && exec $SHELL

Download the latest archive from [Releases](../../releases) or unpack locally:
~~~bash
tar -xzf wleaf.tar.gz && bash wleaf/install.sh && exec $SHELL
~~~

### Usage
* `help` — open interactive menu
* `help <query>` — search by keyword
* `help <path>` — open item directly (e.g., `help 9.1.2`)

All hotkeys and the `help` command work automatically on both EN and RU keyboard layouts.

| Key | Action |
| :--- | :--- |
| `1..9` / `1..6` | Open item |
| `e` / `q` | Next / previous page |
| `v` | Toggle 9 or 6 items per page |
| `0` | Go back (from root -> Favorites) |
| `Backspace` | Jump to root |
| `f` | Add/remove card in Favorites |
| `x` | Edit bookmarks (inside Favorites) |
| `/` | Search by keyword |
| `Space` | Enter exact path or ID |
| `Tab` | Menu (session logs & key remapping) |
| `Esc` / `Ctrl+C` | Exit |

### Customization
See [CUSTOMIZATION.md](CUSTOMIZATION.md) to add custom modules or repack the archive.

### Uninstall
~~~bash
rm -rf ~/.cli_help* ~/.help_modules* ~/.local/bin/рудз
~~~
Remove the `# >>> cli-help-catalog >>> ... # <<< cli-help-catalog <<<` block from `~/.bashrc` or `~/.zshrc`.

### License
MIT License — VolumeZupp. *Note: A significant part of the content and code was generated with an AI assistant.*

---

## Russian

### Требования
* Python 3.8+ (только стандартная библиотека)
* Bash 4+ или Zsh 5+ в терминале с поддержкой UTF-8
* *Ограничения:* не работает в минимальных контейнерах без Python (базовый Alpine) и в стандартных CMD/PowerShell Windows (используйте WSL2 или Git Bash).

### Установка
Быстрая установка через терминал осуществляется при помощи команды находящейся ниже:

curl -fsSL https://raw.githubusercontent.com/VolumeZupp/wleaf/main/install.sh | bash && exec $SHELL

Скачайте архив из раздела [Releases](../../releases) или распакуйте локально:
~~~bash
tar -xzf wleaf.tar.gz && bash wleaf/install.sh && exec $SHELL
~~~

### Использование
* `help` — открыть меню справочника
* `help <слово>` — поиск по ключевому слову
* `help <путь>` — прямой переход к карточке (например, `help 9.1.2`)

Все горячие клавиши и команда запуска автоматически срабатывают как на английской, так и на русской раскладке.

| Клавиша | Действие |
| :--- | :--- |
| `1..9` / `1..6` | Открыть пункт |
| `e` / `q` | Следующая / предыдущая страница |
| `v` | Переключить 9 или 6 пунктов на странице |
| `0` | Назад (из корня -> Избранное) |
| `Backspace` | В корень справочника |
| `f` | Добавить/удалить карточку в Избранном |
| `x` | Редактировать закладки (внутри Избранного) |
| `/` | Поиск по словам |
| `Space` | Ввести точный путь или ID |
| `Tab` | Меню (журнал сессий и переназначение клавиш) |
| `Esc` / `Ctrl+C` | Выход |

### Настройка и сборка
См. [CUSTOMIZATION.md](CUSTOMIZATION.md), чтобы добавить свои модули команд или пересобрать архив.

### Удаление
~~~bash
rm -rf ~/.cli_help* ~/.help_modules* ~/.local/bin/рудз
~~~
Удалите блок `# >>> cli-help-catalog >>> ... # <<< cli-help-catalog <<<` из `~/.bashrc` или `~/.zshrc`.

### Лицензия
MIT License — VolumeZupp. *Примечание: значительная часть контента и кода создана с помощью ИИ.*
