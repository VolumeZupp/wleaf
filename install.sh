#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cp "$DIR/help.py" "$HOME/.cli_help.py"
chmod +x "$HOME/.cli_help.py"

if [ -d "$HOME/.help_modules" ]; then
    rm -rf "$HOME/.help_modules_bak"
    cp -r "$HOME/.help_modules" "$HOME/.help_modules_bak"
fi
mkdir -p "$HOME/.help_modules"
rm -rf "$HOME/.help_modules/__pycache__" "$HOME/.cli_help_cache.pkl"
cp "$DIR/help_modules/"*.py "$HOME/.help_modules/"

python3 -c '
import os
b = os.path.expanduser("~/.local/bin")
os.makedirs(b, exist_ok=True)
p = os.path.join(b, "\u0440\u0443\u0434\u0437")
with open(p, "w", encoding="utf-8") as f:
    f.write("#!/usr/bin/env bash\nexec python3 \"$HOME/.cli_help.py\" \"$@\"\n")
os.chmod(p, 0o755)
'

python3 -m py_compile "$HOME/.cli_help.py" "$HOME/.help_modules/"*.py

BASH_BLK='# >>> cli-help-catalog >>>
unalias help 2>/dev/null || true
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH" ;; esac
help() {
    python3 "$HOME/.cli_help.py" "$@"
    local rc=$?
    [ $rc -eq 2 ] && builtin help "$@"
}
# <<< cli-help-catalog <<<'

ZSH_BLK='# >>> cli-help-catalog >>>
unalias help 2>/dev/null || true
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH" ;; esac
help() {
    python3 "$HOME/.cli_help.py" "$@"
}
# <<< cli-help-catalog <<<'

patch_rc() {
    [ -f "$1" ] || touch "$1"
    python3 -c 'import sys, re; p, b = sys.argv[1], sys.argv[2]; t = re.sub(r"\n?# >>> cli-help-catalog >>>.*?# <<< cli-help-catalog <<<\n?", "\n", open(p, encoding="utf-8").read(), flags=re.S); open(p, "w", encoding="utf-8").write(t.rstrip() + "\n\n" + b + "\n")' "$1" "$2"
}

if [ -n "${ZSH_VERSION:-}" ] || [[ "${SHELL:-}" == *zsh ]]; then
    patch_rc "$HOME/.zshrc" "$ZSH_BLK"
    echo "✓ Whispering Leaf (wleaf) установлен для Zsh! Выполните: exec zsh"
else
    patch_rc "$HOME/.bashrc" "$BASH_BLK"
    echo "✓ Whispering Leaf (wleaf) установлен для Bash! Выполните: exec bash"
fi
