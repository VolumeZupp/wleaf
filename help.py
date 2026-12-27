import os, sys, re, glob, shutil, textwrap, subprocess
import importlib.util
import json

STATE_FILE = os.path.expanduser("~/.cli_help_ctx")
FAVS_FILE = os.path.expanduser("~/.cli_help_favs.json")
PAGE_FILE = os.path.expanduser("~/.cli_help_page")
PAGE_SIZE_FILE = os.path.expanduser("~/.cli_help_pagesize")

def get_page_size():
    if os.path.exists(PAGE_SIZE_FILE):
        try:
            v = int(open(PAGE_SIZE_FILE, encoding="utf-8").read().strip())
            if v in (6, 9):
                return v
        except Exception:
            pass
    return 9

def toggle_page_size():
    new_v = 6 if get_page_size() == 9 else 9
    with open(PAGE_SIZE_FILE, "w", encoding="utf-8") as f:
        f.write(str(new_v))
    set_page(1)
    return new_v

MODULES_DIR = os.path.expanduser("~/.help_modules")
LEGACY_DB = os.path.expanduser("~/.help_db.py")

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
C_CMD = "\033[1;36m"
C_DIM = "\033[2m"
C_BOLD = "\033[1m"
C_WARN = "\033[1;33m"
C_RST = "\033[0m"

def vis_len(s):
    return len(ANSI_RE.sub("", s))

import os, json, time, datetime, inspect

TAB_KEY = chr(9)
SESSIONS_FILE = os.path.expanduser("~/.cli_help_sessions.json")
KEYS_CONFIG_FILE = os.path.expanduser("~/.cli_help_keys.json")
MAX_SESSIONS = 18
CURRENT_SESSION_ID = None

def _load_sessions():
    if os.path.exists(SESSIONS_FILE):
        try:
            data = json.load(open(SESSIONS_FILE, "r", encoding="utf-8"))
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return []

def _save_sessions(sessions):
    try:
        with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(sessions[:MAX_SESSIONS], f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def start_new_session(entry_cmd="help"):
    global CURRENT_SESSION_ID
    sessions = _load_sessions()
    sid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    started = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    CURRENT_SESSION_ID = sid
    sessions.insert(0, {
        "id": sid,
        "started": started,
        "entry": entry_cmd,
        "actions": [],
        "code_logs": [],
    })
    _save_sessions(sessions[:MAX_SESSIONS])

def _append_session_entry(bucket, text):
    sessions = _load_sessions()
    if not sessions:
        start_new_session("help")
        sessions = _load_sessions()
    ts = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
    line = f"[{ts}] {text}"
    arr = sessions[0].setdefault(bucket, [])
    arr.append(line)
    if len(arr) > 400:
        del arr[:-400]
    _save_sessions(sessions)

def get_caller_details(depth=1):
    try:
        frm = inspect.stack()[depth]
        fname = os.path.basename(frm.filename)
        return f"{fname}:{frm.lineno} в {frm.function}()"
    except Exception:
        return "help.py:? в unknown()"

def log_user_action(screen, action_desc):
    _append_session_entry("actions", f"Экран {screen} -> {action_desc}")

def log_code_trace(chain, status="OK", caller=None):
    loc = caller or get_caller_details(2)
    _append_session_entry("code_logs", f"[{loc}] {chain} => {status}")

def log_action(msg, is_err=False):
    loc = get_caller_details(2)
    log_code_trace(msg, "СБОЙ" if is_err else "OK", caller=loc)

def clear_tui_screen():
    if sys.stdout.isatty():
        sys.stdout.write("\033[H\033[2J\033[3J")
        sys.stdout.flush()


def get_term_width():
    return max(44, shutil.get_terminal_size((84, 24)).columns)

def wrap_safe(text, width):
    lines = []
    for raw in str(text).splitlines() or [""]:
        lines.extend(textwrap.wrap(raw, width=width, break_long_words=True, break_on_hyphens=False) or [""])
    return lines
def _convert_legacy(tree):
    out = {}
    for cat in tree:
        c_id, c_title, progs = cat[0], cat[1], cat[2]
        out[c_id] = {"title": c_title, "short": "", "children": {}}
        for p in progs:
            p_id, p_title, p_sub = p[0], p[1], p[2]
            specs = {}
            if len(p) == 5:
                leaves = {"1": {"cmd": ", ".join(p[1]), "short": p[2], "syntax": p[3], "description": p[4]}}
                specs["1"] = {"title": "Команды раздела", "short": "", "children": leaves}
            elif p_sub and len(p_sub[0]) == 5:
                leaves = {lf[0]: {"cmd": ", ".join(lf[1]), "short": lf[2], "syntax": lf[3], "description": lf[4]} for lf in p_sub}
                specs["1"] = {"title": "Команды раздела", "short": "", "children": leaves}
            else:
                for sp in p_sub:
                    leaves = {lf[0]: {"cmd": ", ".join(lf[1]), "short": lf[2], "syntax": lf[3], "description": lf[4]} for lf in sp[2]}
                    specs[sp[0]] = {"title": sp[1], "short": "", "children": leaves}
            out[c_id]["children"][p_id] = {
                "title": ", ".join(p_title) if isinstance(p_title, list) else p_title, "short": "(из legacy-базы)",
                "children": {"1": {"title": "БАЗА", "short": "Базовые команды", "tier": "base", "children": specs}}
            }
    return out

def _load_catalog_raw():
    catalog = {}
    if os.path.exists(LEGACY_DB):
        spec = importlib.util.spec_from_file_location("help_db", LEGACY_DB)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        catalog.update(_convert_legacy(getattr(mod, "TREE", [])))
    for path in sorted(glob.glob(os.path.join(MODULES_DIR, "*.py"))):
        if os.path.basename(path).startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location("hmod", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        catalog.update(getattr(mod, "MODULE_DATA", {}))
    return catalog
def sort_keys(d):
    return sorted(d.keys(), key=lambda x: (int(x) if x.isdigit() else 9999, x))

def is_leaf(node):
    return isinstance(node, dict) and "cmd" in node

def count_leaves(node):
    if is_leaf(node):
        return 1
    ch = node.get("children", {})
    return sum(count_leaves(v) for v in ch.values())

def resolve_path(catalog, parts):
    curr = catalog
    trail = []
    node = None
    for idx, part in enumerate(parts):
        if not isinstance(curr, dict) or part not in curr:
            return None, []
        node = curr[part]
        label = node.get("cmd") if is_leaf(node) else node.get("title", part)
        trail.append((part, label))
        if is_leaf(node):
            if idx != len(parts) - 1:
                return None, []
            return node, trail
        curr = node.get("children", {})
    return node, trail

def is_tier_node(node):
    return isinstance(node, dict) and "tier" in node

def path_exists(catalog, parts):
    if resolve_path(catalog, parts)[0] is not None:
        return True
    if len(parts) >= 2 and parts[-1].isdigit():
        tn, _ = resolve_path(catalog, parts[:-1])
        if is_tier_node(tn):
            return 0 <= int(parts[-1]) - 1 < len(flatten_tier_commands(tn))
    return False

def get_ctx(catalog):
    if os.path.exists(STATE_FILE):
        val = open(STATE_FILE, "r", encoding="utf-8").read().strip()
        if val in ("0", "search"):
            return [val]
        if val:
            parts = val.split(".")
            if path_exists(catalog, parts):
                return parts
    return []

def set_ctx(parts):
    if not parts:
        if os.path.exists(STATE_FILE):
            os.remove(STATE_FILE)
    else:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            f.write(".".join(parts))
def render_grid(headers, rows, col_widths, center_first=True):
    sep = "+" + "+".join("-" * w for w in col_widths) + "+"
    print(sep)
    hdrs = []
    for i, (h, w) in enumerate(zip(headers, col_widths)):
        pad = max(0, w - 2 - vis_len(h))
        if i == 0 and center_first:
            l = pad // 2
            hdrs.append(" " + " " * l + h + " " * (pad - l) + " ")
        else:
            hdrs.append(" " + h + " " * pad + " ")
    print("|" + "|".join(hdrs) + "|")
    print(sep)
    for row in rows:
        wrapped = []
        for cell, w in zip(row, col_widths):
            inner = max(1, w - 2)
            cl = []
            for raw in cell:
                if ANSI_RE.search(raw) and vis_len(raw) <= inner:
                    cl.append(raw)
                else:
                    cl.extend(wrap_safe(ANSI_RE.sub("", raw), inner))
            wrapped.append(cl or [""])
        for li in range(max(len(c) for c in wrapped)):
            parts = []
            for ci, (cl, w) in enumerate(zip(wrapped, col_widths)):
                val = cl[li] if li < len(cl) else ""
                pad = max(0, w - 2 - vis_len(val))
                if ci == 0 and center_first:
                    l = pad // 2
                    parts.append(" " + " " * l + val + " " * (pad - l) + " ")
                else:
                    parts.append(" " + val + " " * pad + " ")
            print("|" + "|".join(parts) + "|")
        print(sep)

def print_footer(trail, extra=""):
    path_lbl = " > ".join(t[1] for t in trail) if trail else "Корень"
    ps = get_page_size() if "get_page_size" in globals() else 9
    print(f"\n{C_DIM}Путь: Каталог > {path_lbl}  [по {ps}]{C_RST}")
    keep = []
    for part in (extra or "").split("|"):
        p = part.strip()
        if any(k in p for k in ("Стр.", "[x/ч]", "Убрать из Избранного")):
            keep.append(p)
    if keep:
        print(f"{C_DIM}{'  |  '.join(keep)}{C_RST}")


def get_page():
    if os.path.exists(PAGE_FILE):
        try:
            return max(1, int(open(PAGE_FILE, "r", encoding="utf-8").read().strip()))
        except Exception:
            pass
    return 1

PAGE_STACK_FILE = os.path.expanduser("~/.cli_help_page_stack.json")

def push_page(p):
    st = []
    if os.path.exists(PAGE_STACK_FILE):
        try:
            st = json.load(open(PAGE_STACK_FILE, encoding="utf-8"))
        except Exception:
            st = []
    st.append(int(p))
    with open(PAGE_STACK_FILE, "w", encoding="utf-8") as f:
        json.dump(st, f)

def pop_page():
    if not os.path.exists(PAGE_STACK_FILE):
        return 1
    try:
        st = json.load(open(PAGE_STACK_FILE, encoding="utf-8"))
        val = int(st.pop()) if st else 1
        with open(PAGE_STACK_FILE, "w", encoding="utf-8") as f:
            json.dump(st, f)
        return max(1, val)
    except Exception:
        return 1

def clear_page_stack():
    if os.path.exists(PAGE_STACK_FILE):
        os.remove(PAGE_STACK_FILE)

def set_page(page):
    with open(PAGE_FILE, "w", encoding="utf-8") as f:
        f.write(str(max(1, int(page))))

def paginate_rows(rows, page=None):
    total = len(rows)
    if total <= get_page_size():
        set_page(1)
        return rows, 1, 1
    total_pages = (total + get_page_size() - 1) // get_page_size()
    cur = get_page() if page is None else page
    cur = max(1, min(cur, total_pages))
    set_page(cur)
    start = (cur - 1) * get_page_size()
    return rows[start:start + get_page_size()], cur, total_pages

def page_hint(cur_p, tot_p):
    if tot_p <= 1:
        return ""
    return f"  {C_DIM}[Стр. {cur_p}/{tot_p}]{C_RST}"


def load_favs():
    if not os.path.exists(FAVS_FILE):
        return []
    try:
        with open(FAVS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []

def save_favs(favs):
    with open(FAVS_FILE, "w", encoding="utf-8") as f:
        json.dump(favs, f, ensure_ascii=False, indent=2)

def describe_path(catalog, parts):
    if len(parts) >= 2 and parts[-1].isdigit():
        tn, trail = resolve_path(catalog, parts[:-1])
        if is_tier_node(tn):
            flat = flatten_tier_commands(tn)
            idx = int(parts[-1]) - 1
            if 0 <= idx < len(flat):
                _, _, lf = flat[idx]
                path_str = " > ".join([t[1] for t in trail])
                return f"{lf.get('cmd', '')} — {lf.get('short', '')}", path_str
    node, trail = resolve_path(catalog, parts)
    if node:
        path_str = " > ".join([t[1] for t in trail])
        title = node.get("title", ".".join(parts))
        short = node.get("short", "")
        desc = f"{title} — {short}" if short else title
        return desc, path_str
    return ".".join(parts), ""

def print_favs(catalog):
    clear_tui_screen()
    set_ctx(["0"])
    favs = load_favs()
    tw = get_term_width()
    w1 = 7
    w2 = max(24, tw - w1 - 3)
    print(f"\n {C_WARN}★ ИЗБРАННОЕ (Сохранённые закладки){C_RST}")
    rows = []
    for idx, item in enumerate(favs, 1):
        p_str = item.get("path", "")
        parts = [x for x in p_str.split(".") if x]
        desc, trail_str = describe_path(catalog, parts)
        right = [desc]
        if trail_str:
            right.append(f"{C_DIM}{trail_str}{C_RST}")
        slot = str(((idx - 1) % get_page_size()) + 1)
        rows.append([[f"{C_DIM}({idx}){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_BOLD}{slot}{C_RST}"], right])
    vis_rows, cur_p, tot_p = paginate_rows(rows)
    if tot_p > 1:
        print(f"{C_DIM}Страница {cur_p} из {tot_p}{C_RST}")
    render_grid(["№", "Сохранённая страница и путь"], vis_rows, [w1, w2])
    max_pick = min(get_page_size(), len(vis_rows)) if vis_rows else 0
    pick_hint = f"[1-{max_pick}] Открыть  |  " if max_pick else ""
    print_footer([("0", "Избранное")], f"{pick_hint}[x/ч] Управление закладками  |  [Bksp/-] В корень{page_hint(cur_p, tot_p)}")


def print_root(catalog):
    log_code_trace(f'print_root() [страница {get_page()}, разделов: {len(catalog)}]', 'ОТРИСОВКА КОРНЯ')
    clear_tui_screen()
    set_from_fav(False)
    set_ctx([])
    tw = get_term_width()
    w1, w3 = 7, 8
    w2 = max(24, min(68, tw - w1 - w3 - 4))
    keys = sort_keys(catalog)
    favs = load_favs()
    print("\n КОРНЕВОЙ КАТАЛОГ CLI-СИСТЕМЫ (Уровень 1)")
    rows = []
    if favs:
        rows.append([["0"], [f"{C_WARN}★ Избранное{C_RST}", f"{C_DIM}Сохранённые страницы и быстрые ссылки ({len(favs)} шт.){C_RST}"], [str(len(favs))]])
    for idx, k in enumerate(keys):
        nd = catalog[k]
        br = "└──" if idx == len(keys) - 1 else "├──"
        title = f"{br} {nd.get('title', k)}"
        desc = [title, f"{C_DIM}{nd['short']}{C_RST}"] if nd.get("short") else [title]
        slot = str((idx % get_page_size()) + 1)
        rows.append([[f"{C_DIM}({k}){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_BOLD}{slot}{C_RST}"], desc, [str(count_leaves(nd))]])
    vis_rows, cur_p, tot_p = paginate_rows(rows)
    if tot_p > 1:
        print(f"{C_DIM}Страница {cur_p} из {tot_p}{C_RST}")
    render_grid(["Код", "Категория и назначение", "Команд"], vis_rows, [w1, w2, w3])
    print_footer([], f"[1-9] Открыть (Space — путь 9.1.1)  |  [/] Поиск{page_hint(cur_p, tot_p)}")

def print_folder(node, trail):
    log_code_trace(f"print_folder('{node.get('title', '')}') [стр. {get_page()}]", 'ОТРИСОВКА РАЗДЕЛА')
    clear_tui_screen()
    tw = get_term_width()
    ch = node.get("children", {})
    keys = sort_keys(ch)
    lvl = len(trail) + 1
    w1, w3 = 7, 8
    w2 = max(24, min(68, tw - w1 - w3 - 4))
    print(f"\n {node.get('title', '').upper()} (Уровень {lvl})")
    if not keys:
        print("  (Раздел пока пуст — ожидает наполнения)")
        print_footer(trail, "[0] Назад  |  [Bksp/-] В корень  |  [f/а] В избранное")
        return
    rows = []
    for idx, k in enumerate(keys):
        sub = ch[k]
        br = "└──" if idx == len(keys) - 1 else "├──"
        t = sub.get("title", k)
        if lvl == 3:
            t = f"{C_BOLD}{t}{C_RST}"
        desc = [f"{br} {t}"]
        if sub.get("short"):
            desc.append(f"    {C_DIM}{sub['short']}{C_RST}")
        if lvl == 3:
            col1 = [k]
        else:
            slot = str((idx % get_page_size()) + 1)
            col1 = [f"{C_DIM}({k}){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_BOLD}{slot}{C_RST}"]
        rows.append([col1, desc, [str(count_leaves(sub))]])
    col_name = {2: "Программа / подсистема", 3: "Уровень владения", 4: "Специализация"}.get(lvl, "Раздел")
    vis_rows, cur_p, tot_p = paginate_rows(rows)
    if tot_p > 1:
        print(f"{C_DIM}Страница {cur_p} из {tot_p}{C_RST}")
    render_grid(["№", col_name, "Команд"], vis_rows, [w1, w2, w3])
    print_footer(trail, f"[1-{min(get_page_size(), len(vis_rows))}] Открыть  |  [0] Назад  |  [Bksp/-] В корень  |  [f/а] В избранное{page_hint(cur_p, tot_p)}")
def print_spec_list(node, trail):
    clear_tui_screen()
    tw = get_term_width()
    ch = node.get("children", {})
    keys = sort_keys(ch)
    w1 = 7
    avail = max(34, tw - w1 - 4)
    w2 = max(18, min(34, int(avail * 0.44)))
    w3 = max(16, min(58, avail - w2))
    print(f"\n {node.get('title', '').upper()} — СПИСОК КОМАНД (Экран 5А)")
    rows = []
    for idx, k in enumerate(keys, 1):
        lf = ch[k]
        cmd_hl = f"{C_CMD}{lf.get('cmd', '')}{C_RST}"
        slot = str(((idx - 1) % get_page_size()) + 1)
        rows.append([[f"{C_DIM}({k}){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_BOLD}{slot}{C_RST}"], [cmd_hl], [lf.get("short", "")]])
    vis_rows, cur_p, tot_p = paginate_rows(rows)
    if tot_p > 1:
        print(f"{C_DIM}Страница {cur_p} из {tot_p}{C_RST}")
    render_grid(["№", "Команда / Конструкция", "Краткая суть"], vis_rows, [w1, w2, w3])
    print_footer(trail, f"[1-{min(get_page_size(), len(vis_rows))}] Открыть  |  [0] Назад  |  [Bksp/-] В корень  |  [f/а] В избранное{page_hint(cur_p, tot_p)}")

HL_KW = re.compile(r"\b(SELECT|FROM|WHERE|INSERT|INTO|VALUES|UPDATE|SET|DELETE|CREATE|ALTER|DROP|TABLE|INDEX|VIEW|SCHEMA|ON|JOIN|LEFT|INNER|GROUP|BY|ORDER|HAVING|LIMIT|OFFSET|BEGIN|COMMIT|ROLLBACK|WITH|RECURSIVE|AS|AND|OR|NOT|NULL|IS|IN|BETWEEN|ILIKE|LIKE|USING|GIN|GIST|UNIQUE|PRIMARY|KEY|REFERENCES|DEFAULT|CONCURRENTLY|EXPLAIN|ANALYZE|BUFFERS|PARTITION|RETURNING|CONFLICT|DO|NOTHING|OVER|CASE|WHEN|THEN|ELSE|END|sudo|psql|pg_dump|pg_restore|grep|awk|sed|find|git|docker|systemctl|ssh|curl)\b", re.I)
HL_FLAG = re.compile(r"(?<!\w)(--?[a-zA-Z0-9_-]+|\\[a-zA-Z0-9_?+!-]+)")

def highlight_code(text):
    s = HL_FLAG.sub(lambda m: f"\033[1;36m{m.group(0)}{C_RST}", text)
    s = HL_KW.sub(lambda m: f"\033[1;35m{m.group(0)}{C_RST}", s)
    return s

def wrap_ansi(text, width):
    out = []
    for raw in str(text).splitlines() or [""]:
        words = raw.split(" ")
        cur, cur_len = [], 0
        for w in words:
            wl = vis_len(w)
            if cur and cur_len + 1 + wl > width:
                out.append(" ".join(cur))
                cur, cur_len = [w], wl
            else:
                cur.append(w)
                cur_len = wl if not cur[:-1] else cur_len + 1 + wl
        out.append(" ".join(cur))
    return out or [""]

def flatten_tier_commands(tier_node):
    flat = []
    for sp_k in sort_keys(tier_node.get("children", {})):
        sp = tier_node["children"][sp_k]
        if is_leaf(sp):
            flat.append((sp_k, sp.get("title", ""), sp))
        else:
            for lf_k in sort_keys(sp.get("children", {})):
                lf = sp["children"][lf_k]
                if is_leaf(lf):
                    flat.append((f"{sp_k}.{lf_k}", sp.get("title", ""), lf))
    return flat

def print_tier_commands(tier_node, trail):
    clear_tui_screen()
    tw = get_term_width()
    flat = flatten_tier_commands(tier_node)
    w1 = 7
    avail = max(34, tw - w1 - 4)
    w2 = max(18, min(32, int(avail * 0.42)))
    w3 = max(18, avail - w2)
    print(f"\n {C_BOLD}{tier_node.get('title', '').upper()} — ВЫБЕРИТЕ КОМАНДУ{C_RST}")
    if not flat:
        print("  (Раздел пока пуст)")
        print_footer(trail, "[0] Назад  |  [Bksp/-] В корень  |  [f/а] В избранное")
        return
    rows = []
    for idx, (_, _, lf) in enumerate(flat, 1):
        slot = str(((idx - 1) % get_page_size()) + 1)
        rows.append([[f"{C_DIM}({idx}){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_BOLD}{slot}{C_RST}"], [f"{C_CMD}{lf.get('cmd', '')}{C_RST}"], [lf.get("short", "")]])
    vis_rows, cur_p, tot_p = paginate_rows(rows)
    if tot_p > 1:
        print(f"{C_DIM}Страница {cur_p} из {tot_p}{C_RST}")
    render_grid(["№", "Команда", "Для чего нужна"], vis_rows, [w1, w2, w3])
    print_footer(trail, f"[1-{min(get_page_size(), len(vis_rows))}] Открыть  |  [0] Назад  |  [Bksp/-] В корень  |  [f/а] В избранное{page_hint(cur_p, tot_p)}")

def render_kv_box(title, pairs, tw, is_code=False):
    w1 = max(14, min(32, int((tw - 3) * 0.44)))
    w2 = max(18, tw - w1 - 3)
    sep = f"+{'-'*w1}+{'-'*w2}+"
    print(f"\n {C_BOLD}{title}{C_RST}")
    print(sep)
    for k, v in pairs:
        k_src = highlight_code(k) if is_code else f"{C_BOLD}{k}{C_RST}"
        k_lines = wrap_ansi(k_src, w1 - 2)
        v_lines = wrap_ansi(v, w2 - 2)
        for i in range(max(len(k_lines), len(v_lines))):
            kl = k_lines[i] if i < len(k_lines) else ""
            vl = v_lines[i] if i < len(v_lines) else ""
            pk = max(0, w1 - 2 - vis_len(kl))
            pv = max(0, w2 - 2 - vis_len(vl))
            print(f"| {kl}{' '*pk} | {vl}{' '*pv} |")
        print(sep)

import shutil as _shutil

EXTERNAL_TOOLS = {
    "rg": ("ripgrep (rg)", "отдельная CLI-утилита в терминале, нужна установка (пакет ripgrep)"),
    "fd": ("fd", "отдельная CLI-утилита в терминале, нужна установка (пакет fd-find / fd)"),
    "fzf": ("fzf", "интерактивный TUI-фильтр в терминале, нужна установка (пакет fzf)"),
    "zoxide": ("zoxide", "отдельная утилита + инициализация в ~/.bashrc (пакет zoxide)"),
    "z": ("zoxide", "команда-алиас утилиты zoxide в Bash/Zsh (пакет zoxide + init в ~/.bashrc)"),
    "zi": ("zoxide + fzf", "интерактивный переход по папкам в терминале (нужны пакеты zoxide и fzf)"),
    "jq": ("jq", "отдельная CLI-утилита для JSON в терминале (пакет jq)"),
    "yq": ("yq", "отдельная CLI-утилита для YAML в терминале (пакет yq)"),
    "bat": ("bat", "отдельная CLI-утилита просмотра файлов в терминале (пакет bat / batcat)"),
    "eza": ("eza", "отдельная CLI-утилита списка файлов в терминале (пакет eza)"),
    "hx": ("Helix (hx)", "отдельный TUI-редактор в терминале (пакет helix)"),
    "nvim": ("Neovim (nvim)", "отдельный TUI-редактор в терминале (пакет neovim)"),
    "tmux": ("Tmux", "терминальный мультиплексор (пакет tmux)"),
    "just": ("Just", "таск-раннер в терминале, читает файл Justfile (пакет just)"),
    "docker": ("Docker", "CLI-клиент и фоновый демон контейнеров (пакет docker.io / docker-ce)"),
    "podman": ("Podman", "движок контейнеров без демона (пакет podman)"),
    "virsh": ("Libvirt / KVM", "управление виртуальными машинами (пакеты qemu-kvm, libvirt)"),
    "tailscale": ("Tailscale", "клиент mesh-VPN в терминале (пакет tailscale + служба tailscaled)"),
    "ufw": ("UFW", "утилита настройки фаервола в терминале (пакет ufw, нужны права sudo)"),
    "nft": ("nftables", "утилита фаервола ядра Linux (пакет nftables, нужны права sudo)"),
    "rclone": ("rclone", "CLI-утилита работы с облачными дисками (пакет rclone)"),
    "restic": ("restic", "CLI-утилита резервного копирования (пакет restic)"),
    "borg": ("BorgBackup", "CLI-утилита резервного копирования (пакет borgbackup)"),
    "psql": ("PostgreSQL CLI (psql)", "интерактивный клиент БД в терминале (пакет postgresql-client)"),
    "pg_dump": ("PostgreSQL CLI (pg_dump)", "утилита дампа БД в терминале (пакет postgresql-client)"),
    "sqlite3": ("SQLite3", "CLI-клиент БД SQLite в терминале (пакет sqlite3)"),
    "btop": ("btop", "интерактивный TUI-монитор ресурсов (пакет btop)"),
    "ncdu": ("ncdu", "интерактивный TUI-анализатор диска (пакет ncdu)"),
    "nmap": ("Nmap", "сетевой сканер в терминале (пакет nmap)"),
    "socat": ("socat", "сетевой ретранслятор в терминале (пакет socat)"),
    "strace": ("strace", "трассировщик системных вызовов (пакет strace)"),
    "ltrace": ("ltrace", "трассировщик библиотечных вызовов (пакет ltrace)"),
}

def detect_env_info(cmd, trail):
    c = (cmd or "").strip()
    trail_txt = " ".join(t[1] for t in (trail or [])).lower()
    if c.startswith(("Ctrl+", "Alt+", "Shift+", "Prefix", "Esc", "Space ")) or "хоткеи оболочки" in c.lower():
        if "fzf" in c.lower() or "fzf" in trail_txt:
            inst = "установлен" if _shutil.which("fzf") else "НЕ установлен"
            return f"Оболочка Bash / Zsh (нажимается в строке терминала; нужен пакет fzf [{inst}] и скрипт key-bindings в ~/.bashrc)"
        if "tmux" in trail_txt:
            return "Внутри запущенной сессии Tmux (нажимается в окне с активным tmux)"
        if "helix" in trail_txt or "neovim" in trail_txt:
            return "Внутри открытого TUI-редактора Helix / Neovim (не в строке Bash)"
        return "Интерактивная строка оболочки Bash / Zsh"
    if "tmux" in trail_txt and not c.startswith("tmux"):
        return "Внутри сессии Tmux (командная строка tmux или конфиг ~/.tmux.conf)"
    if ("helix" in trail_txt or "neovim" in trail_txt) and not c.startswith(("hx", "nvim")):
        return "Внутри открытого TUI-редактора Helix / Neovim"
    if "just" in trail_txt and not c.startswith("just"):
        return "Внутри файла Justfile (запускается командой just в терминале)"
    first_part = c.split("|")[0].strip()
    tokens = [t for t in first_part.split() if not t.startswith("-") and "=" not in t]
    if tokens and tokens[0] == "sudo":
        tokens = tokens[1:]
    bin_name = tokens[0].lstrip(":") if tokens else ""
    if bin_name in EXTERNAL_TOOLS:
        title, desc = EXTERNAL_TOOLS[bin_name]
        inst = "установлен на этом ПК" if _shutil.which(bin_name) else "НЕ установлен на этом ПК"
        return f"Терминал Linux — {title}: {desc} ({inst})"
    if bin_name:
        if _shutil.which(bin_name):
            return f"Терминал Linux / Bash — стандартная утилита '{bin_name}' (работает из коробки)"
        return f"Терминал Linux / Bash — команда '{bin_name}' (стандартная утилита Linux)"
    return "Терминал Linux / Bash (стандартная оболочка)"

def short_env_tag(cmd, trail):
    c = (cmd or "").strip()
    trail_txt = " ".join(t[1] for t in (trail or [])).lower()
    if c.startswith(("Ctrl+", "Alt+", "Shift+", "Prefix", "Esc", "Space ")) or "хоткеи оболочки" in c.lower():
        if "fzf" in c.lower() or "fzf" in trail_txt:
            return " [Bash + fzf]"
        if "tmux" in trail_txt:
            return " [внутри Tmux]"
        return " [режим редактора]"
    first_part = c.split("|")[0].strip()
    tokens = [t for t in first_part.split() if not t.startswith("-") and "=" not in t]
    if tokens and tokens[0] == "sudo":
        tokens = tokens[1:]
    bin_name = tokens[0].lstrip(":") if tokens else ""
    if bin_name in EXTERNAL_TOOLS and bin_name not in ("git", "curl", "wget", "openssl", "gpg", "rsync"):
        return f" [нужен {bin_name}]"
    return ""

def print_command_card(leaf, trail):
    log_code_trace(f"print_command_card('{leaf.get('cmd', '')}')", 'ОТРИСОВКА КАРТОЧКИ')
    clear_tui_screen()
    tw = get_term_width()
    cmd = leaf.get("cmd", "")
    print(f"\n {C_BOLD}КОМАНДА:{C_RST} {highlight_code(cmd)}")
    about = [["Где выполняется", detect_env_info(cmd, trail)], ["Зачем нужна", leaf.get("short", "")]]
    if leaf.get("description"):
        about.append(["Как работает", leaf["description"]])
    render_kv_box("ЧТО ЭТО И ЗАЧЕМ НУЖНО", about, tw, is_code=False)
    if leaf.get("examples"):
        ex = [[x["cmd"], x.get("desc", "")] for x in leaf["examples"]]
        render_kv_box("КАК ИСПОЛЬЗОВАТЬ (слева команда — справа результат)", ex, tw, is_code=True)
    if leaf.get("flags"):
        fl = [[x["flag"], x["desc"]] for x in leaf["flags"]]
        render_kv_box("ПОЛЕЗНЫЕ ДОБАВКИ И КЛЮЧИ", fl, tw, is_code=True)
    if leaf.get("warnings"):
        wn = [["! Осторожно", w] for w in leaf["warnings"]]
        render_kv_box("ЧЕГО БОЯТЬСЯ (ЧАСТЫЕ ОШИБКИ)", wn, tw, is_code=False)
    print_footer(trail, "[0] Назад  |  [Bksp/-] В корень  |  [f/а] В избранное")


def render_node(catalog, parts):
    if len(parts) >= 2 and parts[-1].isdigit():
        tier_node, tier_trail = resolve_path(catalog, parts[:-1])
        if is_tier_node(tier_node):
            flat = flatten_tier_commands(tier_node)
            idx = int(parts[-1]) - 1
            if 0 <= idx < len(flat):
                _, _, leaf = flat[idx]
                set_ctx(parts)
                set_page((idx // get_page_size()) + 1)
                log_code_trace(f"render_node({parts}) -> {leaf.get('cmd', '')}", "ОТРИСОВКА КАРТОЧКИ")
                print_command_card(leaf, tier_trail + [(parts[-1], leaf.get("cmd", ""))])
                return
    node, trail = resolve_path(catalog, parts)
    if not node:
        print(f"Путь [{'.'.join(parts)}] не найден. Введите 0 (назад) или 00 (в корень).")
        return
    set_ctx(parts)
    log_code_trace(f"render_node({parts}) -> {node.get('title', node.get('cmd', ''))}", "ОТРИСОВКА ЭКРАНА")
    if is_leaf(node):
        print_command_card(node, trail)
    elif is_tier_node(node):
        print_tier_commands(node, trail)
    else:
        print_folder(node, trail)

SEARCH_FILE = os.path.expanduser("~/.cli_help_search.json")

def collect_all_leaves(catalog):
    results = []
    def walk(node, parts):
        if is_leaf(node):
            results.append((parts, node))
            return
        if is_tier_node(node):
            for idx, (_, _, lf) in enumerate(flatten_tier_commands(node), 1):
                results.append((parts + [str(idx)], lf))
            return
        for k in sort_keys(node.get("children", {})):
            walk(node["children"][k], parts + [str(k)])
    for k in sort_keys(catalog):
        walk(catalog[k], [str(k)])
    return results

def leaf_matches(leaf, tokens):
    hay = [
        leaf.get("cmd", ""),
        leaf.get("short", ""),
        leaf.get("description", ""),
    ]
    for fl in leaf.get("flags", []):
        hay.extend([fl.get("flag", ""), fl.get("desc", "")])
    for ex in leaf.get("examples", []):
        hay.extend([ex.get("cmd", ""), ex.get("desc", "")])
    hay.extend(leaf.get("warnings", []))
    blob = " ".join(hay).lower()
    return all(t in blob for t in tokens)

def print_search_results(catalog, query=None, hits=None):
    clear_tui_screen()
    if query is None or hits is None:
        if not os.path.exists(SEARCH_FILE):
            print_root(catalog)
            return
        saved = json.load(open(SEARCH_FILE, "r", encoding="utf-8"))
        query = saved.get("query", "")
        hits = saved.get("hits", [])
    else:
        json.dump({"query": query, "hits": hits}, open(SEARCH_FILE, "w", encoding="utf-8"), ensure_ascii=False)
    set_ctx(["search"])
    tw = get_term_width()
    w1 = 7
    avail = max(34, tw - w1 - 4)
    w2 = max(18, min(32, int(avail * 0.42)))
    w3 = max(18, avail - w2)
    print(f"\n {C_BOLD}ПОИСК ПО КАТАЛОГУ: «{query}» (найдено: {len(hits)}){C_RST}")
    rows = []
    for idx, p_str in enumerate(hits, 1):
        parts = p_str.split(".")
        desc, trail_str = describe_path(catalog, parts)
        cmd_part = desc.split(" — ", 1)[0]
        short_part = desc.split(" — ", 1)[1] if " — " in desc else desc
        right = [short_part]
        if trail_str:
            right.append(f"{C_DIM}[{p_str}] {trail_str}{C_RST}")
        slot = str(((idx - 1) % get_page_size()) + 1)
        rows.append([[f"{C_DIM}({idx}){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_BOLD}{slot}{C_RST}"], [f"{C_CMD}{cmd_part}{C_RST}"], right])
    vis_rows, cur_p, tot_p = paginate_rows(rows)
    if tot_p > 1:
        print(f"{C_DIM}Страница {cur_p} из {tot_p}{C_RST}")
    render_grid(["№", "Команда", "Описание и раздел"], vis_rows, [w1, w2, w3])
    print_footer([("search", f"Поиск: {query}")], f"[1-{min(len(hits), get_page_size())}] Открыть  |  [Bksp/-] В корень{page_hint(cur_p, tot_p)}")

def search_db(catalog, query):
    log_code_trace(f"search_db(query='{query}')", "ПОИСК ПО БАЗЕ")
    tokens = [t.lower() for t in query.strip().split() if t.strip()]
    if not tokens:
        return False
    all_leaves = collect_all_leaves(catalog)
    hits = [".".join(parts) for parts, lf in all_leaves if leaf_matches(lf, tokens)]
    if not hits:
        print(f"\n{C_WARN}По запросу «{query}» ничего не найдено.{C_RST}")
        return True
    set_page(1)
    print_search_results(catalog, query, hits)
    return True

import pickle, tty, termios

CACHE_FILE = os.path.expanduser("~/.cli_help_cache.pkl")

def get_modules_mtime():
    if not os.path.isdir(MODULES_DIR):
        return 0.0
    mtimes = [os.path.getmtime(MODULES_DIR)]
    for p in glob.glob(os.path.join(MODULES_DIR, "*.py")):
        if not os.path.basename(p).startswith("_"):
            mtimes.append(os.path.getmtime(p))
    return max(mtimes) if mtimes else 0.0

def load_catalog_fast():
    cur_mt = get_modules_mtime()
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "rb") as f:
                cached_mt, cached_cat = pickle.load(f)
            if cached_mt == cur_mt and cached_cat:
                return cached_cat
        except Exception:
            pass
    cat = _load_catalog_raw()
    try:
        with open(CACHE_FILE, "wb") as f:
            pickle.dump((cur_mt, cat), f, protocol=pickle.HIGHEST_PROTOCOL)
    except Exception:
        pass
    return cat

def _record_raw_keypress(res, caller_loc):
    if not res:
        return
    try:
        k_name = (
            "Esc" if res in ("ESC", "\x1b") else
            "Tab" if res in (chr(9), "\t", "\x09") else
            "Space" if res == " " else
            "Bksp" if res in ("\x7f", "\x08") else
            "Enter" if res in ("\r", "\n") else
            "Ctrl+C" if res == "\x03" else
            res
        )
        scr = "Служебное меню"
        if "show_logs_view" not in caller_loc and "select_session_screen" not in caller_loc and "view_session_entries" not in caller_loc and "view_keymap_screen" not in caller_loc:
            if os.path.exists(CTX_FILE):
                c_txt = open(CTX_FILE, encoding="utf-8").read().strip()
                scr = "Корень" if not c_txt else ("Избранное" if c_txt == "0" else ("Поиск" if c_txt == "search" else c_txt))
            else:
                scr = "Корень"
            scr = f"{scr} | стр.{get_page()}"
        log_user_action(f"[{scr}]", f"нажата клавиша: '{k_name}'")
        log_code_trace(f"read_single_key() -> перехват '{k_name}' (raw={repr(res)})", "ПЕРЕХВАТ ВВОДА", caller=caller_loc)
    except Exception:
        pass

def read_single_key(timeout=None):
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    res = ""
    try:
        tty.setraw(fd)
        if timeout is not None:
            import select
            r, _, _ = select.select([fd], [], [], timeout)
            if not r:
                return None
        raw = os.read(fd, 8)
        if not raw or raw == b"\x1b":
            res = "ESC"
        elif raw.startswith(b"\x1b"):
            res = ""
        else:
            res = raw.decode("utf-8", errors="ignore")
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    if timeout is None and res:
        loc = get_caller_details(2) if "get_caller_details" in globals() else "read_single_key()"
        _record_raw_keypress(res, loc)
    return res

def read_prompt(label):
    sys.stdout.write(f"\n{label} (Esc / Ctrl+C / пустой Enter — отмена): ")
    sys.stdout.flush()
    buf = []
    while True:
        ch = read_single_key()
        if ch in ("ESC", "\x03", "\x04"):
            print("\nОтменено.")
            return ""
        if ch in ("\r", "\n"):
            print()
            return "".join(buf).strip()
        if ch in ("\x7f", "\x08"):
            if buf:
                buf.pop()
                sys.stdout.write("\b \b")
                sys.stdout.flush()
            continue
        if ch.isprintable():
            buf.append(ch)
            sys.stdout.write(ch)
            sys.stdout.flush()

import datetime, inspect

HISTORY_LOG_FILE = os.path.expanduser("~/.cli_help_history.log")
DIAG_LOG_FILE = os.path.expanduser("~/.cli_help_diag.log")
KEYS_CONFIG_FILE = os.path.expanduser("~/.cli_help_keys.json")

def _append_log(filepath, text):
    try:
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] {text}\n"
        lines = []
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                lines = f.readlines()[-499:]
        lines.append(line)
        with open(filepath, "w", encoding="utf-8") as f:
            f.writelines(lines)
    except Exception:
        pass

def get_caller_loc(depth=1):
    try:
        frm = inspect.stack()[depth]
        return f"{frm.function}() [стр.{frm.lineno}]"
    except Exception:
        return "unknown"

def log_user_action(screen, action_desc):
    _append_log(HISTORY_LOG_FILE, f"Экран {screen} -> {action_desc}")

def log_code_trace(chain, status="OK"):
    _append_log(DIAG_LOG_FILE, f"{chain} -> {status}")

def log_action(msg, is_err=False):
    log_code_trace(msg, "СБОЙ" if is_err else "OK")

EN_TO_RU = dict(zip(
    "qwertyuiop[]asdfghjkl;'zxcvbnm,.",
    "йцукенгшщзхъфывапролджэячсмитьбю"
))
RU_TO_EN = {v: k for k, v in EN_TO_RU.items()}

DEFAULT_KEYMAP = [
    ("next_page",   "Следующая страница",          ["e", "у"],            "e"),
    ("prev_page",   "Предыдущая страница",         ["q", "й"],            "q"),
    ("toggle_ps",   "Плотность 9 / 6 пунктов",     ["v", "м"],            "v"),
    ("step_back",   "Шаг назад",                   ["0"],                 "0"),
    ("go_root",     "В корень каталога",           ["\x7f", "\x08", "-"], "Bksp"),
    ("toggle_fav",  "В Избранное / убрать",        ["f", "а"],            "f"),
    ("search",      "Поиск по словам",             ["/"],                 "/"),
    ("direct_path", "Прямой ввод пути",            [" "],                 "Space"),
    ("toggle_tab",  "Меню (журнал и клавиши)",     ["\t"],                "Tab"),
]

def load_keymap():
    saved = {}
    if os.path.exists(KEYS_CONFIG_FILE):
        try:
            saved = json.load(open(KEYS_CONFIG_FILE, "r", encoding="utf-8"))
        except Exception:
            saved = {}
    km = {}
    for act_id, title, def_keys, def_lbl in DEFAULT_KEYMAP:
        if act_id in saved and isinstance(saved[act_id], dict):
            km[act_id] = {
                "title": title,
                "keys": saved[act_id].get("keys", def_keys),
                "label": saved[act_id].get("label", def_lbl),
            }
        else:
            km[act_id] = {"title": title, "keys": list(def_keys), "label": def_lbl}
    return km

def save_keymap(km):
    out = {k: {"keys": v["keys"], "label": v["label"]} for k, v in km.items()}
    with open(KEYS_CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

def key_matches(k, key_list):
    if not k:
        return False
    if k in key_list:
        return True
    if len(k) == 1 and k.lower() in [x.lower() for x in key_list if len(x) == 1]:
        return True
    return False

def make_key_binding(raw_k):
    if raw_k == "ESC":
        return ["ESC"], "Esc"
    if raw_k in ("\x7f", "\x08"):
        return ["\x7f", "\x08", "-"], "Bksp"
    if raw_k == " ":
        return [" "], "Space"
    if raw_k == TAB_KEY:
        return [TAB_KEY], "Tab"
    if raw_k in ("\r", "\n"):
        return ["\r", "\n"], "Enter"
    low = raw_k.lower()
    if low in EN_TO_RU:
        ru = EN_TO_RU[low]
        return [low, low.upper(), ru, ru.upper()], low
    if low in RU_TO_EN:
        en = RU_TO_EN[low]
        return [en, en.upper(), low, low.upper()], en
    return [raw_k, raw_k.upper()], raw_k

def build_hint_bar(km):
    ps = get_page_size() if "get_page_size" in globals() else 9
    return (
        f"{C_BOLD}[Без Enter]{C_RST} 1-{ps}: открыть | {km['prev_page']['label']}/{km['next_page']['label']}: стр | "
        f"{km['step_back']['label']}: назад | {km['go_root']['label']}: корень | {km['toggle_ps']['label']}: 9/6 | "
        f"{km['toggle_fav']['label']}: избр | {km['search']['label']}: поиск | {km['direct_path']['label']}: путь | "
        f"{km['toggle_tab']['label']}: меню | Esc: выход"
    )


def is_tab_press(k):
    if not k:
        return False
    if k in (chr(9), "\t", "\x09"):
        return True
    try:
        return key_matches(k, load_keymap()["toggle_tab"]["keys"])
    except Exception:
        return False

def select_session_screen(mode_title):
    page = 1
    while True:
        clear_tui_screen()
        sessions = _load_sessions()
        tw = get_term_width()
        ps = get_page_size() if "get_page_size" in globals() else 9
        tot_p = max(1, (len(sessions) + ps - 1) // ps)
        page = max(1, min(page, tot_p))
        chunk = sessions[(page - 1) * ps : page * ps]
        print(f"\n {C_WARN}★ {mode_title} — ВЫБОР СЕССИИ (Хранится до {MAX_SESSIONS}){C_RST}")
        rows = []
        for idx, s in enumerate(chunk, (page - 1) * ps + 1):
            slot = str(((idx - 1) % ps) + 1)
            tag = " [ТЕКУЩАЯ]" if idx == 1 else ""
            cnt_a = len(s.get("actions", []))
            cnt_c = len(s.get("code_logs", []))
            title_line = f"{C_WARN}Сессия #{idx}{tag}{C_RST} — старт {s.get('started', '?')} (запуск: {s.get('entry', 'help')})"
            sub_line = f"{C_DIM}Записей в логе кода: {cnt_c} | Действий пользователя: {cnt_a}{C_RST}"
            rows.append([
                [f"{C_DIM}({idx}){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_WARN}{C_BOLD}{slot}{C_RST}"],
                [title_line, sub_line]
            ])
        if not rows:
            rows.append([["-"], [f"{C_DIM}Сохранённых сессий пока нет.{C_RST}"]])
        render_grid(["№", f"Сессии запуска (стр. {page}/{tot_p})"], rows, [7, max(30, tw - 10)])
        max_pick = min(ps, len(chunk)) if chunk else 0
        pick_txt = f"1-{max_pick}: открыть сессию | " if max_pick else ""
        print(f"\n{C_WARN}[Без Enter]{C_RST} {pick_txt}q/e: стр | x/ч: очистить старые | 0: в меню Tab | Tab: в каталог | Esc: выход")
        k = read_single_key()
        if not k:
            continue
        if k in ("ESC", "\x1b", "\x03", "\x04"):
            return "EXIT_APP", None
        if is_tab_press(k):
            return "EXIT_TAB", None
        if k == "0":
            return "BACK", None
        elif k in ("e", "E", "\u0443", "\u0423"):
            if page < tot_p:
                page += 1
        elif k in ("q", "Q", "\u0439", "\u0419"):
            if page > 1:
                page -= 1
        elif k in ("x", "X", "\u0447", "\u0427"):
            cur_s = [s for s in sessions if s.get("id") == CURRENT_SESSION_ID]
            _save_sessions(cur_s)
            page = 1
        elif k in "123456789":
            n_pick = int(k)
            if 1 <= n_pick <= len(chunk):
                return "OK", chunk[n_pick - 1].get("id")

def view_session_entries(title, session_id, bucket):
    page = 1
    filt = ""
    while True:
        clear_tui_screen()
        sessions = _load_sessions()
        sess = next((s for s in sessions if s.get("id") == session_id), None)
        lines = list(sess.get(bucket, [])) if sess else []
        s_label = f"сессия от {sess.get('started', '?')}" if sess else "сессия не найдена"
        tw = get_term_width()
        print(f" {C_WARN}★ {title} ({s_label}){C_RST}")
        if filt:
            print(f" {C_WARN}Фильтр: '{filt}' (/ — изменить, пустой Enter — сбросить){C_RST}")
        lines.reverse()
        if filt:
            fl = filt.lower()
            lines = [l for l in lines if fl in l.lower()]
        ps = get_page_size() if "get_page_size" in globals() else 9
        tot_p = max(1, (len(lines) + ps - 1) // ps)
        page = max(1, min(page, tot_p))
        chunk = lines[(page - 1) * ps : page * ps]
        rows = []
        for idx, l in enumerate(chunk, (page - 1) * ps + 1):
            is_err = any(w in l for w in ("СБОЙ", "ОШИБКА", "ИГНОР", "ПРОПУСК", "[ERR]", "не найден"))
            c_l = f"\033[1;31m{l}\033[0m" if is_err else l
            rows.append([[f"{C_WARN}{idx}{C_RST}"], [c_l]])
        if not rows:
            rows.append([["-"], [f"{C_DIM}В этой сессии записей пока нет.{C_RST}"]])
        render_grid(["#", f"Хронология (всего: {len(lines)}, стр. {page}/{tot_p})"], rows, [6, max(30, tw - 9)])
        print(f"\n{C_WARN}[Без Enter]{C_RST} 0: к выбору сессии | Tab: в каталог | q/e: стр | /: фильтр | Esc: выход")
        k = read_single_key()
        if not k:
            continue
        if k in ("ESC", "\x1b", "\x03", "\x04"):
            return "EXIT_APP"
        if is_tab_press(k):
            return "EXIT_TAB"
        if k == "0":
            return "BACK"
        elif k in ("e", "E", "\u0443", "\u0423"):
            if page < tot_p:
                page += 1
        elif k in ("q", "Q", "\u0439", "\u0419"):
            if page > 1:
                page -= 1
        elif k == "/":
            filt = read_prompt("Фильтр по записям")
            page = 1


def view_keymap_screen():
    while True:
        clear_tui_screen()
        km = load_keymap()
        tw = get_term_width()
        print(f" {C_WARN}★ ПЕРЕНАСТРОЙКА КЛАВИШ{C_RST}")
        print(f" {C_DIM}Нажмите цифру пункта (1-{len(DEFAULT_KEYMAP)}), чтобы задать новую клавишу{C_RST}")
        rows = []
        for idx, (act_id, title, _, _) in enumerate(DEFAULT_KEYMAP, 1):
            rows.append([[f"{C_WARN}{C_BOLD}{idx}{C_RST}"], [title], [f"{C_WARN}{km[act_id]['label']}{C_RST}"]])
        render_grid(["№", "Действие в справочнике", "Клавиша"], rows, [5, max(26, tw - 22), 12])
        print(f"\n{C_WARN}[Без Enter]{C_RST} 1-{len(DEFAULT_KEYMAP)}: изменить | k/л: сброс | 0: в меню | Tab: в каталог | Esc: выход")
        k = read_single_key()
        if not k:
            continue
        if k in ("ESC", "\x1b", "\x03", "\x04"):
            return "EXIT_APP"
        if is_tab_press(k):
            return "EXIT_TAB"
        if k == "0":
            return "BACK"
        elif k in ("k", "K", "\u043b", "\u041b"):
            if os.path.exists(KEYS_CONFIG_FILE):
                os.remove(KEYS_CONFIG_FILE)
        elif k in "123456789":
            idx = int(k) - 1
            if 0 <= idx < len(DEFAULT_KEYMAP):
                act_id, title, _, _ = DEFAULT_KEYMAP[idx]
                print(f"\n{C_WARN}Нажмите новую клавишу для «{title}» (1-9 и Esc зарезервированы):{C_RST}")
                nk = read_single_key()
                if nk and nk not in "123456789" and nk not in ("ESC", "\x1b", "\x03", "\x04"):
                    keys_list, lbl = make_key_binding(nk)
                    km[act_id] = {"title": title, "keys": keys_list, "label": lbl}
                    save_keymap(km)

def restore_catalog_view(catalog):
    cur_ctx = get_ctx(catalog)
    if not cur_ctx:
        print_root(catalog)
    elif cur_ctx == ["0"]:
        print_favs(catalog)
    elif cur_ctx == ["search"]:
        print_search_results(catalog)
    else:
        render_node(catalog, cur_ctx)

def show_logs_view(catalog):
    log_user_action("[Каталог]", "открыто служебное меню Tab")
    while True:
        clear_tui_screen()
        tw = get_term_width()
        w1, w2 = 7, max(30, tw - 10)
        print(f"\n {C_WARN}★ СЛУЖЕБНОЕ МЕНЮ{C_RST}")
        rows = [
            [[f"{C_DIM}(1){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_WARN}{C_BOLD}1{C_RST}"],
             [f"{C_WARN}{C_BOLD}Логи{C_RST}", f"{C_DIM}Выполнение участков кода, номера строк и сбои по сессиям{C_RST}"]],
            [[f"{C_DIM}(2){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_WARN}{C_BOLD}2{C_RST}"],
             [f"{C_WARN}{C_BOLD}Журнал действий{C_RST}", f"{C_DIM}Нажатые клавиши, экраны и ввод по сессиям{C_RST}"]],
            [[f"{C_DIM}(3){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_WARN}{C_BOLD}3{C_RST}"],
             [f"{C_WARN}{C_BOLD}Настройка клавиш{C_RST}", f"{C_DIM}Переназначение кнопок управления{C_RST}"]],
        ]
        render_grid(["№", "Раздел диагностики и настроек"], rows, [w1, w2])
        print(f"\n{C_WARN}[Без Enter]{C_RST} 1-3: открыть | Tab: в каталог | Esc: выход")
        k = read_single_key()
        if not k:
            continue
        if k in ("ESC", "\x1b", "\x03", "\x04"):
            return "EXIT_APP"
        if is_tab_press(k):
            log_user_action("[Служебное меню]", "выход обратно в каталог по Tab")
            restore_catalog_view(catalog)
            return
        elif k == "1":
            while True:
                st, sid = select_session_screen("ЛОГИ ВЫПОЛНЕНИЯ КОДА")
                if st == "EXIT_APP":
                    return "EXIT_APP"
                if st == "EXIT_TAB":
                    restore_catalog_view(catalog)
                    return
                if st != "OK" or not sid:
                    break
                r_ve = view_session_entries("ЛОГИ УЧАСТКОВ КОДА", sid, "code_logs")
                if r_ve == "EXIT_APP":
                    return "EXIT_APP"
                if r_ve == "EXIT_TAB":
                    restore_catalog_view(catalog)
                    return
        elif k == "2":
            while True:
                st, sid = select_session_screen("ЖУРНАЛ ДЕЙСТВИЙ ПОЛЬЗОВАТЕЛЯ")
                if st == "EXIT_APP":
                    return "EXIT_APP"
                if st == "EXIT_TAB":
                    restore_catalog_view(catalog)
                    return
                if st != "OK" or not sid:
                    break
                r_va = view_session_entries("ЖУРНАЛ ДЕЙСТВИЙ", sid, "actions")
                if r_va == "EXIT_APP":
                    return "EXIT_APP"
                if r_va == "EXIT_TAB":
                    restore_catalog_view(catalog)
                    return
        elif k == "3":
            r_vk = view_keymap_screen()
            if r_vk == "EXIT_APP":
                return "EXIT_APP"
            if r_vk == "EXIT_TAB":
                restore_catalog_view(catalog)
                return


def flash_status_msg(msg, delay=1.1):
    sys.stdout.write(f"\r\033[2K{C_WARN}{msg}{C_RST}")
    sys.stdout.flush()
    read_single_key(timeout=delay)
    sys.stdout.write("\r\033[2K")
    sys.stdout.flush()

def interactive_loop():
    if not sys.stdin.isatty():
        return
    need_prompt = True
    while True:
        km = load_keymap()
        if need_prompt:
            print(build_hint_bar(km))
            need_prompt = False
        k = read_single_key()
        if not k:
            continue
        c_now = get_ctx(load_catalog())
        s_now = "Корень" if not c_now else ("Избранное" if c_now == ["0"] else ("Поиск" if c_now == ["search"] else ".".join(c_now)))
        scr_lbl = f"[{s_now} | стр.{get_page()}]"
        k_disp = "Space" if k == " " else ("Tab" if k == TAB_KEY else ("Bksp" if k in ("\x7f", "\x08") else ("Enter" if k in ("\r", "\n") else k)))
        log_user_action(scr_lbl, f"нажато: '{k_disp}'")

        if k in ("ESC", "\x1b", "\x03", "\x04") :
            log_code_trace("interactive_loop() -> exit_app", "ВЫХОД")
            break
        elif is_tab_press(k):
            log_code_trace("interactive_loop() -> show_logs_view()", "ВЫЗОВ МЕНЮ TAB")
            if show_logs_view(load_catalog()) == "EXIT_APP":
                break
            need_prompt = True
        elif key_matches(k, km["next_page"]["keys"]):
            handle_help(["e"])
            need_prompt = True
        elif key_matches(k, km["prev_page"]["keys"]):
            handle_help(["q"])
            need_prompt = True
        elif key_matches(k, km["toggle_ps"]["keys"]):
            new_ps = toggle_page_size()
            log_user_action("[Настройки]", f"переключено на {new_ps} пунктов/стр.")
            log_code_trace(f"interactive_loop() -> toggle_page_size() -> {new_ps}", "ВЫПОЛНЕНО")
            restore_catalog_view(load_catalog())
            need_prompt = True
        elif key_matches(k, km["go_root"]["keys"]):
            handle_help(["root"])
            need_prompt = True
        elif key_matches(k, km["step_back"]["keys"]):
            handle_help([".."])
            need_prompt = True
        elif key_matches(k, km["toggle_fav"]["keys"]):
            handle_help(["00"])
            need_prompt = True
        elif k in ("x", "X", "\u0447", "\u0427") :
            cat = load_catalog()
            if get_ctx(cat) == ["0"]:
                log_code_trace("interactive_loop() -> edit_favorites_mode()", "ВХОД В РЕЖИМ ЗАКЛАДОК")
                edit_favorites_mode(cat)
                need_prompt = True
            else:
                log_code_trace("interactive_loop() -> edit_favorites_mode()", "ПРОПУСК: режим закладок доступен только при ctx == ['0']")
                flash_status_msg("Нет такой функции на этом экране (клавиша не назначена)")
        elif key_matches(k, km["search"]["keys"]):
            q = read_prompt("Поиск")
            if q:
                log_user_action("[Поиск]", f"введено: '{q}'")
                handle_help(q.split())
            else:
                restore_catalog_view(load_catalog())
            need_prompt = True
        elif key_matches(k, km["direct_path"]["keys"]):
            p = read_prompt("Путь/номер")
            if p:
                log_user_action("[Ввод пути]", f"введено: '{p}'")
                handle_help([p])
            else:
                restore_catalog_view(load_catalog())
            need_prompt = True
        elif k in "123456789":
            handle_help([k])
            need_prompt = True
        else:
            log_code_trace("interactive_loop() -> dispatch_key()", f"ИГНОР: для кода {repr(k)} нет привязки в keymap")
            flash_status_msg(f"Клавиша '{k_disp}' не назначена")


def load_catalog():
    return load_catalog_fast()

def edit_favorites_mode(catalog):
    favs = load_favs()
    if not favs:
        print(f"\n{C_WARN}Избранное пусто.{C_RST}")
        return
    print(f"\n{C_BOLD}[Без Enter]{C_RST} Выберите номер закладки (1-9) | 0: выйти из режима")
    k = read_single_key()
    if k in ("0", "ESC", "\x03", "\x04") or k not in "123456789":
        print_favs(catalog)
        return
    cur_p = get_page()
    idx = (cur_p - 1) * get_page_size() + (int(k) - 1)
    if not (0 <= idx < len(favs)):
        print(f"\n{C_WARN}Закладка [{k}] не найдена на этой странице.{C_RST}")
        print_favs(catalog)
        return
    while True:
        favs = load_favs()
        if not (0 <= idx < len(favs)):
            print_favs(catalog)
            return
        title = favs[idx].get("title", favs[idx].get("path", ""))
        print(f"\n{C_BOLD}[Закладка #{idx + 1}: {title}]{C_RST}")
        print(f"{C_BOLD}[Без Enter]{C_RST} 0: выйти из режима | x/ч: удалить | w/ц: вверх | s/ы: вниз")
        act = read_single_key()
        if act in ("0", "ESC", "\x03", "\x04"):
            print_favs(catalog)
            return
        elif act in ("w", "W", "\u0446", "\u0426"):
            if idx > 0:
                favs[idx - 1], favs[idx] = favs[idx], favs[idx - 1]
                save_favs(favs)
                idx -= 1
                set_page((idx // get_page_size()) + 1)
            print_favs(catalog)
        elif act in ("s", "S", "\u044b", "\u042b"):
            if idx + 1 < len(favs):
                favs[idx + 1], favs[idx] = favs[idx], favs[idx + 1]
                save_favs(favs)
                idx += 1
                set_page((idx // get_page_size()) + 1)
            print_favs(catalog)
        elif act in ("x", "X", "\u0447", "\u0427"):
            removed = favs.pop(idx)
            save_favs(favs)
            print(f"\n{C_WARN}Удалено из Избранного: {removed.get('title', '')}{C_RST}")
            if not favs:
                set_page(1)
                print_root(catalog)
            else:
                set_page(min(get_page(), max(1, (len(favs) + get_page_size() - 1) // get_page_size())))
                print_favs(catalog)
            return


FROM_FAV_FILE = os.path.expanduser("~/.cli_help_from_fav")

def set_from_fav(val):
    if val:
        open(FROM_FAV_FILE, "w").write("1")
    elif os.path.exists(FROM_FAV_FILE):
        os.remove(FROM_FAV_FILE)

def is_from_fav():
    return os.path.exists(FROM_FAV_FILE)

def handle_help(args):
    if args:
        log_code_trace(f"{get_caller_loc(1)} -> handle_help({args})", "ВХОД")
    catalog = load_catalog()

    if not args:
        set_page(1)
        print_root(catalog)
        return
    arg = " ".join(args).strip()
    low = arg.lower()
    if low in ("q", "e", "й", "у"):
        ctx = get_ctx(catalog)
        cur = get_page()
        has_pages = False
        if not ctx:
            has_pages = len(catalog) > get_page_size()
        elif ctx == ["0"]:
            has_pages = len(load_favs()) > get_page_size()
        elif ctx == ["search"] and os.path.exists(SEARCH_FILE):
            has_pages = len(json.load(open(SEARCH_FILE, encoding="utf-8")).get("hits", [])) > get_page_size()
        else:
            node, q_trail = resolve_path(catalog, ctx)
            if node:
                if is_tier_node(node):
                    has_pages = len(flatten_tier_commands(node)) > get_page_size()
                elif is_sec15_subsec(node, trail):
                    has_pages = len(flatten_subsec_commands(node)) > get_page_size()
                elif "children" in node:
                    has_pages = len(node["children"]) > get_page_size()
        if not has_pages:
            print(f"\n{C_WARN}На этом экране только одна страница.{C_RST}")
            return
        new_p = cur + 1 if low in ("e", "у") else max(1, cur - 1)
        set_page(new_p)
        if not ctx:
            print_root(catalog)
        elif ctx == ["0"]:
            print_favs(catalog)
        elif ctx == ["search"]:
            print_search_results(catalog)
        else:
            render_node(catalog, ctx)
        return
    if low in ("root", "home", "top"):
        log_code_trace("handle_help(['root']) -> clear_page_stack() -> print_root()", "ВЫПОЛНЕНО")
        print_root(catalog)
        return
    if low == "0":
        ctx = get_ctx(catalog)
        set_page(pop_page())
        if is_from_fav():
            set_from_fav(False)
            print_favs(catalog)
        elif ctx == ["0"]:
            print_root(catalog)
        elif not ctx and load_favs():
            print_favs(catalog)
        elif len(ctx) <= 1:
            print_root(catalog)
        else:
            render_node(catalog, ctx[:-1])
        return
    if low in ("..", "back"):
        ctx = get_ctx(catalog)
        set_page(pop_page())
        if is_from_fav():
            set_from_fav(False)
            print_favs(catalog)
        elif ctx == ["0"]:
            print_root(catalog)
        elif not ctx and load_favs():
            print_favs(catalog)
        elif len(ctx) <= 1:
            print_root(catalog)
        else:
            render_node(catalog, ctx[:-1])
        return
    if low == "00" or low.startswith("00 "):
        ctx = get_ctx(catalog)
        favs = load_favs()
        if ctx == ["0"]:
            toks = low.split()
            if len(toks) == 2 and toks[1].isdigit():
                idx = int(toks[1]) - 1
                if 0 <= idx < len(favs):
                    removed = favs.pop(idx)
                    save_favs(favs)
                    print(f"\n{C_WARN}✓ Закладка [{removed.get('path')}] откреплена от Избранного.{C_RST}")
                else:
                    print(f"\n{C_WARN}Закладка с номером {toks[1]} не найдена.{C_RST}")
            else:
                print(f"\n{C_WARN}Укажите номер закладки для открепления, например: 00 1{C_RST}")
            print_favs(catalog)
            return
        if not ctx:
            print_favs(catalog)
            return
        if ctx == ["search"]:
            print(f"\n{C_WARN}Откройте нужную карточку из результатов (1–9), затем нажмите 00 для сохранения.{C_RST}")
            print_search_results(catalog)
            return
        p_str = ".".join(ctx)
        existing = [i for i, x in enumerate(favs) if x.get("path") == p_str]
        if existing:
            favs.pop(existing[0])
            save_favs(favs)
            print(f"\n{C_WARN}✓ Страница [{p_str}] откреплена от Избранного.{C_RST}")
        else:
            favs.append({"path": p_str})
            save_favs(favs)
            print(f"\n{C_CMD}★ Страница [{p_str}] сохранена в Избранное! (Откройте 0 из корня help){C_RST}")
        render_node(catalog, ctx)
        return
    if "." in arg and all(p.isdigit() for p in arg.split(".")):
        render_node(catalog, arg.split("."))
        return
    if all(a.isdigit() for a in args):
        if len(args) > 1:
            set_page(1)
            render_node(catalog, list(args))
            return
        ctx = get_ctx(catalog)
        if ctx == ["0"]:
            favs = load_favs()
            n_pick = int(arg)
            cur_p = get_page()
            idx = ((cur_p - 1) * get_page_size() + n_pick - 1) if 1 <= n_pick <= get_page_size() else (n_pick - 1)
            if 0 <= idx < len(favs):
                target = [x for x in favs[idx].get("path", "").split(".") if x]
                push_page(get_page())
                set_page(1)
                set_from_fav(True)
                push_page(get_page())
                set_page(1)
                render_node(catalog, target)
            else:
                print(f"Закладка [{arg}] не найдена на текущей странице.")
            return
        if ctx == ["search"] and os.path.exists(SEARCH_FILE):
            hits = json.load(open(SEARCH_FILE, encoding="utf-8")).get("hits", [])
            n = int(arg)
            cur_p = get_page()
            idx = ((cur_p - 1) * get_page_size() + n - 1) if 1 <= n <= get_page_size() else (n - 1)
            if 0 <= idx < len(hits):
                set_page(1)
                render_node(catalog, hits[idx].split("."))
            else:
                print(f"Результат [{arg}] не найден в списке поиска.")
            return
        if not ctx:
            keys = sort_keys(catalog)
            favs = load_favs()
            cur_p = get_page()
            n_pick = int(arg)
            ps = get_page_size()
            if ps < 9 and ps < n_pick <= 9:
                print(f"\n{C_WARN}Включён режим {ps} пунктов на странице (для точного номера нажмите Space).{C_RST}")
                return
            if 1 <= n_pick <= ps and (cur_p > 1 or arg not in catalog):
                row_idx = (cur_p - 1) * get_page_size() + (n_pick - 1)
                key_idx = row_idx
                if 0 <= key_idx < len(keys):
                    push_page(get_page())
                    set_page(1)
                    render_node(catalog, [keys[key_idx]])
                    return
        cur_p = get_page()
        n_pick = int(arg)
        if cur_p > 1 and 1 <= n_pick <= get_page_size():
            cur_node, _ = resolve_path(catalog, ctx)
            if cur_node:
                if is_tier_node(cur_node):
                    real_idx = (cur_p - 1) * get_page_size() + n_pick
                    cand_paged = ctx + [str(real_idx)]
                    if path_exists(catalog, cand_paged):
                        push_page(cur_p)
                        set_page(1)
                        render_node(catalog, cand_paged)
                        return
                elif "children" in cur_node:
                    c_keys = sort_keys(cur_node["children"])
                    idx_k = (cur_p - 1) * get_page_size() + (n_pick - 1)
                    if 0 <= idx_k < len(c_keys):
                        push_page(cur_p)
                        set_page(1)
                        render_node(catalog, ctx + [c_keys[idx_k]])
                        return
            log_code_trace(f"handle_help(['{arg}']) -> path_exists({ctx + [arg]})", f"СБОЙ: узел [{arg}] не найден"); print(f"\n{C_WARN}Пункт [{arg}] не найден на этом уровне (0 — назад, Backspace — в корень).{C_RST}")
            return
            log_code_trace(f"handle_help(['{arg}']) -> path_exists({ctx + [arg]})", f"СБОЙ: узел [{arg}] не найден"); print(f"\n{C_WARN}Пункт [{arg}] не найден на этом уровне (0 — назад, Backspace — в корень).{C_RST}")
            return
        if cur_p > 1 and 1 <= n_pick <= get_page_size():
            cur_node, q_trail = resolve_path(catalog, ctx)
            if cur_node:
                if is_tier_node(cur_node):
                    real_idx = (cur_p - 1) * get_page_size() + n_pick
                    cand_paged = ctx + [str(real_idx)]
                    if path_exists(catalog, cand_paged):
                        push_page(cur_p)
                        set_page(1)
                        render_node(catalog, cand_paged)
                        return
                elif "children" in cur_node:
                    c_keys = sort_keys(cur_node["children"])
                    idx_k = (cur_p - 1) * get_page_size() + (n_pick - 1)
                    if 0 <= idx_k < len(c_keys):
                        push_page(cur_p)
                        set_page(1)
                        render_node(catalog, ctx + [c_keys[idx_k]])
                        return
        cand = ctx + [arg]
        if path_exists(catalog, cand):
            push_page(get_page())
            set_page(1)
            render_node(catalog, cand)
        else:
            log_code_trace(f"handle_help(['{arg}']) -> path_exists({ctx + [arg]})", f"СБОЙ: узел [{arg}] не найден"); print(f"\n{C_WARN}Пункт [{arg}] не найден на этом уровне (0 — назад, Backspace — в корень).{C_RST}")
        return
    if search_db(catalog, arg):
        return
    sys.exit(2)

def run_cli(args):
    if args and args[0].lower() in ("-i", "i", "ш"):
        args = args[1:]
    is_tty = sys.stdin.isatty() and sys.stdout.isatty()
    if is_tty:
        sys.stdout.write("\033[?1049h\033[2J\033[3J\033[H")
        sys.stdout.flush()
    try:
        start_new_session("help " + " ".join(args) if args else "help")
        t0 = time.perf_counter()
        cat_init = load_catalog()
        dt_ms = (time.perf_counter() - t0) * 1000.0
        log_code_trace(f"run_cli() -> load_catalog() [модулей: {len(cat_init)}]", f"ЗАГРУЖЕНО за {dt_ms:.1f} мс")
        if not args:
            log_user_action("[Старт]", "открыто корневое меню")
            set_page(1)
            print_root(cat_init)
        else:
            log_user_action("[Старт]", f"прямой запуск с аргументами: {' '.join(args)}")
            handle_help(args)
        if is_tty:
            interactive_loop()
    finally:
        if is_tty:
            sys.stdout.write("\033[?1049l")
            sys.stdout.flush()


# --- ЕДИНЫЙ ЖУРНАЛ ДЕЙСТВИЙ И МЕНЮ TAB ---
import os, json, time, datetime, inspect

TAB_KEYS = (chr(9), "\t", "\x09")
SESSIONS_FILE = os.path.expanduser("~/.cli_help_sessions.json")
KEYS_CONFIG_FILE = os.path.expanduser("~/.cli_help_keys.json")
MAX_SESSIONS = 18
IN_SERVICE_MENU = False
PENDING_CODE_STEPS = []

def _load_sessions():
    if os.path.exists(SESSIONS_FILE):
        try:
            with open(SESSIONS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return []

def _save_sessions(sessions):
    with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(sessions[:MAX_SESSIONS], f, ensure_ascii=False, indent=2)

def start_new_session(entry_cmd="help"):
    sessions = _load_sessions()
    now = datetime.datetime.now()
    sessions.insert(0, {
        "id": now.strftime("%Y%m%d_%H%M%S_%f"),
        "started": now.strftime("%Y-%m-%d %H:%M:%S"),
        "entry": entry_cmd,
        "events": [],
    })
    _save_sessions(sessions[:MAX_SESSIONS])

def get_caller_details(depth=1):
    try:
        frm = inspect.stack()[depth]
        fname = os.path.basename(frm.filename)
        return f"{fname}:{frm.lineno} в {frm.function}()"
    except Exception:
        return "help.py:? в unknown()"

def log_code_trace(chain, status="OK", caller=None):
    if IN_SERVICE_MENU:
        return
    loc = caller or get_caller_details(2)
    ts = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
    step = f"[{ts}] [{loc}] {chain} => {status}"
    sessions = _load_sessions()
    if sessions and sessions[0].get("events"):
        sessions[0]["events"][-1].setdefault("trace", []).append(step)
        _save_sessions(sessions)
    else:
        PENDING_CODE_STEPS.append(step)

def log_user_action(screen, action_desc, is_err=False):
    global PENDING_CODE_STEPS
    if IN_SERVICE_MENU:
        return
    sessions = _load_sessions()
    if not sessions:
        start_new_session("help")
        sessions = _load_sessions()
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    ev = {
        "time": ts,
        "screen": screen,
        "summary": action_desc,
        "status": "СБОЙ" if is_err else "OK",
        "trace": list(PENDING_CODE_STEPS),
    }
    PENDING_CODE_STEPS.clear()
    arr = sessions[0].setdefault("events", [])
    arr.append(ev)
    if len(arr) > 300:
        del arr[:-300]
    _save_sessions(sessions)

def log_action(msg, is_err=False):
    loc = get_caller_details(2)
    log_code_trace(msg, "СБОЙ" if is_err else "OK", caller=loc)

def _record_raw_keypress(res, caller_loc):
    if not res or IN_SERVICE_MENU:
        return
    if any(x in caller_loc for x in ("show_logs_view", "select_session_screen", "view_session_entries", "view_event_detail", "view_session_scroll", "view_keymap_screen")):
        return
    k_name = (
        "Esc" if res in ("ESC", "\x1b") else
        "Tab" if res in TAB_KEYS else
        "Space" if res == " " else
        "Bksp" if res in ("\x7f", "\x08") else
        "Enter" if res in ("\r", "\n") else
        "Ctrl+C" if res == "\x03" else
        res
    )
    ctx_p = os.path.expanduser("~/.cli_help_ctx")
    if os.path.exists(ctx_p):
        c_txt = open(ctx_p, encoding="utf-8").read().strip()
        scr = "Корень" if not c_txt else ("Избранное" if c_txt == "0" else ("Поиск" if c_txt == "search" else c_txt))
    else:
        scr = "Корень"
    scr_full = f"[{scr} | стр.{get_page()}]"
    log_user_action(scr_full, f"Нажата клавиша '{k_name}'")
    log_code_trace(f"read_single_key() -> '{k_name}' (raw={repr(res)})", "ПЕРЕХВАТ", caller=caller_loc)


def view_event_detail(ev, num, sess_started):
    while True:
        clear_tui_screen()
        tw = get_term_width()
        w1, w2 = 18, max(30, tw - 21)
        print(f"\n {C_WARN}★ ДЕТАЛИ СОБЫТИЯ #{num} (сессия от {sess_started}){C_RST}")
        info_rows = [
            [["Время"], [ev.get("time", "?")]],
            [["Экран"], [ev.get("screen", "?")]],
            [["Действие"], [ev.get("summary", "?")]],
            [["Статус"], [f"\033[1;31m{ev.get('status')}\033[0m" if ev.get("status") == "СБОЙ" else f"\033[1;32m{ev.get('status', 'OK')}\033[0m"]],
        ]
        render_grid(["Параметр", "Значение"], info_rows, [w1, w2])
        traces = ev.get("trace", [])
        print(f"\n {C_WARN}ВНУТРЕННИЕ ЛОГИ ВЫПОЛНЕНИЯ КОДА ({len(traces)}):{C_RST}")
        t_rows = []
        for idx, tr in enumerate(traces, 1):
            is_e = any(w in tr for w in ("СБОЙ", "ОШИБКА", "ИГНОР", "ПРОПУСК", "не найден"))
            t_rows.append([[f"{C_WARN}{idx}{C_RST}"], [f"\033[1;31m{tr}\033[0m" if is_e else tr]])
        if not t_rows:
            t_rows.append([["-"], [f"{C_DIM}Внутренних вызовов кода для этого шага не зафиксировано.{C_RST}"]])
        render_grid(["#", "Файл, строка кода, функция и результат"], t_rows, [5, max(30, tw - 8)])
        print(f"\n{C_WARN}[Без Enter]{C_RST} 0: к списку событий | Tab: в каталог | Esc: выход")
        k = read_single_key()
        if not k:
            continue
        if k in ("ESC", "\x1b", "\x03", "\x04"):
            return "EXIT_APP"
        if is_tab_press(k):
            return "EXIT_TAB"
        if k == "0":
            return "BACK"

def view_session_scroll(events, sess_started):
    clear_tui_screen()
    print(f" {C_WARN}★ СВИТОК ЖУРНАЛА И ЛОГОВ (сессия от {sess_started}, всего: {len(events)}){C_RST}\n")
    for idx, ev in enumerate(events, 1):
        st_c = "\033[1;31m[СБОЙ]\033[0m" if ev.get("status") == "СБОЙ" else f"{C_DIM}[OK]{C_RST}"
        print(f" {C_WARN}#{idx}{C_RST} [{ev.get('time', '?')}] {ev.get('screen', '')} -> {ev.get('summary', '')} {st_c}")
        for tr in ev.get("trace", []):
            print(f"      {C_DIM}└─ {tr}{C_RST}")
    print(f"\n{C_WARN}[Без Enter]{C_RST} 0: назад к таблице | Tab: в каталог | Esc: выход")
    while True:
        k = read_single_key()
        if not k:
            continue
        if k in ("ESC", "\x1b", "\x03", "\x04"):
            return "EXIT_APP"
        if is_tab_press(k):
            return "EXIT_TAB"
        if k == "0":
            return "BACK"


def view_session_entries(session_id):
    page = 1
    filt = ""
    while True:
        clear_tui_screen()
        sessions = _load_sessions()
        sess = next((s for s in sessions if s.get("id") == session_id), None)
        raw_events = list(sess.get("events", [])) if sess else []
        s_started = sess.get("started", "?") if sess else "?"
        tw = get_term_width()
        print(f" {C_WARN}★ ЖУРНАЛ И ЛОГИ (сессия от {s_started}){C_RST}")
        if filt:
            print(f" {C_WARN}Фильтр: '{filt}' (/ — изменить, пустой Enter — сбросить){C_RST}")
        events = list(reversed(raw_events))
        if filt:
            fl = filt.lower()
            events = [e for e in events if fl in e.get("summary", "").lower() or fl in e.get("screen", "").lower()]
        ps = get_page_size() if "get_page_size" in globals() else 9
        tot_p = max(1, (len(events) + ps - 1) // ps)
        page = max(1, min(page, tot_p))
        chunk = events[(page - 1) * ps : page * ps]
        rows = []
        for idx, ev in enumerate(chunk, (page - 1) * ps + 1):
            slot = str(((idx - 1) % ps) + 1)
            is_err = ev.get("status") == "СБОЙ" or any("СБОЙ" in t or "ОШИБКА" in t for t in ev.get("trace", []))
            line1 = f"{C_DIM}[{ev.get('time', '?')}]{C_RST} {ev.get('screen', '')} -> {ev.get('summary', '')}"
            if is_err:
                line1 = f"\033[1;31m{line1}\033[0m"
            rows.append([
                [f"{C_DIM}({idx}){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_WARN}{C_BOLD}{slot}{C_RST}"],
                [line1]
            ])
        if not rows:
            rows.append([["-"], [f"{C_DIM}В этой сессии записей нет.{C_RST}"]])
        render_grid(["№", f"События (всего: {len(events)}, стр. {page}/{tot_p})"], rows, [7, max(30, tw - 10)])
        max_pick = min(ps, len(chunk)) if chunk else 0
        pick_txt = f"1-{max_pick}: развернуть логи | " if max_pick else ""
        print(f"\n{C_WARN}[Без Enter]{C_RST} {pick_txt}g/п: свитком | q/e: стр | /: фильтр | 0: к сессиям | Tab: в каталог | Esc: выход")
        k = read_single_key()
        if not k:
            continue
        if k in ("ESC", "\x1b", "\x03", "\x04"):
            return "EXIT_APP"
        if is_tab_press(k):
            return "EXIT_TAB"
        if k == "0":
            return "BACK"
        elif k in ("e", "E", "\u0443", "\u0423"):
            if page < tot_p:
                page += 1
        elif k in ("q", "Q", "\u0439", "\u0419"):
            if page > 1:
                page -= 1
        elif k == "/":
            filt = read_prompt("Фильтр по событиям")
            page = 1
        elif k in ("g", "G", "\u043f", "\u041f"):
            r_sc = view_session_scroll(raw_events, s_started)
            if r_sc in ("EXIT_APP", "EXIT_TAB"):
                return r_sc
        elif k in "123456789":
            n_pick = int(k)
            if 1 <= n_pick <= len(chunk):
                ev_obj = chunk[n_pick - 1]
                ev_num = (page - 1) * ps + n_pick
                r_dt = view_event_detail(ev_obj, ev_num, s_started)
                if r_dt in ("EXIT_APP", "EXIT_TAB"):
                    return r_dt

def select_session_screen():
    page = 1
    while True:
        clear_tui_screen()
        sessions = _load_sessions()
        tw = get_term_width()
        ps = get_page_size() if "get_page_size" in globals() else 9
        tot_p = max(1, (len(sessions) + ps - 1) // ps)
        page = max(1, min(page, tot_p))
        chunk = sessions[(page - 1) * ps : page * ps]
        print(f"\n {C_WARN}★ ЖУРНАЛ И ЛОГИ — ВЫБОР СЕССИИ (Хранится до {MAX_SESSIONS}){C_RST}")
        rows = []
        for idx, s in enumerate(chunk, (page - 1) * ps + 1):
            slot = str(((idx - 1) % ps) + 1)
            tag = " [ТЕКУЩАЯ]" if idx == 1 else ""
            cnt_e = len(s.get("events", []))
            title_line = f"{C_WARN}Сессия #{idx}{tag}{C_RST} — старт {s.get('started', '?')} (запуск: {s.get('entry', 'help')})"
            sub_line = f"{C_DIM}Записано действий: {cnt_e}{C_RST}"
            rows.append([
                [f"{C_DIM}({idx}){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_WARN}{C_BOLD}{slot}{C_RST}"],
                [title_line, sub_line]
            ])
        if not rows:
            rows.append([["-"], [f"{C_DIM}Сохранённых сессий пока нет.{C_RST}"]])
        render_grid(["№", f"Сессии запуска (стр. {page}/{tot_p})"], rows, [7, max(30, tw - 10)])
        max_pick = min(ps, len(chunk)) if chunk else 0
        pick_txt = f"1-{max_pick}: открыть сессию | " if max_pick else ""
        print(f"\n{C_WARN}[Без Enter]{C_RST} {pick_txt}q/e: стр | x/ч: очистить старые | 0: в меню | Tab: в каталог | Esc: выход")
        k = read_single_key()
        if not k:
            continue
        if k in ("ESC", "\x1b", "\x03", "\x04"):
            return "EXIT_APP", None
        if is_tab_press(k):
            return "EXIT_TAB", None
        if k == "0":
            return "BACK", None
        elif k in ("e", "E", "\u0443", "\u0423"):
            if page < tot_p:
                page += 1
        elif k in ("q", "Q", "\u0439", "\u0419"):
            if page > 1:
                page -= 1
        elif k in ("x", "X", "\u0447", "\u0427"):
            _save_sessions(sessions[:1])
            page = 1
        elif k in "123456789":
            n_pick = int(k)
            if 1 <= n_pick <= len(chunk):
                return "OK", chunk[n_pick - 1].get("id")

def show_logs_view(catalog):
    global IN_SERVICE_MENU
    IN_SERVICE_MENU = True
    try:
        while True:
            clear_tui_screen()
            tw = get_term_width()
            w1, w2 = 7, max(30, tw - 10)
            print(f"\n {C_WARN}★ МЕНЮ{C_RST}")
            rows = [
                [[f"{C_DIM}(1){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_WARN}{C_BOLD}1{C_RST}"],
                 [f"{C_WARN}{C_BOLD}Журнал и логи{C_RST}", f"{C_DIM}Хронология действий по сессиям и внутренние логи каждого шага{C_RST}"]],
                [[f"{C_DIM}(2){C_RST}", f"{C_DIM}номер{C_RST}", " ", f"{C_WARN}{C_BOLD}2{C_RST}"],
                 [f"{C_WARN}{C_BOLD}Перенастройка клавиш{C_RST}", f"{C_DIM}Переназначение кнопок управления{C_RST}"]],
            ]
            render_grid(["№", "Раздел"], rows, [w1, w2])
            print(f"\n{C_WARN}[Без Enter]{C_RST} 1-2: открыть | Tab: вернуться в каталог | Esc: выход")
            k = read_single_key()
            if not k:
                continue
            if k in ("ESC", "\x1b", "\x03", "\x04"):
                return "EXIT_APP"
            if is_tab_press(k):
                restore_catalog_view(catalog)
                return "OK"
            elif k == "1":
                while True:
                    st, sid = select_session_screen()
                    if st == "EXIT_APP":
                        return "EXIT_APP"
                    if st == "EXIT_TAB":
                        restore_catalog_view(catalog)
                        return "OK"
                    if st != "OK" or not sid:
                        break
                    r_ve = view_session_entries(sid)
                    if r_ve == "EXIT_APP":
                        return "EXIT_APP"
                    if r_ve == "EXIT_TAB":
                        restore_catalog_view(catalog)
                        return "OK"
            elif k == "2":
                r_vk = view_keymap_screen()
                if r_vk == "EXIT_APP":
                    return "EXIT_APP"
                if r_vk == "EXIT_TAB":
                    restore_catalog_view(catalog)
                    return "OK"
    finally:
        IN_SERVICE_MENU = False


if __name__ == "__main__":
    a = sys.argv[1:]
    run_cli(a[1:] if a and a[0] == "help" else a)
