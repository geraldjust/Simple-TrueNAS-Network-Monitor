#!/bin/sh
# Run as root on the host, or in a container with appropriate read access.
# No firmware writes, driver changes, or raw mailbox commands.
set -u
echo "=== PCIe temperature diagnostics ==="
for d in /sys/bus/pci/devices/*; do
  [ -r "$d/vendor" ] || continue
  vendor=$(cat "$d/vendor")
  case "$vendor" in 0x15b3|0x10df) ;; *) continue;; esac
  pci=$(basename "$d")
  echo "=== $pci vendor=$vendor device=$(cat "$d/device") ==="
  for f in "$d"/hwmon/hwmon*/temp*_input; do
    [ -r "$f" ] || continue
    echo "$f: $(cat "$f") millidegrees C"
  done
  if [ "$vendor" = 0x15b3 ]; then
    if command -v mget_temp >/dev/null 2>&1; then
      timeout 15 mget_temp -d "$pci" 2>&1 || echo "mget_temp unavailable for this device"
    else
      echo "mget_temp not installed"
    fi
    if command -v mlxreg >/dev/null 2>&1; then
      timeout 15 mlxreg -d "$pci" --reg_name MTMP --get --indexes sensor_index=0 2>&1 || echo "MTMP query unsupported"
    fi
    if command -v mstreg >/dev/null 2>&1; then
      timeout 15 mstreg -d "$pci" --reg_name MTMP --get --indexes sensor_index=0 2>&1 || echo "mstreg MTMP query unsupported"
    fi
  fi
done
echo "=== Emulex sensor capability (not Celsius) ==="
for f in /sys/class/scsi_host/host*/lpfc_temp_sensor; do
  [ -r "$f" ] && echo "$f: $(cat "$f")"
done
echo "=== Historical thermal events (not live readings) ==="
dmesg 2>/dev/null | grep -Ei 'lpfc.*(temperature|thermal|3190|3191)' | tail -30 || true
echo "=== Done ==="
