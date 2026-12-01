#!/bin/bash
# Phase A hardening + low-SD-wear. Run on the Pi as root from this directory.
# Does NOT change networking or sudo (see cutover.sh). Takes effect fully after a reboot.
set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
[ "$(id -u)" -eq 0 ] || { echo "run with sudo"; exit 1; }
# shellcheck source=../kiosk/site-config.sh
source "$SCRIPT_DIR/../kiosk/site-config.sh"
load_site_config "$@"
cd "$SCRIPT_DIR"

RENDERED=$(mktemp -d)
trap 'rm -rf "$RENDERED"' EXIT

# ---------- SSH: key-only, site admin only (validate before applying) ----------
sed "s/^AllowUsers @ADMIN_USER@$/AllowUsers $ADMIN_USER/" sshd-10-thermite.conf > "$RENDERED/sshd.conf"
install -m 0644 "$RENDERED/sshd.conf" /etc/ssh/sshd_config.d/10-thermite.conf
if ! sshd -t; then
  rm -f /etc/ssh/sshd_config.d/10-thermite.conf
  echo "sshd config invalid - reverted"; exit 1
fi
systemctl reload ssh

# ---------- Firewall: inbound SSH only ----------
nft -c -f nftables.conf
install -m 0755 nftables.conf /etc/nftables.conf
systemctl enable nftables.service
systemctl restart nftables.service

# ---------- Low SD wear: logs, swap in RAM; housekeeping timers off ----------
install -d /etc/systemd/journald.conf.d /etc/systemd/logind.conf.d /etc/systemd/system.conf.d /etc/rpi/swap.conf.d
install -m 0644 journald-thermite.conf /etc/systemd/journald.conf.d/thermite.conf
install -m 0644 logind-thermite.conf   /etc/systemd/logind.conf.d/thermite.conf
install -m 0644 watchdog-thermite.conf /etc/systemd/system.conf.d/thermite-watchdog.conf
install -m 0644 swap-thermite.conf     /etc/rpi/swap.conf.d/thermite.conf
install -d /etc/systemd/timesyncd.conf.d
install -m 0644 timesyncd-thermite.conf /etc/systemd/timesyncd.conf.d/90-thermite-save.conf
rm -rf /var/log/journal

for t in apt-daily.timer apt-daily-upgrade.timer man-db.timer dpkg-db-backup.timer \
         logrotate.timer e2scrub_all.timer; do
  systemctl disable --now "$t" 2>/dev/null || true
done
systemctl disable e2scrub_reap.service cron.service 2>/dev/null || true
if systemctl list-unit-files rsyslog.service >/dev/null 2>&1; then systemctl disable --now rsyslog.service || true; fi

# ---------- Services the kiosk doesn't need ----------
for u in avahi-daemon.service avahi-daemon.socket bluetooth.service wpa_supplicant.service \
         udisks2.service cloud-init-hotplugd.socket; do
  systemctl disable --now "$u" 2>/dev/null || true
  systemctl mask "$u"
done

# ---------- USB / Bluetooth kernel lockdown ----------
install -m 0644 modprobe-thermite.conf /etc/modprobe.d/thermite-lockdown.conf

# ---------- Firmware config: no Wi-Fi, no Bluetooth, no UART, no splash ----------
CFG=/boot/firmware/config.txt
if ! grep -q "^# thermite-dashboard" "$CFG"; then
  cp "$CFG" "$CFG.pre-thermite"
  cat >> "$CFG" <<'EOF'

[all]
# thermite-dashboard
dtoverlay=disable-wifi
dtoverlay=disable-bt
enable_uart=0
disable_splash=1
EOF
fi

# ---------- Kernel cmdline: no serial console, refuse USB devices, quiet boot ----------
# A mode ending in D forces the HDMI output on before cage starts, even if the
# monitor is asleep. The margins shrink the picture to undo TV overscan.
VIDEO=video=$DISPLAY_CONNECTOR:$DISPLAY_MODE,margin_left=$MARGIN_LEFT,margin_right=$MARGIN_RIGHT,margin_top=$MARGIN_TOP,margin_bottom=$MARGIN_BOTTOM
CMD=/boot/firmware/cmdline.txt
[ -f "$CMD.pre-thermite" ] || cp "$CMD" "$CMD.pre-thermite"
LINE=$(head -n1 "$CMD")
# Remove our previous forced mode even if the configured connector has changed.
LINE=$(printf '%s\n' "$LINE" | sed -E \
  -e 's/console=serial0,[0-9]+ ?//' \
  -e 's/ ?video=[^ ]*,margin_left=[0-9]+,margin_right=[0-9]+,margin_top=[0-9]+,margin_bottom=[0-9]+//g' \
  -e "s/ ?video=$DISPLAY_CONNECTOR:[^ ]*//g")
for opt in usbcore.authorized_default=0 consoleblank=0 quiet loglevel=3 logo.nologo vt.global_cursor_default=0 \
           "$VIDEO"; do
  echo " $LINE " | grep -q " $opt " || LINE="$LINE $opt"
done
echo "$LINE" > "$CMD"
echo "cmdline: $(cat "$CMD")"

# ---------- Helpers for on-site setup ----------
install -m 0755 thermite-install-ca /usr/local/sbin/thermite-install-ca
install -m 0755 thermite-set-ntp    /usr/local/sbin/thermite-set-ntp
sed -e "s/@ADMIN_GROUP@/$ADMIN_GROUP/" -e "s/@VLAN_ID@/$VLAN_ID/" \
    -e "s/@VLAN_MTU@/$VLAN_MTU/" -e "s/@GATEWAY@/$GATEWAY/" -e "s/@DNS_SERVERS@/$DNS_SERVERS/" \
    thermite-set-vlan > "$RENDERED/thermite-set-vlan"
install -m 0755 "$RENDERED/thermite-set-vlan" /usr/local/sbin/thermite-set-vlan

# ---------- Old on-disk Chromium profile from the first run ----------
rm -rf /home/kiosk/.config /home/kiosk/.cache /home/kiosk/.pki /home/kiosk/.local

# ---------- Site trust (picked up by the kiosk at the next boot) ----------
# The helper accepts PEM or DER. Only top-level .crt files are selected.
for cert in "$SITE_DIR"/certs/*.crt; do
  [ -f "$cert" ] || continue
  /usr/local/sbin/thermite-install-ca --no-restart "$cert"
done

echo HARDEN_DONE - reboot to apply
