#!/usr/bin/env python3
"""Every English text people read, with its Korean, as a language file needs them (bin/hivemux_i18n.py).
사람이 읽는 영어 문장 전부를 그 한국어와 함께, 언어 파일에 필요한 꼴로 (bin/hivemux_i18n.py).

It reads tr("한국어", "English") (and tr_, say, data-t="한국어|English", en('...')) in bin/, share/office/ and
share/claude-mod/. A value inside the text becomes {0}, {1}... in its place.
bin/, share/office/, share/claude-mod/ 의 tr("한국어", "English") (와 tr_, say, data-t="한국어|English", en('...'))
를 읽는다. 문장 안의 값은 그 자리에 {0}, {1}... 이 된다.

    packaging/i18n-keys.py                 # JSON {English: Korean} of every text / 모든 문장
    packaging/i18n-keys.py --missing ja    # only those share/lang/ja.json has no line for / ja.json 에 없는 것만
    packaging/i18n-keys.py --stale ja      # lines in ja.json no code uses any more / 이제 안 쓰는 줄
    packaging/i18n-keys.py --skipped       # calls whose text could not be read / 문장을 읽지 못한 호출
    packaging/i18n-keys.py --values        # the words a value inside a text can be, for "_values" / "_values" 에 넣을 값 낱말
"""
import ast, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
keys, skipped = {}, []


def add(en, ko, where):
    if en and en.strip() and re.search(r"[A-Za-z]", en):
        keys.setdefault(en, ko)


# ── Python ──
inner = []      # words inside a value of an English text / 영어 문장의 값 안에 든 낱말


def template(node):
    """A str node as its text, values as {0}, {1}... (None when it is not text) / 값은 {0}, {1}... 로"""
    n = [0]

    def walk(x):
        if isinstance(x, ast.Constant) and isinstance(x.value, str):
            return x.value
        if isinstance(x, ast.JoinedStr):
            out = ""
            for v in x.values:
                if isinstance(v, ast.Constant):
                    out += v.value
                else:
                    # {'week' if x else 'five hours'}: those words are lines too / 그 낱말도 한 줄이다
                    for c in ast.walk(v.value):
                        if isinstance(c, ast.Constant) and isinstance(c.value, str) and re.search(r"[A-Za-z]{2}", c.value) \
                                and not re.search(r"[가-힣]", c.value) and isinstance(v.value, ast.IfExp):
                            inner.append(c.value)
                    out += "{%d}" % n[0]
                    n[0] += 1
            return out
        if isinstance(x, ast.BinOp) and isinstance(x.op, ast.Add):
            a, b = walk(x.left), walk(x.right)
            if a is None and b is None:
                return None
            if a is None:
                a = "{%d}" % n[0]; n[0] += 1
            if b is None:
                b = "{%d}" % n[0]; n[0] += 1
            return a + b
        return None
    return walk(node)


def python_file(path, src):
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
        if name not in ("tr", "tr_", "t") or name == "t" and "build_screen" not in src:
            continue
        if len(node.args) == 2 and not node.keywords:
            # tr(a if x else b, c if x else d): each branch / 갈래마다
            kos = [node.args[0].body, node.args[0].orelse] if isinstance(node.args[0], ast.IfExp) else [node.args[0]]
            ens = [node.args[1].body, node.args[1].orelse] if isinstance(node.args[1], ast.IfExp) else [node.args[1]]
            got = [(template(k), template(e)) for k, e in zip(kos * (len(ens) // len(kos) or 1), ens)]
            if got and all(e is not None for _, e in got):
                for ko, en in got:
                    add(en, ko or "", path)
                continue
        if name != "t":
            skipped.append(f"{os.path.relpath(path, ROOT)}:{node.lineno}: {ast.unparse(node)[:120]}")
    # pairs written as tuples and handed to tr(*pair) / tuple 로 적어 tr(*pair) 로 넘기는 짝
    for node in ast.walk(tree):
        if isinstance(node, ast.Tuple):
            for a, b in zip(node.elts, node.elts[1:]):
                if all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in (a, b)) \
                        and re.search(r"[가-힣]", a.value) and not re.search(r"[가-힣]", b.value):
                    add(b.value, a.value, path)


# ── shell: say "한국어" "English" ──
def shell_arg(s, i):
    """One shell word starting at s[i] (a quoted one), as text with values as {0}...; (text, end) or None
    s[i] 에서 시작하는 셸 낱말 하나 (따옴표), 값은 {0}... 으로. (글, 끝) 또는 None"""
    out, n = "", 0
    while i < len(s) and s[i] not in " \t\n;)|&":
        q = s[i]
        if q == "'":
            j = s.index("'", i + 1)
            out += s[i + 1:j]
            i = j + 1
        elif q == '"':
            i += 1
            while s[i] != '"':
                c = s[i]
                if c == "\\" and s[i + 1] in '"\\$`':
                    out += s[i + 1]; i += 2
                elif c == "\\" and s[i + 1] == "\n":
                    i += 2
                elif c == "$" and s[i + 1] == "(":
                    depth, i = 1, i + 2
                    while depth:
                        if s[i] == "(":
                            depth += 1
                        elif s[i] == ")":
                            depth -= 1
                        i += 1
                    out += "{%d}" % n; n += 1
                elif c == "$" and s[i + 1] == "{":
                    i = s.index("}", i) + 1
                    out += "{%d}" % n; n += 1
                elif c == "$" and re.match(r"[A-Za-z_0-9#?@]", s[i + 1]):
                    m = re.match(r"\$([A-Za-z_][A-Za-z_0-9]*|[0-9#?@])", s[i:])
                    i += m.end()
                    out += "{%d}" % n; n += 1
                else:
                    out += c; i += 1
            i += 1
        elif q == "$" and s[i + 1:i + 2] == "'":
            j = s.index("'", i + 2)
            out += s[i + 2:j].encode().decode("unicode_escape", "ignore")
            i = j + 1
        else:
            return None
    return out, i


def shell_file(path, src):
    for m in re.finditer(r"(?<![\w-])say ", src):
        i = m.end()
        a = shell_arg(src, i)
        if not a:
            continue
        ko, i = a
        while src[i] in " \t" or src[i:i + 2] == "\\\n":
            i += 2 if src[i] == "\\" else 1
        b = shell_arg(src, i)
        if b:
            add(b[0], ko, path)
        else:
            skipped.append(f"{os.path.relpath(path, ROOT)}: say {src[m.end():m.end() + 100]!r}")


# ── JavaScript / HTML / TSX ──
def js_string(s, i):
    """A JS string literal at s[i]: (text with ${...} as {0}..., end) or None / JS 문자열"""
    q = s[i] if i < len(s) else ""
    if q not in "'\"`":
        return None
    out, n, i = "", 0, i + 1
    while s[i] != q:
        c = s[i]
        if c == "\\":
            nxt = s[i + 1]
            out += {"n": "\n", "t": "\t"}.get(nxt, nxt); i += 2
        elif q == "`" and s[i:i + 2] == "${":
            depth, i = 1, i + 2
            while depth:
                if s[i] == "{":
                    depth += 1
                elif s[i] == "}":
                    depth -= 1
                elif s[i] == "`":   # a template inside: skip it / 안의 템플릿: 건너뛴다
                    i = s.index("`", i + 1)
                i += 1
            out += "{%d}" % n; n += 1
        else:
            out += c; i += 1
    return out, i + 1


def js_file(path, src):
    for m in re.finditer(r"(?<![\w.$])tr\(\s*", src):
        a = js_string(src, m.end())
        if not a:
            continue
        ko, i = a
        j = i
        while src[j] in " \t\n,":
            j += 1
        b = js_string(src, j)
        if b and src[i:j].count(",") == 1:
            add(b[0], ko, path)
        elif not src[m.end():m.end() + 3].startswith(("ko", "k,")):
            skipped.append(f"{os.path.relpath(path, ROOT)}: tr({src[m.end():m.end() + 100]!r}")
    for m in re.finditer(r"""data-t=(["'])([^"'|]*)\|([^"']*)\1""", src):
        add(m.group(3).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">"), m.group(2), path)
    for m in re.finditer(r"(?<![\w.$])en\(\s*'([^']+)'\s*\)", src):
        add(m.group(1), "", path)
    if path.endswith("register.tsx"):   # the diet words in a map / 맵에 든 다이어트 낱말
        for m in re.finditer(r"\{ pending: '([^']*)', notes: '([^']*)', clear: '([^']*)', after: '([^']*)', compacting: '([^']*)' \}", src):
            for w in m.groups():
                if re.search(r"[A-Za-z]", w):
                    add(w, "", path)


def scan():
    """Fill keys and skipped / keys 와 skipped 를 채운다"""
    for p in sorted(glob.glob(os.path.join(ROOT, "bin", "*"))):
        if not os.path.isfile(p) or p.endswith(".pyc"):
            continue
        with open(p, encoding="utf-8", errors="replace") as f:
            src = f.read()
        first = src.split("\n", 1)[0]
        if p.endswith(".py") or "python" in first:
            python_file(p, src)
        elif "sh" in first:
            shell_file(p, src)
    for p in sorted(glob.glob(os.path.join(ROOT, "share", "office", "*.*")) + glob.glob(os.path.join(ROOT, "share", "claude-mod", "hooks", "*.tsx"))):
        if p.endswith((".html", ".js", ".tsx")):
            with open(p, encoding="utf-8") as f:
                js_file(p, f.read())
    for w in inner:
        keys.setdefault(w, "")


if __name__ == "__main__":
    a = sys.argv[1:]
    scan()
    if a[:1] == ["--skipped"]:
        print("\n".join(skipped))
    elif a[:1] == ["--values"]:
        print(json.dumps(sorted(set(inner)), ensure_ascii=False))
    elif a[:1] in (["--missing"], ["--stale"]) and len(a) == 2:
        try:
            with open(os.path.join(ROOT, "share", "lang", a[1] + ".json"), encoding="utf-8") as f:
                have = json.load(f)
        except OSError:
            have = {}
        if a[0] == "--missing":
            out = {k: v for k, v in keys.items() if not have.get(k)}
        else:
            out = {k: v for k, v in have.items() if not k.startswith("_") and k not in keys}
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print(json.dumps(keys, ensure_ascii=False, indent=1))
