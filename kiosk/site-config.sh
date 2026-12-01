#!/bin/bash
# Shared by the Mac staging script and the Pi installers.

site_error() {
  printf '%s: %s\n' "${SITE_DIR:-site.conf}" "$*" >&2
  exit 1
}

valid_ipv4() {
  local address=$1 octet
  local -a octets
  [[ "$address" =~ ^(0|[1-9][0-9]{0,2})(\.(0|[1-9][0-9]{0,2})){3}$ ]] || return 1
  IFS=. read -r -a octets <<< "$address"
  for octet in "${octets[@]}"; do
    (( octet <= 255 )) || return 1
  done
}

load_site_config() {
  local dir=${1:-${SITE_DIR:-$(dirname "${BASH_SOURCE[0]}")/../site}}
  local account='^[a-z_][a-z0-9_-]{0,31}$'
  local host='^[a-zA-Z0-9]([a-zA-Z0-9.-]*[a-zA-Z0-9])?$'
  local https_url='^https://([a-zA-Z0-9][a-zA-Z0-9.-]*|\[[a-fA-F0-9:]+\])(:[0-9]+)?([/?#]|$)'
  local key prefix value
  local -a dns
  [ "$#" -le 1 ] || site_error "usage: $0 [site-directory]"
  SITE_DIR=$dir
  [ -r "$dir/site.conf" ] || site_error "site.conf missing or unreadable (pass its directory or set SITE_DIR)"
  SITE_DIR=$(cd "$dir" && pwd -P)

  HOSTNAME='' TIMEZONE='' ADMIN_USER='' SSH_PUBLIC_KEY='' SSH_PUBLIC_KEY_FILE=''
  STATIC_ADDRESS='' GATEWAY='' DNS_SERVERS='' SCADA_HOST='' SCADA_IP='' KIOSK_URL='' NTP_SERVER=''
  VLAN_ID='' VLAN_MTU=1496 ADMIN_GROUP=''
  LOCALE=en_US.UTF-8 KEYBOARD_MODEL=pc105 KEYBOARD_LAYOUT=us
  DISPLAY_CONNECTOR=HDMI-A-1 DISPLAY_MODE=1920x1080@60D
  # These values are also read by the scripts that source this file.
  # shellcheck disable=SC2034
  MARGIN_LEFT=0 MARGIN_RIGHT=0 MARGIN_TOP=0 MARGIN_BOTTOM=0
  # shellcheck disable=SC2034
  WAITING_TITLE='Connecting to SCADA' BRANDING_ALT='Thermite Pi Dashboard'
  # shellcheck disable=SC2034
  WAITING_LOGO='' FLYBY_LOGO_DARK='' FLYBY_LOGO_LIGHT=''
  # shellcheck disable=SC2034
  OVERLAY_ENABLED=true HOLIDAYS_ENABLED=true FLYBY_ENABLED=true
  # site.conf is trusted shell configuration provided by the installer.
  # shellcheck disable=SC1091
  source "$SITE_DIR/site.conf"

  for key in HOSTNAME TIMEZONE ADMIN_USER STATIC_ADDRESS KIOSK_URL; do
    [ -n "${!key}" ] || site_error "set $key in site.conf"
  done
  [[ "$HOSTNAME" =~ ^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$ ]] ||
    site_error "HOSTNAME must be a single hostname label"
  [[ "$TIMEZONE" =~ ^[A-Za-z0-9_+-]+(/[A-Za-z0-9_+-]+)*$ && -f "/usr/share/zoneinfo/$TIMEZONE" ]] ||
    site_error "TIMEZONE must be a timezone name such as Etc/UTC"
  [[ "$ADMIN_USER" =~ $account && "$ADMIN_USER" != root && "$ADMIN_USER" != kiosk ]] ||
    site_error "ADMIN_USER must be a Linux account name other than root or kiosk"
  ADMIN_GROUP=${ADMIN_GROUP:-$ADMIN_USER}
  [[ "$ADMIN_GROUP" =~ $account && "$ADMIN_GROUP" != kiosk ]] ||
    site_error "ADMIN_GROUP must be a Linux group name other than kiosk"

  if [ -n "$SSH_PUBLIC_KEY_FILE" ]; then
    [ -z "$SSH_PUBLIC_KEY" ] || site_error "set only one of SSH_PUBLIC_KEY and SSH_PUBLIC_KEY_FILE"
    case "/$SSH_PUBLIC_KEY_FILE" in
      //*|*/../*) site_error "SSH_PUBLIC_KEY_FILE must be a .pub file relative to the site directory" ;;
    esac
    [[ "$SSH_PUBLIC_KEY_FILE" == *.pub && -f "$SITE_DIR/$SSH_PUBLIC_KEY_FILE" ]] ||
      site_error "SSH_PUBLIC_KEY_FILE must name an existing .pub file in the site directory"
    SSH_PUBLIC_KEY=$(cat "$SITE_DIR/$SSH_PUBLIC_KEY_FILE")
  fi
  if ! [[ "$SSH_PUBLIC_KEY" =~ ^(ssh-|ecdsa-|sk-)[a-zA-Z0-9@._-]+[\ ]+[a-zA-Z0-9+/]+={0,2}([\ ].*)?$ &&
          ! "$SSH_PUBLIC_KEY" =~ [[:cntrl:]] ]] ||
     ! printf '%s\n' "$SSH_PUBLIC_KEY" | ssh-keygen -l -f - >/dev/null 2>&1; then
    site_error "set SSH_PUBLIC_KEY or SSH_PUBLIC_KEY_FILE to one OpenSSH public key"
  fi

  prefix=${STATIC_ADDRESS#*/}
  if ! [[ "$STATIC_ADDRESS" == */* && "$prefix" =~ ^(0|[1-9][0-9]?)$ && "$prefix" -le 32 ]] ||
     ! valid_ipv4 "${STATIC_ADDRESS%/*}"; then
    site_error "STATIC_ADDRESS must be an IPv4 address/prefix"
  fi
  [ -z "$GATEWAY" ] || valid_ipv4 "$GATEWAY" || site_error "GATEWAY must be an IPv4 address"
  [[ ! "$DNS_SERVERS" =~ [[:cntrl:]] ]] || site_error "DNS_SERVERS must be space-separated IPv4 addresses"
  if [[ "$DNS_SERVERS" =~ [^[:space:]] ]]; then
    IFS=' ' read -r -a dns <<< "$DNS_SERVERS"
    DNS_SERVERS="${dns[*]}"
    for value in "${dns[@]}"; do
      valid_ipv4 "$value" || site_error "DNS_SERVERS must be space-separated IPv4 addresses"
    done
  else
    DNS_SERVERS=
  fi
  if [ -n "$SCADA_HOST$SCADA_IP" ] && { ! [[ "$SCADA_HOST" =~ $host ]] || ! valid_ipv4 "$SCADA_IP"; }; then
    site_error "set both SCADA_HOST (hostname) and SCADA_IP (IPv4 address) for /etc/hosts"
  fi
  [[ "$KIOSK_URL" =~ $https_url && ! "$KIOSK_URL" =~ [[:space:][:cntrl:]] ]] ||
    site_error "KIOSK_URL must be an HTTPS URL without whitespace"
  [[ -z "$NTP_SERVER" || "$NTP_SERVER" =~ ^[a-zA-Z0-9:][a-zA-Z0-9.:-]*$ ]] ||
    site_error "NTP_SERVER must be a single hostname or IP address"
  [[ -z "$VLAN_ID" || "$VLAN_ID" =~ ^[1-9][0-9]{0,3}$ && "$VLAN_ID" -le 4094 ]] ||
    site_error "VLAN_ID must be blank or 1-4094"
  [[ "$VLAN_MTU" =~ ^1[0-9]{3}$ && "$VLAN_MTU" -ge 1280 && "$VLAN_MTU" -le 1500 ]] ||
    site_error "VLAN_MTU must be 1280-1500"

  [[ "$LOCALE" =~ ^[a-zA-Z0-9_.@-]+$ &&
     "$KEYBOARD_MODEL" =~ ^[a-zA-Z0-9_-]+$ && "$KEYBOARD_LAYOUT" =~ ^[a-zA-Z0-9_,-]+$ ]] ||
    site_error "check LOCALE, KEYBOARD_MODEL and KEYBOARD_LAYOUT"
  [[ "$DISPLAY_CONNECTOR" =~ ^[a-zA-Z0-9-]+$ &&
     "$DISPLAY_MODE" =~ ^[0-9]+x[0-9]+(@[0-9]+)?[De]?$ ]] ||
    site_error "set DISPLAY_CONNECTOR and DISPLAY_MODE (for example HDMI-A-1 and 1920x1080@60D)"
  for key in MARGIN_LEFT MARGIN_RIGHT MARGIN_TOP MARGIN_BOTTOM; do
    [[ "${!key}" =~ ^[0-9]+$ ]] || site_error "$key must be a nonnegative pixel count"
  done
  for key in OVERLAY_ENABLED HOLIDAYS_ENABLED FLYBY_ENABLED; do
    [[ "${!key}" == true || "${!key}" == false ]] || site_error "$key must be true or false"
  done
  for key in WAITING_TITLE BRANDING_ALT; do
    [[ -n "${!key}" && ! "${!key}" =~ [[:cntrl:]] ]] || site_error "$key must be one nonempty line"
  done
  for key in WAITING_LOGO FLYBY_LOGO_DARK FLYBY_LOGO_LIGHT; do
    value=${!key}
    [ -n "$value" ] || continue
    [[ "$value" =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*\.(svg|png|jpg|jpeg|webp)$ && -f "$SITE_DIR/branding/$value" ]] ||
      site_error "$key must name an existing SVG, PNG, JPEG or WebP file in branding/"
  done
}
