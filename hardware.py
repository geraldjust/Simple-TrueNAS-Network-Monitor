import time, subprocess
from pathlib import Path
def read(p, default="N/A"):
    try: return p.read_text().strip()
    except OSError: return default
def collect():
    out={"timestamp":int(time.time()),"Hardware":[],"Power":[],"Storage":[],"PCIe Devices":[],"Diagnostics":[],"PSU":[],"PCIe All":[]}
    for d in Path("/sys/class/hwmon").glob("hwmon*"):
        name=read(d/"name")
        for p in sorted(d.glob("*_input")):
            stem=p.name[:-6]
            kind=stem.rstrip("0123456789")
            units={"temp":(1000,"°C"),"fan":(1,"RPM"),"in":(1000,"V"),"power":(1000000,"W"),"curr":(1000,"A")}
            if kind not in units: continue
            scale,unit=units[kind]
            try: value=float(read(p))/scale
            except ValueError: continue
            tab="Storage" if name in ("nvme","drivetemp") else "Power" if kind in ("in","power","curr") else "Hardware"
            if "pmbus" in (name+" "+str((d/"device"/"driver"/"module").resolve())).lower() or name.startswith(("dps","pws")): tab="PSU"
            out[tab].append([name+" · "+read(d/(stem+"_label"),stem),f"{value:.2f} {unit}",str(d.resolve())])
    for d in sorted(Path("/sys/bus/pci/devices").glob("*")):
        vendor=read(d/"vendor"); device=read(d/"device")
        name={"0x15b3":"Mellanox","0x10df":"Emulex","0x1000":"Broadcom / LSI"}.get(vendor,vendor)
        driver=(d/"driver").resolve().name if (d/"driver").exists() else "Unbound"
        temps=[]
        for p in d.glob("hwmon/hwmon*/temp*_input"):
            try: temps.append(f"{float(read(p))/1000:.1f} °C")
            except ValueError: pass
        out["PCIe All"].append([d.name+" · "+name+" "+device,", ".join(temps) or "N/A",driver+" · "+read(d/"current_link_speed")+" · x"+read(d/"current_link_width")])
    out["PCIe Devices"]=[r for r in out["PCIe All"] if any(x in r[2] for x in ("mlx5_core","lpfc","mpt3sas","nvme","igb","ixgbe","i40e","ice","bnxt","amdgpu","nvidia"))]
    for p in Path("/sys/class/block").glob("*"):
        if (p/"partition").exists() or p.name.startswith(("loop","ram","dm-")): continue
        if not (p/"device").exists(): continue
        try: size=f"{int(read(p/'size'))*512/1e9:.1f} GB"
        except ValueError: size="N/A"
        out["Storage"].append([p.name+" · "+read(p/"device/model"),size,"Block device"])
    try:
        result=subprocess.run(["ipmitool","sensor"],capture_output=True,text=True,timeout=12)
        if result.returncode: raise RuntimeError(result.stderr.strip() or "IPMI query failed")
        for line in result.stdout.splitlines():
            cols=[x.strip() for x in line.split("|")]
            if len(cols)<4: continue
            label,value,unit,status=cols[:4]
            tab="PSU" if label.lower().startswith(("ps1","ps2","ps3","psu")) else "Power" if unit.lower() in ("volts","watts","amps") or "psu" in label.lower() else "Hardware"
            out[tab].append([label,value+" "+unit if value not in ("na","N/A") else "N/A","IPMI · "+status])
        out["Diagnostics"].append(["IPMI","Available","Sensor readings"])
    except (OSError,RuntimeError,subprocess.TimeoutExpired) as e:
        out["Diagnostics"].append(["IPMI","Unavailable",str(e)])
    out["Diagnostics"] += [["Mellanox ASIC","Experimental","MST register access not yet working"],["Emulex ASIC","N/A","No verified live temperature query"],["PSU wattage / RPM","N/A unless exposed above","Requires supported PMBus or IPMI sensors"]]
    return out
