#!/bin/bash
set -euo pipefail
IMG="$1"
CANDIDATES=()
for d in $(diskutil list external physical | awk '/^\/dev\/disk/ {print $1}'); do
  SIZE=$(diskutil info "$d" | awk -F'[()]' '/Disk Size/ {print $2}' | awk '{print $1}')
  if [ "$SIZE" -gt 30000000000 ] && [ "$SIZE" -lt 33000000000 ]; then CANDIDATES+=("$d"); fi
done
if [ "${#CANDIDATES[@]}" -ne 1 ]; then
  echo "Expected exactly one ~31GB external disk, found ${#CANDIDATES[@]}: ${CANDIDATES[*]:-none}"
  echo "Reseat the SD card reader and try again."; exit 1
fi
DISK="${CANDIDATES[0]}"
echo "Target: $DISK"; diskutil list "$DISK"
diskutil unmountDisk "$DISK"
/opt/homebrew/bin/xz -dc "$IMG" | /bin/dd of="${DISK/disk/rdisk}" bs=4m
sync
echo FLASH_DONE
