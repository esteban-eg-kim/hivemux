# Changelog

## 0.1.107 — 2026-12-04

- French and Japanese: the sidebar width setting's "on release" (when you let go of the mouse) was translated as a
  released version; it now says letting go.
- German: the hivemux updates option "tell me" addressed you as "du" while the rest of the screens say "Sie"; it
  now reads "nur Bescheid geben".
- The sidebar's "plan" reason (a plan waiting for approval) read as a subscription plan in Japanese, Chinese,
  Spanish, French and German; it now says plan approval.
- Japanese, Chinese, Spanish, French and German: the screen text that was still in English is translated now. This
  covers the team page's levels, role kinds, diet steps, role states, watch results and board headings, the content
  team's starter goals, and the bee office's wait reasons and manager speech bubbles. The key lister
  (packaging/i18n-keys.py) now also finds text kept in tables and passed to tr later.
- The team mode "Save" is now "Economy" in English, so translations no longer mix it up with the Save button.
- "Pages…" in the README's menu list is "Docs…", as the menu says.

## 0.1.106 — 2026-12-04

- Chinese (简体中文), Spanish (Español), French (Français) and German (Deutsch): hivemux's screens come in these
  too, picked like Japanese (the Mac's language by default, or Settings → Language, or `hivemux setup --lang=zh|es|fr|de`).
  Traditional Chinese Macs get Simplified Chinese.
- Japanese: hivemux's screens (sidebar, popups, messages, the bee office, the team page, the band under Claude) now
  come in 日本語 too. The language follows the Mac's own language by default (Settings → Language → Auto); before,
  it was English unless the shell's locale was Korean, and `hivemux setup` fixed it at install time. Picking a
  language in Settings or `hivemux setup --lang=…` keeps it. Each language beyond English and Korean is one file,
  `share/lang/<code>.json`, keyed by the English text (`packaging/i18n-keys.py` lists what a file still lacks).
  A role speaks to you in the Mac's language even when the screen has no file for it.
- Renaming a project now carries everything kept by its name: its own account and fallback, whether it is hidden
  from the Claude app, and its Claudes clocked out by themselves (before, a renamed project ran on the account for
  all projects, showed in the Claude app again, and a reboot resumed a Claude that was clocked out). Its place in
  the sidebar order is kept under a lock, so a drag at the same time is not lost.
- A `#` in a project, folder or Claude name is kept as typed. tmux read it as a format, so a folder like `C#`
  lost its `#`, and `#(...)` in a name ran as a command.
- Clocking out: a Claude clocked out while another was being stopped is now stopped too (before, it stayed on
  overtime for good). Clocking in or out while a project closes no longer loses entries of the clock-out list.
- Connecting to another Mac whose login shell is fish, csh or another non-sh shell works: every remote command
  now runs in `/bin/sh` (before, connecting failed over and over, and ports, Ctrl+V and the office did nothing).
- The forwarded port list on the other Mac comes back after this Mac wakes from sleep; pressing `p` on two ports
  quickly opens both for a phone.
- hivemux and its mod no longer drop one of two commands sent to the same Claude at the same moment (a rename
  and a team message, say).
- The new-year move of usage logs runs once even when the sidebars, the office and the team read them together
  (before, a whole year could be counted twice).
- If tmux cannot start, other Ghostty windows no longer wait on it until that window is closed. A Claude Code
  update watcher that died while starting no longer stops later restarts. Update checks made while offline are
  tried again soon instead of a day later, and moving off the old Homebrew tap works on Linux.
- Connecting to another Mac: two connect windows to the same Mac no longer forward every port twice and delete
  each other's list; the second waits and takes over when the first closes. A Mac without IPv6 on loopback no
  longer sees every port as taken. A dev server run from a folder with "hivemux" in its name (like hivemux.dev)
  is no longer left out of the port list. Over Tailscale SSH or another ssh server, Ctrl+V and the office from
  the other Mac work again (their waiters were ended as leftovers). A hivemux installed with `HIVEMUX_DIR` or
  `XDG_DATA_HOME` there is found, and PATH no longer gets the same folders added again on each attach.
- Reboot restore: a Claude whose folder was not recorded no longer loses how it was started, and panes running
  dash, tcsh or ksh are resumed like the others.
- Updating Claude Code stops only Claude's own process for a conversation, not anything whose command line
  mentions its id, and waits for it to end instead of a fixed second.
- Sharing a page asks for a new link when the earlier one was made under another account than the project's
  own (it compared with the account for all projects).
- `DO_NOT_TRACK=0` now means the same everywhere (tracking allowed), as the telemetry already read it; the local
  command counts read it as "off".
- Yearly ledger roll no longer relies on a 0.2 s pause to catch a line written while it moves the file.
- Removed the status-line prompts kept for tmux older than 3.3 (hivemux needs 3.3): they built a tmux command
  from the typed name, and quotes in a name broke out of it.

- Sidebar: only one sidebar per server now reads Claudes' screens to see an answered dialog or an Esc that
  stopped a turn, and measures background shells. Every sidebar on screen did all of it, so with several screens
  the work multiplied and two could set a card's state over each other. If that sidebar goes away, another takes
  over within seconds.
- Sidebar: a hidden window's frame drawn for it no longer goes over the sidebar that just woke there. A double
  click (rename) needs both clicks from the same screen, so two screens clicking the same card no longer rename
  it. A desktop notice no longer lands in the middle of a frame and leaves stray letters.

- Teams: team.toml is read properly on the Python that comes with macOS. Single-quoted strings, a `[` or `{`
  inside a string, a `#` after an escaped quote, and triple-quoted text over lines no longer break it or read
  the wrong thing, and a mistake says its line. A role whose id cannot be used is shown on the team page
  instead of disappearing without a word.
- Teams: a role's kind is no longer guessed from its name ("qa" inside another word made a role a checker). It
  is what team.toml says, or else follows lead and read-only. Teams made before keep the kinds they showed:
  they are written into team.toml once. The page-sharing role is likewise no longer picked by the word
  "design".
- Teams: steps that waited a fixed second or two for Claude's prompt to come back after a turn now wait for the
  prompt itself, so they no longer type too early on a busy Mac. The same goes for renaming.
- Teams: disbanding takes every team mark off the roles' panes (some stayed and held a later Claude there or
  marked its prompts as hivemux's). A role's Claude is known by the pid its hook recorded, not by a process
  name. The day report counts a day the clocks change as 23 or 25 hours, and a file only renamed today no
  longer shows as new.

- Renaming a task no longer types `/rename` onto what you were writing in Claude's prompt (and sends both with
  Enter), or into an open dialog as an answer. It goes through hivemux's mod, or is typed only into an empty
  prompt; with a draft there, Claude gets the name when the next turn ends. Reconnecting Remote Control with the
  name also waits for an empty prompt, and if its menu has changed it closes it instead of pressing Enter on
  whatever is chosen.

- Accounts: with many accounts, adding an API key account looked as if a pasted key went nowhere. The list ran
  down over the line the key shows on, so the key was drawn over. The popup is now taller with more accounts, and
  when it still does not fit, the list scrolls with the selection (↑ / ↓ say how many more) so what you type and
  paste always shows.

- Sidebar and bee office: subagent counts, today's honey and the list of files a turn changed no longer lose
  updates when several hooks run at once (parallel tool calls, many subagents or panes). Two hooks that read the
  same value each wrote their own, so 40 subagents started together could show as 6, and one could stay "running"
  after all had returned. These updates now take turns.

- Teams: whether a diet waits because a role asked you something is no longer guessed from how its answer ends (a
  "?" or "let me know"). A quoted question or one asked back held diets for nothing, and a question in other words
  was missed. A diet now waits when the role opened a question in questions.md during that turn, and an answer you
  have not looked at yet is always kept for the fresh start to point to, whatever it says.

- API terminal: running background work (a shell, a subagent) is no longer ended by a reconnect. `/rename` and
  `/effort` wait for it to finish before connecting again, and so does going back to Claude Code. A diet first asks
  Claude to wrap the work up, at most twice, as Claude Code does. The ↓ menu now acts on the task you chose even
  when the list changes under it (it could stop another task or crash). Closing or killing the pane puts the
  terminal and the mouse wheel back. What tools and `!` commands print is cleaned: colours and links stay, but cursor
  moves, screen clears and progress bars no longer break the screen. In a short pane (a tight team grid) the input
  shrinks to keep a few rows of output, which used to vanish. When the Claude process behind it ends, it connects
  again (it used to sit with nothing behind the prompt), and stops after three breaks in a minute. A failing command
  or account check says so instead of closing the terminal, a key sequence split between two reads is no longer
  typed as text, and the account file is no longer reloaded every five seconds.
- Switching accounts (or a usage limit arriving) no longer restarts a Claude on your screen while you are typing in
  its prompt: it waits until you send or clear what you wrote.

- Teams: replacing a team with another template no longer leaves the old team's conversations to be resumed by the
  new roles: the old team is put away as with disband first, and replacing one whose Claudes are running asks you to
  stop or disband it. The diet button tells you when background work is still running (it never could).
- Linux: the daily update check no longer stops after the first one.

- Updating, restarting, clocking out or closing a Claude no longer stops another program in its pane. After Claude
  crashed, a dev server started there (`node server.js`) was taken for Claude: it was stopped and `claude --resume`
  was typed over it. Claude now notes its own process when it starts (bin/hivemux-claude-pid), and only that
  process is stopped; account checks no longer take any `node` for Claude either.
- After a reboot, panes that were running Python when saved are no longer closed as leftover sidebars; only the
  panes that really were sidebars are.
- Teams: edits that come at the same moment no longer undo each other. team.toml (the team page and the sidebar),
  the record of which Claude was which role (every role starting at once on `team up`) and the accounts at their
  usage limit (two reaching it together) are each changed under a lock; and a team's watches have one runner, so a
  check no longer runs twice and wakes the role twice.

- Typing into a Claude has one way now (bin/hivemux_type.py), used by teams and account moves alike. The account
  move's wrap-up request (about 900 letters) was typed with Enter right behind it; Claude Code took the burst as a
  paste, the Enter became a new line, and the request sat unsent while the move waited 20 minutes for notes. Typed
  prompts are now sent on one line, Enter after a pause and again if still there, never into an open dialog or over
  what you are typing; a diet's fresh start attaches its notes even when the project's path has a space in it; and
  the "go on after the usage limit" line no longer waits a fixed time first.

- Sidebar: clicking a card no longer leaves the keyboard dead. A click moved the focus to the sidebar and only the
  sidebar's own handling of the release moved it back, so a release it never got (a popup open, a sidebar just
  waking, a resize grip left set) left your keys going to the sidebar, which drops them. A left click now reaches
  the sidebar without taking the focus, the grip mark is cleared wherever the drag ends, and a card that goes to
  another pane of the same window stays there.
- Popups pause the sidebars under them in one place (hivemux-modal), one mark per open popup: a popup that was
  killed no longer pauses the sidebars for good, and closing one popup no longer unpauses another still open.
- Office: pages your Claudes made (artifact copies) open sandboxed, so a script in one can no longer press options,
  clock out or run anything through the office. Requests that act (answers, shifts, team edits, a connected
  computer's report over ssh) are taken only from the office's own pages, so another website cannot trigger them,
  even with an image link; and the office's pages cannot be shown inside another site's frame.

- Teams: role files follow the template's new wording. A project's role files were copied once from the template,
  so when an update changed a line (the web & app lead's board moved out of docs/board.md) the role kept working by
  the old one. hivemux now keeps the template as it was copied (`.hivemux/roles/.base/`) and, when the template
  changes, puts the new lines in where the role file still has the old ones; lines you changed stay yours. Teams made
  before this find the template version they started from. A running role whose file changed restarts when free.

- Teams: a question waiting for you stays on the Board until it is answered. hivemux used to close all of a role's
  open questions whenever you typed in its window, so asking that role something else ("is that fix deployed?") took
  its question off the Board before you had answered it; a diet's fresh start and the "go on after the usage limit"
  line did the same. Now only the team page (an answer or Mark answered) and the role itself (you answered in its
  window, and it writes the answer under the question) close one. Answers from the team page are written into
  questions.md before the role is woken, a question is found by its heading even after lines were added above it,
  and the role that asked is told the same way everywhere (a "개발2" question no longer goes to 개발, and English
  names work too). Roles point you to the team page's Board tab for their questions, not to a file of hivemux's.

- API terminals: background work is on the mode row, as in Claude Code: `1 shell` (or `2 background tasks` with
  subagents) and what the first one does, from the moment it starts until it ends. Before, only the sidebar showed
  it, and a terminal waiting on a shell looked as if nothing was going on. ↓ on an empty prompt lists them (what
  each does, how long it has run): Enter shows the last lines it printed and where the whole output is, x stops it,
  Esc closes the list.

- API terminals: going down the `/` menu no longer breaks the screen. A command whose description has a line break
  (the claude-api skill's) took two rows, so the prompt pinned at the bottom grew past its rows, pushed the screen up
  and left the old menu behind. Each command is now one row.

## 0.1.105 — 2026-12-04

- Teams: a role with an advisor is no longer stopped for a diet it does not need. The context size added up every
  step of an advisor request, so one advisor call read a 108K conversation as 218K; the role was told to stop for a
  diet, the diet did not come (it was under its line), and the role sat idle for three and a half hours in the middle
  of a task. The size is now the main model's last step, and a role told to stop whose diet is not due is told to go
  on. The team report's context figures are read the same way.

- hivemux moved to the hivemux organization: the code is at https://github.com/hivemux/hivemux and Homebrew installs
  with `brew install hivemux/tap/hivemux`. A copy installed from the old tap (`esteban-eg-kim/tap`) moves to
  `hivemux/tap` by itself on its next `hivemux update`. Old links to the repository still work.
- Extensions: `hivemux <name>` runs a `hivemux-<name>` installed apart (from `PATH`, like git-lfs); `hivemux help`
  lists them. The first, hivemux-swarm, is on the way.

## 0.1.104 — 2026-12-03

- Teams: the web & app template's lead no longer keeps its own `docs/board.md` beside the team's board (one such
  file had grown to 1.4 MB); it writes who does what on the board. A read-only role may keep its check scripts in
  its work folder.

- Teams: watches. A role hands hivemux a check to repeat (`hivemux team watch add <name> --run <script> [--mark <cmd>]
  [--every 30m | --at 09:00 --days weekdays] [--until pass|never|<date>]`): hivemux reads the mark (a deploy hash, a
  data version) and runs the script only when it changed, or at the set times, keeps the output in the role's
  `checks/` folder, and messages the role only when the script fails. Waiting and passing runs cost no tokens, and a
  watch goes on through diets and restarts. Every watch ends: once it passes, on a date, or after 7 days; the team
  page lists them with their last result and a Stop button, and disbanding the team stops them.
- Teams: role rules for checks, from one team's trial (a check role there read 510K tokens a request on average,
  opening pages one by one): what has a one-line expected result is checked by a script, not by Claude; a problem
  found by looking becomes a scripted check; a check prints `pass n · fail m` first and only failed lines, read with
  head; new data or a deploy is checked to be in before it is checked; packages match the lockfile before tests in a
  worktree; the lead writes done-criteria a script can check.

- Team report: token numbers come from a usage index (`~/.local/share/hivemux/usage.db`, SQLite). Each request's
  usage is copied once from Claude Code's transcripts, reading only what was added since last time, so a day's
  report opens in about 0.3 seconds and its numbers stay after Claude Code deletes transcripts older than 30 days.
  The office copies new usage every 30 minutes while it runs (the first time takes about half a minute for
  13 GB of transcripts). The file can be deleted any time; it is built again from the transcripts that are left.

- Office, team and docs pages: one menu, **Office · Team · Docs**, the same on all three (the team page had no way
  to the docs, the docs page none to the team). "Pages" is now "Docs" (also the sidebar's right-click menu and
  Settings), and the team page's Korean "판" tab is "상황판". The docs page now looks like the team page: the same
  warm colors, top bar, title row and tabs (HTML files · Artifacts), so moving between them does not shift.
- Team page: opens at once. Its title line's honey count asked for the whole day's report (13-20 seconds on a busy
  team, now 1-2); it now has a light count of its own. A past day's report is kept for 10 minutes, so moving
  between days is quick.
- Teams: a role that works on without resting now diets near its line. Diets waited for a rest, and busy roles
  rarely rest: in one team's day a single turn went on for a thousand requests past the line, and diets came at
  250-390K for lines of 120-160K. Once a role is 30K past its line while working, the next tool result carries a
  line asking it to finish the step, write its notes and end the turn; the diet follows. Once more 60K later.
- Teams: a role that waits in a loop (sleep, until, while) is told, at most once in 10 minutes, to start long work
  once in the background and take the notice instead: every check reads the whole conversation again (723 such
  commands in one team's day). Roles are also told to read several files or places in one command.
- Teams: a task's mockups (chosen or not) live in one folder and are deleted when the screen is built: the tester
  says so (or, with no tester, the role that built it after comparing), and the mockups' maker deletes the folder,
  keeping the decision as text. About once a week the lead lists old mockup folders for the user; nothing is
  deleted before the user says so.
- Teams: roles take screenshots to check something as small JPEGs of only the part they need, open each once, put
  them in `.hivemux/work/<role>/shots/` and delete them when the task is done (hivemux removes ones older than three
  days when the role starts). Only images a person or a document needs stay with the project's documents.
  Every opened image is kept several times over in Claude Code's record of the conversation: on one team the
  designer's record alone was 303 MB, nearly all screenshots.
- Team report: opens in about a second instead of 13 to 20. It read every Claude transcript the roles ever had
  (on a busy team 781 files, 6 GB) for one day; now it skips transcripts not written that day and lines from
  other days without decoding them. The numbers are the same.
- What only Claude reads is in English whatever the screen's language: a role's prompt, the diet's requests, the
  fresh start, what the team page types into a role. Notes, reference notes and messages between roles are terse
  English. What a person reads (answers, questions, the board, the Now and Next of notes) is in the user's
  language: hivemux's setting, else the system's locale (so a Japanese user gets Japanese though the screen is
  English), else the language the user writes in. Korean took more tokens than English for the same meaning, and
  these texts are read again on every request.
- Teams: a Board tab on the team page. The open questions come first, each with a box for its answer: Send sends
  one, Send all bundles what you wrote into one message per role (each role wakes once). Answers go straight to
  the role that asked, not through the lead, and are written under their questions in `.hivemux/questions.md`.
  Below are the lead's board (`.hivemux/board.md`, under 4,000 letters: now, progress, next, for you, decisions,
  good to know) and each role's notes, now and next. A lead had been printing its plans and passing on every
  teammate's result, over 10,000 messages in three days, and the questions scrolled away before they were read.
- Teams: roles write progress and finished work in their notes instead of reporting it to the lead, and tell the
  lead only when it has to hand them the next piece. The lead rewrites its board instead of stacking old ones (one
  had grown to 1.4 MB) and prints one line; a role that writes questions says only how many. Notes use fixed
  headings (Now, Next, Decisions, Key files) so the team page can read them.

## 0.1.103 — 2026-12-03

- Teams: each role's prompt carries rules that save tokens. Every tool call and every message received reads the
  whole conversation again; one team's day was 10,000 requests, most of them small steps. Long output goes to files
  and is read with tail or grep, screenshots are made smaller, shell commands go together and repeated
  run-check-fix loops go to a subagent, long work is started once and waited on, servers that stay up are started
  with `nohup` rather than as background shells, teammates get one message with
  what there is and no "got it" or progress questions (they read each other's notes), and reports stay short.
- Diets: a fresh start no longer writes out again what came before (the last answer, open questions, what was
  done, lists of things to do). With many open items that was a long answer of output tokens at every fresh
  start. They stay in a document (a team role's `.hivemux/run/<role>.start.md`, the API terminal's `.last.md` and
  notes), and the fresh start tells you its path in one line. Same in team roles and the API terminal.
- Teams: a role whose turns keep ending on background work (subagents, shells) now diets too. Such a turn never
  came to rest, so the diet never started: a role with a 120K line grew to 600K. Past its line it is now asked to
  finish or stop that work and note how to start it again (once more 20 minutes later, then no more); it diets
  at its next rest and its fresh start runs that work again from the notes. A server meant to stay up is not
  stopped: it is started again outside Claude (`nohup`), where it holds no diet back. **Diet now** does the same. The team
  page shows it as "Wrapping up background work".
- Accounts: each API key account shows whether its key can be used now (**✓ usable**, **✗ no credit**, **✗ key not
  accepted**), in the popup and in `hivemux account list`, checked by counting tokens, which costs nothing and is
  refused when the credit is gone. Adding a key checks its credit too: a key with none is still added, with a word
  that it has none (it was taken as good before, and failed at the first question).
- API terminal: the key's total under the input says "on this computer". It is what this computer's API terminals
  spent with the key, not what was spent with it elsewhere.
- Team page: the Setup tab no longer shakes when the page scrolls only a little. The title row goes thinner once
  scrolled, which made the page shorter and pulled the scroll back above the line, so it grew again, over and over;
  what it gives up now stays below it as space.

## 0.1.102 — 2026-12-02

- New project: `Enter` goes into the selected folder, as it is pressed by habit, and `Tab` starts the folder you are
  in (as does `Enter` on **▶ Start here** at the top). Going into a folder selects its first folder; a new folder
  (`Ctrl+N`) is gone into at once. The first window after install opens in your home folder, not above it, and
  closing it with `Esc` says where New project is.
- Setup: Remote Control is no longer on by default. It is Claude Code's own setting for every session on the
  computer, also outside hivemux, and the question now says so; `--remote` turns it on without asking.
- Setup: it says when Claude Code is not logged in yet (run `claude` once). The first window otherwise showed
  Claude's login screen while the sidebar said "no Claude".
- Docs: the setup questions as they are (up to six, each with its default and what it changes, Ghostty's other
  settings too).
- Setup: `hivemux` and `hm` work in the terminal you installed from. The PATH it adds is read by new shells only,
  so right after `curl … | bash` both were "command not found". When `~/.local/bin` is in your PATH (Claude Code's
  installer puts it there) setup links the two there; otherwise it says to run `exec $SHELL -l` or open a new tab.
  `hivemux uninstall` removes the links.
- API terminal: scrolled up, typing no longer jumps down to the end. The message you scrolled to stays in view
  while you write the reply under it, and a taller input keeps it there too; sending goes down to the end, where
  your line and its answer appear.

## 0.1.101 — 2026-12-02

- Teams: adding a role can be talked through with the team assistant. **Make it with AI** in the add form opens
  its panel for that one role: say what it should do, and it settles the role with you from the team and the
  project (its level and settings, and where its work overlaps another role's), with a prompt of its own that
  names whom it takes work from and hands it to. Review it, ask for changes, and **Add this role** adds it as it is.
- API terminal: what was printed while the pane was narrower (a smaller client attached, and tmux sizes the window
  to the latest one) stayed folded that narrow after it went wide again. A resize now draws the answers, tool
  results and your lines again at the new width, as Claude Code does.
- Teams: the Setup tab is laid out across the page. The team's ways (mode, done notifications, pages) sit in one
  strip, the roles in a row (the lead first, then Add a role), and the chosen role's sheet spreads in three columns
  under them: the role and how it works, its model, its prompt. Nothing folds and the sheet no longer runs far below
  the chart. "Flow" is now "order", as it only sets where a role is listed (the sidebar, the report), and the title
  row with its tabs stays at the top while the page scrolls.

## 0.1.100 — 2026-12-01

- API terminal: the name others find a session by (a team lead asked to message "wooriga-perf") stayed an old
  one: the name given in the sidebar was shown but not passed on, and `/rename`, which the sidebar sends, went to
  Claude as a question. It now takes the sidebar's name, and `/rename <name>` renames it there and then (on the
  same conversation, and in its transcript, so the name stays on going back to Claude Code).
- API terminal: the mouse wheel scrolled the whole pane in tmux's copy mode and the prompt went up with it. As in
  Claude Code, the wheel and PageUp/PageDown now scroll what was printed above the prompt, which stays; what comes
  meanwhile waits below, and the wheel down to the end or a key typed goes back to it. Selecting with the mouse is
  as before.
- Teams: on a project that runs on an API key, the team assistant answered with the API terminal's screen and its
  own instructions, broken up, instead of an answer: its question opened the terminal. A question asked once
  (`claude -p`) now goes to the key without a terminal and only the answer comes back. The team summary asks the
  same way.
- API terminal: a new conversation (a team role on an API key project, a new pane) had no conversation id on its
  pane, so the sidebar did not list it (a team started there did not show) and a restart began afresh. It takes its
  own id from the start and a restart goes on with it.
- API terminal: after the pane changed size (another screen, a wider or narrower window), the prompt could be drawn
  at the top with bits of the spinner ("3 6 9 24") left among the lines, and the prompt's rows went up into the
  history: tmux rewraps the screen to the new width, so the old prompt was no longer where it was erased. On a resize
  it now starts from an empty screen, as Claude Code does, prints the last lines again at the new width and puts the
  prompt under them.
- API terminal: a team role's advisor (`--settings {"advisorModel": …}`) was dropped; it is passed on now.
- Bee office: bees in the pool swim. They lie in the water with their heads out and swim the crawl, lengths up and
  down a lane of their own, turning at the wall; on the way in and out too. Before, they stood up in the water and
  went round in a small circle, as if walking. In 2D the swimmers go up and down the pool too.
- Bee office: the hot tub on the roof looked like a solid stone drum. It now has a rim round a tiled well with the
  water below it, bubbles and a little steam (more at night and in the snow), and the bees in it lean back with their
  arms on the rim.
- Bee office: the food truck is a kitchen inside, not a solid block: the cook stands on its floor behind a griddle
  with a pot under a hood, a fryer and a shelf of jars, and her whole upper body shows over the counter. On the
  counter: napkins, ketchup and mustard, a bell and a honey tip jar.
- Bee office: the food truck's cooks work in shifts. At nightfall the night cook (dark hat, round glasses) walks up
  to the truck's side, they have a word and swap, and the day cook walks off down the road; in the morning the other
  way round. With the truck shut they just swap. In 2D too.
- API terminal: after the pane grew taller (zoomed, or a popup closed), what came next was printed in among the old
  output, above its end. It now goes at the bottom.
- Accounts: the "restart in the same conversation. Switch?" question showed on one row with "y / n" and was cut off
  in a narrow popup. It now shows whole, over Switch / Cancel buttons (a click, ←→ and Enter, or y / n). Removing an
  account asks the same way, Cancel first.
- Sidebar: the right-click menu is navy with a blue edge. In the grey of the cards under it, it was easy to lose.
- Accounts: after Enter on an account, looking at every Claude took seconds with nothing on the screen, and Enter
  pressed again meanwhile answered the question that came next. A spinner now says what it is doing, and keys pressed
  while it works are dropped. Switching and removing show it too.
- Bee office: the floors above the lobby and the roof are open where the lift shaft goes through: the car rose
  through solid floors.

## 0.1.99 — 2026-11-30

- Bee office: a food truck on the plaza, across from the management office. It opens while the office works: a cook
  stands at the hatch and resting bees queue to buy something. A bee orders off the menu, the cook hands it over, and
  the bee eats it by the truck, the food in its hand. At night it stays open under a string of bulbs and sells
  late-night food. After hours or in the rain the shutter is down and nobody waits. In 2D too.
- Bee office: on the meter board by the management office, "100%" no longer runs off the right edge.
- Bee office: the management office is called "Management Office" in English (the sign said "MANAGEMENT") and
  관리사무소 in Korean (not 관리사무실). The signs shrink the name to fit.
- Bee office: the button (or `M`) that goes up close to the management office is now "Manager" (관리소장), as the view
  follows him on his rounds. In 2D it follows him too; before, it stayed on the booth.
- API terminal: an answer that only quoted "Credit balance is too low" showed the red "Credit used up" warning, as if
  the key had run out. It now shows only when the API says so.
- Window names: a window with no name of its own now shows "claude" while Claude runs in it, like the others. The API
  terminal showed "python3.12" (it is a python program), and scrolling showed "[tmux]". When Claude ends and the shell
  is back, the name follows the shell again.
- Bee office: it could stop opening ("… returned 1") once its port file named a port no server listened on (one
  started on another port and gone since): each open started a server that saw the running one and quit, and gave up.
  That one now writes its port back, so the office opens again.
- Rename task, rename project, new Claude: erasing the name with Backspace no longer moves the cursor up out of the
  input line. The colour of the › before it was counted as 30 letters, so the line editor thought the line wrapped.
- Popups in a narrow window: a row longer than the popup no longer runs over into the next one. What you type (the
  filter and new folder name in New project, the filter in Open, the host in Connect, the account name in Accounts)
  shows its end when it does not fit, and the keys at the foot are cut at the edge: on the last row they pushed the
  whole popup up a row every time it was drawn.

## 0.1.98 — 2026-11-30

- Sidebar: with two columns or more, projects no longer jump from column to column. The column a project goes in was
  chosen by its height, and that changed with the lines that come and go ("shell running", a question, "shell left",
  a team's hand-off): as a Claude went from work to a shell and back, the projects after it moved. Now only its name
  and a row per Claude count, so they move when a Claude or a project comes or goes.
- API terminal: an idle one no longer uses the CPU. It drew its prompt 8 times a second whether anything changed
  or not, 2-3% of a core each (with 38 open, about a whole core); now only while Claude works (the spinner) or
  when what it shows changes.
- Teams: the fresh start after a diet's /clear could stay in the prompt unsent (the Enter typed right behind the
  long text went in as a new line). Enter now comes after a pause, and once more if the text is still there.

## 0.1.97 — 2026-11-30

- Sidebar: a Claude whose turn is over with only background shells left is no longer shown as working. Its card says
  "on a shell" with ◌ (the window list too, instead of the spinner), and under it the shell and whether it still
  works: "shell running" while its processes used the CPU in the last 5 minutes, "shell quiet 2h05" when not. Quiet
  for 30 minutes, Claude counts as done, and the card keeps a "shell left" line. What is a server or a wait is no
  longer guessed from the command's name (a `node serve-build.mjs` server kept a pane "working" for hours, and so did
  a wait loop that never ended); every background shell counts, and what it does is measured. The head of the sidebar
  and each project count these apart (◌). When a pane goes to done this way, its notification says why: "done · shell
  quiet for 30 min · <the shell>".
- Bee office and team report: a Claude waiting only on background shells is no longer counted as working. Its bee
  rests (not overtime when you clock out), the team page shows "on a shell", and the team report counts that time
  apart from work.
- Claude Code: the hivemux line above the prompt has a blank row over it, apart from the line Claude Code ends a
  turn with.

## 0.1.96 — 2026-11-29

- Dotfiles kept as symlinks by a dotfile manager (stow, yadm, chezmoi's symlink mode, home-manager…) stay symlinks
  ([#3](https://github.com/esteban-eg-kim/hivemux/issues/3)): `hivemux setup`, `hivemux terminal` and
  `hivemux uninstall` now change the file the link points to, in place, instead of replacing the link with a
  copy (`~/.tmux.conf`, `~/.zshrc`, `~/.bashrc`, the Ghostty, kitty, Alacritty and WezTerm configs, and
  `~/.claude/settings.json`). The file's mode and hard links stay too, a file with nothing of hivemux in it is not
  touched on removal, and a file that cannot be written (a read-only link into the Nix store) is left as it is,
  with the lines to add yourself. Backups in `~/.local/share/hivemux/backups` now hold the file's content, not
  the link.
- The lines hivemux puts in your dotfiles work on every computer that shares them: they name this computer's
  hivemux through `~/.local/share/hivemux/current` (a link `hivemux setup` makes to where it is installed) with
  `$HOME` or `~`, not this install's path, so a repo of dotfiles used on a Mac with Homebrew and another with a git
  install, or on Linux, needs no change. Where hivemux is not installed they do nothing: tmux starts as usual
  (`source-file -q`), Ghostty, kitty, Alacritty, WezTerm and Terminal.app open your login shell, and the Claude Code
  hooks exit quietly. `hivemux update` rewrites the blocks in the new form; `hivemux doctor` checks the link,
  `hivemux uninstall` removes it.
- API terminal: Ctrl with a digit or a sign (Ctrl+1, Ctrl+<, Ctrl+=…) no longer types something like `[27;5;60~`;
  it does nothing, as in Claude Code, and Ctrl+- is Ctrl+_ (undo). Alt with a digit or sign, Alt+Shift with a
  letter, and Ctrl/Alt with Tab, Backspace or Enter are taken as those keys.

## 0.1.95 — 2026-11-29

- `hivemux update` and the new-version notice look at both hivemux.dev and GitHub's latest release and take the
  higher: the site had stayed at 0.1.89, so anyone on 0.1.89 or later heard of no newer version (and `hivemux
  update` said it was up to date).
- Going between Claude Code and the API terminal no longer leaves the pane at a shell when a Python fails to start:
  the API terminal is started on a Python seen to start (its own venv first, then any python3.x / python3 on PATH,
  wherever installed; each tried twice), not on whatever `/usr/bin/env python3` found (macOS's `/usr/bin/python3`
  once failed with `posix_spawn … Undefined error: 0`). With none, going back goes on to Claude Code without what
  was done meanwhile, and an API key account says so on screen. The API terminal also moves into its venv when
  started on the Python the venv was made from (uv's `python3.12` on PATH), which before went on without the SDK.

## 0.1.94 — 2026-11-29

- Usage stats (README "Usage stats"): one anonymous event a day (version, OS, how it was installed, language; no
  ID, a new random one each time), on by default and sent only after the notice has been shown (`hivemux setup`,
  or the sidebar's new notice line); how often each feature is used (menu items by their key letter, commands by
  name) only if you say yes. Off in Settings → Usage stats, `hivemux-telemetry ping off` or `DO_NOT_TRACK=1`.
- Right-click menu → **Send feedback…** opens a GitHub issue filled in with the version and the OS, in the browser
  of the computer you look from.
- After a sidebar error the sidebar shows **! report an error**: a click shows the error and opens a GitHub issue
  with it, the home folder and user name hidden.
- The settings popup puts a row on each line when it is too short for the usual spacing.
- Going back to Claude Code from the API terminal no longer hangs at "Going back to Claude Code…": the notes of
  what was done through the API now stay until Claude Code answers, and seeing them `hivemux-claude` sent the
  conversation back to the API terminal, which sent it back again, over and over (a copy of the notes a second
  and PATH growing until "Argument list too long"). PATH gets its folders added only once, and duplicates left
  by earlier runs are dropped.
- An API terminal sitting idle no longer grows PATH by its folders every 5 seconds (about 2 MB a day, until
  nothing could start).
- `/back` in the API terminal says the subscription can't be used yet instead of going round to the API again
  (and paying for a "read what was done" turn).
- The copies of what was done through the API, given to Claude Code to read, are removed once Claude Code has
  answered, and only the newest is kept meanwhile.
- An API key file holding only blanks counts as no key everywhere (it sent a pane back and forth), and a
  `@claude_launch` wrapper that runs `hivemux-claude` again is not run a second time.
- Popups (accounts, files and links, ports, settings, connections, new and closing projects) no longer blink
  while an arrow key is held, nor show the cursor running over them: a screen is written over the last one in a
  single update instead of being cleared first. The files and the ports lists move by every key held down (keys
  that came several to a read were dropped), and the account list keeps up with them: it asked tmux for the
  language for every word it drew (58 ms a key, now 7 ms).
- Logs no longer only grow: past 1 MB one is turned over, the last kept as `.1`. The ledgers totals and reports
  are counted from (`honey.log`, a team's `handoffs.log`, `states.log`, `files.log`) lose nothing: once a new
  year has begun the earlier years' lines move to `<name>-<year>.log`, read only for a report on those years, so
  the day, the week and the month read the current year alone (`bin/hivemux_logs.py`).
- A sidebar on screen starts again on new code by itself (an update, an edit), keeping its last frame: each read
  its code when it started or woke, so windows showed old and new sidebars side by side. A half-written or broken
  file is not taken.
- The sidebar's right-click menu is as wide as its items, not the whole sidebar, and opens where it was clicked (a
  card in the second column got it at the left edge), moved left only as far as it must to fit; the cards show on
  around it. A long card name in its title is cut short.
- The account usage bars in the sidebar sit at the middle of their line, level with the text beside them, not at
  its bottom.
- The new project popup no longer closes on an error when keys come quickly (an arrow key held past the end of the
  list, or a key right after opening a folder).
- The popups share one module (bin/hivemux_popup.py) for the language, colors, text widths, drawing, keys and the
  terminal, where each kept its own copy.

## 0.1.93 — 2026-11-29

- A conversation moved to the API terminal keeps its name in the sidebar. The name Claude Code gives a
  conversation by itself was not looked up, so the card showed the shell's command line instead
  ("cd /Users/…/project && --resume"). A conversation with no name yet shows the window's name, as under
  Claude Code.
- A reply to a team role running in the API terminal names that role in the sidebar and the bee office
  ("기획 → ds"), not the address it went to ("기획 → uds:/tmp/cc-socks/…"). Its Claude runs under the API
  terminal, not right under the pane's shell, where hivemux looked for it.
- An image pasted into the API terminal as its file's path (Ctrl+V on a screen from another Mac, or a file dragged
  in) stands as [Image #n], as in Claude Code, not as the path "/tmp/hivemux-paste-…/….png".

## 0.1.92 — 2026-11-28

- The API terminal no longer types a terminal's reply into its line ("[?2026;2$y" and the like, sometimes after
  Claude Code ran on the pane). Read as keys it was also an Esc, which stopped the work under way, and a line not
  empty kept it from moving to another API key or back to Claude Code.
- Ctrl and Alt with a letter work in the API terminal in the Korean input mode too: Ctrl+C typed
  "[27;5;12618~" into the line (tmux sends the key as the Hangul letter on it), and so did Ctrl with any letter
  when tmux sent it in its extended form. Shift+Space is a space ("[27;2;32~" before, with an Esc that stopped
  the work under way).
- The API terminal moves as soon as its project is set to another account (it looked every 20 seconds), and a
  message sent before it moved goes to the new account instead of the old one, whose credit may be gone ("Credit
  balance is too low").
- The API terminal's cost is right: it added up the SDK's running total at every answer, as if each were the
  turn's own, so the sum under the prompt and the cost after each answer grew far beyond what was spent.
- Under the prompt the API terminal also shows what all its API key's terminals have spent ("jijh-api total
  $12.30"), kept in a ledger per key (sdk/cost/<account>.tsv) from this version on.
- When the API key's credit is used up, the API terminal says so in red under the error and asks to change the
  project's account; it does not move by itself.

## 0.1.91 — 2026-11-28

- Move before the limit no longer asks: when a subscription has used 95% of its week or five hours (Settings →
  Move early), its Claudes wrap up and move to the account set for a usage limit, and every screen says how much
  is used, when it resets and where they go. The popup came at night unanswered, and the limit cut the work.
  Going on through the Agent SDK starts a new conversation, so each Claude first finishes its turn, starts
  nothing new, brings the step under way to a safe point and writes down where things stand; the API terminal
  reads that first. After 20 minutes it moves anyway.
- Move before the limit also works for a Claude started before hivemux's mod (it had no figures on its pane, so
  it never moved early): it takes its account's, as another Claude on it last reported them.
- The API terminal's prompt grows to show all of what you type, wrapped lines too, up to half the screen, then
  scrolls inside; before, a long line showed only its end on one row, and the box never passed three rows.

## 0.1.90 — 2026-11-28

- The API terminal now sees the account you choose for its project while it runs, not only the one it started
  for: choose a subscription and it goes back to Claude Code, choose another API key and it goes on with that
  key. Before, it kept going on with the first key, even with no credit left.
- Going back to Claude Code no longer loses the API terminal's conversation when the subscription turns out to
  be at its limit still. Its conversation and what it did are kept until Claude Code answers; at the limit
  again, the API terminal goes on with them.
- A Claude brought back (a restart, an account switch, a reboot) keeps its conversation's name in the Claude
  app, instead of a title made from its messages.

## 0.1.89 — 2026-11-27

- The API terminal (the Agent SDK, at a usage limit) now looks and works like Claude Code. It opens on Claude
  Code's banner and the end of the conversation drawn again. Answers are drawn from their markdown (bold,
  code, lists, tables, coloured code blocks) and wrapped under ⏺. The tools a turn reads and runs fold into one
  line ("Read 2 files, ran 3 shell commands"), and an edit shows its numbered lines on green and red. Your
  message sits on a grey band; the spinner, its verb and the tool under way sit above the prompt, which lies
  between two rules with the conversation's name; the mode is underneath. As in Claude Code, / lists the
  commands and @ the files above the prompt, ! runs a shell command, a long paste stands as [Pasted text #n],
  and Ctrl+C twice quits. It still says it runs on the API, and what it has cost.
- The API terminal no longer loses the rule and the mode under its prompt after the window is resized.

## 0.1.88 — 2026-11-27

- Teams: a restart (an account switch, a usage limit, a Claude Code update) no longer catches a role in the
  middle of its diet; it waits for it. A diet cut off some other way is forgotten, so the role diets again at
  its next line.
- A Claude brought back (a restart, clocking in, a reboot, a team starting) whose conversation has no
  messages, or no transcript at all, starts fresh under the same name: `--resume` of it failed with "No
  conversation found" and left the pane at its shell while the log said it had restarted. A Claude that does
  not stay up is now logged as a failure, with what it said.
- Sidebar: clicking a session from another Mac no longer makes the list jump or its note blink: while that
  screen is attached, every window's sidebar keeps still and shows the same "⇄ Mac attached · animation off"
  row.
- Bee office: no more flicker on the rooftop when zoomed out; the camera's near plane now follows the zoom.

## 0.1.87 — 2026-11-26

- Sidebar foot: one strip, darker than the list, for what is about the system rather than a project: the
  accounts' usage under "Usage · week · 5h" (each account's name, its week as a bar with the percent and its
  five hours, side by side when the sidebar is wide), then the keys on chips in a row, an update or the
  drag.
## 0.1.86 — 2026-11-26

- Bee office: a small management office on the plaza by the road, with a manager. He reads the paper at the
  counter, locks up when everyone clocks out and opens up when they clock in, welcomes a new bee at the gate
  and waves one off, rings a hand bell by a bee that has waited over two and a half minutes (once in ten),
  and reads each account's usage on the meter board out front: a lamp turns on the roof from 70% of a limit,
  a phone call from 90%. In the snow he sweeps the plaza, at night he walks it with a torch. The Management
  button in the floor bar (or M) takes you close to the booth and follows him on his rounds. In 2D too, the
  booth beside the building.

## 0.1.85 — 2026-11-26

- The status line's left block shows hivemux, the logo's hexagon and its name (⬡ hivemux), instead of the
  project you are in; in the sidebar the project you are in has hivemux's blue hexagon ⬢ before its name.
- Sidebar head in one row: "Claude" and how many, then each state with its mark (● need input, ⋯ running, ✓
  done), the office button on the right; on a narrow sidebar the words get shorter or go, and at the
  narrowest the button gives way (it is in the right-click menu too). The status line's marks and pickup
  badges take the sidebar's colours.
- Sidebar: the line of this window's Claude stands out more, lighter with its name bold. The lead wears a
  star after its name, gold in Graphite, yellow in Prism, instead of the word.

## 0.1.84 — 2026-11-26

- Sidebar: a wide sidebar puts the accounts' limits side by side, two at 66 columns, three at 100.
- Sidebar: a team's lead wears a small "lead" badge after its name.
- Sidebar themes, in Settings: Graphite, the grey tiles of 0.1.83, and Prism, the same layout with each project's
  tile and name band in its own colour and the brighter state colours of before.
- Sidebar: the state marks stand out more: ● waiting, a ring ◦ for resting, bolder and brighter than their text.

## 0.1.83 — 2026-11-26

- Sidebar redrawn simpler: a project is a grey tile under its name, which stands on a lighter band half a
  row taller above and below, with its waiting and working counts; no project colours, boxes in boxes or
  band of light. A Claude is one line with a small mark (• waiting, ⋯ working, ✓ done, · resting, done over
  an hour ago too), its name and time; a waiting one keeps its why under it. One clocked out reads "home" on
  the right in lavender, one working on after clocking out "overtime" after its name. A team's roles sit
  under ⁂ and the team's name behind a vertical line, the lead with "lead" after its name, the project's
  other Claudes a row apart after them. The team's last hand-off sits at the end of its line, a row apart,
  behind an envelope. Calmer colours throughout; 66 columns now make two columns of tiles.
- Sidebar: each login account's limits get a row of their own under the list, the week as a small bar (amber
  from 70%) with its percent, then the five hours. An account no Claude has reported on yet reads "not known
  yet" instead of being left out.

## 0.1.82 — 2026-11-25

- hivemux's mod for Claude Code (2.1.287 and later), which setup adds to `~/.claude/settings.json`
  (`env.CLAUDE_CODE_PLUGIN_DIRS`, removed by uninstall; a Claude takes it when it starts again):
  - Each account's weekly limit, as Claude Code reports it after each turn: at the bottom of the sidebar
    (`week default 23% · work 92%`, amber from 70%), in the account popup and `hivemux account list` with when
    it resets.
  - A line above the prompt: the team role, the context against the window, the 5-hour and weekly limits and
    the diet under way.
  - A team diet's `/clear` and notes request run inside Claude Code instead of being typed into the pane: what
    you were typing there stays as it was. The fresh start's request, with its attached notes, is still typed,
    into the empty box after the `/clear`; so is anything the mod has not taken within four seconds.
  - The pane gets Claude Code's own context figure and the window (`@claude_ctx_live`, `@claude_ctx_window`)
    and the limits (`@claude_limit_5h`, `@claude_limit_7d`). A `claude -p` or Agent SDK run in the pane leaves
    it alone.
- Accounts, move before the limit: when a subscription has used 95% of its week or of five hours, a popup asks
  whether to go on with the account set for a usage limit before the limit cuts a turn. On **Move**, each
  Claude moves once it is free and off the screen, and comes back when that window resets; on **Stay** it asks
  no more until then. Settings → **Move early · week** and **· 5 hours** (off, 80 to 98%; 95% by default). It
  needs hivemux's mod and an account to go on with.
- Renaming a Claude that is working no longer waits for its turn to end to send `/rename`: hivemux's mod runs
  it once Claude is free, typed into nothing (`bin/hivemux-mod send`, which team diets use too).
- Team report: the share of what the requests read that came from the cache, for the team and each role, and
  the five turns that read the most (a prompt and all the work after it, with how many requests it took). A
  wrapped prompt reads as what it was: a teammate's message, a background task's notice, a compact.
- Sidebar: a process whose command line `ps` cut in the middle of a Korean letter stopped a poll
  (`UnicodeDecodeError` in sidebar-errors.log).

## 0.1.81 — 2026-11-25

- The settings, open path, new project, connect and sidebar width popups have no bar on the left of the
  selected row: it is told by its tint, as in the account and port lists.
- Agent SDK: the status line under the prompt is plain text below the rule, as in Claude Code; it was drawn as
  a filled gray bar.
- READMEs: what is new, and how the monthly API credits of Max, Ultra and Team plans work with going on at the
  usage limit (the Korean one had nothing on API keys). New pictures of everything, with the sidebar as it is
  now, and `docs/preview/api.sh` for the API, account and phone ones.

## 0.1.80 — 2026-11-25

- Diets, when they should: a role whose last answer asked something was not put on a diet until you had
  answered, and any answer with the word "question" counted ("no questions left"). Of the 5.5 billion tokens
  one team read in a week, half were past the line, four fifths of those behind this. An answer that asks
  now waits like any other you have not read (until you looked and were away a minute, or half again the
  line), and is shown again after the fresh start. Only the end of the answer counts, and only if it asks.
- A teammate's message no longer marks a role's open questions answered, nor holds its diet as if you had
  asked something: both took any prompt for yours.
- A fresh start is smaller. Roles do without Workflow, SendFeedback, ReportFindings and ScheduleWakeup,
  whose descriptions went with every request (52K tokens at the start, 46K now; 33K without Artifact,
  below). `tools_off` in `team.toml` changes it for the team or adds for a role; a running role takes it
  when it starts again.
- What a role hands over: notes of 8,000 letters at most (`notes` in `[diet]`; asked once more when far
  past), records and reasons in `notes/<role>-ref.md`, no copies. The fresh start comes with the notes and
  what it used to open files for (the answer to show again, its open questions, what teammates are doing,
  the hand-offs of the last hour) attached, so it opens neither, and is told to read only the lines its next
  step needs. The same through the Agent SDK.
- Pages as files (settings: Pages to show; artifacts on claude.ai as before by default): Claudes write a
  page you are to see as one HTML file in the project, and publish it as an artifact only when you want it
  shared. In a team one role publishes and the others go without the Artifact tool, 13K tokens of every
  request. The Artifacts list is now Pages: the projects' HTML files too, with what each was shared as, and
  requests to copy that share one or gather the opinions left on it into `<name>.share.md` and the file.
  `hivemux team pages` or the team page sets one team.

## 0.1.79 — 2026-11-24

- Sidebar, much lighter: with 60 Claudes and 59 resting sidebars it used 35% of a core and the tmux server
  14%; now 6% and 4%, and a sixth of the output goes to the terminal. The visible sidebar drew every resting
  one again each second, because the first letter of Claude's title turns while it works; they are drawn when
  what a card shows changes, at most every 3 seconds. Between changes only the cells that move are drawn (the
  spinners, and the cells of the light band whose brightness changed) instead of the whole list being made
  again 30 times a second. A poll starts a few tmux commands instead of dozens, and the status line's spinner
  steps twice a second.
- Sidebar cards have no bar on their left, and the one you are in no white lines at its sides: the state is
  told by the sign and its color, a running card is blue, one that needs input is amber (it no longer pulses),
  the one you are in is lighter. The light band crosses a running card, then rests a moment. `@hivemux-fps` is
  15 by default.

## 0.1.78 — 2026-11-24

- Accounts, go on with an API key at the usage limit: `hivemux account add-key <name>` adds an account that
  runs on an Anthropic API key (asked for, checked, and approved for Claude Code beforehand), and `hivemux
  account fallback <name>` moves the Claudes of a subscription at its usage limit onto it in the same
  conversation; the one the limit cut off is asked to go on. They move back when the limit resets (the time in
  the limit message, else five hours), once off the screen and not working, also when stopped by an API error.
  The status line shows the account they run on. In the account popup: **Add API key account…** and **At a
  usage limit, go on with** (the first API key account added is picked). The key shows as you paste it (the
  middle of a long one left out); the paste brackets and spaces are dropped, and the popup no longer loses
  what is past the first 64 bytes of a paste, which cut keys short and had them refused.
- Accounts: a subscription Claude Code cannot use (a payment past due, billing, an account on hold) also goes
  on with the API key account, for a day or until that account is chosen again; it went on failing before.
- Accounts: the account to go on with at a usage limit can be set per project, in **Account for this
  project…** (`hivemux account fallback <name|off|all> -s <project>`): only the projects picked go on with the
  API key.
- Accounts, the API key account goes on through the Agent SDK by default (`bin/hivemux-sdk`): promotion
  credits that are for the Agent SDK only stopped Claude Code at "Credit balance too low". A small Claude Code
  made with the SDK runs in the pane with the same folder, tools, settings, CLAUDE.md, hooks and team role
  prompt; the conversation passes as documents, as a diet does (a handoff written from the end of the Claude
  Code conversation, and what it did, written after each turn). When the subscription can be used again it
  turns back into Claude Code on the same conversation, which reads what was done first. `hivemux account
  runner <name> claude` runs Claude Code on the key instead. Its screen is laid out as Claude Code's: the
  prompt between two rules with a status line under it (model, cost), `\` Enter or Esc Enter for a new line, a
  spinner with the seconds while it works, Esc to stop, slash commands with Tab completion (/help, /clear,
  /model, /cost, /back, /exit; others such as /compact go to the SDK) and the input history. The prompt stays
  while it works, as in Claude Code: what you send then joins the work under way (the SDK takes it in at its
  next step), and the spinner sits above the prompt. Set the project to another API key account while it runs
  and it starts again on that key at a quiet moment, resuming the same SDK conversation (all of it, not a
  handoff); a reboot on the API resumes it too. Going back to Claude Code ends it. The prompt is pinned to the
  bottom rows, as in Claude Code: the answer scrolls in the rows above (the terminal's scroll region, kept in
  tmux's history too) and the prompt is not drawn again for each line, so it no longer shakes while the answer
  comes. Typing no longer stutters: drawing the prompt asked tmux for the language on every key and every
  tick. Ctrl+V pastes the clipboard's image as `[Image #n]` and sends it with the message, as in Claude Code;
  an image file's path (dragged into the terminal) is sent as the image too. A path that starts with a slash
  is no longer taken for a command. Its session carries the name others message it by (a team role's
  `<project>-<role>`, else the conversation's): a team gone to the API took made-up names ("myapp-d1") and
  lost each other. It diets as a team role does, without typing into a prompt: through the API each turn sends
  the whole conversation again and is paid for. Past the line, once the answer has been seen, it brings the
  notes up to date and starts a fresh SDK conversation from them. A team role keeps its team's line, notes and
  diet.log; any other Claude diets too, at 150K tokens (`@hivemux-sdk-diet`, thousands, `off` to turn it off),
  with its notes in `handoff/<id>.notes.md`. The status line and the sidebar's bar show its context size.
  Shift+Enter makes a new line: it asks for extended keys as Claude Code does, so tmux tells Shift+Enter from
  Enter. Backspace or Delete takes a whole `[Image #n]` at once, as in Claude Code. The status line shows the
  effort, and `/effort low|medium|high|xhigh|max` changes it (connecting again on the same conversation).
  Enter on the completion menu takes the command picked ("/eff" went to Claude as it was), the menu also
  offers the SDK's own commands and skills, and a command neither knows is not sent.
- A conversation Claude Code moved into its daemon kept running there when its pane was restarted (an account
  switch), and the resume was refused ("That session is running in the background"): it is stopped first. A
  team role whose conversation the team did not see start comes back with its role's model, effort and prompt.
  It keeps the pane's title on the conversation's name, as Claude Code does: the sidebar showed the shell's
  command line ("cd … --resume …") as the card's name.
- Account popup: the selected row has no bar on its left.
- A Claude that Claude Code moved into its background daemon (it can do so while a subagent runs) lost its
  pane: the hooks ran there without TMUX_PANE, so the pane stayed "running" with an agent for days, without
  diets or done notifications, and a resume opened the conversation from before the move. The hook now finds
  the pane through the Claude that spawned the daemon and keeps the new conversation on it.
- Agent SDK: a big tool result (over 1MB on one line, a large file or image) stopped the pane with "JSON
  message exceeded maximum buffer size"; the limit is now 256MB, and a broken connection connects again on the
  same conversation instead of quitting. A pane that stopped while on the API comes back as Claude Code with
  what was done through the API, as a return from the SDK does.

## 0.1.77 — 2026-11-22

- Ports: closing the connected terminal window left the port list on the laptop. The window's HUP and the TERM
  from `hivemux connect`'s exit cut the clean-up short; the list now goes first and the clean-up is not cut. A
  list whose forwarding process is gone is dropped from the port list (also one left by an older version).
- Teams, done from the lead only: the pickup board (the numbered badges at the top right) still showed every
  role's done. A member's done stays off it now, as with the notification; needing input still shows.

## 0.1.76 — 2026-11-22

- Teams: done notifications from the lead only, by default. The lead gathers the others' work and tells you, so
  a done from every role was noise. Team page → Setup → **Done notifications** (Lead only / Every role), or
  `hivemux team notify lead|all`. A role that needs input still notifies.
- The lead's star is easier to see: ⭐ in the sidebar, a larger ★ on the office name tags.
- Ports, phone view: without `qrencode` it offers to install it right there (`i`: `brew install qrencode`,
  Homebrew itself left as it is) and shows the QR code as soon as it is in.
## 0.1.75 — 2026-11-22

- Ports: open a forwarded dev server on a phone. `p` in the port list (`Option+W`) forwards it on the Wi-Fi of
  the computer you connected from too and shows the address there (`http://192.168.x.x:5287`) with a QR code;
  `p` again closes it. The Homebrew formula now brings `qrencode` for the code. The selected row is a tinted
  line, without the bar on its left.
- Ports: a dev server started detached through pnpm 10+ (`pnpm dev --host`, run as `pnpm-native`) was not
  forwarded and not in the port list. It is now found like one started through npm or yarn.
- A Claude brought back by clocking in (or any start) could stay off the sidebar until you typed into it: on a
  busy Mac the start hook ran out of its five seconds before it set the state. The state is now set first, and
  the sidebar shows a running Claude with no state yet as resting.
## 0.1.74 — 2026-11-21

- A diet no longer clears a window you are reading. It used to start two minutes after you first looked at the
  answer, even with the window still in front of you; now it waits until you have been away from that window
  for a minute, for any turn, not only one you asked. A window left on screen with no key or mouse for five
  minutes counts as away. Past half again its line a role diets even while you read, and its fresh start shows
  the last answer again, word for word.
- Hide from the Claude app now works: a setting at start did not keep Remote Control off. hivemux reads the
  state from `/remote-control` itself ("Disconnect Remote Control" when connected) and disconnects through its
  menu, a busy Claude when its turn ends, and again when a restart or resume connects it anew. Showing it again
  connects it with its name.

## 0.1.73 — 2026-11-21

- Hide Claudes from the Claude app and claude.ai, for an account shared with someone else: right-click a card →
  **Hide from the Claude app**, or a project name → **Hide this project from the Claude app** (its team too).
  They start without Remote Control (merged into a role's own `--settings`), and the ones running restart in
  the same conversation; a hidden Claude stays hidden through `/clear` and reboots, and is never reconnected.
  The same menu item shows them again. A whole account: `hivemux account hide <name> [off]`.

## 0.1.72 — 2026-11-21

- Disband a team: **Disband team…** on the team page's Setup tab, or `hivemux team disband`. It closes the role
  Claudes (their conversations stay for `claude --resume`) and moves `team.toml`, the role prompts and the
  role-to-conversation list to `.hivemux/disbanded/<time>/`. Notes, reports and worktrees stay.

## 0.1.71 — 2026-11-21

- Team page: going to the office and back to Team returns to the team and tab you were on, not the first team.
  The top bar stays in place while the page scrolls.
- The context bar after a diet: it kept the old conversation's size until the first answer of the new one
  ended, so a finished diet looked undone. It now empties at the fresh start and follows a long turn once a
  minute.
- After a diet, the size logged as where it came back to is the new conversation's first answer, not the end of
  a long first turn. A first turn that went on working logged 150K and so raised the role's line to 200K for
  three hours.

## 0.1.70 — 2026-11-20

- Switching a project to another account no longer loses its conversations. When the account had a
  `projects` folder of its own (made by a Claude that started on it before the folder was linked), resuming
  found none of the conversations and the Claudes did not come back. Such a folder is now merged into
  `~/.claude` and linked, and every Claude started on another account checks the link first.
- A diet no longer clears an answer you have not read. When you asked a role something and looked away, its
  diet waits until you look at that window, then gives you two minutes to read before it starts. Turns
  started by teammates still diet right away.

## 0.1.69 — 2026-11-20

- Reorder a team from the sidebar: drag a role card onto another role, or use Move up / Move down in its
  right-click menu. The lead stays on top, and the team page shows the same order. Reordering on the team
  page now moves the sidebar's team group right away too (before, only once the roles started again).
- Team page Setup: the drop target while dragging a role is a dashed ring around its card.
- A Claude that finished with only a dev server left in the background no longer shows as working for
  hours: scripts such as `npm run dev:api` count as servers now, and an answer that merely says
  "기다리" (no question waiting, waiting on a teammate) no longer counts as waiting on a shell. Team roles
  then diet when their line is reached.
- A diet no longer waits forever behind Claude's dim suggestion in the input box, which hivemux took for a
  draft.

## 0.1.68 — 2026-11-19

- The Claude app's session list now matches the sidebar: a session with no name of its own (listed as
  `<host>-local-<word>-<word>`) gets `/rename` with the sidebar's name the first time its turn ends, once per
  session. One already named by `/rename` or `-n` is left alone. When Remote Control reconnects (the Mac
  woke up, the network came back), the app shows a made-up title such as "Interrupted request" and `/rename`
  no longer reaches it, so hivemux reconnects it with its name (`/remote-control <name>`) once that turn ends.
  `tmux set -g @hivemux-autoname off` stops both.

## 0.1.67 — 2026-11-18

- The bee office in 2D: a cartoon cross-section of the same building (every floor, the roof and the Hive
  Residence on one screen) with flat cartoon bees doing what the 3D ones do: typing, waiting with a hand up,
  holding honey, resting, playing ping-pong, swimming, a beer at the pub, TV, a book or the phone at home.
  It opens by itself where there is no WebGL 2 (a virtual machine without a GPU), and ⚙ → View switches
  between the 3D building and 2D anywhere. The cards, the list and clocking out work the same.
  The bees move where they are (wings, breath, typing hands, steps), and the picture zooms: the wheel,
  a pinch, + / − or the buttons, a drag to move, a floor (1–9 or a click) to fill the window.

## 0.1.66 — 2026-11-18

- The classic drawn office is gone: the bee office is the 3D building, which has everything it had. Old
  `/classic` and `/2d` links open the building. Its own settings (Office look, Drawing, the 💡 lights, the
  2D view) went with it. Where there is no WebGL 2 (a virtual machine without a GPU), the office says so
  instead of a blank window.
- hivemux updates itself: `hivemux update` updates a Homebrew or script install in place (brew or git), runs
  setup again with the answers you gave the first time, reloads tmux and restarts the sidebars and the bee
  office; your sessions and Claudes keep running. Once a day it looks for a new version: the sidebar's bottom
  line turns into "0.1.x · update hivemux" and the bee office's ⚙ gets a dot, and a click shows what changed
  and updates. Settings → hivemux updates: Tell me (default), Automatic (at a moment when no Claude is
  working or waiting for you) or Never check. Right-click → Update hivemux… too. A source checkout is left alone.
- `hivemux setup --again`: setup with the answers given last time, no questions (what `hivemux update` runs).
- Team page: a long role name in the flow of work wraps onto a second line instead of being cut off.

## 0.1.65 — 2026-11-17

- Team page: a new look on warm paper, with three tabs under the team's name: Progress (the roles
  with their state and context against the diet line, the goal for the lead, the flow of work and
  what waits for you), Setup (the team mode, an org chart you can drag to reorder the flow, and the
  chosen role's settings) and Report (the day's report, now part of the team page; `/report` links
  open this tab). The top bar keeps only Office | Team, with what waits for you and Stop team. The
  team mode shows Custom when the levels were set role by role.
- 3D building: the office turns its lights on when it gets dark or the weather turns grey (rain,
  snow, heavy cloud), so it stays bright inside; Settings → Office lights at night → Off keeps it
  dark. The flats' walls no longer flicker where two cells met.
- 3D building: each bee keeps a lane of its own on the path and at the residence door, so bees
  going home no longer pile up on one spot; the mound under the campus takes the planet's colour.
- 3D building: bees at home watch TV, read a book or look at their phones, a few minutes each, and
  sleep late at night; the honey pub has a glass roof over its pergola that keeps the rain off.
- 3D building fixes: no umbrellas over bees at home or under the pub's roof (the bartender too);
  a bee that has got where it was going stops walking on the spot.

## 0.1.64 — 2026-11-17

- The bee office opens on the 3D building now; the drawn office stays at `/classic` ("Classic
  office"). The building has what the classic office had: a waiting bee pops out in front with its
  question and the choices to answer it there (or click it, or its bubble), with a buzz if you like;
  the ☰ list of sessions and the honey ranking (`L`); clocking out and in, computer by computer, from
  a button at the top; team hand-offs flying as letters; a banner and a restart when the server is
  lost; and the settings: pop out or line up, sound, hiding task or project names, day or night,
  office lights at night, following a waiting bee to its floor, the list's side, keep on top.
- 3D building fixes: rain and snow stop on the office roof instead of falling through to the floors;
  no umbrellas inside the flats; clocking out or in no longer moves the bees on overtime to other
  desks or rebuilds the building (which also leaked GPU memory); a bee turned round on the path goes
  on from where it is instead of through the lobby's glass wall; bees fly up to the lower flats out
  in front, clear of the lobby roof; sleeping follows "always day / night"; a flat's lamp comes on as
  its bee gets in; lightning lights the sky; bees are not drawn from the planet; a desk island's
  divider is as long as the desks on its side.
- 3D building: puddles with rings on the plaza and the path to the flats in the rain, snowflakes that
  show against the snow, and the campus on a low mound so it sits on the planet when zoomed out.
- Team template (web & app): the roles that capture or measure screens now start headless Chrome
  through one helper, one at a time, without its per-profile downloads, and always delete the
  temporary profile and their own leftover Chrome; the lead checks disk use now and then.
- The bee office as a building, in real 3D (`/building`, "3D building" on the office page): a glass
  office of three storeys or more with a perspective camera, light and shadows. The lobby has the
  cafe, lounge, ping-pong, the honey wall and the plaza outside; a work floor has a desk island per
  project (small projects share one), a meeting room and the boss's office; a team floor has a
  glass room per team with a long table, the lead at its head and a live whiteboard. Bees are
  modelled in 3D: they type while they work (their screen scrolls code), raise a question when they
  wait, carry honey when done, go down to the lobby by the glass lift to rest, and their subagents
  fly papers to and fro. Drag to turn, right-drag to move, wheel to zoom; the walls facing you are
  cut away. "Whole building" lifts the floors apart to see into each; the floor bar (or 1–9, Esc)
  opens one, with counts per floor and the waiting ones marked. A click on a bee opens its window.
- 3D building: a rooftop to rest on, with a pool, sun loungers under umbrellas, a hot tub, a pub
  under a pergola (a bartender, string lights, a neon sign), a fire pit and a lawn; resting bees
  swim laps, sunbathe and have a beer there. Every bee now has a look of its own, kept across
  restarts: a build and tone, hair, a hat, glasses, a beard or lashes, and clothes in its project's
  colour. Name tags and room labels are larger.
- 3D building: taller storeys and a skin of glass from slab to slab, so the whole building stands
  closed and every floor is seen into through it; "Spread floors" in the floor bar (or E) lifts the
  floors apart as before, and is remembered. The mullions are hairlines, the canopy is glass, and so is the lift
  shaft, rails and car seen riding through it, up to a glass head-house on the roof.
- 3D building: the Hive Residence across the plaza, a honeycomb of glass-fronted flats, one per bee
  by its house number, with a playground and a garden in front. Clocked out, bees clap, walk out
  along the path, fly up to their own flat and go in (the lamp comes on; late at night they sleep);
  clocked in, they fly down and walk back to work, and the view widens to show both while clocked
  out. A bee that left leaves its flat empty with a sign. "Hive Residence" in the floor bar (or H)
  looks at it. Bees are now known by their id, so a bee keeps its look and flat across restarts The flats are glass at both
  ends with a pond out back, a glass lift at the side and a roof garden, so every flat has a view.
- 3D building: zoom out far enough and the world becomes a little planet with the office on top:
  the far lawn and trees fade, the sky turns to space with stars, puffy clouds float round the
  planet, a moon goes by, and the view turns round the planet's middle; zoom in to come back down.
- 3D building: the real sun and weather where you are. The sun stands where it really is for the
  date and place (dawn, a warm dusk, short winter days, a dark night with the lamps on), and the
  weather from Open-Meteo shows outside: grey skies, rain with wet paving and bees under umbrellas
  (the pool, loungers, fire pit and roof lawn empty), snow on the lawns and trees, fog, lightning;
  the planet has fewer clouds on a clear day. A chip at the top shows the temperature and the place.
  The place is found from your IP by default; the building's settings (⚙ at the top, or a click on
  the weather) take a city instead, or turn the weather off, and hold the sky at day or night.
- 3D building: the team table's laptops lean back toward their bee, not over the keyboard, and
  have a lid with a honey logo for the bees across the table.

- Bee office in floors: the campus was too wide to read without panning, so it is a building of
  floors now, each one screen: 1F rest (cafe, lounge, an indoor park, the lobby), 2F work (desk
  pods, the question window, the meeting room), 3F and up the team rooms. A bar on the right lists
  the floors with how many bees work, wait and are done on each (a floor with a question glows
  amber); click one, or use PageUp / PageDown or 1 to 9. Bees take the elevator between floors:
  up when work comes in (running if they were called back), down to play when it is done; a bee
  headed to a floor you are not looking at counts there. The office opens on the floor with a
  question, else the busiest; Settings → "Go to the floor of a new question" follows new ones. A
  team role waiting for you waits at its seat, hand up, so its floor shows it. The building button
  in the view bar (or O) shows all floors at once in section, the elevator shaft with whoever rides
  it; click a floor to go in.

- Bee office: a team role with nothing to do stays in its seat for 45 seconds (the next hand-off
  often comes soon), then goes out to play with the others; when work comes it runs back. The team
  board is redrawn: the chip says how many roles work, wait or are done, and the opened card has
  the flow as steps, each role's state as a coloured pill with its context against the diet line,
  and the last hand-offs with when.

- Bee office: a team's board no longer stands flat over the scene whichever way it turns. It is a
  small chip over the team's whiteboard (the team and a dot per role's state); a click opens the
  whole board, larger, with the last hand-offs, and another click, a click elsewhere or Esc closes it.

- Bee office, back to a rectangle: the modern 3D office is a compact campus again instead of the round
  park (which wasted floor and was hard to take in at a glance): three pods to a row, a corridor, the
  meeting and boss rooms as glass rooms at the back, the lounge band in front, ping-pong out in the
  garden. A team gets a glass team room of its own: its roles round one long table in flow order
  with name cards, the lead in a taller chair at the head, a whiteboard showing the flow, each
  role's state and the last hand-offs, and the team meets there when it gets a goal. Bees look more
  at work: screens show code scrolling, a subagent beyond the first fetches papers from a cabinet
  or shelf and carries them back, a finished team role takes its work to the lead, and a hand-off is
  walked over to the next role's desk with the papers in hand instead of flying as a letter.
  Settings → Office look calls it Campus.

- Team setup without knowing the models: a role picks a level (light, standard, careful, best) and
  hivemux sets its model, effort, advisor and subagents for that kind of role (lead, builder,
  reviewer, research, light work); the four settings fold under "set by hand". The team page's
  header picks a way of running for all roles at once (save, balanced, quality) and shows what
  changes first. Usage shows as a multiple of the standard level or of a balanced team. The wizard
  and the team assistant use the same levels, and the web & app template is balanced (dev on
  sonnet asking opus when it matters).

- A Claude could vanish from the sidebar: a background `claude -p` of hivemux's (the team report's
  summary, the team assistant) run by a bee office started from a pane wrote its own session and
  folder onto that pane. Only a Claude the pane started writes on it now, and those background runs
  carry no pane.

- Team page, easier to use: a running team shows how many roles work, wait or are done at the top,
  and each role says its state in words in the list; the box for the lead's next goal stays open
  (Enter sends) instead of folding away after the first one; a role's start, stop, go-to and delete
  sit at the top of its settings, which are grouped (model and cost, how it works, conversation
  size, prompt); adding a role is one button until you need the form; and it fits a phone.

- Team roles: an advisor (a stronger model the role asks before settling an approach, on a
  recurring error and before finishing; only the advice costs that model) and a model for its
  subagents (haiku makes research reading cheaper), and Fable among the models. The wizard's
  "cost first" gives the lead and dev an opus advisor. What a role can use follows the service it
  runs on: through Bedrock, Vertex or Foundry the advisor is greyed and left unused, its setting
  kept, and Fable falls back to opus. The advisor goes in as a setting, so a Claude Code without it
  still starts.

## 0.1.63 — 2026-11-16

- A Claude started through a wrapper (a program that starts Claude itself, like `peer-claude`)
  comes back through it: restarts for an update or a switch of account, clocking in and the
  resume after a reboot used plain `claude --resume`, which dropped what the wrapper adds (its
  channels and tools).
- Team reports count the honey of a role whose name has a space.

## 0.1.62 — 2026-11-14

- Slow connections: `hivemux connect` compresses the ssh stream; on tmux 3.8 popups open
  without the copy window (tmux 3.8 no longer draws wide text through them), which sent the whole
  screen twice more; the ⇄ badge shows the round trip (orange over 150 ms) and a connection over
  200 ms for a while is told once to use mosh. Both computers need this version for the round trip.
- Open path (`Option+O`) lists links too: the http(s) addresses printed and those hidden under a
  link's text (read from the pane's Claude conversation). Enter opens one in the browser of the
  computer you look from, `^Y` copies it: a hidden link Cmd+click could not open from another
  computer. `hivemux open <address>` does the same.
- Sidebar width over a slow connection: on a screen attached from another computer, dragging the
  sidebar's border or grip moves only a guide line with the width, and the sidebar changes once on
  release (`Esc` or a right click cancels). A live resize sent the whole screen for every column, so
  the border lagged and went past the width wanted. Settings → Width drag: on release on remote
  screens (default), always live, or always on release.
- Right-click menu → Sidebar width: Narrow 24 / Medium 32 / Wide 44 or your own, applied once.
  `prefix <` / `>`: 4 columns narrower / wider. In Settings, stepping through the widths applies the
  last one a moment later instead of every step.
- Settings did not open when this computer's name was not set (since 0.1.49).
- A tmux server started by `hivemux connect` from another computer asks for the Mac's login password
  to unlock the keychain before restoring; without it every resumed Claude said "Not logged in".
- Sidebar: a terminal that is gone (closed pane, ended server) and `hivemux-sidebar respawn` no
  longer fill `sidebar-errors.log`; a signal during the switch to resting no longer ends it.
- Sidebar: while another Mac is viewing, the summary line says "animation off"
  instead of "paused", which read like the Claudes had stopped.

## 0.1.61 — 2026-11-14

- Team page: adding a role asks for its session name too (`<project>-` and
  the part you choose), the name other roles message it by. An English role
  name fills it in; one that is taken or malformed says why instead of
  quietly becoming `role1`

## 0.1.60 — 2026-11-14

- Team page: changes work again. Since 0.1.58 every change on the page
  (add or edit a role, rename, start, stop, send a goal) failed silently in
  the browser, for this computer's teams and for a connected one's

## 0.1.59 — 2026-11-14

- Remote: the other computer's hivemux is the one its tmux runs. A Mac
  running hivemux from git with an old Homebrew copy beside it answered
  with the old copy (no teams from afar, old bee office data, a wrong
  version check). Needs this version on the computer you connect from

## 0.1.58 — 2026-11-14

- Teams on a connected computer: the team page and the report list the
  projects of the computers you are connected to (`⇄ <computer> · <project>`)
  and edit, start, stop and report on their teams there, over the
  connection hivemux connect keeps; the team files stay on that computer.
  Right-click → Team… on a screen attached from another computer opens the
  team page on that computer. Both computers need this version

## 0.1.57 — 2026-11-14

- Remote ports: a dev server started in the background through a wrapper
  (`npm run dev &`, `npx vite`, `pnpm dev` under nohup or a shell) is
  forwarded too. Its listening node sat under the `npm` left behind, not
  directly under launchd, so the port never reached the other computer.
  Needs this version on the computer you connect from
- Ports list: the ports of a computer that stopped connecting no longer
  show. A Mac that came back under another name left its old list for days
  (a dev server there seemed forwarded, and Enter asked a computer that no
  longer listened); a list goes once its computer has not asked for a minute

- Sidebar: one that a signal ends (TERM, HUP while its pane stays, INT) now
  writes so to `sidebar-errors.log`; it used to go and come back with no
  trace. A resting sidebar no longer ends on Ctrl+C

- Bee office: bees with no resting spot left no longer stand on each other.
  They used to go round the courtyard (or along the lounge) by their number,
  which came back to the same place every 10 bees (14 in the classic office),
  so with many sessions 3 to 5 stood in one spot; each now keeps a place of
  its own, spread all round

## 0.1.56 — 2026-11-13

- Claude accounts: log in to more than one Claude account and switch between
  them, for all projects or for one project (right-click → Switch account…,
  on a project name → Account for this project…, or `hivemux account`). Each
  other account is its own Claude config folder that shares settings,
  conversations, skills and history with ~/.claude, so only the login
  differs (running sessions are listed together too, so Claudes on
  different accounts still see each other and message). Switching restarts the Claudes now on another account in the same
  conversation, also one on screen or stopped by a usage limit; one at work
  restarts once it is done. The status line shows the account when it is not
  the default one
- Artifacts: a list of every artifact your Claudes published, with the
  account it belongs to (right-click → Artifacts…, or the bee office's
  Artifacts tab). An artifact opens only for the account that published it,
  so one of another account opens from a copy hivemux keeps of the published
  file, or a click copies a request to publish it again under the account in
  use. The list is read from the conversation transcripts, so it includes
  what was published before this version
- Sidebar: a Claude whose background shell (a build, a data import) still
  runs keeps saying "waiting on 1 shell" until the shell ends. The shells
  are now counted from the processes under each Claude every 3 seconds, not
  read off its screen; a turn that ended without counting them (one started
  by a message from another session) showed the task as idle while the
  shell ran. Servers and watchers still do not count
- Bee office window: the Dock icon is drawn inside macOS's icon grid, so it
  is as big as the other apps' icons instead of larger
- Sidebar: a menu taller than the sidebar (a short window) no longer crashes
  it; the separators go first, then the rows that do not fit. Leaving the
  sidebar no longer fails when a signal cuts the terminal restore short
- Switch account: the picker first says how many Claudes, in which
  projects, will restart in the same conversation, and asks before it does

## 0.1.55 — 2026-11-13

- Teams: a read-only role (QA, review) can write its notes, the questions
  file, its reports (.hivemux/work/<role>/) and what it owns. It used to run
  without Edit and Write at all, so it could not keep its notes; now hivemux
  checks where it writes and refuses only the rest of the project, saying why

## 0.1.54 — 2026-11-13

- Open path: a path followed straight by a Korean particle ("…/impl/에
  있습니다", "report.png를") is found; when a path is not there, up to four
  trailing non-ASCII letters are dropped and it is looked up again
- Sidebar: the working animation no longer stutters. Every second the
  sidebar read tmux and checked the screens of running panes (80-100 ms with
  a few at work) on the same loop that draws, so the animation stopped that
  long; that now runs on its own thread, as do the status line's spinner and
  board updates. Drawing the frames of the other windows' resting sidebars
  (up to 0.7 s) also left the loop, which now keeps a steady 30 frames a
  second; on a busy screen the longest pause between frames went from about
  a second to under 50 ms
- Sidebar: switching to another window no longer freezes its animation for
  a moment. A sidebar woken into a window now draws its first frame from the
  panes and settings alone (about 150 ms from waking, was 350-750 ms) and
  does the rest of its first poll, and the project badges, right after
- Team assistant: "Build the team with AI" on the team page opens a chat
  that answers questions about the team (how many developers, which model and
  why, how to use less) from the project's README and files and the team as
  it stands. When it proposes a change, the panel lists what would be added,
  changed or removed and applies it in one click (on a template when there is
  no team yet; a new role can take after an existing role's prompt)
- Teams: a reply sent to a Claude by its address (uds:/…/<pid>.sock) now
  reads as its role even after that Claude is gone: each role's Claude is
  noted when it starts (.hivemux/pids.tsv), and old logs read through that
  note at their own time, never through whatever has the pid now. A reply
  nobody can place shows once as "Unidentified session"
- Teams: questions to the user close. Roles write them under "(waiting for an
  answer)" and change it to "(answered)"; typing into a role's window marks
  its open questions answered, and the team page shows only open ones, each
  with "Mark as answered"
- Team report: the timeline zooms along time (buttons, ⌘/Ctrl + wheel or a
  pinch at the pointer) and scrolls or drags sideways, with finer time marks
  as it zooms; the role names stay in place. The report no longer goes back
  before the day the team began. Its wording, in Korean and English, is now
  formal
- Team page: its wording, in Korean and English, is now formal too. In the
  report the details box keeps a fixed height of two lines (the title on one,
  longer text cut), so the timeline below no longer jumps as it changes
- Sidebar: "waiting on 1 shell" no longer stays for good when that
  background shell (a server, say) is stopped by hand; no hook comes then, so
  the sidebar now sees the shell count gone from Claude's footer and marks it
  done
- Bee office in 3D: the floor, walls, furniture, bees, yard, village and roof
  are now solid (three.js, bundled), with light and shadows that follow the
  time of day; names, tags, bubbles and team boards stay on top as before.
  Settings → Drawing switches back to the lighter drawing, which the plan,
  the planet and a browser without WebGL keep using
- Bee office park: in 3D the office is now a round campus like a park
  headquarters, a ring of curved glass round a courtyard with a pond, fruit
  trees and benches. Pods of four sit along the ring at pill-shaped white oak
  tables with thin displays and wooden chairs; the boss and meeting rooms are
  glass rooms with oak walls (the comb and jars, the whiteboard); the stone
  elevator core carries the plaques, the clock and the bee of the month; a
  cafe with a stone bar and a long table, a lounge of two sofas, ping-pong,
  olive trees all round. Bees walk round the rooms and the pond; zoomed out,
  the roof is a ring of solar panels. Settings → Office look → Classic brings
  back the old office, which the lighter drawing keeps using
- Office lights: a bulb button (and Settings → Office lights) turns them on
  or off. On, the office stays bright after dark; off, it goes dim
- Teams (first step): `hivemux team use web-app` puts a team in the project's
  `.hivemux/` (team.toml + a prompt per role), and `hivemux team up` opens
  each role in its own window: `claude -n <project>-<role>` with the role's
  model, effort and prompt, plus a block naming the teammates to message.
  The web & app template has research, planning (lead), design, dev (its own
  worktree), QA (read-only) and marketing. `team down` clocks the roles out;
  after a reboot, clocking in or a Claude update, a role resumes with its
  flags. `hivemux team save <id>` keeps a project's team as your template
- Team page: the bee office window has a Team page (the Team link at the top,
  or "Team…" in the sidebar's project menu). Pick a template, or let a
  three-question wizard suggest roles, models and effort with the reasons;
  edit each role (model, effort, worktree, lead, read-only, the folders it
  owns, diet, its prompt, and a preview of the final prompt), add and delete
  roles, start and stop the team or one role. Suggestions drawn from how
  people run teams (a read-only reviewer, sonnet for light roles, one lead,
  no shared folders) come with a button that applies them
- Context and diet: after each answer hivemux notes how many tokens of
  context a Claude has (resting sidebar cards show it, e.g. `142K`). A team
  role past its line (`[diet] at`, in thousands of tokens: 120 by default,
  160 for dev) goes on a diet once it rests: it brings its notes up to
  date, `/clear`s, and carries on from the notes under the same name, so
  the others keep messaging it. `how = "compact"` compacts instead; nothing
  is typed while you are typing in its prompt. The team page shows each
  role's context against its line and has a Diet now button; diets go to
  `.hivemux/diet.log`
- Hand-offs: when a team role messages a teammate, hivemux logs it
  (`.hivemux/handoffs.log`). The team page lists recent hand-offs, the
  project's box in the sidebar shows the last one for half an hour
  (`✉ Planning → Dev · 2m`), and in the bee office a letter flies from one
  desk to the other and the receiver says who it is from and what
- Team page, Getting started: it walks through the first steps. Roles
  stopped at Claude's folder trust question are listed with the folder and
  one button answers them; then a box sends the lead the team's goal (with
  example goals from the template), worded so the lead plans and hands the
  work out (`hivemux team goal "…"` does the same). The team's project
  folder is now where its Claudes started, not tmux's session path, which a
  restored session can keep pointing at another project
- Team report: a page for each day of a team (Report next to Team, or
  `hivemux team report`): time worked, hand-offs, tasks done, tokens and
  diets; a timeline of who worked and waited when, with the hand-offs as
  arrows between roles and the diets as circles; where the work went (who
  handed to whom); what waited on you; each role's day (files, commits,
  tokens, honey); what got made. A small model can write the day's story on
  request (`.hivemux/reports/<date>.md`); Markdown copy and PDF. The hook
  now logs a role's states and changed files for it
- Diet: right after a diet the line moves up (50K above where it came
  back, and half again for 20 minutes), so a role with a low line no longer
  diets every two minutes; the wizard's cost-first line is 100K
- Questions for the user survive a diet: a role whose last answer asks you
  something is not put on a diet until you have answered (one cleared a
  question before anyone read it); notes keep unanswered questions word for
  word and a fresh start shows them again; roles write questions to
  `.hivemux/questions.md`, which the team page shows as Questions for you
- Bee office, teams: a team's roles sit together on one pod in their flow
  order, lead first, on a teal carpet with the team's name; each role holds
  its tool (magnifier, clipboard, brush, headset, flag, megaphone, pen) and
  its name tag shows the role (★ for the lead); a role grows round as its
  context nears its diet line and says so when it diets
- Bee office, teams: an easel by the team's pod is its board (each role,
  its state, its context against the diet line); when you send the team a
  goal, the team meets in the meeting room for a moment, the lead at the
  whiteboard saying the goal, then goes back to work
- Sidebar, teams: a team's roles sit together in the project's box under
  `◆ <team name>`, the project's other Claudes after them under "outside
  the team"; a role's card shows its role, with ★ in front for the lead (the
  bee office's name tags too)
- Team name: edit it in place at the top of the team page (or
  `hivemux team rename "…"`); the sidebar's group and the office follow
- Bee office furniture: desks with end panels, a drawer pedestal and a
  divider down each pod; office chairs on five castors with backs (a tall one
  for the boss); pedestal tables in the meeting room and the cafe; stools;
  a sofa with seat and back cushions, a low table on legs and a floor lamp
  that lights up after dark; bookshelves full of books and a water cooler
  where a pod could go; a park bench with a back; a wall clock at the real
  time
- Hand-offs sent as a reply (to the sender's address, not its name) are
  put down under the right role

## 0.1.53 — 2026-11-11

- Remote: the stale request waits of every computer are cleared, also when a
  screen attaches, not only those of the computer a request goes to. A
  computer that stopped connecting (or connects under another name) left
  them for days
- Remote Ctrl+V of files: from 5 MB the status line there shows the progress
  (`📎 report.pdf and 2 more… 45% (12/27 MB)`) and then how many were pasted.
  A failed copy now says so

## 0.1.52 — 2026-11-11

- Remote Ctrl+V pastes files too: copy a PDF (or any files) in Finder, press
  Ctrl+V in a remote Claude pane, and they are copied over under their own
  names with their paths pasted for Claude to read. Up to 100 MB in all, no
  folders; the files come before an image on the clipboard
- Bee office: a bee's name tag shows the name you gave its session (hivemux
  rename or Claude's `/rename`). Bees without one keep the project name, and
  number it (`api #1`, `api #2`) only among themselves

## 0.1.51 — 2026-11-09

- Resizing the terminal no longer fills a pane with `'... hivemux-sidebar fix
  ...' returned 1` lines. Each window ran a job at once, and the tmux server
  (256 open files on macOS) ran out. The resize hook now starts one job at a
  time, and the server starts with a higher open-file limit
- Sidebar: going back to this screen (or another screen detaching) sizes the
  hidden windows for it ahead of time. After a connection from another Mac,
  opening a window not seen for a while resized it: the sidebar flashed and
  the work pane shrank and grew
- Remote: the computer you are connected to now clears the request waits left
  by dropped connections itself before each Ctrl+V, bee office or `hivemux
  open` request. A connecting computer on 0.1.49 or older left one behind per
  drop (12 in two days), and a stale one could take the request, so the
  request did nothing
- `hivemux connect`: when hivemux is upgraded while the connect window stays
  open, the next reconnect carries on with the new version. Before, the
  window kept the old copy (and its remote handling) until it was closed

## 0.1.50 — 2026-11-04

- Remote versions: both sides of `hivemux connect` check each other. The
  computer you connect from sends its version and the one you connect to
  says on your screen when it is too old, and the other way round, with the
  computer to update and `brew upgrade hivemux`; `hivemux connect --add`
  says it too. `REMOTE_MIN` in `bin/hivemux` is the oldest version the other
  side may run (0.1.50: older ones leave stale request waits behind)
- `hivemux doctor` and `hivemux setup` flag another hivemux that comes first
  in `PATH` (with the startup-file line that adds it) and a Ghostty config
  that opens another hivemux (a leftover 0.1.19 copy ran this way with 0.1.49
  installed)
- Remote: the wait for Ctrl+V and bee office requests ends when its
  connection drops. Before, one stayed behind per lost connection (60 after
  a few days), and a stale one could take a request before the live one did,
  so a paste or opening the office sometimes did nothing
- Bee office from a remote screen: says why it cannot open there (connect
  with an up-to-date hivemux, or that computer's `hivemux connect` stopped
  answering)
- Sidebar: an error no longer closes it. It is written to
  `~/.local/share/hivemux/sidebar-errors.log` and the sidebar starts again in
  the same pane, its last frame still up. Fixed the error it caught: drawing
  a pane 0–2 columns wide

## 0.1.49 — 2026-10-31

- Linux groundwork (tested on Ubuntu 24.04 with tmux 3.4): sidebars no
  longer quit at once there (tmux 3.4 prints the field separator as "\037"),
  a window no longer gets two sidebars (the ensure lock used BSD-only
  `find -mtime -10s`), and opening, revealing and copying go through
  `hivemux-os` (xdg-open, the file manager, wl-copy / xclip / xsel or the
  terminal's clipboard on Linux)
- Linux install: `hivemux setup` offers to install missing tmux, jq, git
  or perl with the distribution's package manager (apt, dnf, pacman,
  zypper, apk; asked, since it runs sudo), says which releases have tmux
  3.3+, installs Ghostty from the distribution's own package or the snap
  when there is a desktop, skips Ghostty on a server reached over ssh, puts
  hivemux on the PATH in `~/.bashrc` too, and `hivemux doctor` checks the
  ssh server. `hivemux terminal` offers Ghostty, WezTerm, kitty and
  Alacritty there
- Linux and remote: `hivemux connect` works between Macs and Linux in
  either direction (tested Mac → Ubuntu and Ubuntu → Ubuntu): dev server
  ports are found on a Linux server without lsof (ss and /proc) and when a
  background server was taken over by systemd; on a Linux laptop the
  clipboard image for Ctrl+V comes from wl-paste or xclip, a new connection
  window opens in Ghostty or the desktop's terminal, and the name shown is
  the host name
- Bee office on Linux: the page opens as an app window in Chrome, Chromium,
  Edge, Brave, Vivaldi or Whale (else the default browser); on a server
  with no desktop the 🐝 button says to connect from another computer,
  where it opens. The office server runs there as on macOS
- Wording: "another Mac" and "this Mac" in menus, popups and messages
  now say "another computer" and "this computer" (Settings: "This
  computer's name"), since the other side can be Linux. README and the
  guide cover Linux: requirements, install, keys (Option is Alt), remote

## 0.1.48 — 2026-10-31

- Option+O finds a file Claude named from its scratchpad
  ("scratchpad/brand/sheet.png"): paths are also looked up in the session's
  own folder under /tmp/claude-<uid>
- Option+O on a screen attached from another Mac opens files on that Mac:
  Enter (unless the editor is VS Code or Cursor, which already opened
  there over Remote-SSH) and Ctrl+F now copy the file over like Tab, instead
  of opening it on the Mac you are not looking at; Ctrl+Y also puts the path
  on that Mac's clipboard

- First install without typing a command: `hivemux setup` offers to install
  Ghostty with Homebrew when it is missing (asked, never with `--yes`), opens
  Ghostty when it is done, and the first window asks for a project folder
  (the sidebar's New project picker), so Claude starts without `hm`

- `hivemux terminal <iterm|wezterm|kitty|alacritty|terminal|ghostty>`
  makes another terminal open every window in hivemux, like Ghostty
  (`--off` stops it; `hivemux setup` run from one of them offers it, default
  no). iTerm2 gets a profile of its own made the default; Terminal.app starts
  it from `~/.zshrc`; the others get a block in their config

## 0.1.47 — 2026-10-30

- Switching windows no longer shows a card in an old state for a moment
  (waiting shown as idle, idle as running, done after you had seen it, a
  missing "waiting on 1 shell"): every hidden sidebar's frame now has one
  owner. A sidebar rests 2 seconds after its window is hidden (was 30), and
  the sidebar on screen draws the resting frames from tmux every second,
  whatever changed and whoever changed it, instead of each hidden sidebar
  waiting to be told. A test now goes through 14 changes (state, question,
  background shell, name, card added or removed, project closed) and checks
  the frame shown on switching matches the live one
- A card's age keeps room for three characters, so its line does not shift
  when "59s" turns into "1m"

## 0.1.46 — 2026-10-30

- A sidebar hidden for 30 seconds rests: it turns into a 1 MB shell that keeps
  its last frame on the pane, and turns back the moment its window is on screen
  (no blank pane). Only the windows on screen run the sidebar program: with 45
  windows about 60 MB instead of 436. `@hivemux-sidebar-rest` sets the seconds
  (0: never rest)
- Each window's sidebar takes about 9 MB instead of 15: its code runs as a
  module Python keeps compiled, instead of a script compiled again at every
  start (the memory that took stayed with the process). With 45 windows that
  is about 250 MB less
- Homebrew downloads 268 KB instead of 26 MB and installs under 1 MB instead of
  28 MB: the README's pictures and videos (docs/) are left out of the release
  archive, and the installer script clones only what runs. The bee office
  window's icon comes from share/logo/

## 0.1.45 — 2026-10-29

- The port list of a connection from another Mac takes in dev servers started
  in the background (`nohup … &`), which leave tmux for launchd: a node,
  python, ruby … of yours working in a folder under home or /tmp
- Option+O finds a long path that Claude wrapped onto an indented next line;
  it found nothing when a reply listed scratchpad files under /private/tmp

## 0.1.44 — 2026-10-29

- In a terminal narrower than the sidebar, the sidebar gives the work pane 40
  columns instead of taking all but one; it grows back to the chosen width
  when the terminal does
- Dragging the sidebar narrower than 16 columns snaps it back instead of
  leaving that one window's sidebar squeezed

- Close project counted each sidebar as a running Claude, so a project with one
  Claude and a shell said "2 Claude tasks"; it counts only the Claudes now

## 0.1.43 — 2026-10-28

- Maximizing or restoring the terminal no longer fills the pane in front with
  "'… hivemux-sidebar fix' returned 1" lines: the resize hook fired for every
  window at once now runs one pass after the burst, and hivemux's tmux hooks
  never print

## 0.1.42 — 2026-10-23

- The bee office no longer slides its view out to the village and back on its
  own: with one Claude clocked out while the rest worked, that bee's evening
  outings (out of its house every minute or two) widened the view each time.
  The view takes the village in only while a Mac is clocked out

- The questions in the sidebar's popups (Clock out, Clock in, Close Claude,
  Update Claude) end with buttons to click instead of "press y"; Cancel is
  chosen first, so Enter alone does nothing, and y still works
- A Claude clocked out by itself shows as "home · right-click to clock in"; a
  plain click on its dimmed card does nothing any more, since it was pressed by
  mistake while picking a project. The right-click menu's Clock in brings it back

## 0.1.41 — 2026-10-22

- Clicking a bee of the other Mac's office goes to that session again: it
  picked a screen from a long-gone connection (a missed detach) and nothing
  happened; it now takes the screen attached from this Mac right now
- Opening the bee office again when it runs as a browser app window (no window
  app on that Mac) no longer piles up windows: the new one stays and the older
  ones close
- Update Claude no longer hangs when macOS holds the new Homebrew binary for
  its "downloaded from the Internet" prompt, which nobody connected from afar
  can answer: the quarantine mark is taken off right after the upgrade, and a
  Claude that doesn't start within 20 s gets a note instead of a frozen popup

## 0.1.40 — 2026-10-22

- A background shell keeps the turn running by what it runs, not by how
  Claude words it: a build, a test run or a retry loop counts ("waiting on 1
  shell") until Claude takes up its end; a dev server or a watcher (npm run
  dev, vite, bootRun, docker compose up, tail -f, --watch…) does not

## 0.1.39 — 2026-10-22

- A turn that ends while a background shell Claude says it waits for is still
  running (a build, a data run) stays running too, the card reading "waiting
  on 1 shell", until Claude takes up the result; a shell it does not wait for,
  such as a dev server, still leaves the turn done
- Clocking a Claude in from its card no longer prints "Clocked in: …" over
  whatever pane is in front (another project's window): the sidebar drops
  the output of the helpers it runs

## 0.1.38 — 2026-10-22

- Bee office: a bee whose Claude was closed (Close Claude, Close project,
  /exit) no longer just vanishes: it holds up a box of its things, says
  goodbye ("I got a sock! I am free!") and walks out by the elevator, the
  goodbye kept up all the way out
- New Claude (right-click → New Claude…, prefix C) asks for its name in a
  popup in the middle of the screen, like renaming, instead of on the status
  line at the top where it went unseen
- Close one Claude: right-click its card → Close Claude… asks first, then
  closes its pane (its window too when nothing else is in it). The project's
  last window keeps its shell, so the project stays. Like /exit it is not
  resumed again and its bee leaves; `claude --resume` still continues the
  conversation
- Clock out one Claude or one project while the rest work on: right-click a
  card → Clock this Claude out…, or a project's name → Clock this project
  out… (overtime as usual). Its card stays dimmed in the sidebar ("home ·
  click to clock in") and a click brings it back in the same conversation;
  in the bee office that bee alone claps and walks home. Clocking everyone
  out and in now sits only on empty space (Clock everyone out… / in…), so the
  menu of a card or a project never reads as just that one
- The commands hivemux types into a shell (resuming each Claude on clock in,
  after a reboot or an update, starting a new one) stay out of the shell
  history: with a shared history, ↑ in any shell brought back the last
  Claude resumed instead of your own last command
- A Claude waiting on a question or an approval while its background agents
  work no longer looks busy: their tool calls flipped the sidebar card and
  the bee back to work although the question was still open
- A turn that ends while Claude's background agents still work is no longer
  done: the bee stays at work (no honey yet) until Claude takes up their
  results and really finishes, so it brings honey once instead of once per
  agent. Meanwhile the sidebar card says "2 agents running" instead of
  flickering between idle and running

## 0.1.37 — 2026-10-22

- Why a Claude waits: the sidebar card and the bee office say what it waits
  for: an approval (with Claude's own description of the command, or the
  file), a plan, a question, an MCP server asking or an error; a finished
  card says how many files the turn changed
- Bee office: a waiting bee holds up a big bubble with why; click it and
  answer right there with the same choices as the terminal (approve, plan
  approval, single or multiple choice, several questions, typed answers),
  also for a connected Mac's bees
- Bee office: on a Mac without the Swift compiler (no window app), it opens
  as a web app in Chrome, Edge, Brave, Whale, Vivaldi or Chromium (its own
  window, no tabs or address bar) before falling back to the browser
- Bee office: losing the server no longer leaves the page stuck on "Lost
  hivemux": it says it is reconnecting and keeps trying, the office window
  starts the server again by itself, and a note says when it is back. The
  server also stays up while the office window is open, even minimized or
  hidden (macOS pauses such a page, so it stopped asking and the server
  quit after 90 seconds)

## 0.1.36 — 2026-10-21

- Clock out: it said "already clocked out" after any clock in
- Clock in after a reboot: each Claude resumes in its own pane (tmux numbers
  panes afresh after a reboot, so they could land in another project's);
  clocking in while a Claude was being stopped no longer loses it; Update
  Claude leaves clocked-out panes for clocking in to start
- Bee office: a bee that left and came back is rehired at once (it took a
  server restart); bees sent home stay on the payroll through a reboot;
  bees of a project closed outside the sidebar are let go; honey ranks
  count bee names with spaces
- Bee office: bees at home no longer drop out of the list after a moment;
  a connected Mac missing from one update no longer sends its bees to work;
  one drawing error no longer freezes the page
- The office server shrugs off a broken ledger, roster or remote answer,
  and the installer runs only once fully downloaded
- Bee office: zoomed out at a low angle the fields no longer end in black
  space: they run far past the view, under a sky that follows the clock
  (blue with drifting clouds by day, dusk, deep blue at night), which only
  turns to space as the view pulls out to the planet
- Bee office: Claudes sharing a project read "api #1", "api #2" (in ⌥ order)
  on their tags and in the list, and hovering a bee shows its session name
  right under it

## 0.1.35 — 2026-10-21

- Bee office: turning the view (right-drag, shift-drag or a two-finger turn)
  pivots on the floor point under the pointer instead of the floor's middle
- Bee office: a bee that popped out could stay hidden for good (only its
  laptop on) when the pop-out's fly-back animation never finished, as in a
  hidden window; it now comes back at once
- Clock out and in: the office's 🌙 button or right-click → Clock out stops
  every Claude for the night (busy ones work overtime and go once done); the
  bees clap and walk home to their own houses in a new village past the yard.
  Clock in brings every one back in the same conversation as the bees walk to
  work. A reboot while clocked out leaves them home. The office's button asks
  Mac by Mac (this Mac, each connected Mac, or all; a connected Mac is clocked
  out over its ssh connection), and every Mac's bees live mixed in one village
  of lanes; hover a house to see who lives there. Off work the bees go out
  before bed: a pub at the village gate, the Honey Pot (beer on the terrace, or inside), a
  park (a ball game for two, benches, chatting by the fountain), or home; from
  11 pm they all sleep at home. The pub has a hanging sign (an iron arm, a
  board with a mug of beer and PUB); hover a house or the pub to look in (its
  roof comes off: a bed and its bee, or the bar, the taps, a shelf of bottles
  and the guests, one of them playing darts), click to keep it open; houses and the pub are bigger. Every house differs: six
  styles (a cottage with a porch roof, two storeys, a flat roof with a planter,
  a hipped roof, a barn-style gambrel roof, a smoking chimney) and six kinds of room (cosy
  bedroom, gaming den, books, plants and a hammock, a piano, a big kitchen);
  two-storey houses have stairs to a loft bed
- Bees are hired, leave (closing the project, or closing that Claude: `/exit`
  at once, a closed window after ten minutes; a reboot, clocking out or an
  update is not leaving) and come back (rehired) by project and name, with a house each; a honey ledger ranks them today, this
  week and this month (list drawer → Honey, and a bee of the month on the
  wall); a full comb goes into a jar on a shelf
- Bee office: the office fills the window (no more 1000px column), with the
  buttons floating on top. The session list is a drawer (☰ button or `L`,
  `Esc` closes) grouped by Mac with waiting sessions first; hovering a row rings
  that bee, and the office moves aside while it is open. Right or left side in
  the settings
- Update Claude checks the latest version first: up to date, it says so; with a
  newer one it asks before updating (how many Claudes will restart). `--yes`
  skips the question. Ctrl+C or closing the popup no longer leaves a Claude
  stopped halfway: restarts run in the background
- Bee office 2D is now the same office seen from straight above (the camera
  rises; walls become lines, the Mac plaques lie over the left wall) instead of
  a separate older plan, so it has the same rooms, carpets, list drawer and
  buttons. It turns a quarter at a time; 3D returns to the angle you had
- Bee office: the meeting and boss rooms have real doorways (a frame and a
  door standing open), and bees walk round the rooms' corner instead of
  through the glass. Things keep their order from every angle (bees on the
  sofa, chairs and laptops at desks), the honeycomb is regular from any side,
  and the page draws 60 frames a second only while you handle it (30 while
  bees walk, 20 when still), about 40% less CPU

## 0.1.34 — 2026-10-21

- After a reboot each Claude resumes in the folder it was started in again: a
  compact or `/clear` no longer moves it to wherever a Bash `cd` had gone (a
  worktree deep inside the project)
- Update Claude: right-click → Update Claude (or `hivemux update-claude`)
  updates Claude Code (brew for a Homebrew install, else `claude update`) and
  restarts each pane's Claude still on an old version, resuming the same
  conversation; a finished, unseen task stays so. One working, waiting for you
  or on a screen restarts later, once done and off screen

## 0.1.33 — 2026-10-21

- Remote: a forwarded dev server port no longer shows a notification (they
  came often, e.g. on every dev server restart); `Option+W` lists the ports

## 0.1.32 — 2026-10-21

- Bee office: the name plaques keep their day colors at night (so they match
  the carpets), stay inside the wall when two Macs start in the same row, and
  are all one size, wide enough for the longest name (a name too long still
  shrinks to fit)

## 0.1.31 — 2026-10-21

- Bee office: each Mac's desks sit on a carpet of its color (honey for this
  Mac, lilac for a remote one), and its name is on a plaque on the left wall
  beside the row where its desks start, instead of a sign on legs

## 0.1.30 — 2026-10-21

- Bee office: a server still running from before an upgrade (whose files
  Homebrew removed, so the page said "This page isn't working") is replaced
  by the new one. When the window cannot be built, the reason is shown, with
  how to reinstall the Command Line Tools when they look broken

## 0.1.29 — 2026-10-21

- Bee office: bigger desks (pods of four, two to a row) so a desk no longer
  looks smaller than its bee, and a wooden sign on legs with each Mac's name
  where its desks start; past three rows the office keeps a readable size
  instead of shrinking (drag or zoom out to see the rest); when name tags
  crowd, working bees' tags step aside for waiting and finished ones (hover or
  zoom in to see them)
- `hivemux open <file>` opens files with the default app of the Mac you look
  from: on a `hivemux connect` screen they are copied to that Mac and opened
  there (a screenshot Claude made shows up on the laptop), else on this Mac.
  Tab in the open-path popup (Option+O) does the same on such a screen. Both
  Macs need this version
- Settings has "This Mac's name": the bee office, the ⇄ badge on remote
  screens and the other Mac's sidebar note show it instead of the computer
  name. Each Mac names itself, so nothing is set per connection

## 0.1.28 — 2026-10-20

- The bee office button (🐝, `prefix B`, the menu) on a screen attached from
  another Mac opens the window on that Mac, the one you are looking at, with
  this Mac's sessions in the office next door. It used to only say to open it
  there. Both Macs need this version

## 0.1.27 — 2026-10-20

- A screen from another Mac whose detach went unnoticed no longer keeps the
  status line spinner still, nor freezes the sidebar of a terminal on this Mac
  that later gets the same tty name: only attached screens count, the list is
  pruned on every detach, and a local terminal drops its own name from it.
- When a screen from another Mac is looking at a window, its sidebar says so
  at the right end of the summary line ("⇄ <Mac> viewing · paused"), so cards
  that stand still there no longer look stuck.
- Option+O (open path) finds files Claude mentions by a path relative to a
  folder it `cd`'ed into (a worktree, a sub project). The hook now records the
  folder Claude works in now (`@claude_pwd`), and paths still not found are
  looked up a few folders below.
- The bee office: the 🐝 button at the top of the sidebar (also `prefix B`,
  the right-click menu and `hivemux office`) opens a window where every Claude session
  is a bee in an office seen at an angle (the mouse turns, tilts and zooms it;
  2D switches to a flat plan), among trees by a river; zooming out puts the roof
  on, and further out it becomes a tiny cartoon planet (low-poly grass, shores
  and lakes, trees sticking out all round, clouds and a little plane; a starry
  sky at night): it types at a shared desk while working, runs to the question window in
  the boss room and pops out in front when it needs you, holds up a jar of
  honey when done and stores it in the honeycomb once seen, and rests in the
  cafe, on the sofa, at ping-pong or in the garden. In plan mode it plans at the whiteboard in the meeting room,
  where two office colleagues join it;
  subagents stand by its desk as small helper bees. Click a bee to go to its
  session. Sessions of a Mac you are connected to show in the office next door
  (that Mac needs this version too). The window is a small native app built
  with swiftc (`hivemux setup` builds it ahead; otherwise a popup shows the
  build's progress); without swiftc the page opens in the browser
- The Claude Code hook now counts subagents per pane (`@claude_agents`), marks
  panes in plan mode (`@claude_plan`) and counts tasks finished today
  (`@hivemux-honey`) for the office

## 0.1.26 — 2026-10-20

- `Ctrl+V` in a Claude pane on a `hivemux connect` screen pastes the image on
  the clipboard of the Mac you connect from: it is copied to the other Mac and
  its path pasted, which Claude Code shows as `[Image #1]`. Claude Code reads
  images from the clipboard of the Mac it runs on, so a screenshot taken on the
  laptop did not paste before. Both Macs need this version

## 0.1.25 — 2026-10-19

- `hivemux connect` notices a silent connection (Wi-Fi off on either Mac) in
  about 7 seconds instead of 37 and shows the reconnect box; until then the
  screen just froze with no word of it

## 0.1.24 — 2026-10-19

- When a `hivemux connect` connection drops, the terminal is put back from the
  other Mac's tmux state first (mouse reporting printed escape codes over a
  broken screen), then a box in the middle shows why it dropped and counts
  down to the next try: `Enter` tries now, `Ctrl+C` stops
- Even gaps around the project boxes: one column on the left like the grip
  column on the right, one column between columns of boxes, and half a row
  between boxes and under the rule

## 0.1.23 — 2026-10-17

- While connected to another Mac, dev servers started in its tmux (`npm run
  dev` by Claude or a shell) are forwarded to the same port on this Mac's
  `localhost` over a separate ssh connection, with a notification for each.
  A port taken here goes to the next free one; a stopped server and closing
  the window let them go. `HIVEMUX_PORTS=0` turns it off
- Port list popup: `Option+W` or right-click menu → Ports, on the remote
  screen or on the Mac itself. Enter opens the server in the browser of the
  Mac you connect from, `Ctrl+Y` copies the address. `hivemux connect
  --ports` lists them in a terminal
- The right-click menu has Open path… (`Option+O`) too
- Settings → Editor picks what Enter in Open path uses: VS Code, Cursor, Zed,
  Sublime Text or the text editor. On a screen attached from another Mac,
  VS Code and Cursor open the file on that Mac over Remote-SSH

## 0.1.22 — 2026-10-17

- Reloading the tmux config (`hivemux setup`, `tmux source-file`) no longer
  adds another copy of hivemux's `terminal-features` entries each time; the
  copies piled up by older versions are removed
- Cards of one project sit together with no blank row between them; a thin
  line in the project's color under each card tells them apart

## 0.1.21 — 2026-10-17

- The card of the window you are in stands out more: a lighter background and a
  bright line on both sides
- The sidebar shows each project as a box with a header band in the project's
  color, its Claude cards inside. Widen the sidebar (drag the grip) and the
  boxes go into 2 or 3 columns, each box in the shortest column. Click, drag
  and right-click work on any column
- When the boxes do not fit, the sidebar drops the blank rows between cards
  in a box and then scrolls (mouse wheel). Cards stay two lines and projects
  stay apart; arrows on the rules show more above or below, and each window's
  sidebar starts scrolled to its own card. The scroll position is shared, so
  going to another window keeps the list where it was. With 11 projects it
  used to go straight to one-line cards without numbers
- A finished task stays "done" until you look at it on the screen that has the
  keyboard focus. A screen that was only attached (another Ghostty window,
  another Mac) used to turn it idle at once, so the "done" mark vanished
- Only the screen that got the keyboard focus last decides window sizes, also
  while you are in another app. A window shown on two screens of different
  sizes (this Mac's Ghostty and another Mac over ssh) used to shrink and grow
  each time you went to it, redrawing Claude and the sidebar
- tmux client hooks (attach, resize, detach) act on the right screen. With two
  screens attached they could get the other one, so a detach removed the wrong
  screen from the remote list and a resize used the other screen's size

## 0.1.20 — 2026-10-17

- Popups from the sidebar menu (rename, new project, close project, new
  Claude, connect, settings) open on the screen that clicked. With another Mac
  attached to the same project they used to open on the first screen in the
  list, often the Mac you were not looking at

## 0.1.19 — 2026-10-16

- The pickup board shows round number badges instead of names: the task's
  `Option` number in an amber (needs input) or green (finished, not seen yet)
  badge, so it takes little room. A waiting one blinks until answered, a
  finished one for its first 10 seconds; still with animation off or while
  another Mac is attached
- The project name in the status line is as wide as the sidebar, so the window
  list starts above the work area, not above the sidebar. A terminal attached
  from another Mac shows "⇄ <Mac name>" at the right, before the clock
- Loading the config resets tmux's status line layout, so a server that ran
  another layout shows the window list again

## 0.1.18 — 2026-10-16

- Pickup board: like the order board at a food court, the right of the top
  status line lists every task, in any project, that needs input (amber
  "● ⌥3 name") or finished and is not seen yet (green "✓ ⌥2 name"), waiting
  ones first. Click a chip to go there; a finished one leaves once you look at
  it. Up to 5 chips, then "+N"

## 0.1.17 — 2026-10-16

- Docs: the README and the guide describe the "mosh · no notifications" label,
  what to do when mosh stops at "Nothing received from server on UDP port"
  (allow `mosh-server` in the other Mac's firewall), and that adding a host asks
  to trust it and for the password the first time

## 0.1.16 — 2026-10-16

- Fix: a mosh host opened from the Connect to… list failed with "mosh: not
  found". The new Ghostty window starts with login's plain PATH; hivemux
  connect now adds where brew puts mosh and sets a UTF-8 locale when there is
  none (mosh requires one)
- When mosh fails, the window stays open until Enter so the error can be read
- mosh says what it costs: the Connect to… list marks a mosh host "mosh · no
  notifications", switching to mosh says the remote work's notifications do not
  reach this Mac, and so does the line shown when a mosh connection starts

## 0.1.15 — 2026-10-16

- First connection to another Mac: adding a host no longer stops at "Host key
  verification failed". `hivemux connect --add` and "+ Add a host…" now ask to
  trust the host and for the login password there once, then add this Mac's ssh
  key there (making one if there is none); later connections need no password.
  A host key that changed is not accepted silently: it says to run
  `ssh-keygen -R <host>` if it is the same Mac
- The Connect to… popup is a little larger, so ssh's questions fit

## 0.1.14 — 2026-10-15

- A session named "0" gets its sidebar again: only hivemux's bootstrap session
  is left without one, and only while it restores (a server left on "0" by the
  0.1.12 restore bug never showed a sidebar)
- `hivemux setup` also adds a sidebar to windows that have none

## 0.1.13 — 2026-10-15

- Fix: starting Ghostty with no tmux server (after a reboot, or when the server
  had ended) could end the server in the middle of the restore and leave an
  empty session "0" instead of your projects. Redrawing the sidebars sent USR1
  to every pane titled as a sidebar, and right after a restore those are still
  plain shells, which USR1 ends; the windows closed and with them the server
- Several Ghostty windows starting at once take turns: one starts tmux and
  restores, the others wait for it and say so ("Restoring your last work…")
  instead of a blank screen
- A tmux server that started without restoring no longer autosaves: it would
  replace the snapshot and the pane → Claude map with an empty one (hivemux
  doctor says so)
- After a restore, a saved sidebar is never removed when it is the last pane of
  its window

## 0.1.12 — 2026-10-15

- Still cards (a remote screen, or `@hivemux-anim off`) are told apart by color:
  a running card gets a blue background and a waiting one a stronger amber one,
  instead of looking like an idle card with a colored bar

## 0.1.11 — 2026-10-15

- Menu → Connect to…: `m` switches the chosen host between ssh and mosh; it
  checks first that mosh is on both Macs (`--add --mosh` checks the other Mac
  too now)
- A screen attached from another Mac no longer gets the sidebar animation: while
  it looks at a window, the cards keep still, and the status line spinner stops
  while it is attached (a running task sent about 40 KB/s to every screen, which
  made typing over a slow link lag)

## 0.1.10 — 2026-10-13

- Opening Ghostty when every session is already on a screen (Ghostty restoring
  several windows, a second window) joins the last used session instead of
  creating an empty numbered one ("8") that now shows in the sidebar
- The still copy behind popups (settings, new project, rename, close) now
  matches the screen: the sidebar background, its bottom rule and the grip
  were lost on most rows
- A project whose Claude windows are all closed (only shells left) stays in the
  sidebar as "no Claude · N windows" instead of disappearing; click a project
  name to go to it
- A Claude that quits leaves the sidebar at once (a shell in front of its pane
  means it ended; its SessionEnd hook comes a second or two later, or never
  after a kill), and closing a window updates the counts at once
- Right-click a project name → Close project: a popup in the middle says what
  closes (windows, Claude tasks) and asks; "Cancel" is chosen first
- Sidebars in other windows redraw when a project or window closes, so
  switching there never shows a closed project for a moment; Close project
  takes it off every sidebar first, then closes it
- Closing the last window of the project you are on no longer closes Ghostty:
  you move to another project (`detach-on-destroy off`)

## 0.1.9 — 2026-10-12

- Work from another Mac: `hivemux connect <host>` attaches to that Mac's
  hivemux over ssh and reconnects when the connection drops (`--mosh` to use
  mosh). `hivemux connect --add <host>` checks and remembers a host; the sidebar
  menu "Connect to…" lists them and opens a new Ghostty window, and
  `prefix Shift+H` connects to the last one. A terminal attached from another
  Mac shows `⇄ <Mac name>` in the status line, and notifications reach it.
  `hivemux doctor` checks Remote Login, sleep and the remembered hosts
- Desktop notifications: a macOS notification when a task needs input or
  finishes, except the one you are looking at (window on screen, terminal
  focused). Sent by the sidebar through tmux as OSC 777, so it also reaches a
  terminal attached over ssh. Turn it off in Settings (saved in `notify`)
- Screenshots updated for the new Settings row

## 0.1.8 — 2026-10-12

- Rename a project from the sidebar: right-click a project name → Rename. It
  keeps its place in the sidebar order and is saved for restore under the new
  name; `hm <folder>` still finds a renamed project by its folder, and the
  new-project browser marks it as open
- `hivemux setup` also restarts the running sidebars, so an update takes
  effect at once
- README and guide: how to update (`brew upgrade hivemux && hivemux setup`, or
  the install command again); hook count corrected to eleven

## 0.1.7 — 2026-10-09

- Fixed a task staying "running" after you stop Claude with Esc (Claude sends
  no hook then): the sidebar sees that Claude's "esc to interrupt" footer and
  progress line are gone and marks the task idle
- A turn that ends on an API error (rate limit, overload, auth) now shows
  "needs input" instead of staying "running" (new `StopFailure` hook; run
  `hivemux setup` again to add it, `hivemux doctor` shows 11 hooks)

## 0.1.6 — 2026-10-09

- Screenshots of the right-click menu, reordering, the new-project folder
  browser and settings in the README and the guide (`docs/img`, made by
  `docs/preview/features.sh` from made-up projects)
- The folder browser shows your home as `~` also when the path goes through a
  symlink

## 0.1.5 — 2026-10-08

- Fixed the right-click menu staying on screen behind a popup it opened
  (Settings, Rename, New project): the menu is now cleared before the popup opens
- A popup open on one tmux server no longer pauses the sidebars of another

## 0.1.4 — 2026-10-08

- Settings popup from the sidebar right-click menu ("Settings…"): language
  (한국어 / English), animation on/off, sidebar width. Changes apply at once and
  are saved in `~/.local/share/hivemux` (`lang`, `anim`, `sidebar-width`)
- A sidebar that starts or restarts shows "Getting ready…" at once instead of an
  empty pane, and draws its first frame even in a hidden window, so it is ready
  when you switch to it

## 0.1.3 — 2026-10-08

- Reorder the sidebar: drag a card to move a task within its project, or drag a
  project header to move the project. `prefix Shift+↑/↓` moves the current task
  (and the project at its edge). `Option+N` and the top window list follow the
  sidebar order; project order is saved in `~/.local/share/hivemux/session-order`
- Right click in the sidebar opens a menu. On a task: go to, rename, move up/down,
  new Claude in this project, new project. On a project name: new Claude, new
  project. On empty space: new project. Double click still renames
- "New project" opens a folder browser in the middle of the screen: move with
  the arrow keys or the mouse, type to filter, `Enter` starts the project in the
  selected folder (like `hm`), `Ctrl+N` makes a new folder
- Fixed menus and popups getting garbled lines and borders while Claude prints
  Korean (or other double-width) text under them, a tmux 3.7 drawing bug. The
  right-click menu is now drawn inside the sidebar (hover, click, `↑↓` `Enter`,
  item letters, `Esc`), and popups (rename, new project, `Option+O`) open over a
  still copy of the screen

## 0.1.2 — 2026-10-08

- Fixed "needs input" turning into "working" on its own while the approval dialog was
  still open. It now clears only when the dialog closes, and becomes "done" (not
  "working") when you choose No
- Fixed the sidebar shrinking and growing back the first time you open each session
  after starting the terminal or a reboot: hidden windows now get the terminal's size
  ahead of time
- Fixed sidebar housekeeping (width restore and others) skipping every other window

## 0.1.1 — 2026-10-08

Run `hivemux setup` again after upgrading: it registers four new Claude Code hooks.

- "Needs input" shows the moment the approval dialog opens (new `PermissionRequest`
  and `PreToolUse` hooks), and the sidebar redraws as soon as any hook fires instead
  of on its next 1-second poll
- "Needs input" clears as soon as you answer, even when the approved tool then runs
  for a long time (the sidebar watches the waiting pane's screen); a denied or
  failed tool also returns to "working"
- Smoother animation at 30 fps that redraws only the rows that changed; CPU use is
  about the same as before. Set `@hivemux-fps` (5–60) to trade smoothness for CPU
- Fixed duplicate sidebars in one window when several hooks created them at once
- Status line shows the session name on a blue badge
- `setup` no longer adds a PATH line to `~/.zshrc` for Homebrew installs in a custom prefix
- Docs: English guide (`docs/guide.en.html`), English and Korean READMEs, preview image

## 0.1.0 — 2026-10-07

First public release.

- Sidebar in every tmux window listing every Claude Code session across all
  tmux sessions: state (working, needs input, done, idle), elapsed time, task name
- Jump with Option+1..9, Option+0 to the oldest waiting session, or click a card
- Rename a task by double/right clicking its card (sends `/rename` to Claude)
- Running cards glow, waiting cards pulse; status bar spinner for running windows
- Survive closing the terminal (tmux) and reboots (tmux-resurrect + per-pane
  `claude --resume`)
- `hm <dir>`: one tmux session per project with a named Claude window
- Option+O: pick a file path from recent output and open it in VS Code at the line
- Draggable sidebar grip; width saved
- Remote Control for every session (optional) to continue from the Claude app
- `hivemux setup | uninstall | doctor`; adds marked blocks, never replaces your config
