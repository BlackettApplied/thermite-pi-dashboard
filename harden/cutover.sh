#!/bin/bash
# Phase B: final cutover. Run on the Pi as root after setting the admin password.
# Switches the wired connection to the site's untagged static IPv4 settings on reboot.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "run with sudo"; exit 1; }
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
# shellcheck source=../kiosk/site-config.sh
source "$SCRIPT_DIR/../kiosk/site-config.sh"
load_site_config "$@"

# ---------- Admin password must exist first, or sudo becomes unusable ----------
if [ "$(passwd -S "$ADMIN_USER" | awk '{print $2}')" != "P" ]; then
  echo "${ADMIN_USER} has no usable password yet - run: sudo passwd $ADMIN_USER"; exit 1
fi
grep -Eq '^%sudo[[:space:]]+ALL=\(ALL(:ALL)?\)[[:space:]]+ALL' /etc/sudoers || { echo "%sudo rule missing in /etc/sudoers"; exit 1; }
id -nG "$ADMIN_USER" | grep -qw sudo || { echo "$ADMIN_USER not in sudo group"; exit 1; }

# A previous trunk trial may have left a profile that can autoconnect on boot.
if nmcli connection show id thermite-vlan >/dev/null 2>&1; then
  echo 'Tagged VLAN profile still present. Run sudo thermite-set-vlan none and confirm the trial first.'
  exit 1
fi
CON=$(nmcli -g GENERAL.CONNECTION device show eth0)
if [ -z "$CON" ] || [ "$(nmcli -g connection.type connection show id "$CON")" != 802-3-ethernet ]; then
  echo 'No active wired NetworkManager profile on eth0'; exit 1
fi

rm -f /etc/sudoers.d/90-cloud-init-users
visudo -c

# ---------- Static IP (saved now, takes effect on reboot) ----------
nmcli connection modify "$CON" \
  connection.autoconnect yes \
  ipv4.method manual ipv4.addresses "$STATIC_ADDRESS" ipv4.gateway "$GATEWAY" \
  ipv4.dns "$DNS_SERVERS" ipv4.ignore-auto-dns yes \
  ipv6.method disabled
nmcli -f ipv4.method,ipv4.addresses,ipv4.gateway,ipv4.dns,ipv6.method connection show "$CON"

# ---------- DNS: discard DHCP-era resolvers on an isolated network ----------
DNS_CONF=/etc/NetworkManager/conf.d/90-thermite-dns.conf
if [ -z "$DNS_SERVERS" ]; then
  install -d /etc/NetworkManager/conf.d
  cat > "$DNS_CONF" <<'CONF'
[main]
dns=none
rc-manager=unmanaged
CONF
  systemctl reload NetworkManager
  printf '# thermite-dashboard: no DNS on this network; names come from /etc/hosts\n' > /etc/resolv.conf.thermite
  chmod 0644 /etc/resolv.conf.thermite
  mv -f /etc/resolv.conf.thermite /etc/resolv.conf
elif [ -f "$DNS_CONF" ]; then
  rm -f "$DNS_CONF"
  systemctl reload NetworkManager
fi

# Keep the bench clock source until the reboot onto the site network.
if [ -n "$NTP_SERVER" ]; then
  /usr/local/sbin/thermite-set-ntp --no-restart "$NTP_SERVER"
fi

echo "CUTOVER_READY - reboot; then reach the Pi at ${STATIC_ADDRESS%/*}"
