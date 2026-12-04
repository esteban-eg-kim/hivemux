#!/usr/bin/env python3
"""The screen's language, in one place. Korean and English are written side by side in the code (tr("한국어",
"English")); any other language is one file, share/lang/XX.json, that maps the English text to it ("_name" is the
language's own name, for the settings). A missing file or a missing line shows the English.
화면 언어를 한곳에서. 한국어와 영어는 코드에 나란히 적는다 (tr("한국어", "English")). 다른 언어는
share/lang/XX.json 파일 하나로, 영어 문장을 그 언어로 옮긴다 ("_name" 은 설정에 보일 그 언어의 이름).
파일이나 줄이 없으면 영어로 나온다.

Which language: HIVEMUX_LANG, else tmux @hivemux-lang (share/hivemux.tmux sets it from the settings' choice, or
from the Mac's first preferred language when that is "auto"), else LANG. Only en, ko and the files in share/lang
count; anything else is English.
어느 언어: HIVEMUX_LANG, 없으면 tmux @hivemux-lang (share/hivemux.tmux 가 설정에서 고른 값으로, "자동"이면
Mac 의 첫 번째 언어로 정한다), 없으면 LANG. en, ko 와 share/lang 의 파일만 친다. 그 밖은 영어.

Text with values in it is found too: the English f"Closing {name}…" is looked up as "Closing {0}…", and the
translation puts the values back by number, so it can reorder them.
값이 들어간 문장도 찾는다: 영어 f"Closing {name}…" 은 "Closing {0}…" 으로 찾고, 번역은 번호로 값을 다시
넣으므로 순서를 바꿔도 된다.

    python3 hivemux_i18n.py auto             # en / ko / ja ... for this Mac / 이 Mac 의 언어
    python3 hivemux_i18n.py tr ja "English"  # one line for the shell scripts / 셸 스크립트용 한 줄
    python3 hivemux_i18n.py names            # code<TAB>name for each language / 언어마다 코드<TAB>이름
"""
import glob, json, os, re, subprocess, sys

LANG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "share", "lang")
BUILTIN = {"en": "English", "ko": "한국어"}
_tables = {}
_memo = {}      # text with values -> its translation, kept small: a sidebar runs for days / 값이 든 문장 -> 번역. 작게 둔다: 사이드바는 며칠씩 돈다
_avail = None


def available():
    """Language codes with their own names, English and Korean first / 언어 코드와 그 언어의 이름, 영어와 한국어 먼저"""
    global _avail
    if _avail is None:
        _avail = dict(BUILTIN)
        for p in sorted(glob.glob(os.path.join(LANG_DIR, "*.json"))):
            c = os.path.basename(p)[:-5]
            if c not in _avail:
                _avail[c] = table(c).get("_name") or c
    return _avail


def norm(v):
    """"en", "ko", "ja"... for a setting or a locale like "ja_JP.UTF-8"; empty means LANG; unknown means English
    설정값이나 "ja_JP.UTF-8" 같은 로케일을 "en", "ko", "ja"... 로. 비면 LANG, 모르는 언어면 영어"""
    v = (v or os.environ.get("LC_ALL") or os.environ.get("LANG") or "").strip().lower()
    c = re.match(r"[a-z]*", v).group(0)[:2]
    return c if c in BUILTIN or os.path.exists(os.path.join(LANG_DIR, c + ".json")) else "en"


def mac_language():
    """The Mac's first preferred language, two letters, or "" (not a Mac) / Mac 의 첫 번째 언어 두 글자, 없으면 "" """
    try:
        out = subprocess.run(["defaults", "read", "-g", "AppleLanguages"], capture_output=True, text=True,
                             timeout=5, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    m = re.search(r'^\s*"?([A-Za-z]{2})', "\n".join(out.splitlines()[1:2]))
    return m.group(1).lower() if m else ""


def auto():
    """The language for "auto": the Mac's, else LANG / "자동"일 때 언어: Mac 의 것, 없으면 LANG"""
    return norm(mac_language())


def table(code):
    """English -> that language, with the "{0}" patterns compiled / 영어 -> 그 언어, "{0}" 꼴은 미리 맞춰 둠"""
    if code not in _tables:
        try:
            with open(os.path.join(LANG_DIR, code + ".json"), encoding="utf-8") as f:
                raw = json.load(f)
            t = {k: v for k, v in raw.items() if isinstance(v, str) and v}
            # the words a value can be ({'week' if ... else 'five hours'}); other values (names) stay as they are
            # 값이 될 수 있는 낱말 ({'week' if ... else 'five hours'}). 다른 값 (이름) 은 그대로 둔다
            t["\0values"] = set(raw.get("_values") or [])
        except (OSError, ValueError, AttributeError):
            t = {"\0values": set()}
        pats = []
        for k, v in t.items():
            if isinstance(v, str) and "{0}" in k and not k.startswith("_"):
                parts = re.split(r"\{(\d+)\}", k)
                # too little fixed text would match anything / 고정된 글이 너무 적으면 아무것에나 맞는다
                if sum(len(p.strip()) for p in parts[::2]) < 3:
                    continue
                rx = "".join(re.escape(p) if i % 2 == 0 else f"(?P<v{p}>.*?)" for i, p in enumerate(parts))
                try:
                    pats.append((re.compile(rx + r"\Z", re.S), v))
                except re.error:   # the same number twice / 같은 번호가 두 번
                    pass
        # longer fixed text first, so the most specific pattern wins / 고정된 글이 긴 것부터, 가장 꼭 맞는 꼴이 이긴다
        pats.sort(key=lambda kv: -len(re.sub(r"\(\?P<v\d+>\.\*\?\)", "", kv[0].pattern)))
        t["\0pats"] = pats
        _tables[code] = t
    return _tables[code]


def translate(en, code):
    """English text in language `code` (as it is when there is no line for it) / 영어 문장을 언어 code 로 (줄이 없으면 그대로)"""
    if code in BUILTIN or not isinstance(en, str) or not en:
        return en
    t = table(code)
    hit = t.get(en)
    if hit is not None:
        return hit
    # a line with its own blank lines or spaces around it / 앞뒤 빈 줄이나 공백이 붙은 문장
    core = en.strip()
    if core != en and core in t:
        return en[:len(en) - len(en.lstrip())] + t[core] + en[len(en.rstrip()):]
    key = (code, en)
    if key in _memo:
        return _memo[key]
    out = en
    for rx, v in t["\0pats"]:
        m = rx.match(en)
        if m:
            # a value that is itself a line ({'week' if ... else 'five hours'}) / 값 자체가 한 줄일 때
            vals = {k[1:]: t.get(x, x) if x in t["\0values"] else x for k, x in m.groupdict().items()}
            out = re.sub(r"\{(\d+)\}", lambda g: vals.get(g.group(1), g.group(0)), v)
            break
    if len(_memo) > 2000:
        _memo.clear()
    _memo[key] = out     # the next time is a plain lookup, a miss too / 다음에는 바로 찾는다. 없는 것도
    return out


def tr(ko, en, code):
    """The text for language `code`: the Korean, the English, or the English translated / 언어 code 의 문장"""
    return ko if code == "ko" else en if code == "en" else translate(en, code)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["auto"]:
        print(auto())
    elif a[:1] == ["norm"]:
        print(norm(a[1] if len(a) > 1 else ""))
    elif a[:1] == ["tr"] and len(a) == 3:
        sys.stdout.write(translate(a[2], norm(a[1])))
    elif a[:1] == ["names"]:
        for c, n in available().items():
            print(f"{c}\t{n}")
    else:
        sys.exit(__doc__)
