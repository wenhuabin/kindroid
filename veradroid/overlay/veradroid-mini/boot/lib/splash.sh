# SPDX-License-Identifier: GPL-3.0-or-later
# Keep Android frames hidden until the reader is ready to draw.
splash_begin() {
    fbink_probe || return 0
    touch "$X/ctl/sleep" "$W/splash.on"
    splash_paint "${2:-3}" clear "${1:-正在准备}"
}

# The Kindle framework may repaint the screen once while its services stop.
splash_after_stop() {
    i=0
    while [ ! -f "$FWD/stopdone" ] && [ "$i" -lt 60 ]; do sleep 1; i=$((i + 1)); done
    sleep 2
    [ -f "$W/splash.on" ] && [ -f "$X/ctl/sleep" ] || return 0
    IFS='|' read -r sp_pct sp_label < "$W/splash.last" || return 0
    fbink_probe && wait_progress "$sp_pct" clear "$sp_label"
}

splash_paint() {
    printf '%s|%s\n' "$1" "$3" > "$W/splash.last.tmp.$$" &&
        mv -f "$W/splash.last.tmp.$$" "$W/splash.last"
    wait_progress "$1" "$2" "$3"
}

splash_update() {
    if [ ! -f "$W/splash.on" ]; then splash_begin "$2" "$1"; return; fi
    fbink_probe || return 0
    splash_paint "$1" update "${2:-正在启动 Android}"
}

# boot_tick still collects dexopt diagnostics between progress updates.
splash_tick() { :; }

# 开机完成：放开显示桥，整屏闪刷把 Android 桌面画出来
splash_end() {
    # Single-core KPW3 black-screen guard: KioskActivity finishes immediately after launching $SINGLE_APP,
    # leaving SurfaceFlinger with a black (0x00) empty frame for several seconds until $SINGLE_APP paints.
    # Wait up to 6s for $SINGLE_APP + non-empty framebuffer before dropping the splash.
    if [ "${HANLI_REQUEST:-0}" != 1 ] && [ -n "${SINGLE_APP:-}" ] && [ "$SINGLE_APP" != none ] && [ "$SINGLE_APP" != default ]; then
        _se_i=0
        while [ $_se_i -lt 12 ]; do
            if pidof "$SINGLE_APP" >/dev/null 2>&1 && { [ -s "$X/fb" ] || [ -s "$X/fb.y8" ] || [ -s "$X/fb2" ]; }; then
                usleep 500000 2>/dev/null || sleep 1
                break
            fi
            usleep 500000 2>/dev/null || sleep 1
            _se_i=$((_se_i + 1))
        done
    fi
    rm -f $X/ctl/sleep $W/splash.on
    # 开机（或自动更新后重启）期间没人碰屏幕，Kindle 的空闲计时一直在走，开完机马上就息屏（#251）：开机画面结束时续一次
    vd_timeout 5 lipc-set-prop -i com.lab126.powerd touchScreenSaverTimeout 1 >/dev/null 2>&1 &
    epd_send FULL
}

sp_escape_hint() {
    for c in TL:左上角 TR:右上角 BL:左下角 BR:右下角; do
        eval "a=\${G_${c%%:*}:-none}"; [ "$c" = BL:左下角 ] && a=${G_BL:-kindle}
        case "$a" in kindle|return) echo "想退出：长按屏幕${c#*:} 2 秒回 Kindle。"; return ;; esac
    done
    echo ""
}
