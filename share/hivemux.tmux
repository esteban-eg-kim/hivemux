# hivemux — Claude Code session board for tmux
#
# Load it from ~/.tmux.conf (hivemux setup adds this line for you):
#   source-file /path/to/hivemux/share/hivemux.tmux
#
# Everything below finds the hivemux scripts through @hivemux-bin, so the
# install location does not matter (git clone, Homebrew, anywhere).

# the real folder, not the link the dotfiles may source this through (~/.local/share/hivemux/current, bin/hivemux)
# 진짜 폴더로. dotfile 이 이것을 링크 (~/.local/share/hivemux/current, bin/hivemux) 로 불러도
run-shell 'tmux set -g @hivemux-bin "$(cd "#{d:current_file}/../bin" && pwd -P)"'
run-shell 'tmux set -g @hivemux-data "${XDG_DATA_HOME:-$HOME/.local/share}/hivemux"'

# ── Terminal / Claude Code compatibility ─────────────────────────────────
set -g default-terminal "tmux-256color"
# Fixed slots, so sourcing this file again overwrites them (set -as appended a copy each
# time); first drop the copies older versions appended
# 고정 자리에 둬서 다시 읽어도 덮어쓴다 (set -as 는 읽을 때마다 하나씩 더 붙었다). 먼저 예전
# 버전이 붙여 둔 사본을 지운다
run-shell 'tmux show -s terminal-features | awk '"'"'$2 == "xterm-ghostty:RGB:extkeys:clipboard:sync:hyperlinks" || $2 == "xterm*:extkeys" { print $1 }'"'"' | while read -r k; do tmux set -su "$k"; done'
set -s terminal-features[90] "xterm-ghostty:RGB:extkeys:clipboard:sync:hyperlinks"
set -s terminal-features[91] "xterm*:extkeys"
set -s extended-keys on          # Shift+Enter newline in Claude Code
set -g allow-passthrough all     # notifications from panes that are not on screen
set -g focus-events on
# when the session you are on ends (its last window closed), move to another one instead of
# leaving tmux, which would close the Ghostty window
# 보던 세션이 끝나면 (마지막 창을 닫음) tmux 를 떠나지 않고 다른 세션으로 넘어간다 (떠나면 Ghostty 창이 닫힌다)
set -g detach-on-destroy off
set -s set-clipboard on
set -sg escape-time 0
set -g mouse on                  # sidebar clicks, grip drag
# Claude Code cannot detect hyperlink support inside tmux: force it (Cmd+click)
set-environment -g FORCE_HYPERLINK 1

# ── Status line (top) ────────────────────────────────────────────────────
set -g status on
# tmux's own line layout: a server that ran another layout before keeps it until reset
# tmux 기본 줄 구성: 전에 다른 구성을 쓴 서버는 되돌리기 전까지 그것을 유지한다
set -gu status-format
set -g status-position top
set -g status-interval 5
set -g status-style "bg=#16181d,fg=#9aa3b2"
set -g status-left-length 120
# the logo's hexagon and hivemux's name on a block as wide as the sidebar, so the window list starts above the work
# area (@hivemux-badge, written by bin/hivemux-sidebar-view status_text)
# 로고의 육각형과 hivemux 이름. 사이드바 폭의 칸이라 창 목록이 작업 칸 위에서 시작한다
# (@hivemux-badge, bin/hivemux-sidebar-view 의 status_text 가 적는다)
set -g status-left "#[bg=#282c34,fg=#e6e9ef]#{?@hivemux-badge,#{E:@hivemux-badge},#[fg=#e6e9ef]  ⬡ #[bold]hivemux  }#[default]"
set -g status-right-length 160
# continuum autosave is triggered from status-right (see Persistence below); not on a server that
# started without restoring (@hivemux-nosave, bin/hivemux-attach): it would replace the snapshot with an empty one
# continuum 자동 저장은 status-right 에서 돈다 (아래 Persistence). 복원 없이 뜬 서버(@hivemux-nosave,
# bin/hivemux-attach)에서는 하지 않는다: 저장본을 빈 상태로 덮어쓰게 되므로
# the pickup board (@hivemux-board, written by bin/hivemux-sidebar-view): tasks that need input or finished;
# then, on a terminal attached from another Mac (bin/hivemux-attach lists it in @hivemux-remote-clients), this Mac's name
# 호출판 (@hivemux-board, bin/hivemux-sidebar-view 가 적는다): 입력이 필요하거나 끝난 작업.
# 그다음, 다른 Mac 에서 붙은 터미널 (bin/hivemux-attach 가 @hivemux-remote-clients 에 적음)이면 이 Mac 의 이름
set -g status-right "#{?@hivemux-nosave,,#(#{@hivemux-continuum-save})}#{E:@hivemux-board}#{?#{m:* #{client_name} *,#{@hivemux-remote-clients}},#[bg=#{?#{e|>:#{s/^.* #{client_name}=([0-9]+) .*$/\\1/:@hivemux-rtt},150},#d9822b,#7c4dff}#,fg=#ffffff#,bold] ⇄ #{?@hivemux-mac-name,#{@hivemux-mac-name},#h}#{?#{m:* #{client_name}=*,#{@hivemux-rtt}},#[nobold] #{s/^.* #{client_name}=([0-9]+) .*$/\\1/:@hivemux-rtt}ms,} #[default] ,}#{?client_prefix,#[bg=#f5a524 fg=#16181d bold] PREFIX #[default] ,}#{?@hivemux-account,#[fg=#c9a0ff]◉ #{@hivemux-account}#[default]  ,}#[fg=#626a78]%m-%d  %H:%M  "
set -g window-status-separator ""
# a window whose Claude only waits on background shells (@claude_bg "0 <shells>", bin/hivemux-hook Stop): ◌, not the spinner
# Claude 가 배경 셸만 기다리는 창 (@claude_bg "0 <셸 수>"): 스피너 대신 ◌
set -g window-status-format "#[fg=#626a78] #I #[fg=#9aa3b2]#W#{?#{==:#{@claude_state},run}, #{?#{m:0 [1-9]*,#{@claude_bg}},#[fg=#8ca4c8]◌,#[fg=#6eb6ff]#{?@claude_spin,#{@claude_spin},⋯}},}#{?#{==:#{@claude_state},wait}, #[fg=#ffb432]●,}#{?#{==:#{@claude_state},done}, #[fg=#50de96]✓,} "
set -g window-status-current-format "#[bg=#2a2f3a,fg=#9aa3b2] #I #[fg=#e6e9ef,bold]#W#[nobold]#{?#{==:#{@claude_state},run}, #{?#{m:0 [1-9]*,#{@claude_bg}},#[fg=#8ca4c8]◌,#[fg=#6eb6ff]#{?@claude_spin,#{@claude_spin},⋯}},}#{?#{==:#{@claude_state},wait}, #[fg=#ffb432]●,}#{?#{==:#{@claude_state},done}, #[fg=#50de96]✓,} #[default]"
set -g pane-border-style "fg=#23262e"
set -g pane-active-border-style "fg=#2c3039"
set -g pane-border-lines single
set -g message-style "bg=#2a2f3a,fg=#e6e9ef"
set -g mode-style "bg=#2a2f3a,fg=#e6e9ef"
# window name ignores the sidebar pane (otherwise it becomes "Python"); a pane running Claude is "claude"
# (the API terminal is a python program, and scrolling would show [tmux])
set -g automatic-rename-format "#{?#{==:#{pane_title},hivemux-sidebar},#{window_name},#{?@claude_state,claude,#{?pane_in_mode,[tmux],#{pane_current_command}}}#{?pane_dead,[dead],}}"

# ── Sidebar ──────────────────────────────────────────────────────────────
# width: saved when you drag the grip/border; 32 columns when nothing is saved
run-shell 'w=$(cat "#{@hivemux-data}/sidebar-width" 2>/dev/null); tmux set -g @hivemux-sidebar-width "${w:-32}"'
# running/waiting animations; set to off to disable
set -gq @hivemux-anim on
set -gq @hivemux-theme graphite
# animation frames per second (2-30)
set -gq @hivemux-fps 15
# desktop notification when a task needs input or finishes (sent through the terminal, also over ssh); off to disable
# 작업이 입력 필요가 되거나 끝나면 데스크톱 알림 (터미널을 거쳐 보내므로 ssh 로 붙어도 온다). off 로 끔
set -gq @hivemux-notify on
# language, animation, notifications and editor chosen in the sidebar menu's Settings (saved files win over the lines above).
# The language "auto" (or none chosen) is the Mac's first preferred language, else LANG (bin/hivemux_i18n.py)
# 사이드바 메뉴의 설정에서 고른 언어, 애니메이션, 알림, 편집기 (저장된 파일이 위 줄보다 우선).
# 언어가 "자동"이거나 고른 적이 없으면 Mac 의 첫 번째 언어, 없으면 LANG (bin/hivemux_i18n.py)
run-shell 'v=$(cat "#{@hivemux-data}/lang" 2>/dev/null); case "$v" in ""|auto) v=$(python3 "#{@hivemux-bin}/hivemux_i18n.py" auto 2>/dev/null) ;; esac; [ -n "$v" ] && tmux set -g @hivemux-lang "$v"; v=$(cat "#{@hivemux-data}/anim" 2>/dev/null); [ -n "$v" ] && tmux set -g @hivemux-anim "$v"; v=$(cat "#{@hivemux-data}/theme" 2>/dev/null); [ -n "$v" ] && tmux set -g @hivemux-theme "$v"; v=$(cat "#{@hivemux-data}/notify" 2>/dev/null); [ -n "$v" ] && tmux set -g @hivemux-notify "$v"; v=$(cat "#{@hivemux-data}/editor" 2>/dev/null); [ -n "$v" ] && tmux set -g @hivemux-editor "$v"; v=$(cat "#{@hivemux-data}/pages" 2>/dev/null); [ -n "$v" ] && tmux set -g @hivemux-pages "$v"; v=$(cat "#{@hivemux-data}/mac-name" 2>/dev/null); [ -n "$v" ] && tmux set -g @hivemux-mac-name "$v"; v=$(cat "#{@hivemux-data}/early-week" 2>/dev/null); [ -n "$v" ] && tmux set -g @hivemux-early-week "$v"; v=$(cat "#{@hivemux-data}/early-5h" 2>/dev/null); [ -n "$v" ] && tmux set -g @hivemux-early-5h "$v"; true'
# the Claude account chosen for all projects and for each project (bin/hivemux-account) / 고른 Claude 계정 (bin/hivemux-account)
# (before panes are restored, so they resume on it / 칸을 복원하기 전에. 그 계정으로 재개하게)
run-shell "{ #{@hivemux-bin}/hivemux-account env; } >/dev/null 2>&1; true"
# Hooks never print: a failed run (one of dozens fired at once by a resize) used to fill the pane in
# front with "'… hivemux-sidebar fix' returned 1" lines
# 훅은 아무것도 찍지 않는다: 한꺼번에 수십 번 도는 훅 (크기 바꿈) 하나가 실패하면 앞의 칸이
# "'… hivemux-sidebar fix' returned 1" 줄로 가득 찼다
set-hook -g after-new-window       'run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar ensure #{window_id}; } >/dev/null 2>&1; true"'
set-hook -g after-new-session      'run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar ensure #{window_id}; } >/dev/null 2>&1; true"'
set-hook -g client-session-changed 'run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar ensure #{window_id}; } >/dev/null 2>&1; true"'
set-hook -g session-window-changed 'run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar ensure #{window_id}; } >/dev/null 2>&1; true"'
set-hook -g pane-exited            'run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar reap; #{@hivemux-bin}/hivemux-sidebar ensure; } >/dev/null 2>&1; true"'
set-hook -g after-kill-pane        'run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar reap; } >/dev/null 2>&1; true"'
# a project or window closed: every sidebar redraws now (hidden ones would show it for a few seconds)
# 프로젝트나 창이 닫힘: 모든 사이드바를 바로 다시 그린다 (숨은 사이드바는 몇 초 동안 남겨 보인다)
set-hook -g session-closed         'run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar wake; } >/dev/null 2>&1; true"'
set-hook -g window-unlinked        'run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar wake; } >/dev/null 2>&1; true"'
# window-resized fires for every window at once (a terminal resize: one per window). Only the first starts
# a job: bin/hivemux-sidebar fix clears @hivemux-fix-pending when it starts, and it fixes every window.
# Fifty jobs at once ran the server out of open files ("returned 1" lines filled the pane)
# window-resized 는 모든 창에서 한꺼번에 불린다 (터미널 크기 변경: 창마다 한 번). 처음 것만 작업을 띄운다:
# bin/hivemux-sidebar fix 가 시작할 때 @hivemux-fix-pending 을 지우고 모든 창을 맞춘다.
# 작업 50개가 한꺼번에 뜨면 서버의 열린 파일이 바닥났다 (칸이 "returned 1" 줄로 찼다)
set-hook -g window-resized         "if -F '#{@hivemux-fix-pending}' '' 'set -g @hivemux-fix-pending 1 ; run-shell -b \"{ #{@hivemux-bin}/hivemux-sidebar fix; } >/dev/null 2>&1; true\"'"
# client hooks name their client with #{hook_client}: #{client_name} there can be another client
# (with two screens attached, a resize or detach of one named the other)
# 클라이언트 훅은 #{hook_client} 로 그 클라이언트를 가리킨다: 거기서 #{client_name} 은 다른 클라이언트일 수 있다
# (화면 두 개가 붙어 있으면 한쪽의 크기 변경이나 떨어짐이 다른 쪽 이름으로 왔다)
set-hook -g client-attached        'run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar presize #{hook_client}; #{@hivemux-bin}/hivemux-sidebar sizer in #{hook_client}; #{@hivemux-bin}/hivemux-sidebar revive; #{@hivemux-bin}/hivemux-wake; } >/dev/null 2>&1; true"'
set-hook -g client-detached        'run-shell -b "{ #{@hivemux-bin}/hivemux-connect --forget-client #{hook_client}; #{@hivemux-bin}/hivemux-sidebar sizer; #{@hivemux-bin}/hivemux-sidebar presize; } >/dev/null 2>&1; true"'
set-hook -g client-resized         'run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar presize #{hook_client}; } >/dev/null 2>&1; true"'
# Only the screen that got the keyboard focus last sizes the windows (tmux ignore-size on the others):
# a window shown on two screens of different sizes (this Mac's Ghostty and another Mac over ssh) no
# longer shrinks and grows each time you go to it, which redrew Claude and the sidebar every time
# 마지막으로 키보드 초점을 받은 화면만 창 크기를 정한다 (나머지는 tmux ignore-size): 크기가 다른 두 화면
# (이 Mac 의 Ghostty 와 ssh 로 붙은 다른 Mac) 이 같은 창을 보면, 갈 때마다 창이 줄었다 커지며 Claude 와
# 사이드바를 다시 그렸다
# Getting the focus (or the other screen detaching) also presizes the hidden windows for this screen: they
# kept the other Mac's size, and opening one after a while shrank or grew it with a flash of the sidebar
# 초점을 받으면 (또는 다른 화면이 떨어지면) 숨은 창도 이 화면 크기로 미리 맞춘다: 다른 Mac 크기로 남아 있어,
# 한동안 안 본 창을 열면 사이드바가 번쩍이며 작업 칸이 줄었다 커졌다
set-hook -g client-focus-in        'run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar sizer in #{hook_client}; #{@hivemux-bin}/hivemux-sidebar presize #{hook_client}; } >/dev/null 2>&1; true"'
set-hook -gu client-focus-out
run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar sizer; } >/dev/null 2>&1; true"
run-shell -b "{ #{@hivemux-bin}/hivemux-sidebar ensure; } >/dev/null 2>&1; true"

# ── Keys ─────────────────────────────────────────────────────────────────
# Option+1..9  jump to that Claude (any session)   Option+0  oldest waiting Claude
bind -n M-1 run-shell -b "#{@hivemux-bin}/hivemux-agents jump 1 '#{client_name}'"
bind -n M-2 run-shell -b "#{@hivemux-bin}/hivemux-agents jump 2 '#{client_name}'"
bind -n M-3 run-shell -b "#{@hivemux-bin}/hivemux-agents jump 3 '#{client_name}'"
bind -n M-4 run-shell -b "#{@hivemux-bin}/hivemux-agents jump 4 '#{client_name}'"
bind -n M-5 run-shell -b "#{@hivemux-bin}/hivemux-agents jump 5 '#{client_name}'"
bind -n M-6 run-shell -b "#{@hivemux-bin}/hivemux-agents jump 6 '#{client_name}'"
bind -n M-7 run-shell -b "#{@hivemux-bin}/hivemux-agents jump 7 '#{client_name}'"
bind -n M-8 run-shell -b "#{@hivemux-bin}/hivemux-agents jump 8 '#{client_name}'"
bind -n M-9 run-shell -b "#{@hivemux-bin}/hivemux-agents jump 9 '#{client_name}'"
bind -n M-0 run-shell -b "#{@hivemux-bin}/hivemux-agents next '#{client_name}'"
bind Space  run-shell -b "#{@hivemux-bin}/hivemux-agents next '#{client_name}'"
# Option+O  pick a file path from this pane's recent output and open it
bind -n M-o run-shell -b "#{@hivemux-bin}/hivemux-open '#{pane_id}' '#{client_name}'"
# Option+W  dev server ports forwarded between Macs (Option+P is Claude Code's model picker)
bind -n M-w run-shell -b "#{@hivemux-bin}/hivemux-ports --pick '#{client_name}'"
# Ctrl+V in a Claude pane on a screen attached from another Mac: paste the image on that Mac's
# clipboard (bin/hivemux-paste). Anywhere else Ctrl+V goes through as before
# 다른 Mac 에서 붙은 화면의 Claude 칸에서 Ctrl+V: 그 Mac 클립보드의 이미지를 붙인다 (bin/hivemux-paste).
# 나머지는 전처럼 Ctrl+V 를 그대로 보낸다
bind -n C-v if -F "#{&&:#{@claude_state},#{m:*#{client_name} *,#{@hivemux-remote-from}}}" \
  "run-shell -b \"#{@hivemux-bin}/hivemux-paste '#{client_name}' '#{pane_id}'\"" "send-keys C-v"
# prefix C  new named Claude window   prefix R  Remote Control server window
bind C run-shell "#{@hivemux-bin}/hivemux-new-claude '#{pane_current_path}'"
# prefix H: a new window attached to the last remote host (bin/hivemux-connect) / 마지막 원격 호스트에 붙은 새 창
bind H run-shell -b "#{@hivemux-bin}/hivemux-connect --window '' '#{client_name}'"
bind R run-shell "#{@hivemux-bin}/hivemux-remote '#{pane_current_path}'"
# prefix B: the bee office window (bin/hivemux-office; also the 🐝 button at the top of the sidebar) / 벌 사무실 창 (사이드바 위 🐝 버튼도)
bind B run-shell -b "#{@hivemux-bin}/hivemux-office --client '#{client_name}'"
# prefix b  hide / show sidebars      prefix S  session + window tree
bind b run-shell -b "#{@hivemux-bin}/hivemux-sidebar toggle"
# prefix < / >  sidebar 4 columns narrower / wider, repeatable (in place of tmux's window and pane menus on these keys)
# 사이드바 4칸 좁히기 / 넓히기, 연달아 누를 수 있다 (이 키에 있던 tmux 의 창, 칸 메뉴 대신)
bind -r < run-shell -b "#{@hivemux-bin}/hivemux-border step -4 '#{window_id}'"
bind -r > run-shell -b "#{@hivemux-bin}/hivemux-border step 4 '#{window_id}'"
bind S choose-tree -Zw
# prefix Shift+Up/Down  move the current task up/down in the sidebar (at a project's edge, the project moves)
# 사이드바에서 지금 작업을 위/아래로 (프로젝트 끝이면 프로젝트가 움직인다)
bind S-Up   run-shell -b "#{@hivemux-bin}/hivemux-order step up '#{pane_id}'"
bind S-Down run-shell -b "#{@hivemux-bin}/hivemux-order step down '#{pane_id}'"
# a chip of the pickup board (its range is "hm" + the pane number) goes to that task; elsewhere, the window under the mouse
# 호출판의 칩 (범위 값이 "hm" + 칸 번호)은 그 작업으로, 그 밖은 마우스 아래 창으로
bind -n MouseDown1Status if -F "#{m/r:^hm[0-9]+$,#{mouse_status_range}}" "run-shell -b \"#{@hivemux-bin}/hivemux-agents go '#{mouse_status_range}' '#{client_name}'\"" "select-window -t ="

# ── Mouse: border and sidebar grip resize ────────────────────────────────
# tmux has no mouse-move events, so feedback starts on press, not on hover.
# The sidebar's own border or grip, on a screen from another computer (@hivemux-remote-clients): a popup over
# the window moves a guide line and the release resizes once (bin/hivemux-resize-ui), because a live resize
# sends the whole screen for every column dragged. @hivemux-resize: remote (that), live (never), release (always)
# 사이드바 자신의 경계선이나 핸들, 다른 컴퓨터에서 붙은 화면 (@hivemux-remote-clients): 창 위의 팝업이 안내선만
# 움직이고 놓을 때 한 번 바꾼다 (bin/hivemux-resize-ui). 실시간으로 바꾸면 끄는 한 칸마다 화면 전체가 가기 때문.
# @hivemux-resize: remote (그렇게), live (안 함), release (항상)
set -gq @hivemux-resize remote
run-shell 'v=$(cat "#{@hivemux-data}/resize" 2>/dev/null); [ -n "$v" ] && tmux set -g @hivemux-resize "$v"; true'
set -g @hivemux-resize-if "#{&&:#{==:#{pane_title},hivemux-sidebar},#{||:#{==:#{@hivemux-resize},release},#{&&:#{!=:#{@hivemux-resize},live},#{m:* #{client_name} *,#{@hivemux-remote-clients}}}}}"
bind -n MouseDown1Border if -F "#{E:@hivemux-resize-if}" {
  run-shell -b "#{@hivemux-bin}/hivemux-border ghost '#{client_tty}' '#{client_name}' '#{window_id}' '#{pane_id}' '#{window_width}' '#{window_height}' '#{?#{==:#{status-position},top},1,0}'"
} {
  select-pane -M
  run-shell -b "#{@hivemux-bin}/hivemux-border down '#{client_tty}'"
}
bind -n MouseDrag1Border resize-pane -M
# a grip drag ends wherever the button comes up, often on the border it moved: the grip mark goes there too, or
# later drags in any pane resized and the next release (a sidebar card's click) was swallowed
# 핸들 끌기는 버튼을 어디서 떼든 끝난다. 옮긴 경계선 위인 때가 많다: 거기서도 핸들 표시를 지운다. 안 그러면 뒤의
# 끌기가 어느 칸에서든 크기를 바꾸고, 다음 뗌 (사이드바 카드 클릭) 이 삼켜졌다
bind -n MouseDragEnd1Border set -gu @hivemux-grip \; run-shell -b "#{@hivemux-bin}/hivemux-border up '#{client_tty}' '#{window_id}'"
bind -n MouseUp1Border      set -gu @hivemux-grip \; run-shell -b "#{@hivemux-bin}/hivemux-border up '#{client_tty}' '#{window_id}'"
# a drag that starts on the sidebar grip column becomes tmux's own resize. A click on the sidebar goes to it
# without moving the focus there: send-keys -M reaches the pane under the mouse whichever has the focus. The
# focus used to move on the press and come back only when the sidebar got the release, so a release it never got
# (a popup open, a sidebar just waking, a grip left set) left the keys going to the sidebar, which drops them: the
# screen seemed frozen. Other panes keep tmux's default (focus, then the click). A new press ends any grip drag
# 사이드바 핸들 열에서 시작한 끌기는 tmux 의 크기 바꾸기가 된다. 사이드바 클릭은 초점을 옮기지 않고 사이드바에 간다:
# send-keys -M 은 초점과 상관없이 마우스 아래 칸에 간다. 전에는 누를 때 초점이 사이드바로 가고 사이드바가 뗌을 받아야
# 돌아왔다. 그래서 뗌을 받지 못하면 (팝업이 열림, 막 깨어나는 사이드바, 남은 핸들 표시) 키가 사이드바로 가서 버려졌고
# 화면이 멈춘 것처럼 보였다. 다른 칸은 tmux 기본 그대로 (초점, 그다음 클릭). 새로 누르면 핸들 끌기는 끝난다
bind -n MouseDown1Pane if -F "#{&&:#{==:#{pane_title},hivemux-sidebar},#{==:#{mouse_x},#{e|-:#{pane_width},1}}}" {
  if -F "#{E:@hivemux-resize-if}" {
    run-shell -b "#{@hivemux-bin}/hivemux-border ghost '#{client_tty}' '#{client_name}' '#{window_id}' '#{pane_id}' '#{window_width}' '#{window_height}' '#{?#{==:#{status-position},top},1,0}'"
  } {
    set -g @hivemux-grip 1
    run-shell -b "#{@hivemux-bin}/hivemux-border down '#{client_tty}'"
  }
} {
  set -gu @hivemux-grip
  if -F -t = "#{==:#{pane_title},hivemux-sidebar}" { send-keys -t = -M } { select-pane -t = ; send-keys -M }
}
# The wheel over an API terminal (bin/hivemux-sdk, which sets @hivemux-sdk-wheel) goes to it, to scroll above its
# prompt as Claude Code does: copy mode moved the whole pane and the prompt went up with it. Elsewhere tmux's default
# API 터미널 (bin/hivemux-sdk, @hivemux-sdk-wheel 을 둔다) 위의 휠은 그것에 보낸다. Claude Code 처럼 입력창 위만
# 스크롤한다: 복사 모드는 칸 전체를 올려 입력창도 사라졌다. 다른 칸은 tmux 기본 그대로
bind -n WheelUpPane if -F "#{&&:#{@hivemux-sdk-wheel},#{!:#{pane_in_mode}}}" { send-keys -t = -H 1b 5b 39 30 30 31 7e } {
  if -F "#{||:#{alternate_on},#{pane_in_mode},#{mouse_any_flag}}" { send-keys -M } { copy-mode -e }
}
bind -n WheelDownPane if -F "#{&&:#{@hivemux-sdk-wheel},#{!:#{pane_in_mode}}}" { send-keys -t = -H 1b 5b 39 30 30 32 7e } { send-keys -M }
bind -n MouseDrag1Pane if -F '#{@hivemux-grip}' "resize-pane -M" \
  "if-shell -F '#{||:#{pane_in_mode},#{mouse_any_flag}}' 'send-keys -M' 'copy-mode -M'"
bind -n MouseDragEnd1Pane if -F '#{@hivemux-grip}' \
  "set -gu @hivemux-grip ; run-shell -b \"#{@hivemux-bin}/hivemux-border up '#{client_tty}' '#{window_id}'\"" "send-keys -M"
bind -n MouseUp1Pane if -F '#{@hivemux-grip}' \
  "set -gu @hivemux-grip ; run-shell -b \"#{@hivemux-bin}/hivemux-border up '#{client_tty}' '#{window_id}'\"" "send-keys -M"

# ── Persistence: tmux-resurrect + tmux-continuum ─────────────────────────
# Uses your existing copies in ~/.tmux/plugins if present, otherwise the ones
# hivemux setup downloaded into $XDG_DATA_HOME/hivemux/plugins.
set -g @resurrect-capture-pane-contents 'on'
set -g @continuum-save-interval '5'
set -g @continuum-restore 'off'       # restore is done by hivemux-attach (waits for it)
run-shell 'tmux set -g @resurrect-hook-post-save-all "#{@hivemux-bin}/hivemux-panes save"'
run-shell 'tmux set -g @resurrect-hook-pre-restore-all "tmux set -g @hivemux-suspend 1"'
run-shell 'tmux set -g @resurrect-hook-post-restore-all "#{@hivemux-bin}/hivemux-panes restore; tmux set -gu @hivemux-suspend; tmux set -gu @hivemux-nosave; #{@hivemux-bin}/hivemux-sidebar rebuild"'
run-shell '#{@hivemux-bin}/hivemux-plugins load'
