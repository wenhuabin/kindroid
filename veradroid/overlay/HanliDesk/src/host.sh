# The stock component is retained for explicit recovery.
hanli_stock_home() {
    adb_sh_t 20 'pm enable com.veradroid.mini/.KioskActivity && cmd package set-home-activity com.veradroid.mini/.KioskActivity' >>"$LOG" 2>&1
}
hanli_select_home() {
    adb_sh_t 20 'cmd package set-home-activity ink.hanli.desk/.Desk' >>"$LOG" 2>&1
    hd_resolved=$(adb_sh_t 20 'cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.HOME' 2>&1)
    case "$hd_resolved" in *ink.hanli.desk/.Desk*|*ink.hanli.desk/ink.hanli.desk.Desk*) vd_slog "Hanli HOME selected"; return 0 ;; esac
    # Legacy package shells may lack set-home-activity. Leave only the verified
    # desk as a HOME candidate; keep all other Mini components available.
    hd_disabled=$(adb_sh_t 20 'pm disable com.veradroid.mini/.KioskActivity' 2>&1)
    case "$hd_disabled" in *disabled*) vd_slog "Hanli HOME: stock kiosk disabled"; return 0 ;; esac
    vd_slog "Hanli HOME selection failed: $hd_resolved / $hd_disabled"
    return 1
}
hanli_return_to_kindle() {
    vd_slog "Hanli unavailable; returning to Kindle"
    log_release
    sh "$VD/boot/stop.sh" </dev/null >/dev/null 2>&1
}
hanli_check_update() (
    file="$W/hanli-version.json"
    result="$X/ctl/hanli-update.result"
    printf '%s\n' 'RUN|正在检查版本…' > "$result"
    if _mu_fetch "$MINI_UPDATE_MANIFEST_URL" "$file" 30; then
        latest=$(_mu_json_get build "$file"); installed=$(cat "$VD/build")
        case "$latest" in
            ''|*[!a-zA-Z0-9._-]*) message='ERR|无法读取版本信息' ;;
            "$installed") message="OK|已是最新版本 $installed" ;;
            *) message="OK|当前版本 $installed，服务器版本 $latest" ;;
        esac
    else message='ERR|无法连接更新服务器'; fi
    printf '%s\n' "$message" > "$result.tmp" && mv -f "$result.tmp" "$result"
)

hanli_preferences() (
    # The parent is owned by the host. Only the installed desk UID may write the pipe.
    exec 7<>"$X/ctl/hanli-pref" || exit 1
    while [ -f "$W/hanli.active" ] && [ "$hd_session" = "$(cat "$W/hanli.active")" ]; do
        IFS= read -r -t 8 hd_pref <&7 || continue
        case "$hd_pref" in
            READY) printf '%s\n' "$hd_session" > "$W/hanli.ready"; continue ;;
            BATTERY)
                hd_level=$(bat_level)
                printf '%s\n' "$hd_level" > "$X/ctl/hanli-battery.tmp" &&
                    mv -f "$X/ctl/hanli-battery.tmp" "$X/ctl/hanli-battery"
                continue ;;
            CHECK_UPDATE) hanli_check_update; continue ;;
            KFB_SMOOTH=[234]|KFB_FLASH=0|KFB_FLASH=4|KFB_FLASH=8|KFB_FLASH=12|KFB_FLASH=16|KFB_CONTRAST=1.[0-9]|KFB_CONTRAST=2.[0-5]|KFB_ANIM_MODE=[01]|PAGE_KEYS_SWAP=[01]|KFB_AUTO_ROTATE=[01]) ;;
            *) continue ;;
        esac
        printf '%s\n' "$hd_pref" > "$W/hanli.pref.new" &&
            mv -f "$W/hanli.pref.new" "$X/ctl/settings.new" || continue
        settings_apply
        hd_key=${hd_pref%%=*}
        case "$hd_key" in
            KFB_SMOOTH|KFB_CONTRAST|KFB_FLASH|KFB_ANIM_MODE)
                # Preserve all other per-reader preferences, including its default profile.
                hd_spec=$(appprof_spec com.tencent.weread.eink)
                hd_keep=$(printf '%s\n' "$hd_spec" | tr ';' '\n' | awk -F= -v k="$hd_key" 'NF>=2 && $1!=k {printf "%s;", $0}')
                appprof_set "com.tencent.weread.eink|${hd_keep}${hd_pref}" ;;
        esac
    done
)

hanli_publish_tree() (
    target="$X/ctl/hanli-tree.b64"
    rm -f "$target"
    for source in /var/local/blanket/low_level_screens/images/splash.png /usr/share/blanket/splash/bg_default.png /usr/share/blanket/splash/bg_*_defaultbg.png; do
        [ -s "$source" ] || continue
        signature=$(od -An -N8 -tx1 "$source" | tr -d '[:space:]')
        [ "$signature" = 89504e470d0a1a0a ] || continue
        openssl base64 -A -in "$source" -out "$target.tmp" &&
            [ -s "$target.tmp" ] && chmod 644 "$target.tmp" &&
            mv -f "$target.tmp" "$target" || continue
        vd_slog "Hanli tree: $source"
        return 0
    done
    rm -f "$target.tmp"
    return 1
)

hanli_start() {
    [ "${HANLI_REQUEST:-0}" = 1 ] || return 1
    hd_apk=/mnt/base-us/HanliDesk/HanliDesk.apk
    [ -r "$hd_apk" ] || return 1
    hd_sum=$(sha256sum "$hd_apk" | cut -d' ' -f1)
    if ! pkg_installed ink.hanli.desk || [ "$hd_sum" != "$(cat "$VD/state/hanli-installed.sha256" 2>/dev/null)" ]; then
        hd_stage="$SYS/data/local/tmp/hanli-desk.apk"
        cp "$hd_apk" "$hd_stage" && chmod 644 "$hd_stage" || return 1
        hd_install=$(adb_sh_t 120 'pm install -r /data/local/tmp/hanli-desk.apk' 2>&1)
        rm -f "$hd_stage"
        if ! printf '%s\n' "$hd_install" | grep -q '^Success'; then
            vd_slog "Hanli install: $hd_install"; return 1
        fi
        printf '%s\n' "$hd_sum" > "$VD/state/hanli-installed.sha256"
    fi
    hd_uid=$(awk '$1=="ink.hanli.desk"{print $2; exit}' "$SYS/data/system/packages.list")
    case "$hd_uid" in ''|*[!0-9]*) return 1 ;; esac
    [ "$hd_uid" -ge 10000 ] || return 1
    rm -f "$X/ctl/hanli-pref"
    (umask 077; mkfifo "$X/ctl/hanli-pref") &&
        chown "$hd_uid:0" "$X/ctl/hanli-pref" && chmod 0200 "$X/ctl/hanli-pref" || return 1
    hanli_publish_tree || vd_slog "Hanli: native Kindle tree unavailable"
    hd_session=$(cat /proc/sys/kernel/random/uuid)
    printf '%s\n' "$hd_session" > "$W/hanli.active"
    hanli_preferences </dev/null >>"$LOG" 2>&1 &
    settings_publish
    hd_launch=$(adb_sh_t 90 'am start -W -f 0x10008000 -n ink.hanli.desk/.Desk' 2>&1)
    vd_slog "Hanli launch: $hd_launch"
    if ! printf '%s\n' "$hd_launch" | grep -qi 'Status: ok'; then
        rm -f "$W/hanli.active"; return 1
    fi
    hd_wait=0
    while [ "$hd_wait" -lt 25 ]; do
        [ "$(cat "$W/hanli.ready" 2>/dev/null)" = "$hd_session" ] && { vd_slog "Hanli UI ready"; hanli_select_home; return $?; }
        sleep 1; hd_wait=$((hd_wait + 1))
    done
    vd_slog "Hanli UI did not acknowledge startup; returning to Kindle"
    rm -f "$W/hanli.active"
    adb_sh_t 12 'am force-stop ink.hanli.desk' >/dev/null 2>&1
    return 1
}
