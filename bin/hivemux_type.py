"""Typing into a Claude's pane: the one way hivemux gives a Claude a prompt / Claude 칸에 치기: hivemux 가 Claude 에게
프롬프트를 주는 단 하나의 길.

Every place that hands a Claude a prompt (a team's diet steps and answers, an account move's wrap-up, the "go on
after the usage limit" line) goes through type_in, so each is marked as hivemux's (mark_typed, read by the
UserPromptSubmit hook so it is never taken for the user's), goes through hivemux's mod when the pane has it, and,
typed, is sent the same careful way. There were three copies, and one pressed Enter right behind a long text,
which Claude Code takes as a paste: the Enter became a new line and the prompt sat unsent.
Claude 에게 프롬프트를 주는 곳 (팀 다이어트 단계와 답, 계정 옮기기의 정리 부탁, 사용 한도 뒤 "이어서" 줄) 은 모두
type_in 을 거친다. 그래서 하나하나 hivemux 것으로 적히고 (mark_typed. UserPromptSubmit 훅이 읽어 사용자의 것으로
여기지 않는다), 칸에 hivemux mod 가 있으면 그것으로, 쳐 넣을 때는 같은 조심스러운 방식으로 보낸다. 전에는 세 벌이
있었고, 그중 하나는 긴 글 바로 뒤에 Enter 를 눌렀다. Claude Code 는 그것을 붙여넣기로 받아 Enter 가 줄바꿈이 되고
프롬프트가 보내지지 않은 채 남았다.
"""
import hashlib, os, re, shutil, subprocess, time

TMUX = shutil.which("tmux") or "/opt/homebrew/bin/tmux"
HERE = os.path.dirname(os.path.realpath(__file__))
PASTED_RE = re.compile(r"</?pasted_content\b[^>]*>")
TYPED_KEEP = 600        # seconds a typed prompt is waited for / 친 프롬프트를 기다리는 초


def tmux(*a):
    return subprocess.run([TMUX, *a], capture_output=True, text=True, stdin=subprocess.DEVNULL, errors="replace").stdout


# ── whose prompt: hivemux writes down what it types before typing it / 누구의 프롬프트: hivemux 는 칠 것을 먼저 적는다 ──
def typed_key(text):
    """The start of a prompt with Claude Code's paste wrapper and the spacing taken out: what the hook passes is
    cut at 400 bytes, so only the start is compared
    Claude Code 의 붙여넣기 감싸개와 띄어쓰기를 뺀 프롬프트의 앞부분: 훅이 넘기는 것은 400 바이트에서 잘리니 앞만 비교한다"""
    t = "".join(PASTED_RE.sub(" ", text).split())[:60]
    return hashlib.sha1(t.encode("utf-8", "replace")).hexdigest()[:12] if t else ""


def mark_typed(pane, text):
    """Write down on the pane that hivemux is about to type text / hivemux 가 text 를 치려 한다고 칸에 적는다"""
    k, now = typed_key(text), int(time.time())
    if not k or not pane:
        return
    old = [e for e in tmux("show", "-pqv", "-t", pane, "@hivemux-typed").split()
           if e.partition(":")[0].isdigit() and now - int(e.partition(":")[0]) < TYPED_KEEP]
    tmux("set", "-p", "-t", pane, "@hivemux-typed", " ".join(old[-7:] + [f"{now}:{k}"]))


def was_typed(pane, text):
    """The prompt is one hivemux typed: true once, the mark taken off / hivemux 가 친 프롬프트다: 한 번 참, 표시는 지운다"""
    k, now = typed_key(text), int(time.time())
    marks = tmux("show", "-pqv", "-t", pane, "@hivemux-typed").split()
    hit = next((e for e in marks if e.endswith(":" + k) and e.partition(":")[0].isdigit()
                and now - int(e.partition(":")[0]) < TYPED_KEEP), None) if k else None
    if hit:
        marks.remove(hit)
        tmux("set", "-p", "-t", pane, "@hivemux-typed", " ".join(marks))
    return bool(hit)


# ── the pane / 칸 ──
def prompt_free(pane):
    """Claude's prompt is empty (or shows its placeholder): typing there clobbers nothing
    Claude 입력창이 비었다 (또는 안내 문구만): 거기 쳐도 덮어쓰는 것이 없다"""
    # dim text there is Claude's suggestion of what to say next, not a draft: it goes away as you type
    # 거기 흐린 글은 다음에 할 말을 Claude 가 추천한 것이지 쓰다 만 글이 아니다: 치기 시작하면 사라진다
    lines = [l for l in tmux("capture-pane", "-e", "-p", "-t", pane).splitlines() if l.strip()]
    for line in reversed(lines[-12:]):
        t = re.sub(r"\x1b\[[0-9;]*m", "", line).strip()
        if t.startswith("❯"):
            rest = re.sub(r"\x1b\[2m.*?(\x1b\[(0|22)?m|$)", "", line.split("❯", 1)[1])
            rest = re.sub(r"\x1b\[[0-9;]*m", "", rest).replace("\xa0", " ").strip()
            return not rest or rest.startswith('Try "')
    return False


def wait_free(pane, most=3.0):
    """Wait (up to most seconds) for the prompt to come back empty after a turn; True once it has. In place of a
    fixed sleep, which was too short on a busy Mac and needlessly long on an idle one
    턴 뒤 입력창이 비어 돌아오기를 기다린다 (많아야 most 초). 돌아오면 True. 고정된 sleep 대신: 바쁜 맥에서는 너무
    짧았고 한가한 맥에서는 쓸데없이 길었다"""
    end = time.time() + most
    while True:
        if prompt_free(pane):
            return True
        if time.time() >= end:
            return False
        time.sleep(0.2)


def on_screen(pane):
    """The pane's window is shown on some screen (someone may be typing there) / 칸의 창이 어느 화면에 보인다 (거기서 치는 사람이 있을 수 있다)"""
    win = tmux("display", "-p", "-t", pane, "#{window_id}").strip()
    return bool(win) and win in tmux("list-clients", "-F", "#{window_id}").split()


def type_in(pane, text, attach=False, offscreen=False, free=False):
    """Have the pane's Claude take text as a prompt; True when it went in.
    Through hivemux's mod when the pane has it: it runs the text once the turn under way is done, and what the
    person is typing stays. Else typed: never into an open dialog (it would land there as an answer), with free only
    into an empty prompt, and with offscreen only while no screen shows the pane; on one line (a newline would send what comes
    before it), Enter after a pause (a long burst is taken as a paste, and an Enter right behind it is a new line),
    and once more if the text is still there. attach: the text has @file mentions to attach, which the mod's
    prompt does not do, so it is always typed (hivemux sends those right after a /clear, into an empty prompt)
    칸의 Claude 가 text 를 프롬프트로 받게 한다. 들어갔으면 True.
    칸에 hivemux mod 가 있으면 그것으로: 하던 턴이 끝나면 실행하고, 사람이 쓰던 글은 그대로다. 없으면 쳐 넣는다: 입력창이
    대화창에는 치지 않고 (대답으로 들어간다), free 면 입력창이 빌 때만, offscreen 이면 어느 화면에도 안 보일 때만. 한 줄로 (줄바꿈은 그 앞까지
    보낸다), 잠깐 쉬고 Enter (한꺼번에 들어온 긴 글은 붙여넣기로 받고, 바로 뒤 Enter 는 줄바꿈이다), 글이 그대로면 한 번
    더. attach: 붙일 @파일 언급이 있다. mod 의 프롬프트는 붙이지 않으니 늘 쳐 넣는다 (hivemux 는 그것을 /clear 직후 빈
    입력창에 보낸다)"""
    mark_typed(pane, text)
    if not attach and subprocess.run([os.path.join(HERE, "hivemux-mod"), "send", pane, text],
                                     stdin=subprocess.DEVNULL, capture_output=True).returncode == 0:
        return True
    if tmux("show", "-pqv", "-t", pane, "@claude_state").strip() == "wait" or (offscreen and on_screen(pane)):
        return False
    if free and not prompt_free(pane):
        return False
    line = " ".join(text.split())
    tmux("send-keys", "-t", pane, "-l", line)
    time.sleep(min(2.0, 0.4 + len(line) / 1500))
    tmux("send-keys", "-t", pane, "Enter")
    for _ in range(8):
        time.sleep(0.5)
        if prompt_free(pane):
            return True
    tmux("send-keys", "-t", pane, "Enter")
    time.sleep(0.5)
    return prompt_free(pane)


if __name__ == "__main__":
    # for shell scripts (bin/hivemux-rename): exit 0 when it went in / is free
    # 셸 스크립트용 (bin/hivemux-rename): 들어갔으면 / 비었으면 0 으로 끝난다
    #   python3 hivemux_type.py type-in <pane> <text> [--free] [--offscreen]
    #   python3 hivemux_type.py prompt-free <pane>
    #   python3 hivemux_type.py wait-free <pane> <seconds>
    import sys
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "type-in":
        sys.exit(0 if type_in(a[1], a[2], free="--free" in a[3:], offscreen="--offscreen" in a[3:]) else 1)
    if len(a) == 2 and a[0] == "prompt-free":
        sys.exit(0 if prompt_free(a[1]) else 1)
    if len(a) == 3 and a[0] == "wait-free":
        sys.exit(0 if wait_free(a[1], float(a[2])) else 1)
    sys.exit(2)
