#!/bin/bash
# Run on the Mac after flash.sh. Leave the image's meta-data in place.
set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
# shellcheck source=kiosk/site-config.sh
source "$SCRIPT_DIR/kiosk/site-config.sh"
load_site_config "$@"

B=/Volumes/bootfs
[ -f "$B/cmdline.txt" ] || { echo "$B not mounted - unplug/replug the card reader"; exit 1; }
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT

# The default private group is created with the user. A separate VLAN confirmation
# group is created first and added as a supplementary group.
extra_groups=
admin_groups='adm, sudo, systemd-journal'
if [ "$ADMIN_GROUP" != "$ADMIN_USER" ]; then
  case "$ADMIN_GROUP" in
    adm|sudo|systemd-journal) ;;
    *)
      extra_groups="groups: ['$ADMIN_GROUP']"
      admin_groups="$admin_groups, '$ADMIN_GROUP'"
      ;;
  esac
fi
yaml_key=${SSH_PUBLIC_KEY//\'/\'\'}
cat > "$STAGE/user-data" <<EOF_USER
#cloud-config
# Thermite Pi Dashboard - first boot (setup phase)
hostname: '$HOSTNAME'
manage_etc_hosts: true
timezone: '$TIMEZONE'
keyboard:
  model: '$KEYBOARD_MODEL'
  layout: '$KEYBOARD_LAYOUT'
locale: '$LOCALE'

# Key-only SSH from first boot
ssh_pwauth: false
disable_root: true

${extra_groups:+$extra_groups
}users:
  - name: '$ADMIN_USER'
    gecos: Dashboard Admin
    groups: [$admin_groups]
    shell: /bin/bash
    lock_passwd: true
    sudo: "ALL=(ALL) NOPASSWD:ALL"
    ssh_authorized_keys:
      - '$yaml_key'

runcmd:
  - [systemctl, enable, --now, ssh]
EOF_USER

# First boot stays on DHCP for package installation. Static settings go on at cutover.
cat > "$STAGE/network-config" <<'EOF_NET'
network:
  version: 2
  ethernets:
    eth0:
      dhcp4: true
      optional: true
EOF_NET

cp "$STAGE/user-data" "$STAGE/network-config" "$B/"
touch "$B/ssh"
diff -q "$STAGE/user-data" "$B/user-data"
diff -q "$STAGE/network-config" "$B/network-config"
sync
diskutil eject "$B"
echo "BOOTFS_STAGED - card ready for the Pi"
