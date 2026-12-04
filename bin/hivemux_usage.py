"""Token usage index / 토큰 사용량 색인.

Claude Code writes every request's usage into its transcript (~/.claude/projects/*/<session>.jsonl) and deletes
transcripts after 30 days. Counting a day from them meant reading whole files (13-20 seconds for a team), and a
deleted transcript took its numbers with it. Here each request's usage is copied once into a SQLite file
($XDG_DATA_HOME/hivemux/usage.db): a transcript is read only from where the last reading stopped, so the numbers
stay after the transcript goes and a day is one query. The transcripts stay the source; this file can be deleted
at any time and is built again from what is left of them.

Claude Code 는 요청마다 사용량을 대화 기록 (~/.claude/projects/*/<세션>.jsonl) 에 쓰고, 30일이 지나면 기록을
지운다. 그것으로 하루를 세면 파일 전체를 읽어야 했고 (팀 하나에 13~20초), 지운 기록과 함께 숫자도 사라졌다.
여기서는 요청마다 사용량을 SQLite 파일 ($XDG_DATA_HOME/hivemux/usage.db) 에 한 번 옮겨 둔다. 기록은 지난번에
멈춘 곳부터만 읽어서, 기록이 지워져도 숫자는 남고 하루는 쿼리 하나다. 원본은 여전히 대화 기록이다. 이 파일은
언제 지워도 되고, 남은 기록으로 다시 만든다.
"""
import datetime, glob, json, os, re, sqlite3, threading, time

DB = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "hivemux", "usage.db")
PROJECTS = os.path.expanduser("~/.claude/projects")
LOCK = threading.Lock()     # one writer in this process / 이 프로세스에서 쓰는 쪽은 하나
TS = re.compile(r'"timestamp":"([^"]+)"')
KINDS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")

SCHEMA = """
create table if not exists files (path text primary key, offset integer, turn text);
create table if not exists requests (sid text, id text, at real, model text, tokens integer, cache_read integer,
    cache_input integer, turn text, primary key (sid, id));
create index if not exists requests_at on requests (sid, at);
create table if not exists turns (sid text, at text, prompt text, primary key (sid, at));
"""


def connect():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    db = sqlite3.connect(DB, timeout=30)
    db.execute("pragma journal_mode=wal")
    db.executescript(SCHEMA)
    return db


def prompt_raw(o):
    """The text of a prompt (a person's, a teammate's or hivemux's), whitespace folded; "" for a tool result or a
    meta line. Its words for the report come later (bin/hivemux-team _prompt_text), in the language of that day.
    프롬프트의 글 (사람, 팀원, hivemux), 빈칸은 하나로. 도구 결과나 메타 줄이면 "". 보고서에 쓸 말은 나중에,
    그날의 언어로 붙인다 (bin/hivemux-team _prompt_text)."""
    m = o.get("message") if isinstance(o, dict) else None
    if o.get("type") != "user" or o.get("isMeta") or o.get("isSidechain") or not isinstance(m, dict):
        return ""
    c = m.get("content")
    if isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            return ""
        c = " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    return re.sub(r"\s+", " ", str(c or "")).strip()[:600]


def _epoch(ts):
    try:
        return datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def update(db, path):
    """Copy what was added to one transcript since the last reading / 기록 하나에서 지난번 뒤에 늘어난 것을 옮긴다"""
    sid = os.path.basename(path)[:-len(".jsonl")]
    row = db.execute("select offset, turn from files where path = ?", (path,)).fetchone()
    offset, turn = row if row else (0, None)
    try:
        size = os.path.getsize(path)
        if size < offset:           # written anew / 새로 쓰였다
            offset, turn = 0, None
        if size == offset:
            return
        f = open(path, "rb")
    except OSError:
        return
    reqs, turns = [], []
    with f:
        f.seek(offset)
        for raw in f:
            if not raw.endswith(b"\n"):     # still being written; read it next time / 아직 쓰는 중. 다음에 읽는다
                break
            offset += len(raw)
            user = b'"type":"user"' in raw and b'"type":"tool_result"' not in raw
            if b'"usage"' not in raw and not user:
                continue
            try:
                o = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(o, dict):
                continue
            if user:
                said = prompt_raw(o)
                if said:
                    turn = str(o.get("timestamp", ""))
                    turns.append((sid, turn, said))
                continue
            m = o.get("message")
            if not isinstance(m, dict) or m.get("role") != "assistant" or not isinstance(m.get("usage"), dict):
                continue
            at = _epoch(o.get("timestamp", ""))
            if at is None or not m.get("id"):
                continue
            u = m["usage"]
            n = sum(int(u.get(k) or 0) for k in KINDS)
            # the context is the last main-model step's: with an advisor the usage adds up all steps of the request
            # 컨텍스트는 마지막 주 모델 단계의 것: 어드바이저가 있으면 usage 는 요청의 모든 단계를 더한다
            steps = [i for i in (u.get("iterations") or []) if isinstance(i, dict) and i.get("type") == "message"]
            c = steps[-1] if steps else u
            reqs.append((sid, m["id"], at, re.sub(r"^claude-|-\d.*$", "", str(m.get("model", ""))), n,
                         int(u.get("cache_read_input_tokens") or 0), sum(int(c.get(k) or 0) for k in KINDS[:3]), turn))
    with db:
        # the first line of a request is kept (later lines of the same request repeat it) / 요청의 첫 줄을 남긴다 (같은 요청의 뒷줄은 되풀이다)
        db.executemany("insert or ignore into requests values (?,?,?,?,?,?,?,?)", reqs)
        db.executemany("insert or ignore into turns values (?,?,?)", turns)
        db.execute("insert or replace into files values (?,?,?)", (path, offset, turn))


def transcript(sid):
    hits = glob.glob(os.path.join(PROJECTS, "*", sid + ".jsonl"))
    return hits[0] if hits else None


def day(sids, start, end):
    """Tokens of these sessions between start and end: total, by model, the cache part, and the 5 costliest turns
    (prompt, its time, tokens, requests). A request copied into two sessions (a fork) counts once.
    이 세션들의 start~end 토큰: 합계, 모델별, 캐시 몫, 가장 많이 쓴 턴 5개 (프롬프트, 시각, 토큰, 요청 수).
    두 세션에 복사된 요청 (fork) 은 한 번만 센다."""
    with LOCK:
        db = connect()
        try:
            for sid in sids:
                path = transcript(sid)
                if path:
                    update(db, path)
            rows = {}
            for sid in sids:
                for r in db.execute("select id, model, tokens, cache_read, cache_input, turn from requests"
                                    " where sid = ? and at >= ? and at < ?", (sid, start, end)):
                    rows.setdefault(r[0], (sid,) + r[1:])
            total, models, cache, turns = 0, {}, {"read": 0, "input": 0}, {}
            for sid, model, n, cr, ci, turn in rows.values():
                total += n
                models[model] = models.get(model, 0) + n
                cache["read"] += cr
                cache["input"] += ci
                if turn is not None:
                    t = turns.setdefault((sid, turn), {"tokens": 0, "requests": 0})
                    t["tokens"] += n
                    t["requests"] += 1
            top = []
            for (sid, at), t in sorted(((k, v) for k, v in turns.items() if v["tokens"]), key=lambda kv: -kv[1]["tokens"])[:5]:
                p = db.execute("select prompt from turns where sid = ? and at = ?", (sid, at)).fetchone()
                top.append({"prompt": p[0] if p else "", "at": int(_epoch(at) or 0), "tokens": t["tokens"], "requests": t["requests"]})
            return total, models, cache, top
        finally:
            db.close()


def update_all(pause=0.005):
    """Bring every transcript in, a little at a time, so numbers stay after Claude Code deletes old ones
    (bin/hivemux-office runs it now and then) / 모든 기록을 조금씩 옮긴다. Claude Code 가 옛 기록을 지워도 숫자가
    남게 (bin/hivemux-office 가 가끔 부른다)"""
    paths = glob.glob(os.path.join(PROJECTS, "*", "*.jsonl"))
    db = None
    try:
        for path in paths:
            with LOCK:
                if db is None:
                    db = connect()
                update(db, path)
            time.sleep(pause)
    finally:
        if db is not None:
            db.close()


if __name__ == "__main__":
    # `hivemux_usage.py update-all`: bin/hivemux-office runs this in its own process, niced, so the office stays quick
    # bin/hivemux-office 가 따로, 낮은 우선순위로 돌린다. 사무실이 느려지지 않게
    import sys
    if sys.argv[1:] == ["update-all"]:
        update_all()
