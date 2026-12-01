#!/bin/bash
# Run on the Pi as root from the directory holding the kiosk files.
set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
[ "$(id -u)" -eq 0 ] || { echo "run with sudo"; exit 1; }
# shellcheck source=site-config.sh
source "$SCRIPT_DIR/site-config.sh"
load_site_config "$@"
cd "$SCRIPT_DIR"

# JSON string for config.js. The site loader rejects control characters in text.
js_string() {
  printf '"'
  printf '%s' "$1" | sed 's/[\\"]/\\&/g'
  printf '"'
}

# Packages (needs internet - run during bench setup, before cutover)
PKGS="cage chromium fonts-dejavu-core fonts-liberation2 nftables ca-certificates libnss3-tools curl openssl overlayroot util-linux"
missing=$(for p in $PKGS; do
  [ "$(dpkg-query -W -f='${db:Status-Status}' "$p" 2>/dev/null)" = installed ] || echo "$p"
done)
if [ -n "$missing" ]; then
  DEBIAN_FRONTEND=noninteractive apt-get update -q
  DEBIAN_FRONTEND=noninteractive apt-get -y -q install --no-install-recommends $missing
fi
for b in /usr/bin/cage /usr/bin/chromium /usr/bin/certutil /usr/bin/curl /usr/bin/setsid; do
  [ -x "$b" ] || { echo "missing $b - aborting before changing boot target"; exit 1; }
done

# cloud-init has done its first-boot job; stop it rewriting /etc/hosts etc. on later boots
touch /etc/cloud/cloud-init.disabled

# Replace the configured SCADA mapping and keep any other names on its old lines.
if [ -n "$SCADA_IP" ]; then
  (
    hosts=$(realpath /etc/hosts)
    hosts_tmp=$(mktemp "$hosts.XXXXXX")
    trap 'rm -f "$hosts_tmp"' EXIT
    LC_ALL=C awk -v host="$SCADA_HOST" -v ip="$SCADA_IP" '
      BEGIN { key = tolower(host) }
      {
        comment = index($0, "#")
        names = comment ? substr($0, 1, comment - 1) : $0
        sub(/\r$/, "", names)
        n = split(names, fields)
        aliases = ""
        removed = 0
        for (i = 2; i <= n; i++) {
          if (tolower(fields[i]) == key) removed = 1
          else aliases = aliases " " fields[i]
        }
        if (!removed) print
        else if (aliases != "")
          print fields[1] aliases (comment ? " " substr($0, comment) : "")
        else if (comment) print substr($0, comment)
      }
      END { print ip, host }
    ' "$hosts" > "$hosts_tmp"
    if ! cmp -s "$hosts" "$hosts_tmp"; then
      chown --reference="$hosts" "$hosts_tmp"
      chmod --reference="$hosts" "$hosts_tmp"
      mv -fT --no-copy "$hosts_tmp" "$hosts"
    fi
  )
fi

id kiosk >/dev/null 2>&1 || useradd --create-home --shell /usr/sbin/nologin --comment "Dashboard kiosk" kiosk
usermod -G video,render,input kiosk
passwd -l kiosk >/dev/null

# Stage the runtime UI before replacing the old copy. Only ship files used on the Pi.
UI=/usr/share/thermite-kiosk/ui
install -d -m 0755 -o root -g root "$(dirname "$UI")"
UI_STAGE=$(mktemp -d "$UI.XXXXXX")
KIOSK_CONF=$(mktemp)
trap 'rm -rf "$UI_STAGE"; rm -f "$KIOSK_CONF"' EXIT
install -m 0644 -o root -g root ui/manifest.json ui/overlay.js ui/overlay.css ui/waiting.html "$UI_STAGE/"
cp -R ui/assets "$UI_STAGE/"
for logo in "$WAITING_LOGO" "$FLYBY_LOGO_DARK" "$FLYBY_LOGO_LIGHT"; do
  [ -n "$logo" ] || continue
  install -m 0644 "$SITE_DIR/branding/$logo" "$UI_STAGE/assets/$logo"
done

# The launcher supplies the live hostname in the waiting URL. Use the same URL
# authority as a fallback when opening the installed waiting screen directly.
wait_host=${KIOSK_URL#https://}
wait_host=${wait_host%%[/?#]*}
wait_host=${wait_host##*@}
case "$wait_host" in
  \[*\]*) wait_host=${wait_host%%]*}] ;;
  *) wait_host=${wait_host%%:*} ;;
esac
wait_locale=${LOCALE%%[.@]*}
wait_locale=${wait_locale//_/-}
cat > "$UI_STAGE/config.js" <<EOF_CONFIG
globalThis.ThermiteKioskConfig = {
  timeZone: $(js_string "$TIMEZONE"),
  locale: $(js_string "$wait_locale"),
  host: $(js_string "$wait_host"),
  waitingTitle: $(js_string "$WAITING_TITLE"),
  brandingAlt: $(js_string "$BRANDING_ALT"),
  waitingLogo: $(js_string "${WAITING_LOGO:-thermite.svg}"),
  flybyLogoDark: $(js_string "${FLYBY_LOGO_DARK:-thermite.svg}"),
  flybyLogoLight: $(js_string "${FLYBY_LOGO_LIGHT:-thermite.svg}"),
  overlayEnabled: $OVERLAY_ENABLED,
  holidaysEnabled: $HOLIDAYS_ENABLED,
  flybyEnabled: $FLYBY_ENABLED
};
EOF_CONFIG
chown -R root:root "$UI_STAGE"
chmod -R u=rwX,go=rX "$UI_STAGE"
# Trixie's mv can exchange two nonempty directories atomically.
if [ -e "$UI" ] || [ -L "$UI" ]; then
  mv -T --exchange --no-copy "$UI_STAGE" "$UI"
else
  mv -T --no-copy "$UI_STAGE" "$UI"
fi

install -d -m 0755 /etc/thermite-kiosk
# Quote the URL for the launcher's POSIX shell.
url=$(printf '%s' "$KIOSK_URL" | sed 's/[\\"$`]/\\&/g')
printf '# /etc/thermite-kiosk/kiosk.conf - dashboard kiosk settings\nKIOSK_URL="%s"\n' "$url" > "$KIOSK_CONF"
install -m 0644 -o root -g root "$KIOSK_CONF" /etc/thermite-kiosk/kiosk.conf
rm -f /etc/thermite-kiosk.conf
install -m 0755 -o root -g root thermite-kiosk         /usr/local/bin/thermite-kiosk
install -m 0644 -o root -g root pam-thermite-kiosk     /etc/pam.d/thermite-kiosk
install -m 0644 -o root -g root thermite-kiosk.service /etc/systemd/system/thermite-kiosk.service

# Invisible cursor: cage 0.3.1 ignores XCURSOR_THEME and always loads the theme named
# "default", so install the transparent cursor AS "default" in a directory that only the
# kiosk service searches (XCURSOR_PATH in thermite-kiosk.service).
rm -rf /usr/share/icons/thermite-blank
C=/usr/share/thermite-kiosk/cursors/default
install -d "$C/cursors"
install -m 0644 cursor/index.theme "$C/index.theme"
install -m 0644 cursor/blank       "$C/cursors/default"
for n in left_ptr arrow top_left_arrow pointer hand1 hand2 text xterm ibeam wait watch progress \
         left_ptr_watch not-allowed crosshair grab grabbing move all-scroll; do
  ln -sf default "$C/cursors/$n"
done

systemctl daemon-reload
systemctl mask getty@tty1.service
systemctl set-default graphical.target
systemctl enable thermite-kiosk.service
systemctl restart thermite-kiosk.service
echo KIOSK_SETUP_DONE
