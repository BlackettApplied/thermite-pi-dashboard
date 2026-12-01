# Thermite Pi Dashboard

Provision a Raspberry Pi 4B running Raspberry Pi OS Lite 64-bit (Trixie) as a
wired, locked-down cage and Chromium kiosk for a ThermiteScada HTTPS HMI.
Provisioning starts with DHCP and internet on a bench, then cuts over to the
site's static IPv4 address.

## Setting up a new site

- Copy `site.example/` into your site repo as `site/` and rename
  `site.conf.example` to `site.conf`.
- Set the hostname, timezone, keyboard, admin username and public key. Keep the
  private key on the admin's computer.
- Confirm the static address/prefix, gateway and DNS with the site. For a network
  without DNS, supply the SCADA hostname and address for `/etc/hosts` and use the
  server's certificate hostname in the HTTPS URL. Set the NTP source if needed.
- Put any CA certificates to trust directly in `site/certs/` as `.crt` files
  (PEM or DER). Keep reference chains and leaf certificates in a subdirectory.
- Select the HDMI connector, mode and any TV overscan margins. Set the overlay
  flags and optionally add logo artwork in `site/branding/`.
- Identify the deployment port and a bench network with DHCP and internet.
  If you need a tagged VLAN trial, arrange access from both paths before trying it.

The provisioning scripts source trusted Bash assignments from `site.conf`. Pass
the site directory as the first argument to `stage-bootfs.sh`,
`kiosk/setup-kiosk.sh`, `harden/harden.sh` and `harden/cutover.sh`, or set
`SITE_DIR` in the script's environment. With neither, they look for a `site/`
directory alongside `kiosk/` and `harden/`. Relative arguments are resolved
from the caller's working directory. `flash.sh` takes only the OS image.
Quote values with spaces or shell characters, including keys and dashboard URLs.

| Key | Required or default | Used by |
|---|---|---|
| `HOSTNAME` | Required | Cloud-init device hostname |
| `TIMEZONE` | Required, IANA name | Cloud-init system time zone, waiting-screen clock and overlay holiday dates |
| `LOCALE` | `en_US.UTF-8` | Cloud-init system locale and waiting-screen date/time format |
| `KEYBOARD_MODEL` | `pc105` | Cloud-init keyboard model |
| `KEYBOARD_LAYOUT` | `us` | Cloud-init keyboard layout |
| `ADMIN_USER` | Required | Cloud-init admin, sshd `AllowUsers`, password and sudo checks at cutover |
| `ADMIN_GROUP` | Admin's private group | Cloud-init group membership and permission to confirm a VLAN trial |
| `SSH_PUBLIC_KEY` | Exactly one key source | Inline OpenSSH public key for cloud-init |
| `SSH_PUBLIC_KEY_FILE` | Exactly one key source | Site-relative `.pub` file for cloud-init |
| `STATIC_ADDRESS` | Required, IPv4/CIDR | NetworkManager at untagged cutover. VLAN trials carry over the active static address. |
| `GATEWAY` | Empty | Static IPv4 gateway at cutover and during VLAN moves |
| `DNS_SERVERS` | Empty, or space-separated IPv4 addresses | Static resolvers at cutover and during VLAN moves. Empty disables DNS. |
| `SCADA_HOST` | Empty, or set with `SCADA_IP` | SCADA name in `/etc/hosts` |
| `SCADA_IP` | Empty, or set with `SCADA_HOST` | SCADA IPv4 address in `/etc/hosts` |
| `KIOSK_URL` | Required, HTTPS | Chromium target, verified readiness probe and waiting-screen server label |
| `NTP_SERVER` | Empty | Hostname or IP saved at cutover for the next boot. Empty skips the site override. |
| `VLAN_ID` | Empty, or 1–4094 | VLAN selected by the explicit `thermite-set-vlan tagged` command |
| `VLAN_MTU` | `1496` | Default tagged-interface MTU for `thermite-set-vlan` |
| `DISPLAY_CONNECTOR` | `HDMI-A-1` | Connector in the kernel `video=` option |
| `DISPLAY_MODE` | `1920x1080@60D` | Resolution, refresh rate and force-on flag in the kernel `video=` option |
| `MARGIN_LEFT` | `0` | Left TV overscan compensation in pixels |
| `MARGIN_RIGHT` | `0` | Right TV overscan compensation in pixels |
| `MARGIN_TOP` | `0` | Top TV overscan compensation in pixels |
| `MARGIN_BOTTOM` | `0` | Bottom TV overscan compensation in pixels |
| `WAITING_TITLE` | `Connecting to SCADA` | Waiting-screen heading and window title |
| `BRANDING_ALT` | `Thermite Pi Dashboard` | Waiting-screen logo alternative text |
| `WAITING_LOGO` | Thermite artwork | Waiting-screen logo filename in `branding/` |
| `FLYBY_LOGO_DARK` | Thermite artwork | Logo filename in `branding/` for fly-bys over dark pages |
| `FLYBY_LOGO_LIGHT` | Thermite artwork | Logo filename in `branding/` for fly-bys over light pages |
| `OVERLAY_ENABLED` | `true` | Master switch for the pixel shift, holiday décor and fly-bys on both pages |
| `HOLIDAYS_ENABLED` | `true` | Holiday décor and greeting, and seasonal fly-by selection |
| `FLYBY_ENABLED` | `true` | Logo and seasonal fly-bys |

Use literal `true` or `false` for the overlay switches. The waiting screen's
own moving card and connection indicator continue with the overlay switched
off. Logo filenames use SVG, PNG, JPEG or WebP. The default mark is adapted from
the ThermiteScada logo.

## Provision a Pi

Run the Mac commands from the base repository. In these examples, set
`SITE_DIR` to the path of your site directory, `PI_BENCH` to the Pi's DHCP
address, and `ADMIN` to the configured admin username. Configure SSH to use the
private key corresponding to the site's public key.

1. In Terminal.app run
   `sudo ./flash.sh <raspios-trixie-arm64-lite.img.xz>`. The script writes to the
   single external physical disk between 30 and 33 GB. Verify that the SD card
   is the only matching device before running it. The Mac script uses Homebrew's
   `xz` at `/opt/homebrew/bin/xz`.
2. Remount the card and run `./stage-bootfs.sh "$SITE_DIR"`. It generates
   cloud-init `user-data` and DHCP `network-config`, creates the `ssh` marker
   and ejects the card. The image's existing `meta-data` stays in place.
3. Boot on DHCP with internet (Mac Internet Sharing works). Copy all three
   directories as siblings under the admin's home directory, where they survive
   the hardening reboot. These commands assume the local site directory is
   named `site`; otherwise use its name in the Pi paths.

   ```sh
   ssh "$ADMIN@$PI_BENCH" 'mkdir -p "$HOME/thermite-provision"'
   scp -r kiosk harden "$SITE_DIR" "$ADMIN@$PI_BENCH:thermite-provision/"
   ssh -t "$ADMIN@$PI_BENCH" 'sudo bash "$HOME/thermite-provision/kiosk/setup-kiosk.sh" "$HOME/thermite-provision/site"'
   ssh -t "$ADMIN@$PI_BENCH" 'sudo bash "$HOME/thermite-provision/harden/harden.sh" "$HOME/thermite-provision/site"'
   ssh -t "$ADMIN@$PI_BENCH" 'sudo reboot'
   ```

   Setup installs the packages and starts the kiosk. Hardening configures
   SSH, the firewall, low-wear settings and boot options. It installs the
   site's CAs for the next kiosk start. The Pi keeps the bench time source
   through the hardening reboot.
4. After reconnecting, set the admin password and cut over.

   ```sh
   ssh -t "$ADMIN@$PI_BENCH" "sudo passwd $ADMIN"
   ssh -t "$ADMIN@$PI_BENCH" 'sudo bash "$HOME/thermite-provision/harden/cutover.sh" "$HOME/thermite-provision/site"'
   ssh -t "$ADMIN@$PI_BENCH" 'sudo reboot'
   ```

   At cutover, sudo begins requiring the admin password. Once the reboot command
   disconnects SSH, move the Pi's Ethernet cable to the site access port and
   reconnect at the configured static address. If you set `NTP_SERVER`,
   timesyncd loads it when it starts at boot.

## Kiosk operation and updates

On boot the kiosk shows a local waiting screen with the server name and when
the wait began. Every 5 seconds the launcher tries the dashboard over verified
HTTPS. A 2xx or 3xx response triggers the handoff to the dashboard browser in
the same cage session, keeping HDMI active. A waiting browser that exits early
is restarted on the next retry. Systemd restarts cage after 5 seconds if the
kiosk exits. A hardware watchdog reboots a hung Pi.

For URL, branding or overlay updates, edit `site.conf` or `branding/`, copy
`kiosk/` and `site/` to the Pi and rerun
`sudo bash /tmp/kiosk/setup-kiosk.sh /tmp/site`. It generates
`/etc/thermite-kiosk/kiosk.conf` and the UI's `config.js`, then restarts
`thermite-kiosk.service`. The manifest and local waiting page load the same
configuration. The kiosk launcher remains at `/usr/local/bin/thermite-kiosk`
and the UI at `/usr/share/thermite-kiosk/ui`.

- **CA trust.** Add a CA to `site/certs/`, rerun hardening and reboot, or copy
  it to the Pi and run `sudo thermite-install-ca /tmp/site-ca.crt`. When run
  directly, the helper updates system trust and Chromium's NSS store, then
  restarts the kiosk.
- **Time.** For a deployed unit, update `NTP_SERVER` in `site.conf` and apply
  the same value on the Pi with `sudo thermite-set-ntp <server>`. This restarts
  timesyncd immediately and the clock can jump. Run each remote sudo command
  with `ssh -t` so you can answer any password prompt. The Pi has no
  battery-backed clock. Timesyncd saves the time hourly so the next boot can
  start from the last saved time if NTP is unreachable.
- **Display.** Change the mode or margins, rerun hardening and reboot. The
  `D` suffix forces HDMI on at boot even when the display fails to assert
  hotplug. On the Pi 4B, `HDMI-A-1` is the port next to USB-C power. Prefer the
  TV's “Fit to Screen” or “Just Scan” setting with zero margins when available.
  Otherwise increase the margins to compensate for overscan.
- **SCADA address.** Change `SCADA_IP` in `site.conf` and rerun kiosk setup to
  update the `SCADA_HOST` mapping in `/etc/hosts`. For DNS sites, leave both
  settings empty to skip the hosts file update.
- **Logs.** Use `journalctl -u thermite-kiosk -b`. The journal lives in RAM.

For development, open `kiosk/ui/preview.html` and use its controls, or open
`kiosk/ui/waiting.html`. Both use the checked-in generic `config.js`.
Append `?thermiteDemo=1` for a faster cycle. The shared holiday themes and
production timing are in `kiosk/ui/overlay.js`. Preview tooling stays on the
development computer.

## VLAN trial and switch ports

An access port on the deployment VLAN uses untagged Ethernet. Provisioning
always cuts over to untagged `eth0`. On a trunk, explicitly run
`sudo thermite-set-vlan tagged` to use `VLAN_ID` and `VLAN_MTU`, or run
`sudo thermite-set-vlan <vlan-id> [mtu]`. To go back to untagged Ethernet,
run `sudo thermite-set-vlan none` and confirm before cutover or moving to an
access port. The tagged-interface default is 1496, which
accommodates trunks that drop full 1500-byte frames with the additional
802.1Q tag. Confirm the trial as the admin over the new path by running
`touch /run/thermite-net/ok` once `/run/thermite-net/applied` exists.

The five-minute reboot deadline is **not a reliable rollback**. Pi OS Trixie
with NetworkManager `+rpt4` and netplan has persisted the “in-memory” trial
immediately. The Pi can return on the new configuration after reboot. Perform
a trial from a bench where the admin computer can reach both Ethernet paths.

## Lockdown, SD wear and recovery

- SSH accepts the configured admin's key only. Root login and forwarding are
  disabled. nftables allows inbound SSH and the existing control traffic needed
  for networking, with outbound traffic unrestricted.
- Wi-Fi, Bluetooth, serial console, extra VTs and VT switching are disabled.
  USB devices are refused by `usbcore.authorized_default=0`, and USB storage
  drivers are blocked.
- Cage 0.3.1 loads the cursor theme named `default`. The service uses a private
  cursor search path with a transparent cursor installed under that name.
- Cloud-init stops after first boot. Avahi, Bluetooth, WPA supplicant,
  udisks2, cron, package maintenance and other housekeeping timers are disabled
  or masked. Journald is volatile and capped at 32 MB. Chromium, cage and Mesa
  caches live in the kiosk session's tmpfs, and swap uses zram. Timesyncd
  saves the current time to disk hourly.

The filesystem stays writable. Optional read-only mode uses
`sudo raspi-config nonint enable_overlayfs` followed by a reboot. To edit a
read-only system, disable overlayfs, reboot, make the change, then enable it
and reboot again.

If SSH becomes unreachable, recover from the card:

1. Put the SD card into another computer. On `bootfs` edit the single line of
   `cmdline.txt`, remove `usbcore.authorized_default=0` and append
   `init=/bin/bash`.
2. Boot the Pi with a USB keyboard attached. From the root shell run
   `mount -o remount,rw /`, repair the network or reset the admin password,
   then run `sync`. Check profiles under
   `/etc/NetworkManager/system-connections/` and `/etc/netplan/`.
3. Put the card back in the other computer, undo the `cmdline.txt` edit, and
   reboot normally. The `cmdline.txt.pre-thermite` and
   `config.txt.pre-thermite` backups contain the original boot settings.
