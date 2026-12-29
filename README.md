# UniXNU-aston — OnePlus Ace 3 (PJE110) / OnePlus 12R

Port of [UniXNU](https://unixnu.com/porting/) (iPadOS 27.0.1 on SM8550 through UEFI) to the OnePlus Ace 3.

- **Device**: OnePlus Ace 3 (PJE110, CN) / OnePlus 12R (CPH2585, global) — codename `aston`
- **SoC**: Qualcomm SM8550 (Snapdragon 8 Gen 2), Adreno 740, 12 GiB SKU (this unit)
- **OS profile**: `ipados-27.0.1-24A446`, 16 KiB CPU + 4 KiB GPU SMMU hybrid pages
- **Status**: skeleton from the live device tree (2026-12-29). Nothing has been built or booted yet.

## Where the values came from

| Value | Source |
| --- | --- |
| model `Kalama MTP,aston`, board-id `0x10008`, msm-id `0x207`/`0x218` | live `/sys/firmware/fdt` of a rooted PJE110 on ColorOS 17.0.1.200 |
| memory ranges (12 GiB) | live DT `memory` node (bootloader holes removed) |
| splash region `0xb8000000 + 0x2b00000` | live DT `/reserved-memory/splash_region` |
| panel `qcom,mdss_dsi_panel_AA551_P_3_A0004_dsc_cmd` | `/proc/cmdline` `msm_drm.dsi_display0=` |
| touch Synaptics S3910 on SPI `0xa90000`, irq GPIO 25, reset GPIO 10 | live DT `synaptics_tcm@0` |
| Wi-Fi/BT WCN6855/QCA6490 (`cnss-qca-converged`, `qca6490`, "kiwi") | live DT + `/vendor/firmware/wlan/qca_cld/qca6490` |
| userdata `/dev/block/sda14`, 4096-B LBAs `4162284..61332474` | `/sys/block/sda/sda14/{start,size}` |
| UEFI `astonPkg` (FD base `0xA7100000`, size `0x300000`, header v4, SMBIOS "Ace 3" `PJE110` / board `23801`) | `uefi-sheng` `Resources/Configs/aston.toml` + `Platforms/OnePlus/astonPkg` |

Full inventory: `../device-inputs/HARDWARE-INVENTORY.md`.

## Current gaps (read before building)

1. **UEFI integration** — upstream `astonPkg` is the stock Mu-Silicium port and does **not** include the UniXNU modules. Fork `uefi-sheng` to `uefi-aston` and add to `aston.dsc` / `aston.fdf`:
   `UniXNUPkg/Application/UniXNU/UniXNU.inf`, `UniXNUPkg/Driver/UniXNUDxe/UniXNUDxe.inf`, `UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.inf`, `DarwinBootPkg/Driver/DarwinBoot.inf`, `DiskIoDxe`, `Fat`, plus `HobLib`/`FdtLib` library mappings (see sheng.dsc for the pattern).
2. **Touch** — no Synaptics TCM component exists in UniXNU (only `ShengNovatekTouch`). A Synaptics S3910 SPI driver has to be written/ported.
3. **Wi-Fi/BT** — Ace 3 uses WCN6855/QCA6490, not WCN7850; `Ath12kWifi` / `QcaBluetooth` cannot be reused.
4. **Firmware preflight** — `scripts/check-aston.py` and the firmware extract scripts are not written; `[firmware.image]` is intentionally absent. Use `G:/1shuaji/ace3 17/images` as the vendor source.
5. **Panel init sequence** — must be extracted from the vendor `dtbo.img` before DPU 9.0 scanout can work.

## Quick start (Linux or macOS host)

```sh
# from a UniXNU checkout with this repo beside it
./unixnu defconfig aston_ipados27_defconfig -D ../UniXNU-aston
./unixnu fetch
./unixnu status --json
./unixnu tree

# after the UEFI fork is ready
./unixnu build firmware --uefi ../uefi-aston
./unixnu build payload --unique-chip-id 00000001 --trust-cache <file> --data-ramdisk <seed>
./unixnu bootimg --uefi ../uefi-aston --dtb ../uefi-aston/Resources/DTBs/aston.dtb
```

`[package] unixnu` points at `../repos/UniXNU` in the working copy; adjust it to your checkout path.

## Testing on the device

Bootloader is unlocked (`/proc/cmdline` shows `oplusboot.verifiedbootstate=orange`). Test boot without writing anything:

```sh
adb reboot bootloader
fastboot boot boot.img
```

## Record

`porting.toml` follows the UniXNU porting-record schema. Validate with:

```sh
python3 scripts/porting-record.py check --device ../UniXNU-aston
```
