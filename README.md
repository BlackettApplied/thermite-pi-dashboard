# Thermite Pi Dashboard

Provisioning scripts that turn a Raspberry Pi 4B running Raspberry Pi OS Lite 64-bit (Trixie) into a locked-down, wired, full-screen wall display (Chromium in `cage`) for a [ThermiteScada](https://thermitescada.com) HMI or another HTTPS dashboard that passes the readiness check below. Network settings, CA certificates, and branding live in a separate directory for each site, so one checkout serves many installations. Built by [Blackett Applied](https://blackettapplied.com) and in daily use on a factory-floor display.

![Waiting screen showing "Connecting to SCADA" with the winter edge theme](docs/waiting-screen.png)

*Local waiting screen (`waiting.html`) with the winter holiday theme, shown until the HTTPS readiness check passes.*

![Demo dashboard with winter decorations and a Santa sleigh fly-by](docs/dashboard-overlay.png)

*Winter decorations and a Santa fly-by on the `preview.html` demo page, which uses sample data.*

## What you get

- **Full-screen Wayland kiosk.** Runs Chromium inside `cage` on `tty1` with an invisible cursor, automatic systemd restart on exit, and a hardware watchdog to reboot a hung Pi.
- **HTTPS readiness check.** Shows a local "Connecting to SCADA" page while it checks the dashboard over verified HTTPS. The browser handoff keeps the same `cage` session and HDMI output active.
- **Optional overlay.** A Manifest V3 extension adds a small periodic pixel shift on eligible pages, date-based edge decorations, and occasional logo or holiday fly-bys. Site settings can disable the whole overlay, the holiday features, or the fly-bys.
- **Access controls.** Key-only SSH for a single admin account, password-required `sudo` after cutover, and an `nftables` firewall that allows SSH and network control traffic. The scripts disable Wi-Fi, Bluetooth, the serial console, and extra virtual terminals, and refuse USB devices by default.
- **Reduced SD-card writes.** Volatile journal with a 32 MiB size limit, Chromium profiles and Chromium, `cage`, and Mesa caches in tmpfs, `zram` swap, fewer housekeeping timers, hourly clock saves, and optional read-only root with `overlayfs`.

## What you need

- A Raspberry Pi 4B connected over wired Ethernet (`eth0` remains active when USB is disabled).
- A microSD card. `flash.sh` requires exactly one external physical disk larger than 30 GB and smaller than 33 GB, typically a 32 GB card. Flash other card sizes manually.
- An HDMI display (connected to `HDMI-A-1` by default, the micro-HDMI port next to USB-C power).
- A Raspberry Pi OS Lite 64-bit (Trixie) `.img.xz` image.
- A macOS or Linux workstation to flash and stage the card. On macOS, `flash.sh` uses `diskutil` and Homebrew's `xz` at `/opt/homebrew/bin/xz`. If the card size or `xz` path differs, flash with Raspberry Pi Imager or `xz` and `dd`, then use `stage-bootfs.sh` once the card is mounted at `/Volumes/bootfs`. On Linux, flash manually and use the templates in `stage-bootfs.sh` to write `user-data`, `network-config`, and an empty `ssh` marker to `bootfs`. Leave the image's `meta-data` in place.
- A bench network with DHCP and internet access for initial package installation.
- An HTTPS dashboard URL, plus any internal CA certificates (PEM or DER `.crt` files) needed to verify it.
- The deployment network's static IPv4 address/prefix, along with any gateway, DNS servers, NTP server, or VLAN ID required on site.

## Quick start

1. Copy `site.example/` to a directory named `site` outside this checkout, rename `site.conf.example` to `site.conf`, and fill in your site's values and SSH public key. Add `certs/*.crt` and `branding/` logos as needed. See [Setting up a new site](#setting-up-a-new-site).
2. On macOS, set `IMAGE` to the path of the downloaded `.img.xz` file and `SITE_DIR` to the path of your site directory. Check that the SD card is the only external physical disk in the supported size range before flashing.

   ```sh
   sudo ./flash.sh "$IMAGE"
   # Remount the card so /Volumes/bootfs is present.
   ./stage-bootfs.sh "$SITE_DIR"
   ```

3. Boot the Pi on a bench network with DHCP and internet, copy `kiosk/`, `harden/`, and your site directory to the Pi, run `kiosk/setup-kiosk.sh` and `harden/harden.sh`, and reboot.
4. Reconnect over SSH as the admin, set the admin password with `sudo passwd "$USER"`, run `harden/cutover.sh`, and reboot. Move the Ethernet cable to the site port and reconnect at the static IPv4 address.

Full commands and caveats are in [Provision a Pi](#provision-a-pi).

## Setting up a new site

- Copy `site.example/` into your site repo as `site/` and rename `site.conf.example` to `site.conf`. Keep that directory outside this public checkout.
- Set the hostname, timezone, keyboard, admin username, and public key. If using `SSH_PUBLIC_KEY_FILE`, remove or comment out the inline `SSH_PUBLIC_KEY` placeholder. Keep the private key on the admin's computer.
- Confirm the static address/prefix, gateway, and DNS with the site. For a network without DNS, supply the SCADA hostname and address for `/etc/hosts` and use the server's certificate hostname in the HTTPS URL. Set the NTP source if needed.
- Put any CA certificates to trust directly in `site/certs/` as `.crt` files (PEM or DER). Keep reference chains and leaf certificates in a subdirectory.
- Select the HDMI connector, mode, and any TV overscan margins. Set the overlay flags and optionally add logo artwork in `site/branding/`.
- Identify the deployment port and a bench network with DHCP and internet. If you need a tagged VLAN trial, arrange access from both paths before trying it.

The provisioning scripts source trusted Bash assignments from `site.conf`. Pass the site directory as the first argument to `stage-bootfs.sh`, `kiosk/setup-kiosk.sh`, `harden/harden.sh`, and `harden/cutover.sh`, or set `SITE_DIR` in the script's environment. With neither, they look for a `site/` directory alongside `kiosk/` and `harden/`. Relative arguments are resolved from the caller's working directory. `flash.sh` takes only the OS image. Quote values with spaces or shell characters, including keys and dashboard URLs.

### `site.conf` reference

| Key | Required or default | Used by |
|---|---|---|
| `HOSTNAME` | Required, single hostname label | Cloud-init device hostname |
| `TIMEZONE` | Required, IANA name | Cloud-init system time zone, waiting-screen clock, and overlay holiday dates |
| `LOCALE` | `en_US.UTF-8` | Cloud-init system locale and waiting-screen date/time format |
| `KEYBOARD_MODEL` | `pc105` | Cloud-init keyboard model |
| `KEYBOARD_LAYOUT` | `us` | Cloud-init keyboard layout |
| `ADMIN_USER` | Required | Cloud-init admin, sshd `AllowUsers`, password, and sudo checks at cutover |
| `ADMIN_GROUP` | `ADMIN_USER` (the admin's private group) | Cloud-init group membership and permission to confirm a VLAN trial |
| `SSH_PUBLIC_KEY` | Exactly one key source | Inline OpenSSH public key for cloud-init |
| `SSH_PUBLIC_KEY_FILE` | Exactly one key source | Site-relative `.pub` file for cloud-init |
| `STATIC_ADDRESS` | Required, IPv4/CIDR | NetworkManager at untagged cutover. VLAN trials carry over the active static address. |
| `GATEWAY` | Empty | Static IPv4 gateway at cutover and during VLAN moves |
| `DNS_SERVERS` | Empty, or space-separated IPv4 addresses | Static resolvers at cutover and during VLAN moves. With an empty value, cutover clears the system resolver settings in `/etc/resolv.conf`. |
| `SCADA_HOST` | Empty, or set with `SCADA_IP` | SCADA name in `/etc/hosts` |
| `SCADA_IP` | Empty, or set with `SCADA_HOST` | SCADA IPv4 address in `/etc/hosts` |
| `KIOSK_URL` | Required, HTTPS | Chromium target, verified readiness probe, and waiting-screen server label |
| `NTP_SERVER` | Empty | Hostname or IP saved at cutover for the next boot. Empty skips the site override. |
| `VLAN_ID` | Empty, or 1-4094 | VLAN selected by the explicit `thermite-set-vlan tagged` command |
| `VLAN_MTU` | `1496`, allowed range 1280–1500 | Default tagged-interface MTU for `thermite-set-vlan` |
| `DISPLAY_CONNECTOR` | `HDMI-A-1` | Connector in the kernel `video=` option |
| `DISPLAY_MODE` | `1920x1080@60D` | Resolution, refresh rate, and force-on flag in the kernel `video=` option |
| `MARGIN_LEFT` | `0` | Left TV overscan compensation in pixels |
| `MARGIN_RIGHT` | `0` | Right TV overscan compensation in pixels |
| `MARGIN_TOP` | `0` | Top TV overscan compensation in pixels |
| `MARGIN_BOTTOM` | `0` | Bottom TV overscan compensation in pixels |
| `WAITING_TITLE` | `Connecting to SCADA` | Waiting-screen heading and window title |
| `BRANDING_ALT` | `Thermite Pi Dashboard` | Waiting-screen logo alternative text |
| `WAITING_LOGO` | Empty (use `thermite.svg`) | Waiting-screen logo filename in `branding/` |
| `FLYBY_LOGO_DARK` | Empty (use `thermite.svg`) | Logo filename in `branding/` for fly-bys over dark pages |
| `FLYBY_LOGO_LIGHT` | Empty (use `thermite.svg`) | Logo filename in `branding/` for fly-bys over light pages |
| `OVERLAY_ENABLED` | `true` | Master switch for the pixel shift, holiday decor, and fly-bys on both pages |
| `HOLIDAYS_ENABLED` | `true` | Holiday decor and greeting, and seasonal fly-by selection |
| `FLYBY_ENABLED` | `true` | Logo and seasonal fly-bys |

Use literal `true` or `false` for the overlay switches. The waiting screen's own moving card and connection indicator continue with the overlay switched off. Logo files use lowercase `.svg`, `.png`, `.jpg`, `.jpeg`, or `.webp` extensions. The default artwork in `kiosk/ui/assets/thermite.svg` is adapted from the ThermiteScada website's Thermite mark.

## Provision a Pi

Provisioning starts with DHCP and internet on a bench, then cuts over to the site's static IPv4 address. Run the macOS commands below from the base repository. Set `IMAGE` to the path of the downloaded `.img.xz` file, `SITE_DIR` to the path of your site directory, `PI_BENCH` to the Pi's DHCP address once it boots, and `ADMIN` to the configured admin username. Configure SSH to use the private key corresponding to the site's public key.

1. Use `diskutil list external physical` to verify the SD card is the only matching disk, then run `sudo ./flash.sh "$IMAGE"` in Terminal.app. The script overwrites the single external physical disk larger than 30 GB and smaller than 33 GB. It uses Homebrew's `xz` at `/opt/homebrew/bin/xz`.
2. Remount the card and run `./stage-bootfs.sh "$SITE_DIR"`. It generates cloud-init `user-data` and DHCP `network-config`, creates the `ssh` marker, and ejects the card. The image's existing `meta-data` stays in place.
3. Boot on DHCP with internet (macOS Internet Sharing works). Copy all three directories as siblings under the admin's home directory, where they survive the hardening reboot. These commands assume the local site directory is named `site`; otherwise use its name in the Pi paths.

   ```sh
   ssh "$ADMIN@$PI_BENCH" 'mkdir -p "$HOME/thermite-provision"'
   scp -r kiosk harden "$SITE_DIR" "$ADMIN@$PI_BENCH:thermite-provision/"
   ssh -t "$ADMIN@$PI_BENCH" 'sudo bash "$HOME/thermite-provision/kiosk/setup-kiosk.sh" "$HOME/thermite-provision/site"'
   ssh -t "$ADMIN@$PI_BENCH" 'sudo bash "$HOME/thermite-provision/harden/harden.sh" "$HOME/thermite-provision/site"'
   ssh -t "$ADMIN@$PI_BENCH" 'sudo reboot'
   ```

   Setup installs the packages and starts the kiosk. Hardening configures SSH, the firewall, low-wear settings, and boot options. It installs the site's CAs for the next kiosk start. The Pi keeps the bench time source through the hardening reboot.

4. After reconnecting, set the admin password and cut over.

   ```sh
   ssh -t "$ADMIN@$PI_BENCH" "sudo passwd $ADMIN"
   ssh -t "$ADMIN@$PI_BENCH" 'sudo bash "$HOME/thermite-provision/harden/cutover.sh" "$HOME/thermite-provision/site"'
   ssh -t "$ADMIN@$PI_BENCH" 'sudo reboot'
   ```

   At cutover, `sudo` begins requiring the admin password. Once the reboot command disconnects SSH, move the Pi's Ethernet cable to the site access port and reconnect at the configured static IPv4 address. Cutover disables IPv6 on the wired profile. If you set `NTP_SERVER`, `timesyncd` loads it when it starts at boot.

## Kiosk operation and updates

On boot the kiosk shows a local waiting screen with the server name and when the wait began. The launcher checks the dashboard with `curl` over verified HTTPS, follows HTTPS redirects, and waits 5 seconds after a failed check before retrying. Each check has a 5-second timeout. A successful probe with a final 2xx or 3xx status triggers the handoff to the dashboard browser in the same `cage` session, keeping HDMI active. If the waiting browser exits early, the launcher starts it again on the next retry. Systemd restarts `cage` after 5 seconds if the kiosk exits. Hardening configures the hardware watchdog to reboot a hung Pi.

For URL, branding, or overlay updates, edit `site.conf`, the `branding/` files, or the overlay source as needed. Copy the updated `kiosk/` and site directories to the same `$HOME/thermite-provision` directory used for provisioning. The example assumes your site directory is named `site`. Set `PI_SITE` to the Pi's static IPv4 address and use the same `ADMIN` and `SITE_DIR` as during provisioning. If read-only overlayfs is active, [disable it and reboot](#lockdown-sd-wear-and-recovery) before copying the files.

```sh
ssh "$ADMIN@$PI_SITE" 'mkdir -p "$HOME/thermite-provision"'
scp -r kiosk "$SITE_DIR" "$ADMIN@$PI_SITE:thermite-provision/"
ssh -t "$ADMIN@$PI_SITE" 'sudo bash "$HOME/thermite-provision/kiosk/setup-kiosk.sh" "$HOME/thermite-provision/site"'
```

Setup only contacts the package repositories if a required package is missing. It writes `/etc/thermite-kiosk/kiosk.conf` and `/usr/share/thermite-kiosk/ui/config.js` and restarts `thermite-kiosk.service` without rebooting the Pi. The extension and the local waiting page both load that `config.js`. The launcher is installed at `/usr/local/bin/thermite-kiosk` and the UI at `/usr/share/thermite-kiosk/ui`.

- **CA trust.** Add a CA to `site/certs/`, copy the updated site directory to the Pi, rerun hardening, and reboot. To apply it without a reboot, copy it to the Pi as `$HOME/thermite-provision/site-ca.crt` and run `sudo thermite-install-ca "$HOME/thermite-provision/site-ca.crt"`. The helper updates system trust and Chromium's NSS store, then restarts the kiosk.
- **Time.** For a deployed unit, update `NTP_SERVER` in `site.conf`. On the Pi, set the shell variable `NTP_SERVER` to the same hostname or IP address and run `sudo thermite-set-ntp "$NTP_SERVER"`. This restarts `timesyncd` immediately and the clock can jump. Run each remote `sudo` command with `ssh -t` so you can answer any password prompt. The Pi 4B has no built-in battery-backed clock. With a writable root, the last hourly save can advance the clock at the next boot if NTP is unreachable. With read-only overlayfs, clock saves made while the overlay is active are lost at reboot.
- **Display.** Change the mode or margins, rerun hardening, and reboot. The `D` suffix forces HDMI on at boot even when the display fails to assert hotplug. On the Pi 4B, `HDMI-A-1` is the port next to USB-C power. Prefer the TV's "Fit to Screen" or "Just Scan" setting with zero margins when available. Otherwise increase the margins to compensate for overscan.
- **SCADA address.** Change `SCADA_IP` in `site.conf` and rerun kiosk setup to update the `SCADA_HOST` mapping in `/etc/hosts`. Renaming `SCADA_HOST` leaves the old hostname entry in place. Remove the old hostname manually from `/etc/hosts` and update `KIOSK_URL` if the dashboard URL changed. Leaving both fields empty skips the file update. When switching to DNS, remove any obsolete mapping manually.
- **Logs.** Use `journalctl -u thermite-kiosk -b`. The journal lives in RAM.

## Customising the overlay

The overlay runs as a Chromium content script (`kiosk/ui/overlay.js` and `kiosk/ui/overlay.css`) driven by a single self-rescheduling timer, with no background animation loop when nothing is moving.

- **Holiday schedule and timing.** Edit `THEMES`, `FLYBYS`, and `TIMING` at the top of `kiosk/ui/overlay.js`. The default table has eight themes (New Year, Valentine's Day, St. Patrick's Day, Easter, Independence Day, Halloween, Thanksgiving, and Christmas/Winter) and supports fixed date ranges, Easter offsets, and nth-weekday rules. The production timer checks every 15 seconds. It schedules 1 px shifts at 4–6 minute intervals on eligible non-scrolling pages, with offsets of up to 4 px left and up. When a holiday theme is active, it shows edge decorations for about 10 minutes with a 2-minute rest. It normally schedules fly-bys at 20–40 minute intervals.
- **Turning features off.** In `site.conf`, set `OVERLAY_ENABLED=false` to turn off the entire overlay (pixel shift, holiday decor, and fly-bys) on both pages, `HOLIDAYS_ENABLED=false` to disable holiday decor, waiting-screen greetings, and seasonal fly-bys while keeping pixel shift and logo fly-bys, or `FLYBY_ENABLED=false` to disable all fly-bys while keeping pixel shift and holiday decor.
- **Local preview.** Open `kiosk/ui/preview.html` in a desktop browser and use its controls, or open `kiosk/ui/waiting.html`. Both load the checked-in example `kiosk/ui/config.js`. Kiosk setup installs the waiting page and leaves the preview tooling on the development computer.
- **URL query parameters.** The overlay reads these on both `preview.html` and `waiting.html`.
  - `thermiteTheme=<name|none>` forces a theme from `THEMES` (or `none`/`off`).
  - `thermiteDate=YYYY-MM-DD` supplies the calendar date for automatic theme selection. By default the overlay uses the current date in the configured timezone.
  - `thermiteFlyby=now` queues a fly-by for the first timer check at least 2.5 seconds after startup, if fly-bys are enabled. It selects from the active theme or uses the logo if no theme is active. Use a key from `FLYBYS` in place of `now` to choose a fly-by directly.
  - `thermiteDemo=1` switches to `DEMO_TIMING` to speed up decorations, pixel shifts, and fly-bys. It also cycles through themes when holidays are enabled and no theme is forced.
  - `preview.html` also accepts `controls=0` (hide the control bar), `light=1` (switch to a light dashboard background), and `static=1` (freeze the 2-second fake-data updates).

## VLAN trial and switch ports

An access port on the deployment VLAN uses untagged Ethernet. Provisioning always cuts over to untagged `eth0`. With the static address active on a trunk, run `sudo thermite-set-vlan tagged` if you configured `VLAN_ID`. This uses the configured `VLAN_MTU`. To specify a VLAN directly, set `VID` to its numeric ID and run `sudo thermite-set-vlan "$VID"`. To override the MTU as well, set `MTU` and run `sudo thermite-set-vlan "$VID" "$MTU"`. The default MTU of 1496 leaves four bytes for the 802.1Q tag on trunks with a tight frame-size limit. To go back to untagged Ethernet, run `sudo thermite-set-vlan none` and confirm before moving to an access port. Cutover requires the same step if the `thermite-vlan` profile exists. To confirm a trial, reconnect as the admin over the new path, wait for `/run/thermite-net/applied`, and run `touch /run/thermite-net/ok`. The helper creates `/run/thermite-net/saved` once the change is saved and the reboot timer is canceled.

The helper arms a five-minute reboot timer before applying the trial. **The reboot can bring the Pi back on the new settings.** Pi OS Trixie with NetworkManager `+rpt4` and netplan has been observed saving trial changes immediately. Perform a trial from a bench where the admin computer can reach both Ethernet paths.

## Lockdown, SD wear, and recovery

- SSH accepts only public-key authentication for the configured admin. Root login, TCP forwarding, agent forwarding, X11 forwarding, and tunneling are disabled. `nftables` allows inbound SSH and the control traffic needed for networking, with outbound traffic unrestricted.
- Wi-Fi, Bluetooth, serial console, extra VTs, and VT switching are disabled. USB devices are refused by `usbcore.authorized_default=0`, and USB storage drivers are blocked.
- Kiosk setup installs a transparent cursor theme named `default` in the service's private cursor search path.
- Kiosk setup disables cloud-init after first boot. Hardening disables or masks Avahi, Bluetooth, WPA supplicant, `udisks2`, `cron`, package maintenance, and other housekeeping timers. The journal uses RAM with a 32 MiB size limit. Chromium, `cage`, and Mesa caches live in the kiosk session's tmpfs, and swap uses `zram`. Hardening configures `timesyncd` to save the clock hourly between NTP syncs.

The root filesystem stays writable by default. To enable read-only root, run `sudo raspi-config nonint enable_overlayfs` and reboot. Writes to the root overlay, including hourly clock saves, disappear at reboot. To make persistent changes, run `sudo raspi-config nonint disable_overlayfs`, reboot, make the changes, then enable overlayfs and reboot again.

If SSH becomes unreachable with a writable root, recover from the card. If overlayfs is still active, use a Linux computer to mount the card's root partition and make persistent repairs there.

1. Put the SD card into another computer. On `bootfs` edit the single line of `cmdline.txt`, remove `usbcore.authorized_default=0`, and append `init=/bin/bash`.
2. Boot the Pi with a USB keyboard attached. From the root shell run `mount -o remount,rw /`, repair the network or reset the admin password, then run `sync`. Check profiles under `/etc/NetworkManager/system-connections/` and `/etc/netplan/`. Shut down the Pi before removing the card.
3. Put the card back in the other computer, undo the `cmdline.txt` edit, and reboot normally. The `cmdline.txt.pre-thermite` and `config.txt.pre-thermite` backups contain the original boot settings.

## Contributing

Issues and pull requests are welcome.

## License

MIT License. Copyright (c) 2026 [Blackett Applied](https://blackettapplied.com). See [LICENSE](LICENSE).

This software is provided as-is, without warranty of any kind. Test on the bench before deploying to a production floor.
