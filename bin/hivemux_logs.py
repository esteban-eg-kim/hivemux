"""Logs and ledgers that grow / 커지는 기록과 장부.

A log (what happened, for finding out why: shift.log, resume.log, ...) is turned over past a size: the last one
stays as <name>.1, so it takes at most twice that. A ledger (what totals and reports are counted from: honey.log,
a team's handoffs.log, states.log, files.log) loses nothing: the lines of an earlier year move to <name>-<year>
<ext> once a new year has begun, and the readers read the years they are asked about. Only the current year is
read for the day, the week and the month, so a reading does not slow down year after year.
Ledger lines start with their epoch (then a space or a tab). The bash writers just append (bin/hivemux-hook);
the moving is done here, by the Python that writes or reads them.

기록 (무슨 일이 있었는지, 까닭을 찾으려고: shift.log, resume.log, ...) 은 크기를 넘으면 돌린다: 지난 것은
<이름>.1 로 하나만 남아서 많아야 그 두 배다. 장부 (합계와 보고서를 세는 것: honey.log, 팀의 handoffs.log,
states.log, files.log) 는 아무것도 잃지 않는다: 새해가 되면 지난해 줄은 <이름>-<연도><확장자> 로 옮기고, 읽는
쪽은 물은 기간의 해만 읽는다. 오늘, 이번 주, 이번 달은 올해 것만 읽어서, 해가 갈수록 읽기가 느려지지 않는다.
장부의 줄은 epoch 로 시작한다 (그 뒤 빈칸이나 탭). bash 로 쓰는 곳은 덧붙이기만 한다 (bin/hivemux-hook).
옮기기는 여기서, 그 장부를 쓰거나 읽는 파이썬이 한다.
"""
import fcntl, glob, os, re, time

LOG_MOST = 1 << 20          # a log's size before it is turned over / 기록을 돌리는 크기


def rotate(path, most=LOG_MOST):
    """Past most bytes, path becomes path.1 (the one before goes) / most 바이트를 넘으면 path 는 path.1 이 된다 (그 앞의 것은 지운다)"""
    try:
        if os.path.getsize(path) > most:
            os.replace(path, path + ".1")
    except OSError:
        pass


def log(path, text):
    """A line into a log, turned over past LOG_MOST / 기록에 한 줄. LOG_MOST 를 넘으면 돌린다"""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        rotate(path)
        with open(path, "a") as f:
            f.write(text if text.endswith("\n") else text + "\n")
    except OSError:
        pass


# ── ledgers / 장부 ──

def _epoch(line):
    head = line.split(None, 1)[0] if line.strip() else ""
    return int(head) if head.isdigit() else None


def _year(t):
    return time.localtime(t).tm_year


def archive(path, year):
    """<name>-<year><ext> / <이름>-<연도><확장자>"""
    base, ext = os.path.splitext(path)
    return f"{base}-{year}{ext}"


def archives(path):
    """[(year, file)] of the years moved out, oldest first / 옮겨 둔 해들, 오래된 것부터"""
    base, ext = os.path.splitext(path)
    out = []
    for f in glob.glob(glob.escape(base) + "-*" + glob.escape(ext)):
        m = re.fullmatch(re.escape(base) + r"-(\d{4})" + re.escape(ext), f)
        if m:
            out.append((int(m.group(1)), f))
    return sorted(out)


def _split(path, src, this):
    """src's lines to their years' files (and this year's back to path), then src away. A writer that had src open
    may still add a line while it is read: src goes only once a read finds nothing more, in place of waiting a
    moment and hoping (the hook writes these with >>)
    src 의 줄을 그 해의 파일로 (올해 것은 path 로) 옮기고 src 를 지운다. src 를 열어 둔 쪽이 읽는 동안 줄을 더할 수
    있다: 더 읽을 것이 없을 때에만 지운다. 잠깐 기다리고 바라지 않는다 (훅이 >> 로 쓴다)"""
    keep, old = [], {}
    with open(src, errors="replace") as f:
        while True:
            got = f.readlines()
            for line in got:
                t = _epoch(line)
                if t is not None and _year(t) < this:
                    old.setdefault(_year(t), []).append(line)
                else:
                    keep.append(line)
            if not got:
                time.sleep(0.05)        # one more look for a write that was under way / 쓰던 중인 것을 한 번 더 본다
                if not f.readlines():
                    break
                f.seek(0)
                keep, old = [], {}
    for y, lines in old.items():
        with open(archive(path, y), "a") as f:
            f.writelines(lines)
    if keep:                 # after what was written meanwhile: the readers go by time / 그 사이 쓴 것 뒤에: 읽는 쪽은 시각으로 본다
        with open(path, "a") as f:
            f.writelines(keep)
    os.unlink(src)


def roll(path):
    """Once a new year has begun: the earlier years' lines out of path. It is moved aside first (a writer appending
    meanwhile starts a new file, one that had it open goes on in the moved one), so no line is lost
    새해가 되면 지난해들의 줄을 path 에서 옮긴다. 먼저 옆으로 옮겨서 (그 사이 덧붙이는 쪽은 새 파일을 만들고, 이미
    열었던 쪽은 옮긴 파일에 이어 쓴다) 줄을 잃지 않는다"""
    this = _year(time.time())

    def due():
        if glob.glob(glob.escape(path) + ".rolling-*"):
            return True
        with open(path, errors="replace") as f:
            t = _epoch(f.readline())
        return t is not None and _year(t) < this
    try:
        if not due():
            return
        # alone, from the sidebars, the office and the team together: two that each split the same moved file put
        # a whole year in twice. Under the lock a moved file left over is one whose run was cut short
        # 혼자 한다 (사이드바, 사무실, 팀이 함께 읽는다): 둘이 같은 옮긴 파일을 각자 나누면 한 해가 두 번 들어갔다. 잠금
        # 안에서 남아 있는 옮긴 파일은 중간에 끊긴 것이다
        with open(path + ".roll-lock", "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            for left in glob.glob(glob.escape(path) + ".rolling-*"):
                _split(path, left, this)
            with open(path, errors="replace") as f:
                t = _epoch(f.readline())
            if t is None or _year(t) >= this:
                return
            moved = f"{path}.rolling-{os.getpid()}"
            os.rename(path, moved)
            _split(path, moved, this)
    except OSError:
        pass


def lines(path, since=None):
    """The ledger's lines (with those moved out of years from since's on; all with since None), oldest year first
    장부의 줄 (since 의 해부터 옮겨 둔 것과 함께, since 가 None 이면 전부), 오래된 해부터"""
    roll(path)
    first = _year(since) if since is not None else 0
    for y, f in archives(path) + [(None, path)]:
        if y is not None and y < first:
            continue
        try:
            with open(f, errors="replace") as fh:
                yield from fh
        except OSError:
            pass


def append(path, line):
    """A line into a ledger / 장부에 한 줄"""
    roll(path)
    with open(path, "a") as f:
        f.write(line if line.endswith("\n") else line + "\n")


def first_epoch(path):
    """The epoch of the ledger's first line, moved out or not (None: empty) / 장부 첫 줄의 epoch (옮겼든 아니든, None: 비었다)"""
    for _, f in archives(path) + [(None, path)]:
        try:
            with open(f, errors="replace") as fh:
                t = _epoch(fh.readline())
            if t is not None:
                return t
        except OSError:
            pass
    return None


def tail(path, n):
    """The last n lines, reaching into the last year moved out when this one has fewer
    마지막 n 줄. 올해 것이 모자라면 옮겨 둔 마지막 해에서 채운다"""
    try:
        with open(path, errors="replace") as f:
            out = f.read().splitlines()[-n:]
    except OSError:
        out = []
    old = archives(path)
    if len(out) < n and old:
        try:
            with open(old[-1][1], errors="replace") as f:
                out = f.read().splitlines()[-(n - len(out)):] + out
        except OSError:
            pass
    return out
