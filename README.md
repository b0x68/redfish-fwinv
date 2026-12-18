# Redfish Inventory Tool

A small Python tool that pulls the firmware inventory from server BMCs over the Redfish API and prints every component's version: BMC, UEFI/BIOS, drives, GPUs, PCIe devices, power supplies.

It is the first step toward fleet firmware tooling. Before you can roll out firmware safely, you need to know what every host is actually running.

## Requirements

- Python 3.9+
- `requests`
- Network access to the BMC management network (see notes below)

```
pip install requests
```

## Usage

```
python redfish-fwinv.py <bmc-host> [<bmc-host> ...]
```

The script prompts for the BMC username and password. The password is read with `getpass`, so it is not echoed and never lands in shell history or environment variables.

Example:

```
$ python redfish-fwinv.py bmc01.example.com
BMC user: admin
BMC password:
== bmc01.example.com
  ID                             NAME                                          VERSION
  ------------------------------ --------------------------------------------- -------
  BMC-Primary                    Firmware:BMC                                  1.20
  BMC-Primary-Pending            Firmware:BMC                                  None
  BMC-Backup                     Firmware:BMC                                  1.10
  UEFI                           Firmware:UEFI                                 2.40
  UEFI-Pending                   Firmware:UEFI                                 None
  Disk1                          Firmware:DISK-ExampleSSD                      A100
  GPU1                           GPU firmware                                  10.0.1
  GPU2                           GPU firmware                                  10.0.1
  PSU1                           POWER-PSU1                                    3.5
```

Unreachable hosts print a one-line error and the script moves on to the next host.

## How it works

1. `GET /redfish/v1/UpdateService/FirmwareInventory` returns a list of links, one per firmware component.
2. The script fetches each link and records the component's `Id`, `Name` and `Version`.

The certificate check is disabled because BMCs usually ship with self-signed certificates. Run it only on a trusted management network.

## Lessons from running it on real hardware

**Key on `Id`, not `Name`.** The first version stored results in a dictionary keyed by `Name`. Many components share a name: every GPU is "GPU firmware", and the active BMC image, the backup image and the empty pending slot are all "Firmware:BMC". Later entries silently overwrote earlier ones. The report showed one GPU instead of eight and showed the backup BMC version as if it were the running one. Each entry's `Id` is unique, so the fixed version keys on that.

**`*-Pending` entries are usually empty slots.** A pending entry with `Version: null` and `Status.State: Disabled` means nothing is staged. It does not mean an update is waiting for a reboot.

**Cross-check the BMC against the OS.** On one host, the BMC's per-GPU entries reported the same VBIOS version for all eight GPUs, but the slot-level entries showed one card on a different version. `nvidia-smi --query-gpu=index,pci.bus_id,vbios_version --format=csv` from the host OS confirmed the mismatch. The out-of-band view can be stale or wrong, so a drift check should compare both sources.

## Network notes

Redfish is served by the BMC, not the host OS. You reach it over the BMC's management network port. A server's OS cannot reach its own BMC over Redfish unless the vendor's host interface (often called "Ethernet over USB") is enabled. Keep that interface disabled on shared or multi-user hosts, since it gives every local user a network path to the BMC.

## Roadmap

- [ ] Skip entries where `Status.State` is `Disabled`
- [ ] Query hosts in parallel (one host takes about 20 seconds when run sequentially)
- [ ] Output JSON or CSV for use in other tools
- [ ] `--baseline` file of approved versions per hardware model, with a drift report
- [ ] Read credentials from a secrets file or vault instead of an interactive prompt
- [ ] Prometheus exporter for firmware versions

Tested against a single BMC vendor so far. Other vendors' Redfish implementations add their own extensions, so names and IDs will differ.
