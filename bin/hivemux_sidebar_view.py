"""Left tmux sidebar: Claude status board for every session.
tmux 왼쪽 사이드바: 모든 세션의 Claude 상태판.

Run by bin/hivemux-sidebar in the left pane of each window.
bin/hivemux-sidebar 가 각 창 왼쪽 칸에서 실행한다.
- one card per task, grouped by project (tmux session)
  프로젝트(세션)별로 묶어 작업마다 카드로 표시
- the task you are looking at is highlighted with ▶
  지금 보고 있는 작업은 밝은 카드 + ▶
- click or press 1-9 to jump; double/right click to rename; q or Esc returns focus
  클릭하거나 1-9 를 누르면 이동, 더블/오른쪽 클릭은 이름 바꾸기, q 나 Esc 는 원래 칸으로
"""
import errno, functools, os, queue, re, shlex, socket, select, shutil, signal, subprocess, sys, termios, threading, time, tty, unicodedata
import hivemux_i18n          # the screen's language, one place for every helper / 화면 언어, 모든 도우미가 한곳에서

# Ignore the redraw signal (SIGUSR1) first, so it cannot kill us before the handler is installed
# 바로 다시 그리기 신호(SIGUSR1)를 처리기 등록 전에 받아도 종료되지 않게 먼저 무시한다
signal.signal(signal.SIGUSR1, signal.SIG_IGN)

TMUX = shutil.which("tmux") or "/opt/homebrew/bin/tmux"


def _lang():
    """UI language: HIVEMUX_LANG > tmux @hivemux-lang (share/hivemux.tmux) > LANG / 화면 언어: HIVEMUX_LANG > tmux @hivemux-lang (share/hivemux.tmux) > LANG"""
    v = os.environ.get("HIVEMUX_LANG") or subprocess.run([TMUX, "show", "-gqv", "@hivemux-lang"],
                                                          capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip()
    return hivemux_i18n.norm(v)


LANG = _lang()


def tr(ko, en):
    return hivemux_i18n.tr(ko, en, LANG)
ME = os.environ.get("TMUX_PANE", "")
FRAME_LOG = os.environ.get("HIVEMUX_DEBUG_FRAMES", "")
if FRAME_LOG:
    with open(FRAME_LOG, "a") as _dbg:
        _dbg.write(f"{time.time():.4f} start\n")   # debugging the animation's pace: when each frame went out / 애니메이션 속도 확인용: 프레임마다 나간 시각
# render() reads and sets a few globals (the scroll, the buttons' places); the sidebar draws its own frame on the
# main thread and the resting sidebars' frames on a writer thread, so one render at a time
# render() 는 몇몇 전역 (스크롤, 버튼 자리) 을 읽고 쓴다. 자기 화면은 주 스레드에서, 쉬는 사이드바 화면은 쓰기
# 스레드에서 그리니 한 번에 하나만
RENDER_LOCK = threading.Lock()
# one writer on the terminal at a time: a notice from the poller thread (notify_changes) written into the middle of
# a frame broke its escape sequence, and the frame showed stray letters
# 터미널에는 한 번에 하나만 쓴다: 폴 스레드의 알림 (notify_changes) 이 화면 중간에 끼어 이스케이프를 끊었고, 화면에
# 엉뚱한 글자가 보였다
OUT_LOCK = threading.Lock()

# Its code changed (an update, an edit): a sidebar on screen starts again on it, keeping its last frame. Each one
# read the code when it started or woke, so windows showed old and new sidebars side by side (one that stayed on
# screen kept the old for days). Only once the files stay the same for a check and compile: a half-written file
# would crash it / 코드가 바뀌면 (업데이트, 수정) 화면의 사이드바는 마지막 화면을 둔 채 새 코드로 다시 시작한다.
# 사이드바마다 시작하거나 깨어날 때 코드를 읽어서, 창마다 옛 사이드바와 새 사이드바가 섞였다 (화면에 계속 있던 것은
# 며칠씩 옛 코드였다). 파일이 한 번 확인하는 동안 그대로이고 컴파일될 때만: 쓰다 만 파일이면 죽는다
CODE = [os.path.realpath(__file__), os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-sidebar-view")]


def code_sig():
    try:
        return tuple(os.stat(f).st_mtime_ns for f in CODE)
    except OSError:
        return None


CODE_SIG = [code_sig(), None]       # (started on, seen last check) / (시작할 때의 것, 지난 확인 때 본 것)


def code_changed():
    now = code_sig()
    seen, CODE_SIG[1] = CODE_SIG[1], now
    if now is None or now == CODE_SIG[0] or now != seen:
        return False
    try:
        for f in CODE:
            with open(f) as src:
                compile(src.read(), f, "exec")
    except (OSError, SyntaxError, ValueError):
        CODE_SIG[0] = now             # broken: not again until it changes / 망가짐: 다시 바뀔 때까지 시도하지 않는다
        return False
    return True
# a popup of this tmux server is open (bin/hivemux-rename, -open, -settings, hm --ask) / 이 tmux 서버의 팝업이 열려 있다
# open popups, one file each named by its opener's pid (bin/hivemux-modal pause_dir) / 열린 팝업. 연 쪽 pid 이름의 파일 하나씩
PAUSES = "/tmp/hivemux-pauses-%d-%s" % (os.getuid(), subprocess.run([TMUX, "display", "-p", "#{pid}"], capture_output=True, text=True,
                                                                    stdin=subprocess.DEVNULL).stdout.strip())


def paused():
    """A popup is open: one whose opener is alive (a dead one's mark is taken off)
    팝업이 열려 있다: 연 프로세스가 살아 있는 것 (죽은 것의 표시는 지운다)"""
    try:
        names = os.listdir(PAUSES)
    except OSError:
        return False
    for n in names:
        try:
            os.kill(int(n), 0)
            return True
        except PermissionError:
            return True
        except (ValueError, OSError):
            try:
                os.remove(os.path.join(PAUSES, n))
            except OSError:
                pass
    return False
ORDER_FILE = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "hivemux", "session-order")
GRIP = f"/tmp/hivemux-grip-{os.getuid()}"     # grip is being dragged (created by bin/hivemux-border) / 핸들을 끄는 중 (bin/hivemux-border 가 만든다)


# A hidden sidebar rests: it draws a last frame and turns into a small shell (REST_SH, about 1 MB instead
# of 9) that keeps the pane and its screen, until bin/hivemux-sidebar ensure wakes it with SIGUSR2 when its
# window comes on screen; the shell then turns back into the sidebar, so the pane never goes blank. Python
# only for the windows on screen. While it rests, one sidebar on screen draws its frame (paint_resting), so
# every hidden frame has one owner and is at most a poll old, whatever changed and whoever changed it.
# @hivemux-sidebar-rest: seconds hidden before resting (default 2, 0: never). @hivemux-rest on the pane
# says it rests.
# 숨은 사이드바는 쉰다: 마지막 화면을 그리고 작은 셸(REST_SH, 9MB 대신 약 1MB)로 바뀌어 칸과 화면을 그대로
# 둔다. 창이 화면에 나오면 bin/hivemux-sidebar ensure 가 SIGUSR2 로 깨우고, 셸은 다시 사이드바로 바뀐다. 그래서
# 칸이 비지 않는다. 파이썬은 화면에 나온 창에만 돈다. 쉬는 동안은 화면의 사이드바 하나가 그 화면을 그린다
# (paint_resting). 그래서 숨은 화면마다 주인이 하나이고, 무엇이 어디서 바뀌었든 한 번 읽는 주기보다 낡지
# 않는다. @hivemux-sidebar-rest: 쉬기 전 숨어 있는 초 (기본 2, 0: 안 쉼). 칸의 @hivemux-rest 는 쉬는 중이라는 표시.
# $0: this sidebar's command, $1: tmux. The mark is set only once the shell can take SIGUSR2; if the
# window came on screen meanwhile, it wakes by itself. Waking ignores SIGUSR2 first: two hooks can wake
# it at once, and the ignore lasts into Python (the launcher ignores it too).
# $0: 이 사이드바의 명령, $1: tmux. 표시는 셸이 SIGUSR2 를 받을 수 있게 된 뒤에 단다. 그사이 창이 화면에
# 나왔으면 스스로 깬다. 깨어날 때는 먼저 SIGUSR2 를 무시한다: 훅 둘이 한꺼번에 깨울 수 있고, 무시는
# 파이썬까지 이어진다 (실행 파일도 무시한다).
# The trap passes "$@" on: a function has its own $1, so a bare `trap wake` ran "" instead of tmux, the mark
# stayed on a sidebar that was awake, no visible sidebar counted as live in paint_resting, and resting frames
# grew old (the window you went to showed idle cards as running for a moment)
# 트랩은 "$@" 를 넘긴다: 함수의 $1 은 따로라서 그냥 `trap wake` 는 tmux 대신 "" 를 실행했다. 깨어난 사이드바에
# 표시가 남아 paint_resting 이 보이는 사이드바를 하나도 살아 있다고 보지 않았고, 쉬는 화면이 낡았다
# (옮겨 간 창에서 대기 카드가 잠깐 작업 중으로 보였다)
# $2: the log. A key (Ctrl+C) does not end it; TERM, or HUP while its pane stays (closing a window sends HUP
# too), is written down: a sidebar that went away and came back left no trace before
# $2: 기록 파일. 키 (Ctrl+C) 로는 끝나지 않는다. TERM, 또는 칸이 남아 있는데 온 HUP (창을 닫아도 HUP 이 온다)
# 은 적어 둔다: 사이드바가 사라졌다 다시 생겨도 전에는 흔적이 없었다
REST_SH = """trap '' USR1 INT QUIT
ended() { printf '%s %s\\n  the resting sidebar ended (%s)\\n\\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$TMUX_PANE" "$3" >> "$2"; exit 1; }
trap 'ended "$@" TERM' TERM
trap '"$1" list-panes -t "$TMUX_PANE" >/dev/null 2>&1 && [ -z "$("$1" show -pqv -t "$TMUX_PANE" @hivemux-respawn)" ] && ended "$@" HUP; exit 1' HUP
wake() { trap '' USR2; "$1" set -pu -t "$TMUX_PANE" @hivemux-rest; export HIVEMUX_SIDEBAR_RESUMED=1; exec "$0"; }
trap 'wake "$@"' USR2
"$1" set -p -t "$TMUX_PANE" @hivemux-rest 1
case "$("$1" display -p -t "$TMUX_PANE" '#{window_active} #{session_attached}')" in "1 "[1-9]*) wake "$@" ;; esac
while :; do read -r _ || sleep 1; done"""
def tcset(fd, attrs):
    """termios.tcsetattr, again when a signal cuts it short (EINTR ended the sidebar: sidebar-errors.log)
    termios.tcsetattr. 신호가 끊으면 다시 (EINTR 로 사이드바가 끝났다: sidebar-errors.log)"""
    for _ in range(5):
        try:
            return termios.tcsetattr(fd, termios.TCSADRAIN, attrs)
        except termios.error as e:
            if e.args[0] != errno.EINTR:
                raise


WAKE_R, WAKE_W = os.pipe()          # SIGUSR1 -> wakes select() via this pipe / SIGUSR1 -> 이 파이프로 select() 를 깨운다
os.set_blocking(WAKE_R, False)
os.set_blocking(WAKE_W, False)
US = "\x1f"
FIELDS = ["pane_id", "session_name", "window_index", "window_name", "@claude_state",
          "@claude_state_at", "@claude_session", "window_id", "pane_active", "pane_last",
          "window_active", "session_attached", "pane_title", "@claude_title", "@claude_name", "pane_current_command",
          "@hivemux-closing", "@claude_wait", "@claude_touched", "@claude_bg", "@claude_offwork", "pane_index",
          "pane_tty", "pane_width", "pane_height", "@hivemux-rest", "@claude_ctx", "@hivemux-handoff", "@hivemux-rolename", "@hivemux-team", "@hivemux-roleorder", "pane_pid", "@hivemux-quiet",
          "@claude_bg_what", "@claude_bg_cpu"]
# a shell in front means Claude has quit there (its SessionEnd hook comes a second or two later, or never)
# 칸 앞에 셸이 있으면 그 Claude 는 끝났다 (SessionEnd 훅은 1~2초 늦게 오거나 안 온다)
SHELLS = {"zsh", "bash", "fish", "sh", "dash", "tcsh", "ksh", "login"}

@functools.lru_cache(maxsize=4096)
def cwidth(c):
    """Cell width of one character (cached) / 글자 하나의 칸 폭 (캐시)"""
    return 0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1


@functools.lru_cache(maxsize=4096)
def width(s):
    return sum(cwidth(c) for c in s)


@functools.lru_cache(maxsize=1024)
def fit(s, w):
    n = 0
    for i, c in enumerate(s):
        n += cwidth(c)
        if n > w:
            out = s[:i - 1] + "…" if i else ""
            return out + " " * max(0, w - width(out))
    return s + " " * (w - n)


def tmux(*a):
    # never the pane's terminal as its stdin: a tmux child reading it could take a click's bytes from the sidebar
    # 칸의 터미널을 stdin 으로 주지 않는다: 그것을 읽는 tmux 자식이 사이드바의 클릭 바이트를 가져갈 수 있다
    out = subprocess.run([TMUX, *a], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout
    # some tmux versions (3.4) print a control character in a format as an escape ("\037"): put it back
    # 어떤 tmux (3.4) 는 형식 안의 제어 문자를 이스케이프("\037")로 내보낸다: 되돌린다
    return out.replace("\\037", "\x1f") if any("\x1f" in x for x in a) else out


def age(at, now):
    try:
        s = max(0, now - int(at))
    except ValueError:
        return ""
    if s < 60:
        return f"{s}s"
    if s < 3600:
        return f"{s // 60}m"
    return f"{s // 3600}h{(s % 3600) // 60:02d}"



# ── Design tokens (24-bit color) / 디자인 토큰 (24비트 색) ──────────────
# muted: a soft gold for waiting, slate blue for work, sage for done; the text in three greys
# 차분하게: 기다림은 옅은 금색, 작업은 슬레이트 블루, 완료는 세이지. 글씨는 회색 세 단계
C = {
    "bg":      (21, 23, 27),     # sidebar background / 사이드바 바탕
    "card_hi": (38, 42, 49),     # badges, menu / 배지, 메뉴
    "rule":    (38, 42, 49),     # divider / 구분선
    "text":    (217, 220, 227),  # text / 본문
    "text2":   (160, 166, 177),  # secondary text / 보조
    "text3":   (115, 122, 134),  # dim text / 흐림
    "run":     (110, 170, 240),
    "run_hi":  (190, 210, 235),
    "glow":    (54, 92, 140),     # band of light over running cards / 작업 중 카드를 지나는 빛 띠
    "wait":    (232, 165, 62),
    "wait_bg": (45, 37, 21),
    "wait_hi": (64, 50, 24),
    "run_bg_sel":  (42, 66, 100),  # the drag and update badges / 끌기, 업데이트 배지
    "shell":   (128, 150, 184),  # waiting on a background shell, not working / 배경 셸을 기다림, 작업 중 아님
    "done":    (100, 200, 150),
    "idle":    (98, 105, 117),
    "home":    (156, 147, 191),  # clocked out, at home (bin/hivemux-shift) / 퇴근해서 집에 감
    "drop":    (36, 52, 78),     # drop target while dragging / 끄는 중 놓을 자리
    "tile":    (28, 31, 37),     # a project's tile / 프로젝트 판
    "tile_head": (40, 44, 52),   # the band of its name / 이름 띠
    "foot":    (16, 17, 21),     # the strip at the foot: usage, keys / 아래 띠: 사용량, 키
    "cur":     (54, 64, 82),     # this window's Claude / 이 창의 Claude
    "guide":   (92, 99, 112),    # the line before a team's roles / 팀 역할 앞의 세로 줄
    "star":    (226, 190, 110),  # the lead's star / 리드 별
    "remote":  (156, 147, 191),  # "viewed from another Mac" note (the status line's ⇄ badge) / 원격 화면 안내 (상태줄 ⇄ 표시)
    # the right-click menu: navy with a blue edge, not the grey of the cards and tiles under it, which it was lost among
    # 오른쪽 클릭 메뉴: 남색 바탕에 파란 테두리. 아래 카드·판과 같은 회색이라 그 사이에서 헷갈렸다
    "menu":      (27, 36, 56),
    "menu_edge": (90, 150, 230),
    "menu_rule": (52, 70, 102),
    "menu_sel":  (54, 96, 160),
}
STATE_TEXT = {"wait": tr("입력 필요", "needs input"), "run": tr("작업 중", "running"), "shell": tr("셸 기다림", "on a shell"),
              "done": tr("완료", "done"), "idle": tr("대기", "idle"),
              "home": tr("퇴근 · 오른쪽 클릭으로 출근", "home · right-click to clock in")}
# small marks that sit on the text line / 글자 줄에 앉는 작은 기호
STATE_ICON = {"wait": "●", "run": "⋯", "shell": "◌", "done": "✓", "idle": "◦", "home": "◦"}
# the marks fuller, brighter than their state's text and bold: small and muted, they got lost in the line
# 기호는 꽉 차게, 상태 글씨보다 밝고 굵게: 작고 흐려서 줄 안에 묻혔다
MARK_COLOR = {"wait": (255, 180, 50), "run": (110, 182, 255), "shell": (140, 164, 200), "done": (80, 222, 150)}
LOGO_BARS = [(90, 169, 255), (245, 165, 36), (62, 207, 142)]   # the logo's bars / 로고의 막대 (docs/logo)
# Themes (@hivemux-theme, Settings; read when the sidebar starts). graphite: grey tiles, colour only for the states.
# prism: the same layout in the colours of old, each project's tile in its own colour, brighter states
# 테마 (@hivemux-theme, 설정. 사이드바가 시작할 때 읽는다). graphite: 회색 판, 색은 상태에만.
# prism: 같은 배치에 예전 색: 프로젝트마다 제 색의 판, 더 밝은 상태 색
THEME = os.environ.get("HIVEMUX_THEME") or subprocess.run([TMUX, "show", "-gqv", "@hivemux-theme"],
                                                          capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip() or "graphite"
# project colours (fixed by a hash of the name), prism only / 프로젝트 색 (이름 해시로 고정), prism 에서만
PROJECT_HUES = [(167, 139, 250), (244, 114, 182), (45, 212, 191), (251, 146, 60),
                (96, 165, 250), (163, 230, 53), (250, 204, 21), (232, 121, 249)]
if THEME == "prism":
    C.update({"bg": (22, 24, 29), "text": (230, 233, 239), "text2": (154, 163, 178), "text3": (98, 106, 120),
              "run": (90, 169, 255), "wait": (245, 165, 36), "done": (62, 207, 142), "home": (132, 126, 206),
              "wait_hi": (88, 64, 18), "rule": (44, 48, 57), "card_hi": (42, 47, 58), "star": (250, 204, 21)})
    MARK_COLOR = {"wait": (255, 176, 40), "run": (100, 178, 255), "shell": (140, 164, 200), "done": (62, 220, 150)}


def hue_of(name):
    return PROJECT_HUES[sum(ord(c) for c in name) % len(PROJECT_HUES)]
# why a pane waits (@claude_wait from bin/hivemux-hook: "<kind>\t<tool>\t<text>") / 칸이 기다리는 이유
WHY_TEXT = {"approve": tr("승인", "approve"), "plan": tr("계획 승인", "plan"), "ask": tr("질문", "question"),
            "input": tr("입력", "input"), "error": tr("오류", "error")}


def state_line(p, st):
    """The card's second line: the state, with why it waits (and the line about it: a command's description,
    a file, the question) or how many files a finished turn changed
    카드 둘째 줄: 상태, 그리고 기다리는 이유 (와 그 한 줄: 명령 설명, 파일, 질문) 또는 끝난 턴이 고친 파일 수"""
    if p.get("@claude_offwork") and st in ("run", "wait"):   # clocked out, works on until done / 퇴근했지만 끝날 때까지 일한다
        return state_line(dict(p, **{"@claude_offwork": ""}), st) + tr(" · 야근 후 퇴근", " · overtime")
    if st == "wait" and p.get("@claude_wait"):
        kind, tool, text = (p["@claude_wait"].split("\t") + ["", "", ""])[:3]
        if kind in WHY_TEXT:
            if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                text = os.path.basename(text)
            return f"{WHY_TEXT[kind]} · {text}" if text else WHY_TEXT[kind]
    bg = [int(x) for x in p.get("@claude_bg", "").split() if x.isdigit()] + [0, 0]
    if st == "run" and (bg[0] or bg[1]):
        # the turn ended, its background agents or shells work on / 턴은 끝났고 배경 에이전트나 셸이 일한다
        a, sh = bg[0], bg[1]
        if a and sh:
            return tr(f"에이전트 {a}개 · 셸 {sh}개 실행 중", f"{a} agent{'s' if a > 1 else ''}, {sh} shell{'s' if sh > 1 else ''} running")
        if a:
            return tr(f"에이전트 {a}개 실행 중", f"{a} agent" + ("s" if a > 1 else "") + " running")
        return tr(f"셸 {sh}개 기다림", f"waiting on {sh} shell" + ("s" if sh > 1 else "")) + " · " + bg_text(p, int(time.time()))
    if st == "done":
        n = len([f for f in p.get("@claude_touched", "").split("\t") if f])
        out = STATE_TEXT[st] + (tr(f" · 파일 {n}개", f" · {n} file" + ("s" if n > 1 else "")) if n else "")
        # shells left that went quiet (track_bg_shells) / 조용해진 채 남은 셸
        return out + (" · " + left_text(p) if p.get("@claude_bg_cpu") else "")
    return STATE_TEXT[st]


def left_text(p):
    """A done card's line about the shells left behind: "shell left · quiet 2h05 · npm run dev"
    완료 카드의 남은 셸 줄: "남은 셸 · 조용함 2h05 · npm run dev" """
    return tr("남은 셸 · ", "shell left · ") + bg_text(p, int(time.time()))


def look_of(p):
    """The state a card shows: as the pane's, but a turn over with only background shells left is "shell"
    카드가 보여 주는 상태: 칸의 것과 같되, 턴이 끝나고 배경 셸만 남았으면 "shell" """
    st = p["@claude_state"]
    return "shell" if st == "run" and bg_only(p) else st if st in STATE_TEXT else "idle"

FRAME = 0
NOW_T = 0.0      # animation clock (seconds); motion is time-based so frame rate only changes smoothness
                 # 애니메이션 시계(초). 시간 기준이라 프레임 수는 부드러움만 바꾼다
TICK = 1 / 15    # animation frame interval (15 fps; the spinner steps 10 times a second) / 애니메이션 프레임 간격(초당 15. 스피너는 10걸음)
# where the spinners of the last render are: [(row, column, background, colour, bold)], 0-based. Between changes only these
# cells are drawn: the whole list, 50 cards of it, was made again for every frame
# 마지막 render 의 스피너 자리: [(줄, 열, 바탕, 색, 굵게)], 0부터. 바뀐 것이 없는 동안은 이 칸만 그린다. 전에는 프레임마다
# 카드 50장짜리 목록 전체를 다시 만들었다
SPOTS = []
# the running cards' rows, for the band of light: [(row, column, cells, background)]; a frame draws the cells whose
# brightness (one of GLOW_STEPS) changed, not the card
# 빛 띠가 지나갈 작업 중 카드의 줄: [(줄, 열, 칸들, 바탕)]. 프레임마다 카드가 아니라 밝기 (GLOW_STEPS 단계) 가 바뀐 칸만 그린다
GLOWS = []
GLOW_STEPS, GLOW_R = 5, 3.2
SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
ANIM = True
REST = 2.0                           # see REST_SH / REST_SH 참고
# Card or project being dragged: {"kind": "card"|"group", "src": pane|session, "over": pane|session|None}
# 끄는 중인 카드나 프로젝트: {"kind": "card"|"group", "src": 칸|세션, "over": 칸|세션|None}
DRAG = None
# Rows scrolled off the top of the project list (mouse wheel), and the pane whose card the
# list last scrolled to; a new sidebar starts scrolled to its own card
# 프로젝트 목록이 위로 넘어간 줄 수 (마우스 휠), 그리고 마지막으로 맞춰 보인 카드의 칸.
# 새 사이드바는 자기 카드가 보이게 시작한다
SCROLL, SCROLL_TO = 0, None
BOX_MIN, COL_GAP = 30, 2   # narrowest project tile, columns between tiles / 판 최소 폭, 판 사이 칸
# Right-click menu while open: {"rows": [(label, key, action) | None], "y": row, "sel": index, "title", "at": {row: index}}
# 열려 있는 오른쪽 클릭 메뉴: {"rows": [(이름, 키, 동작) | None], "y": 줄, "sel": 고른 번호, "title", "at": {줄: 번호}}
MENU = None
REMOTE_MAC = None   # a screen from another Mac is attached, to any window: its name, or "" / 다른 Mac 화면이 붙어 있음 (어느 창이든): 그 이름 또는 ""
OFFICE_BTN = None   # (row, first column, end column) of the bee office button / 벌 사무실 버튼의 (줄, 첫 열, 끝 열)
SHIFT_BTN = None    # row of "clocked out · clock in" / "퇴근 중 · 출근하기" 줄
SHIFT_FILE = os.path.join(os.path.dirname(ORDER_FILE), "shift")
_shift = [None, False]


def clocked_out():
    """Clocked out (bin/hivemux-shift), read again only when the file changes / 퇴근 중인지. 파일이 바뀔 때만 다시 읽는다"""
    try:
        m = os.stat(SHIFT_FILE).st_mtime
    except OSError:
        return False
    if m != _shift[0]:
        try:
            with open(SHIFT_FILE) as f:
                _shift[:] = [m, f.read().split()[:1] == ["off"]]
        except OSError:
            _shift[:] = [m, False]
    return _shift[1]
# A newer hivemux (bin/hivemux-update leaves it there; Settings → Updates off: none). The sidebars also ask it to look
# now and then: once a day, and with automatic updates on, at a quiet moment
# 더 새 hivemux (bin/hivemux-update 가 남긴다. 설정 → 업데이트가 끔이면 없다). 사이드바가 가끔 확인도 시킨다:
# 하루에 한 번, 자동 업데이트면 조용한 때
UPDATE_NEW = os.path.join(os.path.dirname(ORDER_FILE), "update-new")
UPDATE_BTN = None    # row of the "update" line / "업데이트" 줄
_update = [None, ""]
_update_tick = [0.0]
# Usage stats, feedback and error reports (bin/hivemux-telemetry): the line under the keys shows the last sidebar error
# to report, else the usage stats notice until it is answered
# 사용 통계, 피드백, 오류 보고 (bin/hivemux-telemetry): 키 아래 줄에 보고할 마지막 사이드바 오류를, 없으면 답할 때까지
# 사용 통계 안내를 보인다
DATA_DIR = os.path.dirname(ORDER_FILE)
ERROR_REPORT = os.path.join(DATA_DIR, "error-report")
USAGE_FILE = os.path.join(DATA_DIR, "usage-stats")
COUNTS_FILE = os.path.join(DATA_DIR, "usage-counts")
NOTE_BTN = None      # (row, "error" | "stats") of that line / 그 줄의 (줄, "error" | "stats")


LIMITS = os.path.join(os.path.dirname(ORDER_FILE), "limits")
_limits = [0.0, []]


def week_limits():
    """[(account, week % used or None, five hours % used or None)] the Claudes reported (share/claude-mod:
    <data>/limits/<account>.tsv), for every login account (API key accounts have no limit), the default first; a
    window that has reset since counts as 0, a reading older than a week as none. Read again every five seconds
    Claude 들이 알려 온 계정별 주간, 5시간 한도 사용률 (share/claude-mod: <data>/limits/<계정>.tsv). 로그인 계정 모두
    (API 키 계정은 한도가 없다), 기본 계정이 먼저. 그 뒤로 초기화된 창은 0, 일주일보다 오래된 값은 없음. 5초마다 읽는다"""
    import datetime
    now = time.time()
    if now - _limits[0] < 5:
        return _limits[1]
    accounts = os.path.join(os.path.dirname(LIMITS), "accounts")
    try:
        names = [n for n in sorted(os.listdir(accounts)) if os.path.isdir(os.path.join(accounts, n))
                 and not os.path.exists(os.path.join(accounts, n, "api-key"))]
    except OSError:
        names = []
    try:
        names += [f[:-4] for f in os.listdir(LIMITS) if f.endswith(".tsv") and f[:-4] not in names]
    except OSError:
        pass
    rows = []
    for name in ["default"] + sorted(set(names) - {"default"}):
        try:
            with open(os.path.join(LIMITS, name + ".tsv")) as fh:
                row = (fh.readline().rstrip("\n").split("\t") + [""] * 5)[:5]
        except OSError:
            row = [""] * 5
        got = []
        for used, resets in ((row[0], row[1]), (row[2], row[3])):
            try:
                pct = float(used)
            except ValueError:
                pct = None
            if pct is not None and (not row[4].isdigit() or now - int(row[4]) > 8 * 86400):
                pct = None
            try:
                if pct is not None and resets and datetime.datetime.fromisoformat(resets.replace("Z", "+00:00")).timestamp() < now:
                    pct = 0.0
            except ValueError:
                pass
            got.append(pct)
        rows.append((name, *got))
    # only the default account and nothing known: no rows / 기본 계정 하나에 아는 것이 없으면 줄을 두지 않는다
    if len(rows) == 1 and rows[0][1] is None and rows[0][2] is None:
        rows = []
    _limits[:] = [now, rows]
    return rows


def limit_bar(ln, pct, n, bg=None):
    """A thin bar of n cells, pct full, on bg, at the middle of the line like the text beside it (▂ sat at its
    bottom); rows under each other stay apart / bg 위의 n 칸 가는 막대. 옆 글자처럼 줄 가운데에 (▂ 는 아래에 붙었다).
    위아래 줄이 붙지 않는다"""
    col = C["wait"] if pct >= 70 else C["run"]
    full = round(max(0.0, min(100.0, pct)) * n / 100)
    ln.put("━" * full, col, bg).put("━" * (n - full), C["guide"], bg)
    return ln


def update_new():
    """The newer version, read again only when the file changes / 더 새 버전. 파일이 바뀔 때만 다시 읽는다"""
    try:
        m = os.stat(UPDATE_NEW).st_mtime
    except OSError:
        return ""
    if m != _update[0]:
        try:
            with open(UPDATE_NEW) as f:
                _update[:] = [m, f.read().strip()]
        except OSError:
            _update[:] = [m, ""]
    return _update[1]


def no_track():
    """DO_NOT_TRACK / HIVEMUX_NO_TELEMETRY (the sidebar has tmux's global environment) / (사이드바는 tmux 전역 환경을 받는다)"""
    return any(os.environ.get(k, "").strip().lower() not in ("", "0", "false", "no") for k in ("DO_NOT_TRACK", "HIVEMUX_NO_TELEMETRY"))


def note_line():
    """"error": a sidebar error to report; "stats": the usage stats question, not answered yet; else ""
    "error": 보고할 사이드바 오류, "stats": 아직 답하지 않은 사용 통계 질문, 아니면 """""
    if os.path.exists(ERROR_REPORT):
        return "error"
    if not os.path.exists(USAGE_FILE) and not no_track():
        return "stats"
    return ""


def use(name):
    """One use of a feature (menu.card.r), written only when you said yes to the feature counts; bin/hivemux-telemetry
    sends how many of each, once a day / 기능을 한 번 씀. 기능별 횟수에 동의했을 때만 적는다. 하루 한 번
    bin/hivemux-telemetry 가 이름별 횟수를 보낸다"""
    try:
        if no_track() or open(USAGE_FILE).read().strip() != "on":
            return
        if os.path.exists(COUNTS_FILE) and os.path.getsize(COUNTS_FILE) > 256 * 1024:
            return
        with open(COUNTS_FILE, "a") as f:
            f.write(name + "\n")
    except OSError:
        pass


def update_tick():
    """Every 5 minutes, have bin/hivemux-update look if it is due (it keeps to once a day, one at a time), and
    bin/hivemux-telemetry send the day's ping if it has not yet
    5분마다 bin/hivemux-update 에게 때가 됐으면 확인하게 한다 (하루에 한 번, 한 번에 하나는 그쪽이 지킨다).
    bin/hivemux-telemetry 에게는 오늘 핑을 아직 안 보냈으면 보내게 한다"""
    now = time.time()
    if now - _update_tick[0] < 300:
        return
    _update_tick[0] = now
    data = os.path.dirname(ORDER_FILE)
    try:
        sent = open(os.path.join(data, "telemetry-day")).read().strip() == time.strftime("%Y-%m-%d")
    except OSError:
        sent = False
    if not sent and not no_track() and os.path.exists(os.path.join(data, "telemetry-noticed")):
        subprocess.Popen([os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-telemetry"), "tick"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        due = now - os.stat(os.path.join(data, "update-check")).st_mtime > 72000
    except OSError:
        due = True
    try:
        auto = open(os.path.join(data, "update")).read().strip() == "auto"
    except OSError:
        auto = False
    if due or (auto and update_new()):
        subprocess.Popen([os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-update"), "tick"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


OFFWORK_FILE = os.path.join(os.path.dirname(ORDER_FILE), "offwork.tsv")
_offwork = [None, []]


def offwork_rows():
    """offwork.tsv (bin/hivemux-shift): "<pane> <target> <session id> <cwd> <tmux pid> <bee>" per Claude clocked
    out, read again only when the file changes / 퇴근한 Claude 목록. 파일이 바뀔 때만 다시 읽는다"""
    try:
        m = os.stat(OFFWORK_FILE).st_mtime
    except OSError:
        return []
    if m != _offwork[0]:
        try:
            with open(OFFWORK_FILE, errors="replace") as f:
                _offwork[:] = [m, [r for r in (l.rstrip("\n").split("\t") for l in f) if len(r) == 6]]
        except OSError:
            _offwork[:] = [m, []]
    return _offwork[1]


_server = []


def home_cards(panes):
    """Claudes clocked out and home: their panes (a shell in front), as dimmed cards. A click does nothing
    (one landed on a card by mistake while picking a project); the right-click menu clocks in.
    The pane by its id while the same tmux runs; after a reboot by its place (as bin/hivemux-shift does)
    퇴근해서 집에 간 Claude: 그 칸 (앞에 셸) 을 흐린 카드로. 클릭해도 아무 일 없다 (프로젝트를 고르다 카드를 잘못
    눌렀다). 출근은 오른쪽 클릭 메뉴에서. 같은 tmux 가 도는 동안은 칸 id 로, 재부팅 뒤에는 자리로 (bin/hivemux-shift 와 같다)"""
    rows = offwork_rows()
    if not rows:
        return []
    if not _server:
        _server.append(tmux("display", "-p", "#{pid}").strip())
    by_id = {p["pane_id"]: p for p in panes}
    by_place = {f'{p["session_name"]}:{p["window_index"]}.{p["pane_index"]}': p for p in panes}
    out, seen = [], set()
    for pane, target, _sid, _cwd, srv, bee in rows:
        p = (by_id.get(pane) if srv == _server[0] else None) or by_place.get(target)
        if not p or p["pane_id"] in seen or p["pane_current_command"].lstrip("-") not in SHELLS:
            continue
        seen.add(p["pane_id"])
        name = bee.rsplit("/", 1)[-1] if bee != "-" else ""
        out.append(dict(p, **{"@claude_state": "home", "@claude_state_at": "",
                              "@claude_name": p["@claude_name"] or p["@claude_title"] or (name if name != "claude" else "")}))
    return out


PENDING = None      # menu action to run once the closed menu is off the screen / 닫힌 메뉴가 화면에서 지워진 뒤 실행할 동작


@functools.lru_cache(maxsize=4096)
def sgr(bg, fg, bold=False):
    # bold may be (bold, colour): also underline the cell in that colour (a thin line under a card)
    # bold 가 (굵게, 색) 이면 그 색 밑줄도 긋는다 (카드 아래 가는 선)
    ul = ""
    if isinstance(bold, tuple):
        bold, c = bold
        ul = ";4;58;2;%d;%d;%d" % c
    return "\x1b[0;48;2;%d;%d;%d;38;2;%d;%d;%d%s%sm" % (*bg, *fg, ";1" if bold else "", ul)


@functools.lru_cache(maxsize=4096)
def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def glow_levels(n, t):
    """The band of light over a card n columns wide at time t: the brightness of each column. It crosses at 11 columns a
    second, then rests a moment / t 초에 폭 n 인 카드를 지나는 빛 띠: 열마다의 밝기. 초당 11칸으로 지나가고 잠깐 쉰다"""
    pos = t * 11.0 % (n + 30) - 6
    return tuple(int(GLOW_STEPS * 2.718 ** (-((x - pos) / GLOW_R) ** 2) + .5) for x in range(n))


class Motion:
    """What moves between two renders: the spinners and the band of light, drawn cell by cell over the frame
    두 render 사이에 움직이는 것: 스피너와 빛 띠. 화면 위에 칸 단위로 그린다"""

    def __init__(self):
        self.spots, self.glows, self.step, self.lit, self.fresh = [], [], -1, (), False

    def take(self, covered):
        """Right after a render; True when the frame has to be drawn whole, or a band would stay where a card was
        (covered: the menu lies over the cards) / render 바로 뒤에. 화면을 통째로 그려야 하면 True: 아니면 카드가 있던
        자리에 띠가 남는다 (covered: 메뉴가 카드를 덮음)"""
        spots, glows = ([], []) if covered else (list(SPOTS), list(GLOWS))
        moved = any(self.lit) and [g[:2] for g in glows] != [g[:2] for g in self.glows]
        self.spots, self.glows, self.fresh = spots, glows, True
        if moved:
            self.lit = ()
        return moved

    def frame(self, t):
        step = int(t * 10) % len(SPIN)
        n = sum(cwidth(c[0]) for c in self.glows[0][2]) if self.glows else 0
        was, now = (self.lit if len(self.lit) == n else (0,) * n), glow_levels(n, t)
        icons, out = {(y, x) for y, x, *_ in self.spots}, []
        if self.fresh and any(now) or was != now:
            for y, x, cells, bg in self.glows:
                col, at, look = 0, -1, None
                for ch, _, fg, b in cells:
                    w = cwidth(ch)
                    if (now[col] != was[col] or self.fresh and now[col]) and (y, x + col) not in icons:
                        k = mix(bg, C["glow"], now[col] / GLOW_STEPS), fg, b
                        out.append(("" if at == col else f"\x1b[{y + 1};{x + col + 1}H") + ("" if look == k else sgr(*k)) + ch)
                        at, look = col + w, k
                    col += w
        if step != self.step or self.fresh or n and now[1] != was[1]:
            out += [f"\x1b[{y + 1};{x + 1}H{sgr(mix(bg, C['glow'], now[1] / GLOW_STEPS if n else 0), fg, b)}{SPIN[step]}" for y, x, bg, fg, b in self.spots]
        self.step, self.lit, self.fresh = step, now, False
        return "".join(out) + "\x1b[0m" if out else ""


PANES = []      # the panes of the last snapshot (see paint_resting) / 마지막 스냅숏의 칸들 (paint_resting 참고)


def snapshot():
    global PANES
    fmt = US.join("#{%s}" % f for f in FIELDS)
    panes = [dict(zip(FIELDS, l.split(US))) for l in tmux("list-panes", "-a", "-F", fmt).splitlines()]
    PANES = [p for p in panes if len(p) == len(FIELDS)]
    return view(PANES, ME)


def view(panes, me_id):
    """What the sidebar in pane me_id shows, from the panes of a snapshot
    me_id 칸의 사이드바가 보여 줄 것 (스냅숏의 칸들에서)"""
    me = next((p for p in panes if p["pane_id"] == me_id), None)
    if not me:
        return None
    # a project about to close (bin/hivemux-close-project-ui) is left out before it goes, so no screen shows it
    # 곧 닫힐 프로젝트 (bin/hivemux-close-project-ui)는 닫히기 전에 빼서, 어느 화면에도 보이지 않게 한다
    closing = me["@hivemux-closing"]
    if closing:
        panes = [p for p in panes if p["session_name"] != closing or p["pane_id"] == me_id]
    mywin = [p for p in panes if p["window_id"] == me["window_id"] and p["pane_id"] != me_id]
    act = next((p for p in mywin if p["pane_active"] == "1"), None) or \
        next((p for p in mywin if p["pane_last"] == "1"), None) or (mywin[0] if mywin else None)
    current = act["pane_id"] if act else ""
    visible = me["window_active"] == "1" and me["session_attached"] not in ("", "0")
    # a Claude whose start hook never got to set a state (a busy Mac) still shows, as resting
    # 시작 훅이 상태를 적지 못한 Claude (바쁜 맥) 도 쉬는 것으로 보인다
    for p in panes:
        if p["@claude_session"] and not p["@claude_state"] and p["pane_current_command"] == "claude":
            p["@claude_state"] = "idle"
    items = [p for p in panes if p["@claude_session"] and p["@claude_state"]
             and p["pane_current_command"].lstrip("-") not in SHELLS]
    # project order from the session-order file (bin/hivemux-order), then tmux order (name, window index)
    # 프로젝트 순서는 session-order 파일(bin/hivemux-order), 그다음 tmux 순서(이름, 창 번호)
    rank = {}
    try:
        with open(ORDER_FILE) as f:
            for l in f:
                rank.setdefault(l.rstrip("\n"), len(rank))
    except OSError:
        pass
    items = [p for _, p in sorted(enumerate(items), key=lambda e: (rank.get(e[1]["session_name"], len(rank)), e[0]))]
    # every project (session), also one with no Claude left (only shells): (name, windows, a pane to go to)
    # 모든 프로젝트(세션). Claude 가 없고 셸만 남은 것도: (이름, 창 수, 이동할 칸)
    work = [p for p in panes if p["pane_title"] != "hivemux-sidebar" and p["window_name"] != "·"]
    names = list(dict.fromkeys(p["session_name"] for p in panes))
    names.sort(key=lambda s: rank.get(s, len(rank)))
    sessions = [(s, len({p["window_id"] for p in work if p["session_name"] == s}),
                 next((p["pane_id"] for p in work if p["session_name"] == s and p["pane_active"] == "1"), "")
                 or next((p["pane_id"] for p in work if p["session_name"] == s), "")) for s in names]
    return items, current, visible, me["session_name"], sessions, home_cards(panes)



HOST_RE = re.compile(r"^[^@\s]+@[^:\s]+:")
LEAD_RE = re.compile(r"^[^\w가-힣]+")


def task_name(p):
    """Task name: a team role's name (bin/hivemux-team, "⭐ " for the lead) > name set in the sidebar > terminal title
    sent by Claude > -n name > window name. / 작업 이름: 팀 역할 이름 (bin/hivemux-team, 리드는 "★ ") > 사이드바에서 바꾼
    이름 > Claude가 보낸 터미널 제목 > -n 이름 > 창 이름."""
    if p.get("@hivemux-rolename"):
        return p["@hivemux-rolename"]
    if p.get("@claude_name"):
        return p["@claude_name"]
    t = LEAD_RE.sub("", p.get("pane_title", "")).strip()
    host = socket.gethostname()
    if t and not HOST_RE.match(p.get("pane_title", "")) and t not in (host, host.split(".")[0]) \
            and t.lower() not in ("claude code", "claude"):
        return t
    if p.get("@claude_title"):
        return p["@claude_title"]
    win = p["window_name"]
    return win if win not in ("claude", p["session_name"]) else tr("새 대화", "new chat")


class Line:
    """Build one line cell by cell (char, bg, fg, bold) and render it to width w. / 한 줄을 (글자, 바탕, 글자색, 굵게) 칸 단위로 쌓아 폭 w에 맞춰 출력한다."""

    def __init__(self, w, bg):
        self.w, self.bg, self.cells, self.n = w, bg, [], 0   # n: columns used so far / 지금까지 쓴 칸 수

    def used(self):
        return self.n

    def put(self, text, fg=None, bg=None, bold=False, limit=None):
        fg = fg or C["text3"]
        bg = bg or self.bg
        room = (limit if limit is not None else self.w) - self.used()
        if width(text) > room:
            text = fit(text, room)
        for ch in text:
            self.cells.append((ch, bg, fg, bold))
        self.n += width(text)
        return self

    def fill(self, to, bg=None):
        n = to - self.used()
        if n > 0:
            self.put(" " * n, C["text"], bg)
        return self

    def right(self, text, fg, bg=None, bold=False, margin=0):
        self.fill(self.w - margin - width(text), bg)
        return self.put(text, fg, bg, bold)

    def tint(self, bg=None, fg=None):
        """Recolor the whole line (drag feedback) / 줄 전체 색 바꾸기 (끌기 표시)"""
        self.fill(self.w)
        self.cells = [(ch, bg or b_, fg or f_, bo) for ch, b_, f_, bo in self.cells]
        return self

    def render(self):
        self.fill(self.w)
        out, cur = [], None
        for ch, bg, fg, b in self.cells:
            k = (bg, fg, b)
            if k != cur:
                out.append(sgr(bg, fg, b))
                cur = k
            out.append(ch)
        return "".join(out)


def pick(spans, row, x):
    """What is under mouse column x (1-based) on row: spans is {row: [(x0, x1, value)]}
    마우스 x 열(1부터) / row 줄 아래의 대상. spans 는 {줄: [(x0, x1, 값)]}"""
    return next((v for x0, x1, v in spans.get(row, ()) if x0 <= x - 1 < x1), None)


def render(items, current, w, h, cur_sess="", sessions=(), homes=()):
    now = int(time.time())
    BG = C["bg"]
    # a pane 2 columns wide or less (a window squeezed for a moment) has no room for a box: cards came out
    # with no cells and drawing them crashed (sidebar-errors.log) / 2칸 이하인 칸 (잠깐 좁아진 창) 에는 상자가
    # 들어가지 않는다: 칸이 하나도 없는 카드가 나와 그리다가 오류가 났다 (sidebar-errors.log)
    if w < 3:
        return [Line(max(w, 0), BG).fill(max(w, 0)).render() for _ in range(max(h, 0))], ({}, {})
    L = lambda: Line(w, BG)
    lines, targets = [], {}
    n_wait = sum(1 for p in items if p["@claude_state"] == "wait")
    n_run = sum(1 for p in items if look_of(p) == "run")
    n_shell = sum(1 for p in items if look_of(p) == "shell")

    # Header: title + count
    # 머리: 제목 + 개수
    # one row: the title with how many Claudes, the states with their marks (what waits first), the bee office button
    # (bin/hivemux-office) on the right; the words shorter, then gone, when the sidebar is narrow
    # 한 줄: 제목과 Claude 수, 상태와 기호 (기다리는 것 먼저), 오른쪽에 벌 사무실 버튼 (bin/hivemux-office).
    # 사이드바가 좁으면 말을 줄이고, 그래도 좁으면 뺀다
    hd = L().put("  Claude", C["text"], bold=True).put(f"  {len(items)}", C["text3"])
    global OFFICE_BTN
    btn, OFFICE_BTN = tr(" 사무실 ", " office "), None
    x0 = w - 2 - width(btn)
    n_done = sum(1 for p in items if p["@claude_state"] == "done")
    counts = [(n, st) for n, st in ((n_wait, "wait"), (n_run, "run"), (n_shell, "shell"), (n_done, "done")) if n]
    # narrowest: the marks against their counts, and if that does not fit beside the office button, no button
    # (it is in the right-click menu too) / 가장 좁으면 기호에 수를 붙이고, 그래도 사무실 버튼 옆에 안 들어가면
    # 버튼을 뺀다 (오른쪽 클릭 메뉴에도 있다)
    forms = [({"wait": tr("입력 필요", "need input"), "run": tr("작업 중", "running"), "shell": tr("셸 기다림", "on shells"), "done": tr("완료", "done")}, "   ", " "),
             ({"wait": tr("기다림", "wait"), "run": tr("작업", "run"), "shell": tr("셸", "shell"), "done": tr("완료", "done")}, "  ", " "),
             ({}, "  ", " "), ({}, " ", "")]
    for with_btn in (True, False):
        room = (x0 - 2 if with_btn else w - 2) - hd.used()
        for words, gap, sep in forms:
            parts = [(gap, STATE_ICON[st] + sep, f"{n}", " " + words[st] if words else "", st) for n, st in counts]
            if sum(width(g + a + b + c) for g, a, b, c, _ in parts) <= room:
                break
        else:
            continue
        break
    else:
        parts, with_btn = [], True
    for g, a, b, c, st in parts:
        hd.put(g, C["text3"]).put(a, MARK_COLOR[st], bold=True).put(b, C[st]).put(c, C["text3"])
    if with_btn and x0 >= hd.used() + 2:
        hd.fill(x0).put(btn, C["text2"], C["card_hi"])
        OFFICE_BTN = (len(lines) + 1, x0, x0 + width(btn))
    lines += [L(), hd, L()]
    summary = L().put("  ")
    # why the lines stand still: a screen from another Mac is attached, said on a row of its own; shorter forms
    # when the sidebar is narrow. Every window shows the same row: a click moving that screen to another window
    # shows that window's last frame first, and a row that came, went or changed there made the list jump or blink
    # 줄이 멈춘 이유: 다른 Mac 화면이 붙어 있다. 따로 한 줄에. 사이드바가 좁으면 짧게 줄인다. 모든 창이 같은 줄을
    # 보인다: 클릭으로 그 화면이 다른 창에 가면 그 창의 마지막 화면이 먼저 보여서, 거기서 줄이 생기거나 없어지거나
    # 바뀌면 목록이 튀거나 깜빡였다
    if REMOTE_MAC is not None:
        mac = REMOTE_MAC or tr("원격", "remote")
        # "animation off", not "paused": the Claudes go on working, only the drawing holds still
        # "멈춤" 이 아니라 "애니메이션 끔": Claude 는 계속 일하고, 그림만 가만히 있다
        for note in (tr(f"⇄ {mac} 연결 · 애니메이션 끔", f"⇄ {mac} attached · animation off"),
                     tr(f"⇄ {mac} · 애니메이션 끔", f"⇄ {mac} · animation off"),
                     tr("⇄ 원격 · 애니메이션 끔", "⇄ remote · animation off"), "⇄"):
            if summary.used() + 1 + width(note) <= w - 1:
                summary.right(note, C["remote"], margin=1)
                break
    else:
        summary = None
    global SHIFT_BTN
    SHIFT_BTN = None
    if clocked_out() and not items:
        # everyone went home: say so, and a click clocks in / 모두 퇴근: 그렇다고 보이고, 누르면 출근
        # (the paused note, if any, stays on the right, short) / (애니메이션 끔 표시가 있으면 오른쪽에 짧게 남긴다)
        summary = L().put("  ").put(tr("퇴근 중 · 눌러서 출근", "clocked out · click to clock in"), C["home"])
        if REMOTE_MAC is not None:
            summary.right("⇄", C["remote"], margin=1)
        SHIFT_BTN = len(lines)
    # a row for a note only when there is one / 안내할 것이 있을 때만 한 줄
    if summary:
        lines += [summary, L().fill(w)]

    # groups in project order; a project with no Claude has no members (shown as "no Claude")
    # 프로젝트 순서의 묶음. Claude 가 없는 프로젝트는 멤버 없이 ("Claude 없음") 보인다
    # cards of Claudes clocked out by themselves come after the others, without a ⌥ number
    # 혼자 퇴근한 Claude 의 카드는 나머지 뒤에, ⌥ 번호 없이
    numbered = list(enumerate(items, 1)) + [(0, p) for p in homes]
    groups = [(s, [(i, p) for i, p in numbered if p["session_name"] == s]) for s, _, _ in sessions] or \
        [(s, [(i, p) for i, p in numbered if p["session_name"] == s]) for s in dict.fromkeys(p["session_name"] for _, p in numbered)]
    info = {s: (n, pane) for s, n, pane in sessions}

    dragging = DRAG and DRAG.get("moved")
    # Project boxes in a grid: as many columns as the sidebar width holds (resize it with the grip).
    # Each box goes to the shortest column, so tall projects do not leave holes.
    # 프로젝트 상자 격자: 사이드바 폭에 들어가는 만큼 열을 둔다 (핸들로 폭을 바꾼다).
    # 상자는 가장 짧은 열에 넣어서 긴 프로젝트가 빈자리를 만들지 않는다.
    # columns 1 .. w-2: one free column on the left like the grip column on the right; between boxes
    # one column, or half a row (about as wide as a column) / 1 ~ w-2 열: 오른쪽 핸들 칸처럼 왼쪽도 한 칸
    # 비운다. 상자 사이는 한 칸, 위아래로는 반 줄 (한 칸 폭과 비슷하다)
    usable = w - 2
    ncol = max(1, (usable + COL_GAP) // (BOX_MIN + COL_GAP))
    cw = (usable - COL_GAP * (ncol - 1)) // ncol

    def box(sess, members):
        """One project: a grey tile under its name, a line per Claude, plus {row: pane} for them. The name sits on a
        lighter band half a row taller above and below; a team's roles hang under ⁂ and its name behind a vertical
        line, the project's other Claudes a row apart after them (bin/hivemux-team)
        프로젝트 하나: 이름 아래 회색 판, Claude 마다 한 줄, 그리고 {줄: 칸}. 이름은 위아래로 반 줄씩 더 큰 밝은 띠
        위에. 팀 역할은 ⁂ 와 팀 이름 아래 세로 줄 뒤에, 프로젝트의 다른 Claude 는 한 줄 띄워 그 뒤에 (bin/hivemux-team)"""
        tile, band, guide_c, cur_c = C["tile"], C["tile_head"], C["guide"], C["cur"]
        if THEME == "prism":
            # the tile and its band in the project's colour, the one you are in a step deeper
            # 판과 이름 띠는 그 프로젝트 색으로, 지금 있는 프로젝트는 한 단계 진하게
            hue, here = hue_of(sess), sess == cur_sess
            tile, band = mix(C["bg"], hue, .14 if here else .09), mix(C["bg"], hue, .42 if here else .28)
            guide_c, cur_c = mix(C["text3"], hue, .55), mix(tile, C["text"], .22)
        S = lambda bg=tile: Line(cw, bg)
        rows, cards, spots = [], {}, []
        passing = 0                     # rows that come and go (see build) / 생겼다 없어지는 줄 (build 참고)
        # a team's roles first (the lead first, then the flow) / 팀 역할 먼저 (리드 먼저, 그다음 흐름)
        rank = lambda p: int(p.get("@hivemux-roleorder")) if str(p.get("@hivemux-roleorder", "")).isdigit() else 99
        members = sorted(members, key=lambda m: (0, rank(m[1])) if m[1].get("@hivemux-rolename") else (1, 0))
        team_name = next((m[1].get("@hivemux-team") for m in members if m[1].get("@hivemux-rolename")), "")
        looks = {p["pane_id"]: look_of(p) for _, p in members}
        n_wait, n_run = sum(s == "wait" for s in looks.values()), sum(s == "run" for s in looks.values())
        n_shell = sum(s == "shell" for s in looks.values())
        right = " ".join(t for t in (f"•{n_wait}" if n_wait else "", f"⋯{n_run}" if n_run else "", f"◌{n_shell}" if n_shell else "") if t) or \
            (str(len(members)) if len(members) > 1 else "")
        hd = S(band).put(" ")
        if sess == cur_sess:            # the project you are in: hivemux's hexagon before it / 지금 프로젝트: 이름 앞에 육각형
            hd.put("⬢ ", LOGO_BARS[0], band)
        hd.put(sess, C["text"], band, bold=True, limit=cw - 1 - (width(right) + 2 if right else 0))
        if n_wait or n_run or n_shell:
            hd.fill(cw - 1 - width(right), band)
            if n_wait:
                hd.put(f"•{n_wait}", C["wait"], band).put(" " if n_run or n_shell else "", C["text3"], band)
            if n_run:
                hd.put(f"⋯{n_run}", C["run"], band).put(" " if n_shell else "", C["text3"], band)
            if n_shell:
                hd.put(f"◌{n_shell}", C["shell"], band)
        elif right:
            hd.right(right, C["text3"], band, margin=1)
        head = [S(C["bg"]).put("▄" * cw, band), hd.fill(cw, band), S().put("▀" * cw, band)]
        if dragging and DRAG["kind"] == "group":
            if sess == DRAG["src"]:
                hd.tint(fg=C["text3"])
            elif sess == DRAG["over"]:
                hd.tint(bg=C["drop"])
        rows += head
        if not members:
            n = info.get(sess, (0, ""))[0]
            rows.append(S().put(" ").put(tr(f"Claude 없음 · 창 {n}개", f"no Claude · {n} window" + ("s" if n != 1 else "")),
                                         C["text3"], limit=cw - 1).fill(cw))
        for mi, (i, p) in enumerate(members):
            role = bool(p.get("@hivemux-rolename"))
            if role and mi == 0:
                rows.append(S().put(" ⁂ ", C["text3"]).put(team_name, C["text2"], limit=cw - 1).fill(cw))
            elif team_name and not role and members[mi - 1][1].get("@hivemux-rolename"):
                rows.append(S().fill(cw))             # the team and the others a row apart / 팀과 나머지 사이 한 줄
            guide = " │" if role else ""
            st = looks[p["pane_id"]]
            # done over an hour ago rests like idle / 끝난 지 한 시간 넘으면 대기처럼 쉰다
            old = st == "done" and p["@claude_state_at"].isdigit() and now - int(p["@claude_state_at"]) >= 3600
            dim = st in ("idle", "home") or old
            bg = C["wait_hi"] if st == "wait" else cur_c if p["pane_id"] == current else tile
            drag_src = dragging and DRAG["kind"] == "card" and p["pane_id"] == DRAG["src"]
            if dragging and DRAG["kind"] == "card" and p["pane_id"] == DRAG["over"] and not drag_src:
                bg = C["drop"]
            icon, hue_ = ("◦", C["home"] if st == "home" else C["text2"]) if dim else (STATE_ICON[st], MARK_COLOR[st])
            t = age(p["@claude_state_at"], now) if not dim else tr("퇴근", "home") if st == "home" else ""
            # at rest, the size of its context instead (bin/hivemux-team, every request reads it again)
            # 쉬는 동안은 컨텍스트 크기 (bin/hivemux-team. 매 요청이 다시 읽는 양)
            if not t and st == "idle" and p.get("@claude_ctx", "").isdigit():
                t = f"{int(p['@claude_ctx']) // 1000}K"
            name = task_name(p)
            # the lead says so in grey after its name, not with a star / 리드는 별 대신 이름 뒤에 회색으로
            # the lead: a star after its name, in the theme's colour / 리드: 이름 뒤 별, 테마 색으로
            lead = "★" if name.startswith("⭐ ") else ""
            name = name[2:] if lead else name
            # clocked out but working on until done (bin/hivemux-shift) / 퇴근했지만 끝날 때까지 일한다 (bin/hivemux-shift)
            late = tr("  야근", "  overtime") if p.get("@claude_offwork") and st in ("run", "wait") else ""
            r = S().put(guide, guide_c).put(" ", C["text"], bg)
            if st == "run" and ANIM:
                spots.append((len(rows), r.used(), bg, hue_, True))
                icon = SPIN[int(NOW_T * 10) % len(SPIN)]
            r.put(icon, hue_, bg, bold=not dim).put(" ", hue_, bg)
            room = cw - (width(t) + 2 if t else 1)
            # this window's Claude: a lighter line and its name bright and bold, also at rest
            # 이 창의 Claude: 밝은 줄, 이름은 쉬는 중에도 밝고 굵게
            here = p["pane_id"] == current
            r.put(name, C["text2"] if dim and not here else C["text"], bg, bold=here,
                  limit=room - (width(lead) + 1 if lead else 0) - width(late))
            if lead and r.used() + 1 + width(lead) <= room:
                r.put(" ", C["text"], bg).put(lead, C["star"], bg)
            r.put(late, C["home"], bg, limit=room)
            r.fill(cw - 1 - width(t), bg).put(t, C["wait"] if st == "wait" else C["home"] if st == "home" else C["text3"], bg).fill(cw, bg)
            lns = [r]
            if st == "wait":
                lns.append(S().put(guide, guide_c).put("   " + state_line(dict(p, **{"@claude_offwork": ""}), st), C["wait"], bg,
                                                          limit=cw - 1).fill(cw, bg))
            elif st == "shell":
                # what it waits on and how that does: "shell running", or quiet for how long / 무엇을 기다리고 그것이 어떤지
                lns.append(S().put(guide, guide_c).put("   " + bg_text(p, now, tr("셸", "shell")), C["shell"], bg, limit=cw - 1).fill(cw, bg))
            elif st == "done" and not old and p.get("@claude_bg_cpu"):
                lns.append(S().put(guide, guide_c).put("   " + left_text(p), C["text3"], bg, limit=cw - 1).fill(cw, bg))
            passing += len(lns) - 1
            for x in lns:
                if drag_src:
                    x.tint(fg=C["text3"])
                cards[len(rows)] = p["pane_id"]
                rows.append(x)
            # the team's last hand-off, for half an hour, at the end of its line (bin/hivemux-team)
            # 팀의 마지막 넘김, 30분 동안, 팀 세로 줄 끝에 (bin/hivemux-team)
            if role and (mi == len(members) - 1 or not members[mi + 1][1].get("@hivemux-rolename")):
                ho = p.get("@hivemux-handoff", "").split("\t", 3)
                if len(ho) == 4 and ho[0].isdigit() and now - int(ho[0]) < 1800:
                    t = age(ho[0], now)
                    # the envelope of the Nerd Font Ghostty carries: ✉ came out small and faint
                    # Ghostty 에 들어 있는 Nerd Font 의 편지: ✉ 는 작고 흐리게 나왔다
                    r = S().put(guide, guide_c).put(" \uf0e0 ", C["text2"]).put(f"{ho[1]} → {ho[2]}", C["text3"], limit=cw - width(t) - 2)
                    # a row of the line above it, apart from the roles / 위에 세로 줄만 있는 한 줄: 역할들과 떨어지게
                    rows += [S().put(guide, guide_c).fill(cw), r.fill(cw - 1 - width(t)).put(t, C["text3"]).fill(cw)]
                    passing += 2
        rows.append(S(C["bg"]).put("▀" * cw, tile))
        return rows, cards, spots, [], passing

    def build():
        """Lay the boxes out; returns (lines, {row: [(x0, x1, pane)]}, {row: [(x0, x1, session)]}, spinners (see SPOTS))
        상자를 배치한다. 돌려주는 값: (줄들, {줄: [(x0, x1, 칸)]}, {줄: [(x0, x1, 세션)]}, 스피너 자리 (SPOTS 참고))"""
        cols = [[] for _ in range(ncol)]            # per column: [(rows, cards, sess)] / 열마다
        hts = [0] * ncol
        # Which column a project goes in is chosen by its rows that stay (its name and a row per Claude), not by the
        # ones that come and go (a shell it waits on, a question, a shell left, a team's hand-off): those changed
        # the shortest column, and the projects after it jumped from column to column as a Claude went from work to
        # a shell and back / 프로젝트가 들어갈 열은 남는 줄 (이름과 Claude 마다 한 줄) 로 고른다. 생겼다 없어지는 줄
        # (기다리는 셸, 질문, 남은 셸, 팀의 넘김) 로 고르면 가장 짧은 열이 바뀌어, Claude 가 일과 셸을 오갈 때마다 그
        # 뒤 프로젝트들이 열을 오갔다
        fixed = [0] * ncol
        sp, gl = [], []
        for sess, members in groups:
            rows, cards, spots, glows, passing = box(sess, members)
            k = fixed.index(min(fixed))
            fixed[k] += len(rows) - passing
            gap = 0                                 # the tiles' own half rows keep them apart / 판의 반 줄이 사이를 띄운다
            cols[k].append((rows, cards, sess, hts[k] + gap))
            sp.extend((hts[k] + gap + j, 1 + k * (cw + COL_GAP) + x, *look) for j, x, *look in spots)
            gl.extend((hts[k] + gap + j, 1 + k * (cw + COL_GAP) + x, *look) for j, x, *look in glows)
            hts[k] += gap + len(rows)
        height = max(hts) if hts else 0
        out = [L().put(" ") for _ in range(height)]
        tg, hg = {}, {}
        for k, col in enumerate(cols):
            cx = 1 + k * (cw + COL_GAP)
            for i, (rows, cards, sess, top) in enumerate(col):
                for j, r in enumerate(rows):
                    ln = out[top + j]
                    ln.fill(cx)
                    ln.cells += r.cells
                    ln.n += r.n
                    if j in cards:
                        tg.setdefault(top + j, []).append((cx, cx + cw, cards[j]))
                    else:
                        hg.setdefault(top + j, []).append((cx, cx + cw, sess))
        return out, tg, hg, sp, gl

    global SCROLL, SCROLL_TO, SPOTS, GLOWS
    # each account's week (share/claude-mod), a row under the list's rule / 계정마다 주간 한도. 목록 아래 구분선 밑 한 줄
    wl = week_limits()
    names = [tr("기본", "default") if a == "default" else a for a, _, _ in wl]
    nw = min(10, max((width(n) for n in names), default=0))
    # The foot: what is about the system, not a project, on a strip of its own, darker than the list: the accounts'
    # usage (a cell each: its name, the week as a bar with its percent, the five hours; side by side when the sidebar
    # is wide), the keys on chips, an update or the drag / 발: 프로젝트가 아니라 시스템에 관한 것을 목록보다 어두운
    # 띠 하나에: 계정 사용량 (계정마다 한 칸: 이름, 주간은 막대와 퍼센트, 5시간. 넓으면 옆으로), 칩 위의 키, 업데이트나 끌기
    wk, fh = tr("주간", "week"), tr("5시간", "5h")
    fixed = nw + 13                                          # name, "  ", " 31%", "  ", "41%" / 이름과 숫자 자리
    per_row = max(1, min(len(wl), (w - 2) // (fixed + 10 + 3))) if wl else 1
    bar = 10 if per_row > 1 else max(4, min(14, w - 5 - fixed))
    cell = fixed + bar
    rows_l = -(-len(wl) // per_row)
    keys = [(" ⌥0 ", tr("기다리는 작업으로", "go to waiting") if n_wait else tr("기다리는 작업", "next waiting")),
            (" ⌥1-9 ", tr("이동 · 우클릭 메뉴", "jump · r-click menu"))]
    one_row = 2 + sum(width(a) + 1 + width(b) for a, b in keys) + 4 <= w - 1
    key_rows = 1 if one_row else 2
    new = update_new()
    note = note_line()
    extra = 1 if (dragging or new or note) else 0
    foot = 2 + key_rows + extra + (rows_l + 2 if wl else 0)
    avail = h - foot - len(lines)       # rows for the list / 목록에 쓸 줄 수
    # If it does not fit, the list scrolls (cards stay two lines, projects stay apart)
    # 넘치면 목록을 스크롤한다 (카드는 두 줄, 프로젝트 사이 빈 줄은 그대로)
    body, tg, hg, sp, gl = build()
    if not items and not sessions and not homes:
        body = [L(), L().put(tr("  실행 중인 Claude가 없습니다", "  No Claude sessions yet"), C["text2"]), L(),
                L().put("  ", C["text3"]).put("prefix ⇧C", C["text"]).put(tr("  새 Claude", "  new Claude"), C["text3"]),
                L().put("  ", C["text3"]).put(tr("hm 폴더", "hm <dir>"), C["text"]).put(tr("    프로젝트 열기", "   open project"), C["text3"])]
        tg, hg, sp, gl = {}, {}, [], []
    top_max = max(0, len(body) - avail)
    if current != SCROLL_TO:            # bring this window's card into view / 이 창의 카드가 보이게
        SCROLL_TO = current
        mine = [k for k, v in tg.items() if any(pid == current for _, _, pid in v)]
        if mine:
            SCROLL = min(max(SCROLL, max(mine) - avail + 2), min(mine) - 2)
    SCROLL = max(0, min(SCROLL, top_max))
    base = len(lines) - SCROLL
    lines += body[SCROLL:SCROLL + avail]
    targets = {base + k: v for k, v in tg.items() if SCROLL <= k < SCROLL + avail}
    heads = {base + k: v for k, v in hg.items() if SCROLL <= k < SCROLL + avail}
    SPOTS, GLOWS = ([(base + j, x, *look) for j, x, *look in l if SCROLL <= j < SCROLL + avail and base + j < h - foot] for l in (sp, gl))
    # more above / below: an arrow at the right end of the rule above / below the list
    # 위/아래에 더 있음: 목록 위/아래 구분선 오른쪽 끝에 화살표
    if SCROLL:
        lines[base + SCROLL - 1].cells[w - 5:w - 2] = [(c, BG, C["text2"], False) for c in " ▲ "]
    more_below = SCROLL < top_max
    lines = lines[:h - foot]
    while len(lines) < h - foot:
        lines.append(L())
    FB = C["foot"]
    F = lambda: Line(w, FB)
    lines.append(L().put("▄" * (w - 1), FB))             # the strip's soft top edge / 띠의 부드러운 위 끝
    if more_below:      # more below the list: an arrow on that edge / 목록 아래에 더 있음: 그 끝에 화살표
        lines[-1].cells[w - 5:w - 2] = [(c, BG, C["text2"], False) for c in " ▼ "]
    if wl:
        hd = F().put("  " + tr("사용량", "Usage"), C["text2"], bold=True)
        lines.append(hd.put(f"   {wk} · {fh}", C["text3"], limit=w - 2))
        for r0 in range(0, len(wl), per_row):
            ln = F()
            for k, (name, (acc, week, five)) in enumerate(zip(names[r0:r0 + per_row], wl[r0:r0 + per_row])):
                ln.fill(2 + k * (cell + 3))
                ln.put(fit(name, nw) + " " * (nw - width(fit(name, nw))) + "  ", C["text"])
                if week is None:
                    ln.put(fit(tr("아직 모름", "not known yet"), cell - nw - 2), C["text3"])
                    continue
                limit_bar(ln, week, bar, FB).put(f" {week:3.0f}%", C["wait"] if week >= 70 else C["text2"])
                ln.put("  " + ("—" if five is None else f"{five:.0f}%"), C["text3"] if five is None else C["wait"] if five >= 70 else C["text2"])
            lines.append(ln)
        lines.append(F())                                 # apart from the keys / 키와 떨어지게
    # the keys, on chips / 키 안내, 칩 위에
    chip = lambda ln, key, text, hot=False: ln.put(key, C["wait"] if hot else C["text2"], C["wait_hi"] if hot else C["card_hi"]).put(" " + text, C["wait"] if hot else C["text3"])
    k = F().put("  ")
    chip(k, *keys[0], hot=bool(n_wait))
    if one_row:
        lines.append(chip(k.put("    "), *keys[1]))
    else:
        lines += [k, chip(F().put("  "), *keys[1])]
    global UPDATE_BTN, NOTE_BTN
    UPDATE_BTN = NOTE_BTN = None
    if dragging:
        lines.append(F().put("  ").put(" ↕ ", C["run"], C["run_bg_sel"]).put(tr("  놓을 곳에서 떼기", "  release to drop"), C["run"]))
    elif new:
        # a newer hivemux: a click opens the update (bin/hivemux-update) / 더 새 hivemux: 누르면 업데이트 (bin/hivemux-update)
        UPDATE_BTN = len(lines)
        lines.append(F().put("  ").put(f" {new} ", C["run"], C["run_bg_sel"]).put(tr("  hivemux 업데이트", "  update hivemux"), C["run"]))
    elif note == "error":
        # the last sidebar error: a click shows it and offers a GitHub issue (bin/hivemux-telemetry --error)
        # 마지막 사이드바 오류: 누르면 보이고 GitHub 이슈를 권한다 (bin/hivemux-telemetry --error)
        NOTE_BTN = (len(lines), note)
        lines.append(F().put("  ").put(" ! ", C["run"], C["run_bg_sel"]).put(tr("  오류 보고하기", "  report an error"), C["run"]))
    elif note == "stats":
        # the usage stats notice: nothing is sent before it has been shown; a click asks about the feature counts
        # 사용 통계 안내: 보이기 전에는 아무것도 보내지 않는다. 누르면 기능별 횟수를 묻는다
        NOTE_BTN = (len(lines), note)
        lines.append(F().put("  ").put(" i ", C["run"], C["run_bg_sel"]).put(tr("  익명 사용 통계 안내", "  anonymous usage stats"), C["run"]))
        if not os.path.exists(os.path.join(DATA_DIR, "telemetry-noticed")):
            try:
                with open(os.path.join(DATA_DIR, "telemetry-noticed"), "w") as f:
                    f.write(time.strftime("%Y-%m-%d") + "\n")
            except OSError:
                pass
    lines.append(F())                                     # a row under, so the strip ends at the window's foot / 아래 한 줄: 띠가 창 바닥까지
    # Rightmost column: resize grip, a 7-row pill at the vertical middle
    # 오른쪽 끝 칸: 폭 조절 핸들. 세로 가운데 7줄짜리 알약 모양 막대
    #   ▄ rounded top / lighter bar with grip dots / ▀ rounded bottom; blue while dragging
    #   ▄  둥근 위끝 / 밝은 막대 + 가운데 점무늬 / ▀ 둥근 아래끝. 끄는 중엔 파랗게
    mid = h // 2
    drag = os.path.exists(GRIP)
    pill = C["run"] if drag else C["card_hi"]
    dots = (240, 246, 255) if drag else C["text3"]
    for y in range(h):
        ln = lines[y]
        ln.fill(w)
        ch, bg_, fg_, b_ = ln.cells[-1]
        d = y - mid
        if d == -3:
            ln.cells[-1] = ("▄", BG, pill, False)
        elif d == 3:
            ln.cells[-1] = ("▀", BG, pill, False)
        elif -2 <= d <= 2:
            ln.cells[-1] = ("⠿" if -1 <= d <= 1 else " ", pill, dots, False)
    if MENU:
        draw_menu(lines, w, h)
    return [l.render() for l in lines], (targets, heads)


def board(items, now, blink):
    """The pickup board at the right of the window list (food court style): every task, in any
    project, that needs input (amber) or finished and is not seen yet (green), as a round badge
    with its number (the sidebar's ⌥ number). Waiting first, then finished, oldest first.
    A waiting one blinks until answered, a finished one for its first BLINK_DONE seconds (blink:
    False keeps them still). Click one (MouseDown1Status, share/hivemux.tmux) to go there.
    Returns (status line text, whether something blinks).
    창 목록 오른쪽의 호출판 (푸드코트 호출판처럼): 어느 프로젝트든 입력이 필요하거나(호박색) 끝나고 아직
    안 본(초록) 작업을 번호(사이드바의 ⌥ 번호)가 든 동그란 배지로. 입력 필요가 먼저, 그다음 완료, 오래된 순.
    입력 필요는 답할 때까지, 완료는 처음 BLINK_DONE 초 동안 깜빡인다 (blink 가 False 면 멈춤).
    누르면 (MouseDown1Status, share/hivemux.tmux) 그 작업으로 간다.
    돌려주는 값: (상태줄 글, 깜빡이는 것이 있는지)."""
    num = {p["pane_id"]: i for i, p in enumerate(items, 1)}
    at = lambda p: int(p["@claude_state_at"]) if p["@claude_state_at"].isdigit() else 0
    # a team member's done stays off the board like its notification: the lead tells (bin/hivemux-team)
    # 팀원의 완료는 알림처럼 호출판에도 올리지 않는다: 리드가 알린다 (bin/hivemux-team)
    calls = sorted((p for p in items if p["@claude_state"] == "wait"
                    or (p["@claude_state"] == "done" and p.get("@hivemux-quiet") != "done")),
                   key=lambda p: (p["@claude_state"] != "wait", at(p)))
    if not calls:
        return "", False
    lit = int(now * 2) % 2 == 0                 # blink phase: 0.5 s on, 0.5 s off / 깜빡임: 0.5초 켜짐, 0.5초 꺼짐
    blinking = False
    out = []
    for p in calls:
        wait = p["@claude_state"] == "wait"
        flash = blink and (wait or now - at(p) < BLINK_DONE)
        blinking |= flash
        color = BADGE_WAIT if wait else BADGE_DONE
        n = num[p["pane_id"]]
        # a round badge: Ghostty's built-in Nerd Font half circles around the number; blinking, it
        # goes out to the bare number and back
        # 동그란 배지: Ghostty 에 들어 있는 Nerd Font 반원 두 개 사이에 번호. 깜빡일 때는 번호만 남았다가 돌아온다
        if not flash or lit:
            badge = f"#[fg={color},bg={STATUS_BG}]\ue0b6#[bg={color},fg={STATUS_BG},bold]{n}#[fg={color},bg={STATUS_BG},nobold]\ue0b4"
        else:
            badge = f"#[fg={color},bg={STATUS_BG},bold] {n} #[nobold]"
        out.append(f"#[range=user|hm{p['pane_id'].lstrip('%')}]{badge}#[norange default]")
    return " ".join(out) + "   ", blinking


BLINK_DONE = 10                    # seconds a finished one blinks / 완료가 깜빡이는 초
BADGE_WAIT, BADGE_DONE, STATUS_BG = "#ffb432", "#50de96", "#16181d"


def status_text(items, w):
    """The status line's left block, as wide as the sidebar (w, with its border), so the window list starts above the
    work area: the logo's hexagon and hivemux's name. tmux styles in it (#[...])
    상태줄 왼쪽 칸. 사이드바 폭 (w, 경계선 포함) 이라 창 목록이 작업 칸 위에서 시작한다: 로고의 육각형과 hivemux
    이름. tmux 스타일 (#[...]) 이 들어 있다"""
    hexc = lambda c: "#%02x%02x%02x" % c
    return f"#[fg={hexc(C['text'])}]  ⬡ #[bold]hivemux#[nobold]" + " " * max(0, w - 11)


_badge_clean = set()


def badges(w, names, text):
    """The status line's left block (status_text), the same on every project: one global option (@hivemux-badge),
    and the projects' own, from the time it named the project, cleared once
    상태줄 왼쪽 칸 (status_text). 어느 프로젝트에서나 같다: 전역 옵션 하나 (@hivemux-badge). 프로젝트 이름을 보이던
    때의 프로젝트별 값은 한 번 지운다"""
    changed = False
    if tmux("show", "-gqv", "@hivemux-badge").rstrip("\n") != text:
        tmux("set", "-g", "@hivemux-badge", text)
        changed = True
    for s in names:
        if s not in _badge_clean:
            _badge_clean.add(s)
            tmux("set", "-qu", "-t", f"={s}:", "@hivemux-badge", ";", "set", "-qu", "-t", f"={s}:", "@hivemux-badge-bg")
            changed = True
    if changed:
        for c in tmux("list-clients", "-F", "#{client_name}").split():
            tmux("refresh-client", "-S", "-t", c)


def active_client(sess):
    """The client that last pressed a key or clicked on sess: a popup goes on the screen that asked
    for it, not the first client in the list (another Mac's screen, or this Mac's while working from
    another one over hivemux-attach)
    sess 에서 마지막으로 키를 누르거나 클릭한 화면: 팝업은 요청한 화면에 띄운다. 목록의 첫 화면이면
    다른 Mac 에서 붙어 쓰는 동안 이 Mac 화면에 떠서 보이지 않았다"""
    rows = [l.split(" ", 1) for l in tmux("list-clients", "-t", f"={sess}", "-F",
                                          "#{client_activity} #{client_name}").splitlines() if " " in l]
    return max(rows, key=lambda r: int(r[0]) if r[0].isdigit() else 0)[1] if rows else ""


def rename(pid):
    sess = tmux("display", "-p", "-t", ME, "#{session_name}").strip()
    client = active_client(sess)
    tmux("run-shell", "-b", os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-rename") + f" prompt {pid} '{client}'")


def office():
    """Open the bee office window (bin/hivemux-office) for the screen that asked / 요청한 화면을 위해 벌 사무실 창을 연다"""
    sess = tmux("display", "-p", "-t", ME, "#{session_name}").strip()
    bg_run(os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-office"), "--client", active_client(sess))


def bg_run(*argv):
    """Run a helper in the background through tmux (it outlives this call). Its output is dropped: tmux shows what
    run-shell prints over the pane in front, which may be another project's (a clock in said so there)
    tmux 로 도우미를 뒤에서 실행. 출력은 버린다: tmux 는 run-shell 이 찍은 글을 앞에 있는 칸 위에 띄우는데, 그 칸이
    다른 프로젝트의 칸일 수 있다 (출근 결과가 거기 떴다)"""
    tmux("run-shell", "-b", " ".join(shlex.quote(x) for x in argv) + " >/dev/null 2>&1")


def clock_in(pid):
    """Bring one Claude back from home in the same conversation (bin/hivemux-shift) / 집에 간 Claude 하나를 같은 대화로 출근시킨다"""
    bg_run(os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-shift"), "on", "--pane", pid)


def pane_hidden(pid):
    """Kept out of the Claude app, by itself or with its project (bin/hivemux-account hide) / Claude 앱에서 숨김"""
    return bool(tmux("show", "-pqv", "-t", pid, "@hivemux-hidden").strip())


def project_hidden(sess):
    try:
        return sess in {l.strip() for l in open(os.path.join(os.path.dirname(ORDER_FILE), "hidden-projects"))}
    except OSError:
        return False


def menu(y, pid=None, sess=None, items=(), homes=(), x=1):
    """Open the right-click menu under row y. pid: a card, sess: a project header.
    It is drawn by the sidebar itself, not tmux display-menu: tmux 3.7 draws a pane's Korean (wide)
    text through menus and popups over it, so a menu over a printing Claude got garbled.
    오른쪽 클릭 메뉴를 y 줄 아래에 연다. pid: 카드, sess: 프로젝트 이름 줄.
    tmux display-menu 가 아니라 사이드바가 직접 그린다: tmux 3.7 은 칸의 한글(두 칸 폭) 글자를 그 위 메뉴와
    팝업을 뚫고 그려서, 출력 중인 Claude 위의 메뉴가 깨졌다."""
    global MENU
    here = os.path.dirname(os.path.realpath(__file__))
    empty = not pid and not sess        # empty space: only "New project" / 빈 곳: "새 프로젝트" 만
    my = tmux("display", "-p", "-t", ME, "#{session_name}").strip()
    client = active_client(my)
    if pid and not sess:
        sess = next((p["session_name"] for p in list(items) + list(homes) if p["pane_id"] == pid), "")
    sess = sess or my
    # project folder: the Claude's folder of the card, else the first card of the project
    # 프로젝트 폴더: 그 카드 Claude 의 폴더, 없으면 그 프로젝트 첫 카드의 폴더
    src = pid or next((p["pane_id"] for p in items if p["session_name"] == sess), "") or ME
    d = tmux("display", "-p", "-t", src, "#{?@claude_cwd,#{@claude_cwd},#{pane_current_path}}").strip() or os.path.expanduser("~")
    rows = []
    shift = os.path.join(here, "hivemux-shift")
    home = {p["pane_id"] for p in homes}
    if pid in home:                     # a Claude at home: only back to work / 집에 간 Claude: 출근만
        rows += [(tr("출근", "Clock in"), "i", lambda: clock_in(pid)),
                 (tr("이동", "Go to"), "g", lambda: goto(pid)),
                 (tr("Claude 닫기…", "Close Claude…"), "x", lambda: bg_run(os.path.join(here, "hivemux-close-claude"), pid, client)),
                 None]
    elif pid:
        rows += [(tr("이동", "Go to"), "g", lambda: goto(pid)),
                 (tr("이름 바꾸기…", "Rename…"), "r", lambda: rename(pid)),
                 None,
                 # out of the Claude app and claude.ai, for an account shared with others (bin/hivemux-account hide)
                 # Claude 앱과 claude.ai 에서 숨기기. 같이 쓰는 계정에 (bin/hivemux-account hide)
                 (tr("앱에 보이기", "Show in the Claude app") if pane_hidden(pid) else tr("앱에서 숨기기", "Hide from the Claude app"), "d",
                  lambda: bg_run(os.path.join(here, "hivemux-account"), "hide", "--pane", pid, "off" if pane_hidden(pid) else "on")),
                 (tr("위로 옮기기", "Move up"), "k", lambda: bg_run(os.path.join(here, "hivemux-order"), "step", "up", pid)),
                 (tr("아래로 옮기기", "Move down"), "j", lambda: bg_run(os.path.join(here, "hivemux-order"), "step", "down", pid)),
                 None]
        # this Claude alone: the rest work on / 이 Claude 만: 나머지는 계속 일한다
        if not next((p for p in items if p["pane_id"] == pid and p["@claude_offwork"]), None):
            rows[-1:-1] = [(tr("이 Claude 퇴근…", "Clock this Claude out…"), "h", lambda: bg_run(shift, "--popup", "off", client, "--pane", pid))]
        rows[-1:-1] = [(tr("Claude 닫기…", "Close Claude…"), "x", lambda: bg_run(os.path.join(here, "hivemux-close-claude"), pid, client))]
    elif not empty:                     # project name row / 프로젝트 이름 줄
        rows += [(tr("이름 바꾸기…", "Rename…"), "r", lambda: bg_run(os.path.join(here, "hivemux-rename-project"), "prompt", sess, client)),
                 # the team page of the bee office window (bin/hivemux-team) / 벌 사무실 창의 팀 화면 (bin/hivemux-team)
                 (tr("팀…", "Team…"), "m", lambda: bg_run(os.path.join(here, "hivemux-office"), "--team", sess, "--client", client)),
                 (tr("프로젝트 닫기…", "Close project…"), "x", lambda: bg_run(os.path.join(here, "hivemux-close-project"), sess, client)),
                 # this project on its own Claude account (bin/hivemux-account) / 이 프로젝트만 다른 Claude 계정으로 (bin/hivemux-account)
                 (tr("이 프로젝트 계정…", "Account for this project…"), "e", lambda: bg_run(os.path.join(here, "hivemux-account"), "--popup", client, "-s", sess)),
                 (tr("이 프로젝트 앱에 보이기", "Show this project in the Claude app") if project_hidden(sess) else tr("이 프로젝트 앱에서 숨기기", "Hide this project from the Claude app"), "d",
                  lambda: bg_run(os.path.join(here, "hivemux-account"), "hide", "-s", sess, "off" if project_hidden(sess) else "on"))]
        # this project's Claudes only; windows and shells stay / 이 프로젝트의 Claude 만. 창과 셸은 그대로
        if any(p["session_name"] == sess and not p["@claude_offwork"] for p in items):
            rows.append((tr("이 프로젝트 퇴근…", "Clock this project out…"), "h", lambda: bg_run(shift, "--popup", "off", client, "--project", sess)))
        if any(p["session_name"] == sess for p in homes):
            rows.append((tr("이 프로젝트 출근", "Clock this project in"), "i", lambda: bg_run(shift, "on", "--project", sess)))
        rows.append(None)
    if not empty:
        rows.append((tr("새 Claude…", "New Claude…"), "n", lambda: bg_run(os.path.join(here, "hivemux-new-claude"), d, sess, client)))
    rows.append((tr("새 프로젝트…", "New project…"), "p", lambda: bg_run(os.path.join(here, "hm"), "--ask", client, d)))
    rows += [None, (tr("경로 열기…", "Open path…"), "o", lambda: bg_run(os.path.join(here, "hivemux-open"), pid or ME, client)),
             (tr("포트 목록…", "Ports…"), "t", lambda: bg_run(os.path.join(here, "hivemux-ports"), "--pick", client)),
             (tr("벌 사무실", "Bee office"), "b", office),
             # the pages the Claudes made: HTML files, and artifacts with each one's account (bin/hivemux-artifacts) / 만든 페이지: HTML 파일, 아티팩트와 그 계정
             (tr("문서…", "Docs…"), "f", lambda: bg_run(os.path.join(here, "hivemux-office"), "--artifacts"))]
    # everyone at once: only from empty space, so it never reads as this card's or this project's
    # 모두 한꺼번에: 빈 곳에서만. 이 카드나 이 프로젝트만의 일로 읽히지 않게
    if empty and (clocked_out() or homes):
        rows.append((tr("모두 출근하기…", "Clock everyone in…"), "i", lambda: bg_run(shift, "--popup", "on", client)))
    if empty and not clocked_out() and items:
        rows.append((tr("모두 퇴근하기…", "Clock everyone out…"), "h", lambda: bg_run(shift, "--popup", "off", client)))
    rows += [(tr("Claude 업데이트…", "Update Claude…"), "u", lambda: bg_run(os.path.join(here, "hivemux-claude-update"), "--popup", client)),
             (tr(f"hivemux 업데이트 ({update_new()})…", f"Update hivemux ({update_new()})…") if update_new() else tr("hivemux 업데이트…", "Update hivemux…"),
              "v", lambda: bg_run(os.path.join(here, "hivemux-update"), "--popup", client)),
             (tr("계정 전환…", "Switch account…"), "a", lambda: bg_run(os.path.join(here, "hivemux-account"), "--popup", client)),
             None, (tr("원격 연결…", "Connect to…"), "c", lambda: bg_run(os.path.join(here, "hivemux-connect"), "--pick", client)),
             # narrow / medium / wide in one go: no drag over a slow connection / 좁게 / 보통 / 넓게를 한 번에: 느린 연결에서 끌지 않고
             (tr("사이드바 폭…", "Sidebar width…"), "w", lambda: bg_run(os.path.join(here, "hivemux-settings"), client, "width")),
             (tr("설정…", "Settings…"), "s", lambda: bg_run(os.path.join(here, "hivemux-settings"), client)),
             # a GitHub issue filled in with the version and the OS (bin/hivemux-telemetry) / 버전과 OS 를 채운 GitHub 이슈
             (tr("피드백 보내기…", "Send feedback…"), "?", lambda: bg_run(os.path.join(here, "hivemux-telemetry"), "feedback", client))]
    # card: the task name; project name row: the project; empty space: "New"
    # 카드: 작업 이름, 프로젝트 이름 줄: 프로젝트 이름, 빈 곳: "새로 만들기"
    title = tr("새로 만들기", "New") if empty else (next((task_name(p) for p in list(items) + list(homes) if p["pane_id"] == pid), "") if pid else "") or sess
    kind = "empty" if empty else "home" if pid in home else "card" if pid else "project"
    MENU = {"rows": rows, "y": y, "x": x, "sel": None, "title": title, "at": {}, "press": None, "kind": kind}
    sys.stdout.write("\x1b[?1003h")       # hover highlight: report plain moves too / 마우스만 움직여도 받아 강조
    sys.stdout.flush()


def menu_close():
    global MENU
    MENU = None
    # tmux turns all mouse reporting off on ?1003l, so turn clicks and drags back on
    # tmux 는 ?1003l 에 마우스 보고를 모두 끄므로 클릭과 끌기를 다시 켠다
    sys.stdout.write("\x1b[?1003l\x1b[?1000h\x1b[?1002h\x1b[?1006h")
    sys.stdout.flush()


def menu_run(i):
    """Close the menu and run item i after the next frame: a popup pauses drawing and copies the
    screen, so the menu must be gone from the screen first
    메뉴를 닫고 i 번 항목은 다음 화면을 그린 뒤 실행한다: 팝업은 그리기를 멈추고 화면을 찍어 가므로
    메뉴가 먼저 화면에서 사라져야 한다"""
    global PENDING
    rows, kind = MENU["rows"], MENU.get("kind", "")
    menu_close()
    if 0 <= i < len(rows) and rows[i]:
        use(f"menu.{kind}.{rows[i][1]}")         # by its key letter only / 키 글자로만
        PENDING = rows[i][2]


def draw_menu(lines, w, h):
    """Draw MENU over the rendered Line objects; MENU["at"] maps screen rows to items
    렌더한 줄 위에 MENU 를 그린다. MENU["at"] 은 화면 줄 -> 항목 번호"""
    # (number, row) shown: taller than the sidebar, the separators go first, then the rows past its bottom
    # (it ran off the screen and the sidebar crashed: sidebar-errors.log)
    # (번호, 항목) 보일 것: 사이드바보다 길면 구분선부터 빼고, 그래도 길면 아래쪽을 자른다
    # (화면 밖으로 넘어가 사이드바가 죽었다: sidebar-errors.log)
    shown = list(enumerate(MENU["rows"]))
    if len(shown) + 2 > h:
        shown = [(i, r) for i, r in shown if r is not None]
    shown = shown[:max(0, h - 2)]
    # box: as wide as its longest item (label, two spaces, "(k) "), at most columns 1 to w-3 (the last column is
    # the grip); a longer title is cut. It took the sidebar's whole width: a wide sidebar gave a wide empty menu.
    # It opens at the column clicked (a card in the second column got it at the left edge), moved left as far as
    # it must to fit / 상자: 가장 긴 항목 (이름, 빈칸 둘, "(k) ") 만큼, 넓어도 1 열부터 w-3 열까지 (끝 칸은 핸들).
    # 더 긴 제목은 줄인다. 사이드바 폭을 다 써서 넓은 사이드바에서는 메뉴도 넓고 비어 보였다. 클릭한 열에서 열고
    # (두 번째 열의 카드에서도 왼쪽 끝에 나왔다), 넘치면 들어갈 만큼만 왼쪽으로 옮긴다
    need = max([16] + [width(r[0]) + 10 for _, r in shown if r])
    bw = max(16, min(need, w - 3))
    left = max(1, min(MENU.get("x", 1), w - 2 - bw))
    MENU["bw"], MENU["bx"] = bw, left
    bh = len(shown) + 2
    top = MENU["y"] + 1 if MENU["y"] + 1 + bh <= h else max(0, MENU["y"] - bh)
    edge, box, hi = C["menu_edge"], C["menu"], C["menu_sel"]
    MENU["at"] = {}

    def row(y, build):
        if not 0 <= y < len(lines):
            return
        bl = Line(bw, C["bg"])
        build(bl)
        # the line under it shows on both sides of the box (the grip with it); a wide letter cut by an edge is a space
        # 상자 양옆은 아래 줄이 그대로 보인다 (핸들도). 가장자리에 걸린 두 칸 글자는 빈칸으로
        end = left + bl.n
        ln = Line(w, C["bg"])
        col = 0
        for cell in lines[y].cells:
            cw = width(cell[0])
            if col + cw <= left:
                ln.cells.append(cell)
                ln.n += cw
            elif col < left:
                ln.cells.append((" ",) + tuple(cell[1:]))
                ln.n += 1
            col += cw
        ln.fill(left)
        ln.cells += bl.cells
        ln.n = end
        col = 0
        for cell in lines[y].cells:
            cw = width(cell[0])
            if col >= end:
                ln.cells.append(cell)
                ln.n += cw
            elif col + cw > end:
                ln.cells.append((" ",) + tuple(cell[1:]))
                ln.n += 1
            col += cw
        lines[y] = ln

    title = fit(MENU["title"], bw - 6).rstrip()
    row(top, lambda ln: ln.put("╭─ ", edge, box).put(title, (255, 255, 255), box, True)
        .put(" " + "─" * max(0, bw - 5 - width(title)), edge, box).put("╮", edge, box))
    for n, (i, r) in enumerate(shown):
        y = top + 1 + n
        if r is None:
            row(y, lambda ln: ln.put("│", edge, box).put("─" * (bw - 2), C["menu_rule"], box).put("│", edge, box))
            continue
        label, key, _ = r
        on = MENU["sel"] == i
        bgc = hi if on else box
        MENU["at"][y] = i
        row(y, lambda ln, label=label, key=key, on=on, bgc=bgc: ln.put("│", edge, box)
            .put(" " + fit(label, bw - 8).rstrip(), (255, 255, 255) if on else C["text"], bgc, on)
            .fill(bw - 5, bgc).put(f"({key}) ", C["text"] if on else C["menu_edge"], bgc).put("│", edge, box))
    row(top + bh - 1, lambda ln: ln.put("╰" + "─" * (bw - 2) + "╯", edge, box))


def goto(pid):
    sess = tmux("display", "-p", "-t", pid, "#{session_name}").strip()
    win = tmux("display", "-p", "-t", pid, "#{window_id}").strip()
    if not sess:
        return
    tmux("switch-client", "-t", f"={sess}")
    tmux("select-window", "-t", win)
    tmux("select-pane", "-t", pid)



DIALOG_RE = re.compile(r"(?i)\besc to cancel\b")   # footer of Claude's approval/question dialogs / Claude 승인·질문 창의 맨 아랫줄
BUSY_RE = re.compile(r"(?i)\besc to interrupt\b")  # footer while Claude is working / Claude 가 작업 중일 때의 아랫줄
# Claude's progress line ("✻ Finagling… (10s · ↓ 89 tokens)"): kept when a narrow pane cuts the footer
# Claude 의 진행 줄 ("✻ Finagling… (10s · ↓ 89 tokens)"): 좁은 칸에서 아랫줄이 잘려도 남는다
SPIN_RE = re.compile(r"(?i)^\s*[^\s\w❯⏺⎿│>]\s+\w[^…]*…\s*\((\d|esc\b)")


SCAN_STALE = 12     # seconds without a word from the scanning sidebar before another takes over / 다른 사이드바가 넘겨받기까지 초


def scanner(now):
    """This sidebar is the one that reads Claudes' screens (clear_answered, clear_interrupted, background shells):
    one for the server, not one per window. Every sidebar read every waiting and working pane's screen and ran ps
    each poll (ten windows, ten times the work), and two could see a dialog differently and set states over each
    other. The scanner says it is alive on @hivemux-scanner ("<pane> <epoch>") each poll; one gone quiet (closed,
    stopped, or its window long hidden) is taken over by the next to poll
    화면을 읽는 사이드바가 이것인지 (clear_answered, clear_interrupted, 배경 셸): 창마다가 아니라 서버에 하나. 전에는
    사이드바마다 기다리고 일하는 모든 칸의 화면을 읽고 폴마다 ps 를 돌렸고 (창 열 개면 열 배), 둘이 대화창을 다르게
    보고 서로 상태를 덮어썼다. 읽는 쪽은 폴마다 @hivemux-scanner ("<칸> <epoch>") 에 살아 있다고 적는다. 조용해진
    것은 (닫힘, 멈춤, 창이 오래 숨음) 다음에 폴하는 사이드바가 넘겨받는다"""
    if not ME:
        return True
    cur = tmux("show", "-gqv", "@hivemux-scanner").split()
    try:
        held = len(cur) == 2 and cur[0] != ME and now - float(cur[1]) < SCAN_STALE
    except ValueError:
        held = False
    if held:
        return False
    tmux("set", "-g", "@hivemux-scanner", f"{ME} {int(now)}")
    return True


def clear_answered(items, waits, now):
    """Claude sends no hook between "user answered the approval" and "tool finished", so a long
    tool kept showing "input needed". While a pane waits, look for the dialog footer
    ("Esc to cancel"); once it was there and is gone (answered here or from the phone), mark the
    pane running, or done if Claude is not working (the user chose "No": no hook fires then either).
    Any other screen change (the blinking ⏺, clicks, focus) is ignored.
    승인에 답한 뒤 도구가 끝날 때까지 Claude 는 훅을 보내지 않아 오래 걸리는 도구는 계속 "입력 필요"로 보였다.
    기다리는 동안 승인 창 맨 아랫줄("Esc to cancel")을 찾고, 있다가 사라지면 (여기서든 폰에서든 답함)
    작업 중으로, Claude 가 일하지 않으면 완료로 바꾼다 ("No"를 골랐을 때도 훅이 오지 않는다).
    다른 화면 변화(깜빡이는 ⏺, 클릭, 포커스)는 무시한다."""
    for pid in [k for k in waits if not any(p["pane_id"] == k and p["@claude_state"] == "wait" for p in items)]:
        del waits[pid]
    for p in items:
        if p["@claude_state"] != "wait":
            continue
        pid, at = p["pane_id"], p["@claude_state_at"]
        tail = [ln for ln in tmux("capture-pane", "-p", "-t", pid).splitlines() if ln.strip()][-12:]
        shown = any(DIALOG_RE.search(ln) for ln in tail)
        st = waits.get(pid)
        _, seen, missing = st if st and st[0] == at else (at, False, 0)
        if shown:
            waits[pid] = (at, True, 0)
        elif seen and tail:
            missing += 1
            if missing < 2:             # gone on two polls in a row, not a redraw glitch / 두 번 연속 없을 때만 (다시 그리는 중 아님)
                waits[pid] = (at, True, missing)
                continue
            del waits[pid]
            set_state(p, "run" if any(BUSY_RE.search(ln) for ln in tail) else "done", now)
        else:
            waits[pid] = (at, False, 0)


def wake_others():
    """Make the other sidebars re-read and redraw now (SIGUSR1). A hidden one draws only when woken, so a
    change made here (not by a hook, which wakes them all) stayed old there until its window came on screen:
    a done card you had looked at showed "done" for a moment in the next window
    다른 사이드바가 바로 다시 읽고 그리게 한다 (SIGUSR1). 숨은 사이드바는 깨울 때만 그려서, 훅이 아니라
    여기서 바꾼 것은 그 창이 화면에 나올 때까지 낡아 있었다: 보고 지나간 완료 카드가 다음 창에서 잠깐 완료로 보였다"""
    for l in tmux("list-panes", "-a", "-F", "#{pane_id} #{pane_pid} #{m:*hivemux-sidebar-view*,#{pane_start_command}}").splitlines():
        pid_, ppid, ok = (l.split() + ["", "", ""])[:3]
        if ok == "1" and pid_ != ME:
            try:
                os.kill(int(ppid), signal.SIGUSR1)
            except (OSError, ValueError):
                pass


def set_state(p, new, now):
    ts = str(int(now))
    pid = p["pane_id"]
    tmux("set", "-p", "-t", pid, "@claude_state", new)
    tmux("set", "-p", "-t", pid, "@claude_state_at", ts)
    tmux("set", "-w", "-t", pid, "@claude_state", new)
    if new != "wait":
        tmux("set", "-pu", "-t", pid, "@claude_wait")
    tmux("refresh-client", "-S")
    p["@claude_state"], p["@claude_state_at"] = new, ts
    wake_others()


def clear_interrupted(items, runs, now):
    """Esc in Claude stops the turn without any hook (no Stop), so the pane kept showing "working".
    While a pane runs, Claude's footer ends with "esc to interrupt" (in a narrow pane, the progress
    line stays); when both are missing on three
    polls in a row (not a redraw, not the moment between the prompt and the first frame), the turn
    was stopped: mark the pane idle. The next hook (a new prompt, a tool) sets it again.
    Claude 에서 Esc 로 멈추면 훅이 오지 않아 (Stop 없음) 계속 "작업 중"으로 보였다.
    작업 중에는 Claude 맨 아랫줄 끝에 "esc to interrupt" 가 (좁은 칸에서는 진행 줄이) 있다. 세 번 연속 없으면 (다시 그리는 중이나
    입력 직후 첫 화면 전이 아님) 멈춘 것이니 대기로 바꾼다. 다음 훅(새 입력, 도구)이 다시 정한다."""
    for pid in [k for k in runs if not k.startswith("bg") and not any(p["pane_id"] == k and p["@claude_state"] == "run" for p in items)]:
        del runs[pid]
    track_bg_shells(items, runs, now)
    # (background agents at work while Claude itself waits are left out / Claude 는 쉬어도 배경 에이전트가 일하는 칸은 뺀다)
    busy = [p for p in items if p["@claude_state"] == "run" and not p.get("@claude_bg")]
    if not busy:
        return
    # every one's screen from one tmux call; a pane gone meanwhile ends the list, the rest come with the next poll
    # 모든 칸의 화면을 tmux 한 번으로. 그 사이 사라진 칸이 있으면 거기서 끝나고 나머지는 다음에 읽는다
    args = [a for p in busy for a in ("display", "-p", "-t", p["pane_id"], "\x1e#{pane_id} #{pane_in_mode}", ";", "capture-pane", "-p", "-t", p["pane_id"], ";")]
    shots = {}
    for part in tmux(*args[:-1]).replace("\\036", "\x1e").split("\x1e")[1:]:
        first, _, screen = part.partition("\n")
        shots[first.split(" ")[0]] = (first.endswith(" 1"), screen)
    for p in busy:
        pid, at = p["pane_id"], p["@claude_state_at"]
        if pid not in shots or shots[pid][0]:
            continue                    # scrolled back: the screen is not Claude's now / 스크롤 중: 지금 화면이 아니다
        tail = [ln for ln in shots[pid][1].splitlines() if ln.strip()][-12:]
        st = runs.get(pid)
        missing = st[1] if st and st[0] == at else 0
        if not tail or any(BUSY_RE.search(ln) or SPIN_RE.match(ln) for ln in tail):
            runs[pid] = (at, 0)
            continue
        missing += 1
        if missing < 3:
            runs[pid] = (at, missing)
            continue
        del runs[pid]
        set_state(p, "idle", now)


# A background shell left when Claude's turn ended (a build, a data run, a wait loop, a dev server): Claude is told
# when it ends, but what it is cannot be told from its name (a "serve-build.mjs" is a server, a test run starts
# servers of its own). So the card says "waiting on a shell", apart from working, with the shell, and whether its
# processes use the CPU: running while they did in the last BG_QUIET seconds, quiet (for how long) when not. Quiet
# for BG_REST, Claude counts as done (it rests, the shell stays on its card): a dev server, or a wait that will not
# end, no longer reads as work. @claude_bg_cpu "<cpu s>|<at>|<last busy>|<rested>" on the pane, so every sidebar
# measures the same
# Claude 의 턴이 끝날 때 남은 배경 셸 (빌드, 데이터 수집, 기다리는 반복, 개발 서버): 끝나면 Claude 가 알림을 받지만,
# 무엇인지는 이름으로 알 수 없다 ("serve-build.mjs" 는 서버이고, 테스트 실행은 제 서버를 띄운다). 그래서 카드는
# 작업 중과 따로 "셸 기다림" 이라고 그 셸과 함께 적고, 그 프로세스들이 CPU 를 쓰는지 본다: 최근 BG_QUIET 초 안에
# 썼으면 실행 중, 아니면 조용함 (얼마나). BG_REST 동안 조용하면 Claude 는 끝난 것으로 친다 (쉰다, 셸은 카드에 남는다):
# 개발 서버나 끝나지 않는 기다림이 더는 작업으로 보이지 않는다. @claude_bg_cpu "<CPU 초>|<잰 때>|<마지막 바쁨>|<쉼>"
# 을 칸에 두어 사이드바마다 같게 잰다
BG_QUIET, BG_REST = 300, 1800
BG_BUSY = 0.02      # share of one core over a minute or more that counts as busy / 1분 이상 동안 코어 하나의 이 몫을 쓰면 바쁨
# a Bash call of Claude Code: its shell sources the snapshot of your shell first / Claude Code 의 Bash 호출: 셸이 먼저 내 셸의 스냅숏을 읽는다
SNAPSHOT = "/shell-snapshots/snapshot-"


def shell_command(args):
    """The command in a Bash call's shell: "... && eval '<command>' < /dev/null && pwd -P ..." / Bash 호출 셸 안의 명령"""
    cmd = args.split(" && eval '", 1)[-1]
    cmd = cmd.rsplit("' < /dev/null", 1)[0]
    return cmd.replace("'\\''", "'").replace("'\"'\"'", "'")


def cpu_secs(t):
    """ps's cputime ("1-02:03:04.5", "61:02.33", "0:04.87") in seconds / ps 의 CPU 시간을 초로"""
    days, _, t = t.rpartition("-")
    s = 0.0
    for part in t.split(":"):
        try:
            s = s * 60 + float(part)
        except ValueError:
            return 0.0
    return s + (int(days) * 86400 if days.isdigit() else 0)


def bg_shells(items):
    """{pane: [(command, cpu seconds of it and everything it started)]}: the shells a pane's Claude runs, from one ps
    {칸: [(명령, 그 셸과 그것이 띄운 모든 것의 CPU 초)]}: 칸의 Claude 가 돌리는 셸. ps 한 번으로"""
    kids, cpu = {}, {}
    # comm last but one: a name with spaces (an app's helper) only spoils args, not used for those
    # comm 은 끝에서 둘째: 이름에 띄어쓰기가 있으면 (앱의 도우미) args 만 틀어지고, 그것은 쓰지 않는다
    for ln in subprocess.run(["ps", "-ax", "-o", "pid=,ppid=,time=,comm=,args="], capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL).stdout.splitlines():
        f = ln.split(None, 4)
        if len(f) >= 4:
            kids.setdefault(f[1], []).append((f[0], f[3], f[4] if len(f) > 4 else ""))
            cpu[f[0]] = cpu_secs(f[2])

    def tree(pid, depth=0):
        return cpu.get(pid, 0.0) + (sum(tree(k, depth + 1) for k, _, _ in kids.get(pid, [])) if depth < 30 else 0.0)

    out = {}
    for p in items:
        if not p.get("@claude_session") or not p.get("pane_pid"):
            continue
        # Claude: the pane shell's child, or its grandchild / Claude: 칸 셸의 자식, 또는 손자
        claude = next((pid for pid, comm, _ in kids.get(p["pane_pid"], []) if re.search(r"(^|/)(claude|node)$", comm)), None) or next(
            (pid for k, _, _ in kids.get(p["pane_pid"], []) for pid, comm, _ in kids.get(k, []) if re.search(r"(^|/)(claude|node)$", comm)), None)
        if not claude:
            continue
        out[p["pane_id"]] = [(shell_command(a), tree(pid)) for pid, _, a in kids.get(claude, []) if SNAPSHOT in a]
    return out


def bg_quiet(p, total, now, start):
    """Seconds since the pane's shells last used the CPU (BG_BUSY over a minute or more), measuring as it goes;
    first measured, they count as busy at start
    칸의 셸들이 마지막으로 CPU 를 쓴 뒤 지난 초 (1분 이상 동안 BG_BUSY). 재면서 적는다. 처음 잴 때는 start 에 바빴다고 친다"""
    f = p.get("@claude_bg_cpu", "").split("|")
    try:
        last, at, busy, rested = float(f[0]), float(f[1]), float(f[2]), f[3]
    except (ValueError, IndexError):
        last, at, busy, rested = total, now, start, ""
    if total < last - 0.01:                                   # a process ended and took its time along / 끝난 프로세스가 제 시간을 가져갔다
        last, at = total, now
    elif now - at >= 60:
        if (total - last) / (now - at) >= BG_BUSY:
            busy = now
        last, at = total, now
    rec = f"{last:.2f}|{int(at)}|{int(busy)}|{rested}"
    if rec != p.get("@claude_bg_cpu"):
        set_bg(p, cpu=rec)
    return now - busy


def bg_rested(p):
    return p.get("@claude_bg_cpu", "").endswith("|1")


def set_bg(p, bg=None, what=None, cpu=None):
    """Write the background marks on the pane (and @claude_bg on its window too, for the status line); "" unsets
    배경 표시를 칸에 적는다 (@claude_bg 는 상태줄을 위해 창에도). "" 이면 지운다"""
    pid = p["pane_id"]
    for name, val, win in (("@claude_bg", bg, True), ("@claude_bg_what", what, False), ("@claude_bg_cpu", cpu, False)):
        if val is None:
            continue
        if val:
            tmux("set", "-p", "-t", pid, name, val)
            win and tmux("set", "-w", "-t", pid, name, val)
        else:
            tmux("set", "-pu", "-t", pid, name)
            win and tmux("set", "-wu", "-t", pid, name)
        p[name] = val


def bg_only(p):
    """Claude's turn is over and only background shells are left (no subagents): "waiting on a shell", not working
    Claude 의 턴은 끝났고 배경 셸만 남았다 (서브에이전트 없음): 작업 중이 아니라 "셸 기다림" """
    agents, shells = ([int(x) for x in p.get("@claude_bg", "").split() if x.isdigit()] + [0, 0])[:2]
    return p.get("@claude_state") == "run" and not agents and shells > 0


def bg_text(p, now, head=""):
    """How the shell does and what it is, for its card (how first: a narrow card cuts the end): "running · npm run
    build", "quiet 3h05 · until grep …"; head before it ("shell running · …": what it is about, plain without it,
    "running" read as Claude's work) / 카드에 적을 셸의 모습과 그 셸 (모습 먼저: 좁은 카드는 끝을 자른다):
    "실행 중 · npm run build", "조용함 3h05 · until grep …". 앞에 head ("셸 실행 중 · …": 무엇의 모습인지. 없으면
    "실행 중" 이 Claude 의 일로 읽혔다)"""
    f = p.get("@claude_bg_cpu", "").split("|")
    what = " ".join(p.get("@claude_bg_what", "").split())
    if len(f) < 3 or not f[2].isdigit():
        how = head      # not measured yet / 아직 재지 않음
    else:
        q = now - int(f[2])
        how = tr("실행 중", "running") if q < BG_QUIET else tr("조용함 ", "quiet ") + age(f[2], now)
        how = f"{head} {how}" if head else how
    return f"{how} · {what}" if how and what else how or what


def track_bg_shells(items, runs, now):
    """Background shells are counted and measured here (every 3 s, one ps): the Stop hook counts them when a turn
    ends, but a later turn (a message from another session) could end without them, and when one ended because
    someone stopped it no hook came. A pane waiting on shells is done when none is left on two checks in a row, or
    when they have been quiet for BG_REST; a pane just done goes back to waiting when its shells work. Background
    agents keep their own count.
    배경 셸은 여기서 세고 잰다 (3초마다, ps 한 번): Stop 훅이 턴 끝에 세지만, 다음 턴 (다른 세션의 메시지) 이 셸
    없이 끝나기도 했고, 누가 셸을 끄면 훅이 오지 않았다. 셸을 기다리는 칸은 두 번 연속 셸이 없거나 BG_REST 동안
    조용하면 끝난다. 막 끝난 칸은 그 셸이 일하면 다시 기다린다. 배경 에이전트는 따로 센다."""
    if now - runs.get("bg@", 0) < 3:
        return
    runs["bg@"] = now
    live = bg_shells(items)
    for p in items:
        pid, key = p["pane_id"], "bg:" + p["pane_id"]
        if pid not in live or p.get("@claude_offwork"):
            continue
        sh = live[pid]
        agents, shells = ([int(x) for x in p.get("@claude_bg", "").split() if x.isdigit()] + [0, 0])[:2]
        st = p["@claude_state"]
        if not sh:
            if p.get("@claude_bg_cpu") or p.get("@claude_bg_what"):
                set_bg(p, what="", cpu="")
            if st == "run" and p.get("@claude_bg") and shells and not agents:
                runs[key] = runs.get(key, 0) + 1
                if runs[key] >= 2:
                    del runs[key]
                    set_bg(p, bg="")
                    set_state(p, "done", now)
            continue
        runs.pop(key, None)
        if not p.get("@claude_bg_what"):
            # the command without the cd it starts with / 앞의 cd 를 뗀 명령
            set_bg(p, what=" ".join(re.sub(r"^\s*cd\s+(\"[^\"]*\"|'[^']*'|\S+)\s*(&&|;)\s*", "", sh[0][0]).split())[:120])
        # waiting on them: busy until now (the turn just ended); at rest: shells from before, not busy until seen to be
        # 기다리는 중: 지금까지 바빴다 (턴이 막 끝남). 쉬는 중: 전부터 있던 셸이니 바쁜 것을 볼 때까지 바쁘지 않다
        waiting = st == "run" and bool(p.get("@claude_bg"))
        quiet = bg_quiet(p, sum(c for _, c in sh), now, now if waiting else now - BG_QUIET)
        if st == "run" and p.get("@claude_bg"):
            if agents:
                continue
            if shells != len(sh):
                set_bg(p, bg=f"0 {len(sh)}")
            if quiet >= BG_REST:
                set_bg(p, bg="", cpu=p["@claude_bg_cpu"].rsplit("|", 1)[0] + "|1")
                set_state(p, "done", now)
        # just done (a turn the hook saw end without them) and they work: still Claude's work. Later, a dev server
        # busy for a while (pages opened) is not / 막 끝났고 (훅이 셸 없이 끝난 턴) 셸이 일한다: 아직 Claude 의 일이다.
        # 나중에 잠깐 바빠진 개발 서버 (페이지를 염) 는 아니다
        elif st == "done" and quiet < 60 and not bg_rested(p) and p.get("@claude_state_at", "").isdigit() \
                and now - int(p["@claude_state_at"]) < BG_QUIET:
            set_bg(p, bg=f"0 {len(sh)}")
            set_state(p, "run", now)


NOTIFY_GAP = 10      # seconds before the same pane may notify the same state again / 같은 칸이 같은 상태로 다시 알리기까지 초


def clear_quit(shells):
    """Claude quit but its state is still on the pane (SessionEnd not come yet, or the process was
    killed): after three polls with a shell in front, clear it like the SessionEnd hook does
    Claude 가 끝났는데 상태가 칸에 남음 (SessionEnd 가 아직 안 왔거나 강제 종료): 셸이 세 번 연속 앞에
    있으면 SessionEnd 훅처럼 지운다"""
    stale = {p["pane_id"] for p in PANES if p["@claude_state"] and p["pane_current_command"].lstrip("-") in SHELLS}
    for pid in list(shells):
        if pid not in stale:
            del shells[pid]
    for pid in stale:
        shells[pid] = shells.get(pid, 0) + 1
        if shells[pid] >= 3:
            del shells[pid]
            tmux("set", "-pu", "-t", pid, "@claude_state")
            tmux("set", "-pu", "-t", pid, "@claude_state_at")
            tmux("set", "-wu", "-t", pid, "@claude_state")


def notify_changes(items, seen, sent, now, emit):
    """Desktop notification when a task starts needing input or finishes.
    Every sidebar keeps the last (state, time) of each task; only the sidebar on screen sends,
    and tmux passes it to the terminals showing that window (also over ssh). A task in the window
    you are looking at (terminal focused) is left out. The first poll only records.
    작업이 입력 필요가 되거나 끝나면 데스크톱 알림을 띄운다.
    모든 사이드바가 작업마다 마지막 (상태, 시각)을 기억하고, 화면에 보이는 사이드바만 보낸다.
    tmux 가 그 창을 보여 주는 터미널로 넘긴다 (ssh 로 붙은 터미널에도). 지금 보고 있는 창(터미널에
    초점)의 작업은 빼고, 처음 읽을 때는 기억만 한다."""
    first = not seen
    fresh = {p["pane_id"]: (p["@claude_state"], p["@claude_state_at"]) for p in items}
    new = [p for p in items if not first and seen.get(p["pane_id"]) not in (None, fresh[p["pane_id"]])
           and p["@claude_state"] in ("wait", "done")]
    seen.clear()
    seen.update(fresh)
    if not new or not emit:
        return
    looking = {l.split(" ", 1)[0] for l in tmux("list-clients", "-F", "#{window_id} #{client_flags}").splitlines()
               if "focused" in l}
    for p in new:
        pid, st = p["pane_id"], p["@claude_state"]
        if p["window_id"] in looking:
            continue
        if st == "done" and p.get("@hivemux-quiet") == "done":   # a team member: the lead tells (bin/hivemux-team) / 팀원: 리드가 알린다
            continue
        if sent.get(pid, ("", 0))[0] == st and now - sent[pid][1] < NOTIFY_GAP:
            continue
        sent[pid] = (st, now)
        clean = lambda s: re.sub(r"[\x00-\x1f\x7f;]", " ", s).strip()
        body = f"{p['session_name']} · {STATE_TEXT[st]}"
        if st == "done" and bg_rested(p):
            # done because its shells were quiet for BG_REST, not because Claude said so: say that, and which shell
            # Claude 가 끝낸 것이 아니라 셸이 BG_REST 동안 조용해서 완료: 그렇다고, 어떤 셸인지 적는다
            what = " ".join(p.get("@claude_bg_what", "").split())
            body += tr(f" · 셸이 {BG_REST // 60}분 동안 조용함", f" · shell quiet for {BG_REST // 60} min")
            body += f" · {what[:40]}{'…' if len(what) > 40 else ''}" if what else ""
        osc = "\x1b]777;notify;%s;%s\x07" % (clean(task_name(p)), clean(body))
        # tmux passthrough: ESC doubled inside / tmux 패스스루: 안의 ESC 는 두 번
        with OUT_LOCK:
            sys.stdout.write("\x1bPtmux;" + osc.replace("\x1b", "\x1b\x1b") + "\x1b\\")
            sys.stdout.flush()


def write_all(tty, data, limit=0.5):
    """Write all of data to a pane's terminal: a whole frame is tens of KB and the terminal takes a few at a
    time, so one write left the rest out (half-drawn rows). False if it did not all go within limit seconds
    칸의 터미널에 data 를 모두 쓴다: 화면 하나는 수십 KB 이고 터미널은 몇 KB 씩 받아서, 한 번 쓰면 나머지가
    빠졌다 (반쯤 그려진 줄). limit 초 안에 다 못 쓰면 False"""
    try:
        t = os.open(tty, os.O_WRONLY | os.O_NOCTTY | os.O_NONBLOCK)
    except OSError:
        return False
    end = time.time() + limit
    try:
        while data:
            try:
                data = data[os.write(t, data):]
            except BlockingIOError:
                if time.time() > end:
                    return False
                select.select([], [t], [], 0.05)
        return True
    except OSError:
        return False
    finally:
        os.close(t)


def paint_resting(painted, scroll):
    """Keep the frames of resting sidebars (see REST_SH) current: a resting sidebar cannot draw, and the
    frame it left grew old, so the window you went back to after a while showed it and then jumped to the
    new one. One visible sidebar (the lowest pane number) draws them into their panes, only the rows
    that changed, and only when what it shows changed or its ages are 30 seconds old (drawing all of them
    every second took a third of a core) (painted: pane -> (size, rows, what it showed, when))
    쉬는 사이드바(REST_SH 참고)의 화면을 최신으로 둔다: 쉬는 사이드바는 그리지 못해서 남긴 화면이 낡았고,
    한참 만에 돌아간 창이 그 화면을 보이다가 새 화면으로 튀었다. 보이는 사이드바 하나(칸 번호가 가장
    작은 것)가 그 칸들에 그려 준다. 보여 줄 것이 바뀌었거나 시간 표시가 30초 지났을 때만, 바뀐 줄만
    (매초 모두 그리면 CPU 코어의 3분의 1을 썼다) (painted: 칸 -> (크기, 줄들, 보여 준 것, 시각))"""
    global SCROLL, SCROLL_TO, OFFICE_BTN, SHIFT_BTN, UPDATE_BTN, NOTE_BTN, SPOTS, GLOWS
    side = [p for p in PANES if p["pane_title"] == "hivemux-sidebar"]
    live = [p["pane_id"] for p in side if not p["@hivemux-rest"] and p["window_active"] == "1"
            and p["session_attached"] not in ("", "0")]
    if not live or min(live, key=lambda i: int(i[1:])) != ME:
        painted.clear()
        return
    now = time.time()
    # the same for every one of them but the card marked and the project: read once, not once a sidebar (there were 82)
    # 표시할 카드와 프로젝트 말고는 모두 같다: 사이드바마다가 아니라 (82개였다) 한 번만 읽는다
    v = view(PANES, ME)
    if not v:
        return
    items, _, _, _, sessions, homes = v
    # what a card shows: the whole pane title changes every second while a Claude works (its first letter turns), so
    # every resting sidebar was drawn again every second
    # 카드에 보이는 것만: 칸 제목은 Claude 가 일하는 동안 매초 바뀌어 (첫 글자가 돈다) 쉬는 사이드바를 매초 모두 다시 그렸다
    shows = repr([(q["pane_id"], q["session_name"], q["@claude_state"], task_name(q), state_line(q, q["@claude_state"])
                   if q["@claude_state"] in STATE_TEXT else "", q.get("@hivemux-team"), q.get("@hivemux-roleorder"), q.get("@hivemux-handoff"))
                  for q in items + homes] + [sessions, scroll, clocked_out(), update_new(), note_line(), REMOTE_MAC])
    by_win = {}
    for q in PANES:
        by_win.setdefault(q["window_id"], []).append(q)
    for p in side:
        pid = p["pane_id"]
        if p["@hivemux-rest"] != "1":
            painted.pop(pid, None)
            continue
        size = int(p["pane_width"]), int(p["pane_height"])
        wins = [q for q in by_win[p["window_id"]] if q["pane_id"] != pid]
        act = next((q for q in wins if q["pane_active"] == "1"), None) or next((q for q in wins if q["pane_last"] == "1"), None) or (wins[0] if wins else None)
        current, cur_sess = act["pane_id"] if act else "", p["session_name"]
        sig = shows, current, cur_sess
        old = painted.get(pid)
        # a change goes out within 3 seconds, the ages every 30: a window you go to draws its own at once
        # 바뀐 것은 3초 안에, 경과 시간은 30초마다: 옮겨 간 창은 바로 자기 화면을 그린다
        if old and old[0] == size and now - old[3] < (30 if old[2] == sig else 3):
            continue
        time.sleep(.003)     # on the writer thread: let the visible sidebar's frames through between panes / 쓰기 스레드에서: 칸 사이마다 보이는 사이드바의 프레임을 먼저 보낸다
        with RENDER_LOCK:
            keep = SCROLL, SCROLL_TO, OFFICE_BTN, SHIFT_BTN, UPDATE_BTN, NOTE_BTN, SPOTS, GLOWS
            try:
                SCROLL, SCROLL_TO = scroll, None       # as it will start when woken / 깨어날 때처럼
                lines, _ = render(items, current, *size, cur_sess, sessions, homes)
            finally:
                SCROLL, SCROLL_TO, OFFICE_BTN, SHIFT_BTN, UPDATE_BTN, NOTE_BTN, SPOTS, GLOWS = keep
        # the rows that changed, but all of them every 30 seconds: rows it took as unchanged may not be
        # what the pane shows (the sidebar drew there itself while awake)
        # 바뀐 줄만, 단 30초마다 모두: 안 바뀌었다고 본 줄이 칸에 보이는 것과 다를 수 있다 (깨어 있던
        # 사이드바가 직접 그렸다)
        if old and old[0] == size and now - old[3] < 30:
            frame = "".join(f"\x1b[{i + 1};1H{ln}" for i, ln in enumerate(lines) if i >= len(old[1]) or old[1][i] != ln)
        else:
            frame = "\x1b[H" + "\r\n".join(lines)
        painted[pid] = size, lines, sig, now
        if not frame:
            continue
        # woken since the snapshot (its window came on screen): it draws itself now, and this older frame went over
        # its first one / 스냅숏 뒤에 깨어남 (창이 화면에 나옴): 이제 스스로 그린다. 이 낡은 화면이 그 첫 화면을 덮었다
        if tmux("show", "-pqv", "-t", pid, "@hivemux-rest").strip() != "1":
            painted.pop(pid, None)
            continue
        if not write_all(p["pane_tty"], (frame + "\x1b[0m\x1b[H").encode()):
            painted.pop(pid, None)         # draw it whole next time / 다음에 통째로 그린다


def main():
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    tty.setcbreak(fd)
    out = sys.stdout
    # 1002: also report motion while a button is held (drag to reorder) / 버튼을 누른 채 움직임도 받는다 (끌어서 순서 바꾸기)
    out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[?1000h\x1b[?1002h\x1b[?1006h")
    # Show "getting ready" at once, until the first real frame (never an empty pane); not when waking from
    # a rest, whose last frame is still on the pane
    # 첫 화면을 그릴 때까지 "준비 중" 을 바로 보여 준다 (빈 칸으로 두지 않는다). 쉬다가 깨어날 때는 빼고:
    # 마지막 화면이 칸에 그대로 있다
    resumed = os.environ.pop("HIVEMUX_SIDEBAR_RESUMED", "")
    # a running sidebar does not rest: clear the mark here too (a shell resting since before the REST_SH fix
    # wakes without clearing it) / 돌고 있는 사이드바는 쉬지 않는다: 여기서도 표시를 지운다 (REST_SH 를
    # 고치기 전부터 쉬던 셸은 지우지 못하고 깬다)
    tmux("set", "-pu", "-t", ME, "@hivemux-rest")
    tmux("set", "-pu", "-t", ME, "@hivemux-respawn")      # bin/hivemux-sidebar respawn
    try:
        if resumed:
            raise OSError
        w0, h0 = os.get_terminal_size()
        ready = [Line(w0, C["bg"]) for _ in range(h0)]
        ready[1].put("  Claude", C["text"]).put(tr("  세션", "  sessions"), C["text3"])
        ready[3].put("  " + SPIN[0] + " ", C["run"]).put(tr("준비 중…", "Getting ready…"), C["text2"])
        out.write("\x1b[H" + "\r\n".join(l.render() for l in ready) + "\x1b[0m")
    except OSError:
        pass
    out.flush()
    # SIGUSR1 = re-read and redraw now (state change from a hook, grip pressed/released).
    # The handler does nothing; the wakeup fd makes select() return.
    # SIGUSR1 = 바로 다시 읽고 그리기 (훅의 상태 변경, 핸들 누름/놓음). 처리기는 비워 두고 wakeup fd 로 select() 를 깨운다.
    signal.signal(signal.SIGUSR1, lambda *_: None)
    signal.set_wakeup_fd(WAKE_W, warn_on_full_buffer=False)
    resized = [True]
    signal.signal(signal.SIGWINCH, lambda *_: resized.__setitem__(0, True))
    global FRAME, ANIM, NOW_T, TICK, PENDING, REMOTE_MAC, REST
    prev, prev_size = None, None     # last frame, for drawing only the rows that changed / 직전 프레임(바뀐 줄만 그리기용)
    border = os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-border")
    targets, heads, buf = {}, {}, ""
    global DRAG, SCROLL
    quits = {}                       # pane -> polls with a shell in front (see clear_quit) / 칸 -> 셸이 앞에 있던 횟수
    runs = {}                        # pane -> (state time, polls without the busy footer) (see clear_interrupted) / 칸 -> (상태 시각, 작업 중 표시가 없던 횟수)
    seen, sent = {}, {}              # notify_changes: pane -> (state, time); pane -> (state, sent at) / 칸 -> (상태, 시각); 칸 -> (상태, 보낸 시각)
    waits = {}                       # pane -> (state time, dialog seen, polls without it) (see clear_answered) / 칸 -> (상태 시각, 승인 창 봤음, 안 보인 횟수)
    snap, last_poll, last_spin, last_board, last_badge, woke = None, 0.0, None, None, None, False
    hidden_at = None                 # since when hidden (see REST_SH) / 언제부터 숨었나 (REST_SH 참고)
    code_at = time.time()            # last look at the code (code_changed) / 코드를 마지막으로 본 때 (code_changed)
    # Scroll is shared by every sidebar (each window has its own): after the wheel stops, this one
    # stores it in @hivemux-scroll and wakes the others, so the window you go to shows the same place
    # 스크롤은 모든 사이드바가 같이 쓴다 (창마다 사이드바가 따로 있다): 휠이 멈추면 @hivemux-scroll 에
    # 적고 다른 사이드바를 깨워서, 옮겨 간 창도 같은 자리를 보여 준다
    shared = tmux("show", "-gqv", "@hivemux-scroll").strip()
    if shared.isdigit():
        SCROLL = int(shared)
    painted, paint, polled, t0 = {}, False, False, time.time()    # see paint_resting; when this one started / paint_resting 참고; 시작 시각
    scrolled = 0.0                   # when the wheel last turned here / 여기서 휠을 마지막으로 굴린 시각
    board_blink = False
    REMOTE_ON = False
    dirty, motion = True, Motion()   # something may look different / 다르게 보일 수 있음

    def poll_once(scroll_now):
        """One poll: the panes, the settings, and the checks that read panes' screens (on the poller thread)
        한 번 읽기: 칸, 설정, 칸 화면을 읽는 확인들 (poller 스레드에서)"""
        nonlocal shared
        nowf = time.time()
        got = {"snap": snapshot()}
        if got["snap"] is None:
            return got
        # the settings and the screens in one tmux call, not one each (36 a second were started)
        # 설정과 화면을 tmux 한 번으로. 따로 부르지 않는다 (초당 36개를 띄웠다)
        head, *rest_ = (tmux("display", "-p", "#{@hivemux-scroll}\t#{@hivemux-anim}\t#{@hivemux-sidebar-rest}\t#{@hivemux-fps}\t#{@hivemux-notify}\t#{@hivemux-remote-clients}",
                             ";", "list-clients", "-F", "#{client_name} #{window_id}").splitlines() or [""])
        v, anim, rest, fps, notify, remote = [x.strip() for x in (head.split("\t") + [""] * 6)[:6]]
        scroll = None
        if v != shared:
            shared = v
            if v.isdigit() and not scroll_now:
                scroll = int(v)
        got["scroll"], got["shared"] = scroll, shared
        anim = anim != "off"
        got["rest"] = (float(rest) or float("inf")) if rest.isdigit() else 2.0
        # a screen attached from another Mac (bin/hivemux-attach): every animation frame and
        # status line spinner step would go over the network and make its typing lag, so keep
        # them still while it is attached, in every window, so a click to another window finds it still too
        # 다른 Mac 에서 붙은 화면 (bin/hivemux-attach): 애니메이션 프레임과 상태줄 스피너가 모두
        # 네트워크로 가서 입력이 느려지므로, 붙어 있는 동안 멈춘다. 클릭으로 다른 창에 가도 가만히 있게 모든 창에서
        # only screens still attached count: a detach the hook missed leaves its name behind
        # 지금 붙어 있는 화면만 센다: 훅이 놓친 분리는 이름을 남긴다
        remote = set(remote.split())
        clients = [l.split(" ", 1) for l in rest_ if " " in l]
        remote_on, remote_mac = any(c in remote for c, _ in clients), None
        if remote_on:
            anim = False
            # the Mac's name when hivemux connect told it (bin/hivemux-attach) / hivemux connect 가 알려 줬으면 그 Mac 이름
            macs = dict(l.split(" ", 1) for l in tmux("show", "-gqv", "@hivemux-remote-from").splitlines() if " " in l)
            remote_mac = next((macs[c] for c, _ in clients if c in remote and c in macs), "")
            # the name it goes by there (Settings, sent by its hivemux-ports) / 그 Mac 에서 정한 이름 (설정, 그 Mac 의 hivemux-ports 가 보냄)
            if remote_mac:
                remote_mac = tmux("show", "-gqv", f"@hivemux-name-{remote_mac}").strip() or remote_mac
        got["anim"], got["remote_on"], got["remote_mac"] = anim, remote_on, remote_mac
        # @hivemux-fps: animation frames per second (default 15) / @hivemux-fps: 초당 애니메이션 프레임 (기본 15)
        got["tick"] = 1 / max(2, min(30, int(fps))) if fps.isdigit() else 1 / 15
        snap = got["snap"]
        if snap[2] and scanner(nowf):
            clear_answered(snap[0], waits, nowf)
            clear_interrupted(snap[0], runs, nowf)
            clear_quit(quits)
        notify_changes(snap[0], seen, sent, nowf,
                       snap[2] and notify != "off")
        return got

    def quick_poll():
        """The first poll, woken into a window: just the panes and the settings, two tmux calls, so its first
        frame comes at once (the full poll, with the screen checks, follows on the poller); None when a screen
        from another Mac is attached, which needs the full one
        첫 읽기 (창에 들어와 깨어남): 칸과 설정만, tmux 두 번. 그래서 첫 화면이 바로 나온다 (화면 확인이 든
        전체 읽기는 poller 가 뒤이어). 다른 Mac 의 화면이 붙어 있으면 전체 읽기가 필요해 None"""
        nonlocal shared
        got = {"snap": snapshot()}
        if got["snap"] is None:
            return got
        anim, rest, fps, scroll, remote = (tmux("display", "-p", "#{@hivemux-anim}\t#{@hivemux-sidebar-rest}\t#{@hivemux-fps}\t#{@hivemux-scroll}\t#{@hivemux-remote-clients}")
                                           .rstrip("\n").split("\t") + [""] * 5)[:5]
        if remote.strip():
            return None
        shared = scroll.strip()
        got.update(scroll=int(shared) if shared.isdigit() else None, shared=shared, anim=anim.strip() != "off",
                   rest=(float(rest) or float("inf")) if rest.strip().isdigit() else 2.0, remote_on=False, remote_mac=None,
                   tick=1 / max(2, min(30, int(fps))) if fps.strip().isdigit() else 1 / 15)
        return got

    box, box_lock, want = [None], threading.Lock(), threading.Event()

    def poller():
        """Polls every second, or at once when asked (a wake, a click), and wakes the loop to draw
        매초, 또는 부르면 바로 (깨움, 클릭) 읽고, 그리라고 루프를 깨운다"""
        while True:
            want.wait(1.0)
            want.clear()
            try:
                got = poll_once(scrolled)
            except Exception:           # keep polling; the loop keeps the last state / 계속 읽는다. 루프는 마지막 상태를 쓴다
                try:
                    import traceback
                    with open(CRASH_LOG, "a") as f:
                        f.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')} poller {ME}\n{traceback.format_exc()}")
                except OSError:
                    pass
                continue
            with box_lock:
                box[0] = got
            try:
                os.write(WAKE_W, b"p")
            except OSError:
                pass
    threading.Thread(target=poller, daemon=True).start()
    # the status line's spinner and board are set and redrawn by tmux calls (5 ms each, several times a second):
    # done in order on a thread of their own, so a frame never waits for them
    # 상태줄의 스피너와 호출판은 tmux 호출로 정하고 다시 그린다 (한 번에 5ms, 초에 여러 번): 자기 스레드에서 차례로
    # 해서 프레임이 기다리지 않게 한다
    later = queue.Queue()

    def writer():
        while True:
            fn = later.get()
            try:
                fn()
            except Exception:
                pass
    threading.Thread(target=writer, daemon=True).start()
    try:
        while True:
            nowf = time.time()
            update_tick()
            # the poll runs on its own thread (poller below): its tmux calls and the screen checks of running
            # panes take 80-100 ms, and done here they stopped the animation for that long every second
            # 읽기는 자기 스레드에서 돈다 (아래 poller): tmux 호출과 작업 중인 칸 화면 확인에 80~100ms 가 들어,
            # 여기서 하면 매초 그만큼 애니메이션이 멈췄다
            if snap is None:
                got = quick_poll() or poll_once(None)
                want.set()          # the rest of the poll (the screen checks) right after the first frame / 나머지 읽기 (화면 확인) 는 첫 화면 바로 뒤에
            else:
                if last_poll == 0:
                    last_poll = nowf
                    want.set()
                with box_lock:
                    got, box[0] = box[0], None
            if got is not None:
                snap = got["snap"]
                if snap is None:
                    break
                shared = got["shared"]
                if got["scroll"] is not None and not scrolled:   # another sidebar scrolled / 다른 사이드바가 스크롤함
                    SCROLL = got["scroll"]
                ANIM, REST, REMOTE_ON, REMOTE_MAC, TICK = got["anim"], got["rest"], got["remote_on"], got["remote_mac"], got["tick"]
                paint, polled = snap[2], True
                # woken from a rest: draw everything once more, in case a frame for the rest landed after the first
                # 쉬다 깨어남: 쉬는 동안의 화면이 첫 화면 뒤에 왔을 수도 있어서 한 번 더 모두 그린다
                if resumed and nowf - t0 >= 0.5:
                    resized[0], resumed = True, ""
                # focus moved elsewhere (clicked another pane): close the menu / 다른 칸을 눌러 초점이 떠났으면 메뉴를 닫는다
                if MENU and tmux("display", "-p", "-t", ME, "#{pane_active}#{window_active}").strip() != "11":
                    menu_close()
            items, current, visible, cur_sess, sessions, homes = snap
            # a popup is open: do not draw (but always draw the first frame)
            # 팝업이 열려 있음: 그리지 않는다 (첫 화면은 그린다)
            if prev is not None and paused():
                r, _, _ = select.select([fd, WAKE_R], [], [], 0.2)
                for f in r:
                    try:
                        os.read(f, 1024)
                    except BlockingIOError:
                        pass
                continue
            animating = visible and ANIM and any(look_of(p) == "run" for p in items)
            # drawn between changes: the cells that move only (Motion) / 바뀐 것이 없는 동안: 움직이는 칸만 (Motion)
            if not dirty and got is None and prev is not None and not (woke or resized[0] or MENU or DRAG or scrolled or PENDING):
                moves = motion.frame(time.time()) if animating else ""
                if moves:
                    out.write(moves)
                    out.flush()
                still = True
            else:
                still = False
            dirty = False
            FRAME += 1
            NOW_T = time.time()
            # Spinner for running windows in the top status line (driven by the visible sidebar)
            # 맨 위 창 목록의 작업 중 스피너 (보이는 사이드바 하나가 맡는다)
            # 2 steps/s: each one is a tmux call and draws the whole status line again
            # 초당 2번: 한 번마다 tmux 를 부르고 상태줄 전체를 다시 그린다
            if visible:
                spin = SPIN[int(NOW_T * 2) % len(SPIN)] if animating and not REMOTE_ON and any(look_of(p) == "run" for p in items) else ""
                if spin != last_spin:
                    later.put(lambda spin=spin: tmux("set", *(("-g", "@claude_spin", spin) if spin else ("-gu", "@claude_spin")), ";", "refresh-client", "-S"))
                    last_spin = spin
            if visible and not (still and not board_blink):
                # a finished task you are looking at becomes "seen": on the screen that has the keyboard
                # focus, not one that is only attached (another Ghostty window, another Mac), where it
                # used to turn idle at once while you looked elsewhere
                # 보고 있는 완료 작업은 "봤음": 키보드 초점이 있는 화면에 떠 있을 때만. 붙어만 있는 화면
                # (다른 Ghostty 창, 다른 Mac) 에서도 바로 대기로 바뀌어, 다른 곳을 보는 동안 완료가 사라졌다
                done_here = next((p for p in items if p["pane_id"] == current and p["@claude_state"] == "done"), None)
                focused = done_here and done_here["window_id"] in {
                    l.split(" ", 1)[0] for l in tmux("list-clients", "-F", "#{window_id} #{client_flags}").splitlines()
                    if "focused" in l}
                if focused:
                    tmux("set", "-p", "-t", current, "@claude_state", "idle")
                    tmux("set", "-w", "-t", current, "@claude_state", "idle")
                    done_here["@claude_state"] = "idle"
                    wake_others()
                    if done_here.get("@hivemux-rolename"):   # a diet may wait for this (bin/hivemux-team seen) / 다이어트가 이걸 기다릴 수 있다
                        bg_run(os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-team"), "seen", current)
                # the pickup board (see board), redrawn on every screen only when it changes
                # 호출판 (board 참고). 바뀔 때만 모든 화면의 상태줄을 다시 그린다
                # the status line's left block, as wide as the sidebar (see status_text) / 사이드바 폭의 상태줄 왼쪽 칸
                key = (os.get_terminal_size()[0] + 1, tuple(s for s, _, _ in sessions),
                       status_text(items, os.get_terminal_size()[0] + 1))
                if key != last_badge:   # one tmux call a project: on the writer thread / 프로젝트마다 tmux 호출: 쓰기 스레드에서
                    later.put(lambda key=key: badges(*key))
                    last_badge = key
                # it blinks like the sidebar animates: not with animation off, nor while a screen from
                # another Mac is attached (every blink would go over the network)
                # 사이드바 애니메이션처럼: 애니메이션을 껐거나 다른 Mac 의 화면이 붙어 있으면 깜빡이지 않는다
                # (깜빡일 때마다 네트워크로 간다)
                b, board_blink = board(items, NOW_T, ANIM and not REMOTE_ON)
                if b != last_board:
                    def put_board(b=b):
                        if b != tmux("show", "-gqv", "@hivemux-board").rstrip("\n"):
                            tmux("set", "-g", "@hivemux-board", b)
                            for c in tmux("list-clients", "-F", "#{client_name}").split():
                                tmux("refresh-client", "-S", "-t", c)
                    later.put(put_board)
                    last_board = b
            # draw while visible; a hidden sidebar draws its first frame, when woken (a project closed, a state
            # changed) and after each poll, only the rows that changed: what changed with no hook waking it
            # (a field without a state change) showed old for a moment in the window you switched to
            # 보일 때 그린다. 숨은 사이드바는 첫 화면, 깨울 때 (프로젝트 닫힘, 상태 바뀜), 그리고 읽을 때마다
            # 바뀐 줄만 그린다: 훅이 깨우지 않은 변화 (상태는 그대로인 항목) 가 옮겨 간 창에서 잠깐 낡게 보였다
            if not still and (visible or prev is None or woke or polled):
                woke = polled = False
                w, h = os.get_terminal_size()
                with RENDER_LOCK:
                    lines, (targets, heads) = render(items, current, w, h, cur_sess, sessions, homes)
                    if motion.take(bool(MENU) or not animating):
                        prev = None
                # Draw only rows that changed since the last frame; a full redraw only on
                # the first frame or a resize. Cuts what tmux has to parse by ~10x.
                # 직전 프레임과 달라진 줄만 그린다. 첫 프레임과 크기 변경 때만 전체를 그린다.
                # NOTE: keep this separate from the input buffer `buf` (mixing them made the
                # sidebar parse its own output as keys and jump around)
                # 주의: 입력 버퍼 `buf` 와 다른 변수를 쓴다 (섞이면 자기 출력을 키로 읽어 마구 이동한다)
                if prev is None or prev_size != (w, h) or resized[0]:
                    frame = "\x1b[H" + "\r\n".join(lines)
                    resized[0] = False
                else:
                    frame = "".join(f"\x1b[{i + 1};1H{ln}" for i, ln in enumerate(lines) if i >= len(prev) or prev[i] != ln)
                if frame:
                    with OUT_LOCK:
                        out.write(frame + "\x1b[0m" + (motion.frame(NOW_T) if animating else ""))
                        out.flush()
                    if FRAME_LOG:
                        with open(FRAME_LOG, "a") as dbg:
                            dbg.write(f"{time.time():.4f} {len(frame)}\n")
                prev, prev_size = lines, (w, h)
            # after this one's own frame, which must not wait for them / 자기 화면을 그린 뒤에 (그 화면이 기다리지 않게)
            if paint:      # on the writer thread: drawing every resting sidebar takes up to a second / 쓰기 스레드에서: 쉬는 사이드바를 모두 그리는 데 1초 가까이 걸린다
                paint = False
                later.put(lambda sc=int(shared) if shared.isdigit() else 0: paint_resting(painted, sc))
            if PENDING:
                act, PENDING = PENDING, None
                act()
            hidden_at = None if visible else (hidden_at or time.time())
            if time.time() - code_at >= 2 and not (MENU or DRAG or PENDING):
                code_at = time.time()
                if code_changed():
                    out.flush()
                    tcset(fd, old)
                    os.environ["HIVEMUX_SIDEBAR_RESUMED"] = "1"      # the last frame is still up / 마지막 화면이 남아 있다
                    os.environ.pop("HIVEMUX_SIDEBAR_CRASHES", None)
                    os.execv(sys.executable, [sys.executable, CODE[1]])
            if hidden_at and time.time() - hidden_at >= REST and not (MENU or DRAG or scrolled):
                w, h = os.get_terminal_size()
                with RENDER_LOCK:
                    lines, _ = render(items, current, w, h, cur_sess, sessions, homes)
                out.write("\x1b[H" + "\r\n".join(lines) + "\x1b[0m\x1b[?1000l\x1b[?1002l\x1b[?1006l\x1b[H")
                out.flush()
                tcset(fd, old)
                # a shell cannot trap a signal it started with ignored (the launcher ignores SIGUSR2)
                # 셸은 무시된 채로 받은 신호를 잡지 못한다 (실행 파일이 SIGUSR2 를 무시한다)
                signal.signal(signal.SIGUSR2, signal.SIG_DFL)
                sh = "/bin/dash" if os.path.exists("/bin/dash") else "/bin/sh"
                os.execv(sh, [sh, "-c", REST_SH, os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-sidebar-view"), TMUX, CRASH_LOG])
            # a steady pace: the time this frame took comes off the wait / 일정한 속도: 이번 프레임에 든 시간을 기다림에서 뺀다
            wait_s = max(.004, TICK - (time.time() - nowf)) if animating else 1.0
            if visible and board_blink:          # wake for the next blink step / 다음 깜빡임에 맞춰 깬다
                wait_s = min(wait_s, 0.5 - (time.time() % 0.5) + 0.01)
            if scrolled:
                if time.time() - scrolled >= 0.25:
                    scrolled, shared = 0.0, str(SCROLL)
                    tmux("set", "-g", "@hivemux-scroll", shared)
                    wake_others()
                else:
                    wait_s = min(wait_s, 0.26 - (time.time() - scrolled))
            r, _, _ = select.select([fd, WAKE_R], [], [], wait_s)
            dirty = bool(r) or not animating
            if WAKE_R in r:
                try:
                    got_bytes = os.read(WAKE_R, 512)
                except BlockingIOError:
                    got_bytes = b""
                if got_bytes.strip(b"p"):       # a signal (a hook, a click elsewhere), not the poller / 신호 (훅, 다른 곳 클릭). poller 가 아님
                    last_poll, woke = 0, True
            if fd not in r:
                continue
            last_poll = 0  # re-read right after a click or key / 클릭/키 입력 뒤에는 바로 새로 읽는다
            try:
                chunk = os.read(fd, 1024).decode(errors="ignore")
            except BlockingIOError:     # ready, then gone (read elsewhere) / 준비됐다가 사라짐 (다른 곳이 읽음)
                continue
            if os.environ.get("HIVEMUX_DEBUG_INPUT"):   # debug: log raw input / 디버그: 받은 입력 기록
                with open(os.environ["HIVEMUX_DEBUG_INPUT"], "a") as dbg:
                    dbg.write(f"{time.time():.3f} {ME} {chunk!r}\n")
            buf += chunk
            order = os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-order")
            sess_of = {p["pane_id"]: p["session_name"] for p in items + homes}
            released = False
            for m in re.finditer(r"\x1b\[<(\d+);(\d+);(\d+)([Mm])", buf):
                b, x, y, kind = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)
                w_now = os.get_terminal_size()[0]
                row = y - 1
                if MENU:
                    # The menu takes the mouse: hover highlights, a left click runs an item, a click
                    # elsewhere closes it, a right click elsewhere opens it there
                    # 메뉴가 마우스를 받는다: 올리면 강조, 왼쪽 클릭은 실행, 다른 곳 클릭은 닫기, 다른 곳 오른쪽 클릭은 거기서 다시 열기
                    # in the box: where and as wide as drawn (draw_menu) / 상자 안: 그린 자리와 폭 (draw_menu)
                    bx = MENU.get("bx", 1)
                    at = MENU["at"].get(row) if bx <= x - 1 < bx + MENU.get("bw", w_now) else None
                    if b in (32, 35, 34):            # move / 움직임
                        MENU["sel"] = at
                    elif b == 0 and kind == "M":
                        MENU["press"] = at
                        if at is None:
                            menu_close()
                            released = True
                    elif b == 0 and kind == "m":
                        if at is not None and MENU["press"] == at:
                            menu_run(at)
                            released = True
                    elif b == 2 and kind == "m":
                        if at is None and x < w_now:
                            menu(row, pid=pick(targets, row, x), sess=pick(heads, row, x), items=items, homes=homes, x=x - 1)
                    continue
                if b in (64, 65):               # wheel: scroll the list 3 rows / 휠: 목록을 3줄씩 스크롤
                    SCROLL = max(0, SCROLL + (3 if b == 65 else -3))
                    woke, scrolled = True, time.time()
                    continue
                if b == 32 and kind == "M":     # motion with the left button held / 왼쪽 버튼을 누른 채 움직임
                    if DRAG:
                        if row != DRAG["y"] or abs(x - DRAG["x"]) > 1:
                            DRAG["moved"] = True
                        if DRAG["kind"] == "card":
                            o = pick(targets, row, x)
                            DRAG["over"] = o if o and sess_of.get(o) == sess_of.get(DRAG["src"]) else None
                        else:
                            DRAG["over"] = pick(heads, row, x) or sess_of.get(pick(targets, row, x))
                    continue
                if b == 2 and kind == "m":      # right button released: open the menu now, so this release cannot close it
                    # 오른쪽 버튼 뗌: 이때 메뉴를 연다 (누를 때 열면 이 뗌이 메뉴를 바로 닫아 버린다)
                    DRAG = None
                    # on a card: task menu; on a project name or empty space: new Claude / new project
                    # (empty space: for the project shown in this window). It keeps focus for its keys
                    # 카드: 작업 메뉴, 프로젝트 이름 줄이나 빈 곳: 새 Claude / 새 프로젝트 (빈 곳은 이 창의 프로젝트).
                    # 메뉴 키를 받도록 초점을 둔다
                    if x < w_now:
                        menu(row, pid=pick(targets, row, x), sess=pick(heads, row, x), items=items, homes=homes, x=x - 1)
                    else:
                        released = True
                    continue
                if b == 0 and kind == "m":      # left button released / 왼쪽 버튼 뗌
                    released = True
                    d, DRAG = DRAG, None
                    if not d:
                        continue
                    if d["moved"]:
                        if d["over"] and d["over"] != d["src"]:
                            subprocess.run([order, d["kind"], d["src"], d["over"]],
                                           stdin=subprocess.DEVNULL, capture_output=True)
                            last_poll = 0
                    elif d["kind"] == "group":       # click on a project name: go to it / 프로젝트 이름 클릭: 그 프로젝트로
                        tmux("switch-client", "-t", "=" + d["src"])
                    elif d["kind"] == "card" and any(p["pane_id"] == d["src"] for p in homes):
                        pass                         # a Claude at home: the menu clocks it in, not a click / 집에 간 Claude: 출근은 메뉴에서, 클릭은 아니다
                    elif d["kind"] == "card":
                        pid = d["src"]
                        # Double click: the first click may switch sessions, so remember it in a tmux global option
                        # 더블클릭: 첫 클릭이 다른 세션으로 이동시키므로 기록은 tmux 전역 옵션에 둔다
                        # with the screen that clicked: two screens clicking the same card made a rename
                        # 누른 화면과 함께: 두 화면이 같은 카드를 누르면 이름 바꾸기가 됐다
                        who = tmux("display", "-p", "-t", ME, "#{client_name}").strip()
                        last = tmux("show", "-gqv", "@hivemux-lastclick").split()
                        t = time.time()
                        tmux("set", "-g", "@hivemux-lastclick", f"{pid} {t:.3f} {who}")
                        if (len(last) == 3 and last[0] == pid and last[2] == who and t - float(last[1]) < 0.45):
                            tmux("set", "-gu", "@hivemux-lastclick")
                            rename(pid)
                        else:
                            goto(pid)
                    continue
                if kind != "M" or x >= w_now:   # grip column: tmux handles the drag (see hivemux.tmux) / 오른쪽 끝 핸들: 끌기는 tmux 가 처리한다
                    continue
                if b == 0 and UPDATE_BTN is not None and row == UPDATE_BTN:
                    DRAG, released = None, True     # update hivemux / hivemux 업데이트
                    bg_run(os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-update"), "--popup",
                           active_client(tmux("display", "-p", "-t", ME, "#{session_name}").strip()))
                    continue
                if b == 0 and NOTE_BTN is not None and row == NOTE_BTN[0]:
                    DRAG, released = None, True     # the error to report, or the usage stats question / 보고할 오류, 또는 사용 통계 질문
                    bg_run(os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-telemetry"),
                           "--error" if NOTE_BTN[1] == "error" else "--ask",
                           active_client(tmux("display", "-p", "-t", ME, "#{session_name}").strip()))
                    continue
                if b == 0 and SHIFT_BTN is not None and row == SHIFT_BTN:
                    DRAG, released = None, True     # clock in / 출근
                    bg_run(os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-shift"), "--popup", "on",
                           active_client(tmux("display", "-p", "-t", ME, "#{session_name}").strip()))
                    continue
                if b == 0 and OFFICE_BTN and row == OFFICE_BTN[0] and OFFICE_BTN[1] <= x - 1 < OFFICE_BTN[2]:
                    DRAG, released = None, True     # the bee office button / 벌 사무실 버튼
                    office()
                    continue
                if b == 0:
                    # Press: start a possible drag; it is a click if released on the same row
                    # 누름: 끌기 시작 후보. 같은 줄에서 떼면 클릭
                    DRAG = None
                    tp, hp = pick(targets, row, x), pick(heads, row, x)
                    if tp:
                        DRAG = {"kind": "card", "src": tp, "over": tp, "moved": False, "y": row, "x": x}
                    elif hp:
                        DRAG = {"kind": "group", "src": hp, "over": hp, "moved": False, "y": row, "x": x}
                    released = not tp and not hp
                # right press: nothing yet, the menu opens on release (above)
                # 오른쪽 누름: 아직 아무것도 하지 않는다. 메뉴는 뗄 때 연다 (위)
            # A left click no longer moves the focus here (share/hivemux.tmux MouseDown1Pane); a right click does,
            # for the menu's keys. When the focus is here with no menu, give it back to this window's work pane;
            # only then, so a card's goto() to a pane in this window is not undone
            # (otherwise the sidebar is saved/restored as active and the window gets named Python)
            # 왼쪽 클릭은 이제 초점을 여기로 옮기지 않는다 (share/hivemux.tmux MouseDown1Pane). 오른쪽 클릭은 메뉴 키를
            # 받으려 옮긴다. 메뉴 없이 초점이 여기 있으면 이 창의 작업 칸으로 돌려놓는다. 그때만: 카드의 goto() 가
            # 이 창의 다른 칸으로 옮긴 것을 되돌리지 않게 (안 그러면 초점이 사이드바에 남은 채 저장/복원되고 창 이름도 Python)
            if released and current and not MENU and tmux("display", "-p", "-t", ME, "#{pane_active}").strip() == "1":
                tmux("select-pane", "-t", current)
            rest = re.sub(r"\x1b\[<\d+;\d+;\d+[Mm]", "", buf)
            buf = ""
            # Keys are honoured only when a single key arrives on its own. Anything else
            # (escape sequences, pasted or injected text) is ignored, so stray input can
            # never fire a burst of jumps.
            # 키는 한 글자가 단독으로 들어왔을 때만 처리한다. 제어 신호, 붙여넣기, 다른 곳에서
            # 들어온 글자는 무시해서 엉뚱한 입력이 연속 이동을 일으키지 못하게 한다.
            if MENU and rest:
                # menu keys: ↑↓ choose, Enter run, the letter in (x) runs that item, Esc / q close
                # 메뉴 키: ↑↓ 고르기, Enter 실행, (x) 글자는 그 항목 실행, Esc / q 닫기
                live = [i for i, r in enumerate(MENU["rows"]) if r]
                cur = MENU["sel"] if MENU["sel"] in live else None
                if rest in ("\x1b[A", "\x1bOA", "\x1b[B", "\x1bOB"):
                    step = -1 if rest in ("\x1b[A", "\x1bOA") else 1
                    k = live.index(cur) + step if cur is not None else (0 if step > 0 else len(live) - 1)
                    MENU["sel"] = live[k % len(live)]
                elif rest in ("\r", "\n"):
                    if cur is not None:
                        menu_run(cur)
                        tmux("select-pane", "-t", current) if current else None
                elif rest in ("\x1b", "q", "\x03"):
                    menu_close()
                    if current:
                        tmux("select-pane", "-t", current)
                else:
                    hit = next((i for i in live if MENU["rows"][i][1] == rest), None)
                    if hit is not None:
                        menu_run(hit)
                        if current:
                            tmux("select-pane", "-t", current)
            elif rest and len(rest) == 1:
                if "1" <= rest <= "9":
                    tmux("run-shell", "-b", os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-agents") + f" jump {rest}")
                elif rest in ("q", "\x1b"):
                    tmux("select-pane", "-t", "{last}")
            elif rest and os.environ.get("HIVEMUX_DEBUG_INPUT"):
                with open(os.environ["HIVEMUX_DEBUG_INPUT"], "a") as dbg:
                    dbg.write(f"{time.time():.3f} {ME} IGNORED {rest!r}\n")
    finally:
        # on a crash the sidebar starts again in this pane (see restart): stay on the alternate screen, so
        # its last frame stays up until the new one draws / 오류로 끝나면 이 칸에서 다시 시작한다 (restart 참고):
        # 대체 화면에 그대로 남아 새 화면을 그릴 때까지 마지막 화면이 보인다
        crash = isinstance(sys.exc_info()[1], Exception)
        out.write("\x1b[?1003l\x1b[?1000l\x1b[?1002l\x1b[?1006l" + ("" if crash else "\x1b[?7h\x1b[?25h\x1b[?1049l\x1b[0m"))
        out.flush()
        # a signal can cut it short (EINTR, sidebar-errors.log): once more / 신호가 끊을 수 있다 (EINTR): 한 번 더
        for _ in range(3):
            try:
                tcset(fd, old)
                break
            except termios.error:
                pass


CRASH_LOG = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "hivemux", "sidebar-errors.log")


def restart():
    """An error ended the sidebar: write it to CRASH_LOG and start again in the same pane. Before, the pane
    closed, the work pane took the whole window, and the pane-exited hook made a new sidebar a moment later.
    Five crashes in a row, each within a minute of starting, end it as before (the hook still brings one back).
    오류로 사이드바가 끝남: CRASH_LOG 에 적고 같은 칸에서 다시 시작한다. 전에는 칸이 닫혀 작업 칸이 창을
    다 차지했고, 조금 뒤 pane-exited 훅이 새 사이드바를 만들었다. 시작하고 1분 안에 다섯 번 잇달아 끝나면
    전처럼 끝낸다 (훅이 다시 만든다)."""
    import traceback
    # the pane's terminal is gone (pane closed, tmux server ended): nothing to draw on, not a crash
    # 칸의 터미널이 사라짐 (칸이 닫힘, tmux 서버 끝남): 그릴 곳이 없을 뿐 오류가 아니다
    err = sys.exc_info()[1]
    if isinstance(err, OSError) and err.errno == errno.EIO:
        os._exit(0)
    try:
        if os.path.getsize(CRASH_LOG) > 256 * 1024:
            os.replace(CRASH_LOG, CRASH_LOG + ".old")
    except OSError:
        pass
    try:
        with open(CRASH_LOG, "a") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + ME + "\n" + traceback.format_exc() + "\n")
    except OSError:
        pass
    # the last one, for the "report an error" line (bin/hivemux-telemetry --error) / "오류 보고하기" 줄에 쓸 마지막 오류
    try:
        with open(os.path.join(os.path.dirname(CRASH_LOG), "error-report"), "w") as f:
            f.write("hivemux sidebar " + time.strftime("%Y-%m-%d %H:%M:%S") + "\n" + traceback.format_exc())
    except OSError:
        pass
    quick = time.time() - STARTED < 60
    n = int(os.environ.get("HIVEMUX_SIDEBAR_CRASHES", "0") or 0) + 1 if quick else 1
    if n >= 5:
        sys.exit(1)
    os.environ["HIVEMUX_SIDEBAR_CRASHES"] = str(n)
    os.environ["HIVEMUX_SIDEBAR_RESUMED"] = "1"          # the last frame is still up / 마지막 화면이 남아 있다
    time.sleep(0.5)
    launcher = os.path.join(os.path.dirname(os.path.realpath(__file__)), "hivemux-sidebar-view")
    os.execv(sys.executable, [sys.executable, launcher])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--name":
        fmt = US.join("#{%s}" % f for f in FIELDS)
        line = tmux("display", "-p", "-t", sys.argv[2], fmt).strip("\n")
        p = dict(zip(FIELDS, line.split(US)))
        print(task_name(p) if len(p) == len(FIELDS) else "")
        sys.exit(0)
    STARTED = time.time()

    def ended(sig, _):
        """A signal ends the sidebar (no error, so nothing was written): note it, unless it is the HUP of a closed
        pane / 신호로 끝남 (오류가 아니라 아무것도 남지 않았다): 적어 둔다. 닫힌 칸의 HUP 은 빼고"""
        # nor the HUP of bin/hivemux-sidebar respawn (the pane says @hivemux-respawn) / bin/hivemux-sidebar respawn 의 HUP 도 빼고
        here = tmux("display", "-p", "-t", ME, "#{pane_id} #{@hivemux-respawn}").split() if sig == signal.SIGHUP else [ME]
        if here == [ME]:
            try:
                with open(CRASH_LOG, "a") as f:
                    f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + ME + f"\n  ended by {signal.Signals(sig).name}\n\n")
            except OSError:
                pass
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, ended)
    signal.signal(signal.SIGHUP, ended)
    try:
        main()
    except KeyboardInterrupt:
        ended(signal.SIGINT, None)
    except Exception:
        restart()
