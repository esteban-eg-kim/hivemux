"""What the popups share (bin/hivemux-*-ui, the account popup in bin/hivemux-account): tmux, the language, the
colors, text widths, drawing a screen without it blinking, keys, and the raw terminal. Each had its own copy.
팝업이 함께 쓰는 것 (bin/hivemux-*-ui, bin/hivemux-account 의 계정 팝업): tmux, 언어, 색, 글자 폭, 깜빡이지 않게
화면 그리기, 키, raw 터미널. 팝업마다 따로 복사해 두었다.

    sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
    from hivemux_popup import tr, fg, bg, BG, frame, keys, Screen, ...
"""
import os, re, select, shutil, subprocess, sys, termios, time, tty, unicodedata
import hivemux_i18n          # the screen's language, one place for every helper / 화면 언어, 모든 도우미가 한곳에서

TMUX = shutil.which("tmux") or "/opt/homebrew/bin/tmux"


def tmux(*a):
    return subprocess.run([TMUX, *a], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout


# ── the language / 언어 ──

_lang = [0.0, ""]


def lang():
    """"en", "ko", "ja"...: HIVEMUX_LANG, else tmux @hivemux-lang (share/hivemux.tmux), else LANG. Asked of tmux at
    most once a second: a popup asked it for every word it drew, some 7 ms each, and a held arrow key outran it
    "en", "ko", "ja"...: HIVEMUX_LANG, 없으면 tmux @hivemux-lang (share/hivemux.tmux), 없으면 LANG. tmux 에는 1초에 한 번만
    묻는다: 팝업은 그리는 말마다 물어 (한 번에 7ms 쯤) 누르고 있는 화살표 키를 따라가지 못했다"""
    if time.time() - _lang[0] > 1:
        _lang[:] = [time.time(), hivemux_i18n.norm(os.environ.get("HIVEMUX_LANG") or tmux("show", "-gqv", "@hivemux-lang").strip())]
    return _lang[1]


def forget_lang():
    """The language was just changed: ask again on the next word / 언어를 방금 바꿨다: 다음 말에서 다시 묻는다"""
    _lang[0] = 0.0


def tr(ko, en):
    return hivemux_i18n.tr(ko, en, lang())


# ── colors / 색 ──

TEXT, T2, T3 = (230, 233, 239), (154, 163, 178), (98, 106, 120)
ACC, OK, BAD, WARN = (90, 169, 255), (62, 207, 142), (240, 98, 98), (240, 180, 70)
SEL_BG, BG, RULE = (42, 47, 58), (30, 33, 40), (44, 48, 57)
BTN = SEL_BG
RST, BOLD = "\x1b[0m", "\x1b[1m"


def fg(c): return "\x1b[38;2;%d;%d;%dm" % c
def bg(c): return "\x1b[48;2;%d;%d;%dm" % c


# ── text width / 글자 폭 ──

def width(s):
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def cut(s, w):
    """Shorten from the right (…) to width w / 뒤를 줄여서(…) 폭 w 에 맞춘다"""
    if width(s) <= w:
        return s
    out = ""
    for c in s:
        if width(out) + width(c) > w - 1:
            break
        out += c
    return out + "…"


def cut_left(s, w):
    """Shorten from the left (…) to width w; the end of a path matters most
    앞을 줄여서(…) 폭 w 에 맞춘다. 경로는 끝부분이 중요하다"""
    if width(s) <= w:
        return s
    out = ""
    for c in reversed(s):
        if width(out) + width(c) > w - 1:
            break
        out = c + out
    return "…" + out


# ── drawing / 그리기 ──
# A popup drew each screen as "clear everything, then write it again" (ESC[2J), with the cursor shown: holding an
# arrow key redrew it some thirty times a second, so the list blinked and the cursor ran over it. frame() turns
# such a screen into one written over the last: no clearing first, each line's rest cleared as it ends, the rows
# jumped over and what is left below cleared after, the cursor hidden, and the whole of it in one synchronized
# update (tmux 3.8 shows it at once; a terminal that does not know it passes over it).
# 팝업은 화면마다 "전부 지우고 다시 쓰기" (ESC[2J) 로 그렸고 커서도 보였다: 화살표 키를 누르고 있으면 초당 30번쯤
# 다시 그려 목록이 깜빡이고 커서가 그 위를 돌아다녔다. frame() 은 그런 화면을 앞의 것 위에 덮어 쓰는 것으로 바꾼다:
# 먼저 지우지 않고, 줄이 끝날 때 그 줄의 나머지를, 건너뛴 줄과 아래 남은 것을 뒤에 지우고, 커서를 숨기고, 전체를
# 한 번의 동기화 갱신으로 (tmux 3.8 은 한 번에 보여 준다. 모르는 터미널은 그냥 넘어간다).

TOKENS = re.compile(r"(\x1b\[2J|\x1b\[H|\x1b\[\d+;\d+H|\r\n)")
CUP = re.compile(r"\x1b\[(\d+);\d+H")


def frame(s, back=None):
    """The screen s (it starts at ESC[H and may clear with ESC[2J) as written over the last one. back: the
    background to clear with, the popup's (BG) unless said
    화면 s (ESC[H 에서 시작하고 ESC[2J 로 지울 수 있다) 를 앞의 것 위에 덮어 쓰는 것으로. back: 지울 때의 바탕색,
    따로 말하지 않으면 팝업의 것 (BG)"""
    b = bg(BG) if back is None else back
    # no wrapping (ESC[?7l, on again when the popup gives the terminal back, Screen._off): a row longer than the
    # popup (keys at the foot, what is typed, in a narrow window) ran over into the next one, and on the last row
    # pushed the whole screen up a row each frame / 줄바꿈 없음 (ESC[?7l. 팝업이 터미널을 돌려줄 때 다시 켠다,
    # Screen._off): 팝업보다 긴 줄 (좁은 창에서 아래 키 안내, 친 글자) 이 다음 줄로 넘쳤고, 마지막 줄에서는 그릴
    # 때마다 화면 전체를 한 줄씩 밀어 올렸다
    out, row, seen = ["\x1b[?2026h\x1b[?25l\x1b[?7l"], 1, set()

    def first(r):
        # a row is cleared whole the first time this frame reaches it, before anything is written on it: a row can
        # jump to a later column (a value after its label, buttons), which left the last frame's letters and colours
        # in the gap / 이번 화면에서 처음 닿은 줄은 쓰기 전에 통째로 지운다: 같은 줄에서 뒤 칸으로 건너뛰는 줄 (이름
        # 뒤의 값, 버튼) 은 그 틈에 앞 화면의 글자와 색이 남았다
        if r not in seen:
            seen.add(r)
            out.append(f"\x1b[{r};1H{b}\x1b[2K")

    for t in TOKENS.split(s):
        if t == "\x1b[2J" or not t:
            continue
        if t == "\x1b[H":
            row = 1
            first(1)
        elif t == "\r\n":
            out.append(b + "\x1b[K" + t)
            row += 1
            first(row)
            continue
        else:
            m = CUP.fullmatch(t)
            if m:
                r = int(m.group(1))
                if r > row:         # the rest of this row and the rows in between / 이 줄의 나머지와 그 사이 줄
                    out.append(b + "\x1b[K")
                    for k in range(row + 1, r):
                        first(k)
                first(r)
                row = r
        out.append(t)
    out.append(b + "\x1b[K\x1b[J\x1b[?2026l")
    return "".join(out)


# ── keys and the terminal / 키와 터미널 ──

KEYS = re.compile(r"\x1b\[<\d+;\d+;\d+[Mm]|\x1b\[[0-9;]*[A-Za-z~]|\x1bO[A-Za-z]|\x1b|[\s\S]")


def keys(data):
    """What one read got, as keys and mouse events: a held arrow key comes several to a read
    한 번 읽은 것을 키와 마우스 이벤트로 나눈다: 누르고 있는 화살표 키는 한 번에 여러 개가 온다"""
    return KEYS.findall(data)


UNFINISHED = re.compile(rb"\x1b(\[[0-9;<]*|O)?$")


def read_keys(fd, n=1024):
    """keys() of what is there to read. A read can end inside a key (a burst of arrows cut after its ESC, which
    then closed the popup as Esc) or inside a letter (a Korean one, dropped): the rest is waited for a moment
    읽을 수 있는 것의 keys(). 읽은 것이 키 중간 (화살표 묶음이 ESC 뒤에서 잘려 Esc 로 팝업이 닫혔다) 이나 글자
    중간 (한글이 빠졌다) 에서 끝날 수 있다: 나머지를 잠깐 기다린다"""
    data = os.read(fd, max(n, 1024))
    for _ in range(8):
        try:
            data.decode()
            cut = False
        except UnicodeDecodeError as e:
            cut = e.reason == "unexpected end of data"
        if not (cut or UNFINISHED.search(data)) or not select.select([fd], [], [], .03)[0]:
            break
        more = os.read(fd, 1024)
        if not more:
            break
        data += more
    return keys(data.decode(errors="ignore"))


class Screen:
    """The popup's terminal: raw keys, no cursor, the mouse if asked. start() at the top, end() in the finally;
    pause() around a command that needs the plain terminal (a login, brew), resume() after
    팝업의 터미널: raw 키, 커서 없음, 원하면 마우스. 처음에 start(), finally 에서 end(). 보통 터미널이 필요한
    명령 (로그인, brew) 앞뒤로 pause(), resume()"""

    def __init__(self, mouse=False, out=None):
        self.fd, self.out, self.mouse, self.old = sys.stdin.fileno(), out or sys.stdout, mouse, None

    def _on(self):
        tty.setraw(self.fd)
        self.out.write("\x1b[?25l\x1b[?7l" + ("\x1b[?1000h\x1b[?1006h" if self.mouse else ""))
        self.out.flush()

    def _off(self, home=""):
        self.out.write(("\x1b[?1000l\x1b[?1006l" if self.mouse else "") + "\x1b[?2026l\x1b[?25h\x1b[?7h" + RST + home + "\x1b[2J")
        self.out.flush()
        termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old)

    def start(self):
        self.old = termios.tcgetattr(self.fd)
        self._on()
        return self

    def pause(self):
        self._off("\x1b[H")

    def resume(self):
        self._on()

    def end(self):
        if self.old is not None:
            self._off()
