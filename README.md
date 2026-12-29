# UniXNU-aston —— 一加 Ace 3 / 一加 12R 的 UniXNU 移植

把 [UniXNU](https://unixnu.com/porting/)（在 SM8550 上通过 UEFI 引导 iPadOS）移植到一加 Ace 3（PJE110）的**设备仓库**。

- **设备**：一加 Ace 3（PJE110，国行）/ 一加 12R（CPH2585，海外），代号 `aston`
- **SoC**：高通 SM8550（骁龙 8 Gen 2），Adreno 740，本机 12 GiB
- **目标系统**：iPadOS 27.0.1（`24A446`，arm64e，xnu-12377.121.6）
- **页表**：16 KiB CPU + 4 KiB GPU SMMU 混合页表
- **Bootloader**：已解锁（`verifiedbootstate=orange`）

## 当前进度

| 项目 | 状态 |
| --- | --- |
| Android 双系统分区 | ✅ `userdata` 154.086 GiB（sda14）+ `unixnu` 64 GiB（sda15）；Skyward Recovery 切分，Android 17 正常启动，数据完整 |
| v1 内核 + payload + boot.img | ✅ WSL2 Linux 构建成功；内核 SHA-256 `2c95220b…f767a`，boot.img 31,293,440 字节 |
| 源存储运行时（ShengUfs） | ✅ GPT 根布局改为查找 `unixnu` 分区；`VirtioMmioBlock` / `VerifiedRoot` / `RamBlock` 已接入 |
| GitHub Actions macOS 构建 | ✅ `package` workflow 已注册，用 `macos-build` 分支生成 Data seed、trust cache、GPU addon 和 `userdata-root.img` |
| `unixnu` 分区写入根镜像 | ⏳ 等待 Actions 产出的 `userdata-root.img` |
| 真机启动 iOS / iPadOS | ⏳ 尚未验证；显示、GPU、触摸、Wi‑Fi 驱动还没启用 |
| 预链接回归门禁 | ⚠️ 临时关闭（479 missing / 2356 stubbed site，见 `porting.toml`） |

### 双系统分区布局

| 分区 | 块设备 | 起始 LBA（4096 B） | 结束 LBA | 大小 |
| --- | --- | --- | --- | --- |
| `userdata`（Android） | `/dev/block/sda14` | 4162284 | 44555007 | 154.086 GiB |
| `unixnu`（UniXNU） | `/dev/block/sda15` | 44555008 | 61332223 | 64 GiB |

> 不要格式化或覆盖 `userdata`（sda14），Android 数据在里面。UniXNU 的根镜像只写 `unixnu`（sda15）。

## GitHub Actions 构建（推荐，macOS runner）

1. 打开 [Actions](https://github.com/PAIC41/UniXNU-aston/actions) → 左侧 **`package`** → **Run workflow**
2. **Use workflow from** 选择 **`macos-build`**（必须；`master` 是 Linux 配置，Data mount/runtime 关闭）
3. 参数：

| 输入 | 值 | 说明 |
| --- | --- | --- |
| `os` | `27` | iPadOS 27.0.1 |
| `page_size` | `16k` | 16K CPU 页 |
| `gpu_backend` | `native` | NativeMetal 主线 |
| `unixnu_ref` | 默认 `8d507ac…` | 与已验证核心一致 |
| `init_data` | ✅ true | 首次安装生成 Data seed |
| `data_size_gib` | 留空 | 用 board 默认 64 |
| `unique_chip_id` | `00000001` 或自定 8 位十六进制 | 平台种子；记牢 |
| `data_seed_url` / `data_seed_sha256` | 留空 | 首次安装不需要 |

首次运行约 1–2 小时（job 上限 6 小时）。完成后下载三个 artifact（**都只保留 1 天**）：

- `images-27-16k` → `boot/boot.img`、`payload/payload.img`、`kernel/kernel.macho`、`package.manifest.json`
- `installation-seed-27-16k` → `runtime/data.dbr`、`runtime/inputs.json`（**安装身份，必须长期保存**）
- `userdata-27-16k` → `userdata/userdata-root.img`、`userdata/userdata-root.json`

工作流使用同 owner 的固件仓库 [PAIC41/uefi-aston](https://github.com/PAIC41/uefi-aston)（默认分支 `main`），它包含 `uefi-sheng f8cd578 + 5d5d257` 的 `astonPkg` UniXNU 集成。

## 后续真机安装（拿到 Actions 产物后）

1. 先把 `installation-seed-27-16k` 里的 `data.dbr` + `inputs.json` 复制到安全位置（另一块硬盘/网盘）。
2. 把 `userdata-root.img` 写入 `/dev/block/by-name/unixnu`（Android 内用 root `dd`，或在 Skyward Recovery 中写入）。**不要写 `userdata`。**
3. 用 Actions 产出的 `boot.img` 启动：

```sh
adb reboot bootloader
fastboot boot boot.img
```

Actions 产出的 `boot.img` / `payload.img` 已经带上 Data seed、owner trust cache 和 GPU addon；本仓库 `master` 上 WSL 构建的 v1 boot.img 不含 Data seed。

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| `board.toml` | 板级配置：组件、归档配方、双系统 `unixnu` 分区（LBA 44555008..61332223）、payload、firmware、runtime |
| `configs/aston_ipados27_defconfig` | 内核 defconfig（16K 页、source storage、owner root、Data mount；分支间开关不同） |
| `drivers/ShengUfs` | 本地 vendored ShengUfs 源存储驱动；`RootLayout.h` GPT 查找名为 `unixnu` |
| `package/` | source storage 运行时源文件（`SourceStorage.cpp`、`BootLog.c`、`BootReset.c`、`BootLatencyTrace.c` 等） |
| `patches/xnu-12377/` | 设备 XNU 补丁序列，含存储/源存储/诊断弱默认钩子 |
| `scripts/policies/ipados-27.0.1-24A446/` | 签名 root policy 头（OS、SystemOS） |
| `scripts/package.sh` | GitHub Actions / 本地打包入口 |
| `.github/workflows/package.yml` | macOS 构建工作流 |
| `porting.toml` | UniXNU 移植记录（13 个区域） |

## 分支说明

- **`master`**：Linux/WSL 构建配置（v1 存储栈，runtime 关闭、`CONFIG_XNU_OWNER_DATA_MOUNT=n`，用于无 macOS 时的内核迭代）。
- **`macos-build`**：GitHub Actions 用；打开 `[payload.runtime]`、`CONFIG_XNU_OWNER_DATA_MOUNT=y`，并额外构建上传 `userdata-root.img`。**运行 `package` workflow 必须选这个分支。**

## 本地 Linux / WSL2 构建

```sh
# 需要先准备好 UniXNU 核心 checkout 及 Linux 工具链
./unixnu defconfig aston_ipados27_defconfig -D ../UniXNU-aston
./unixnu build kernel -j 8
./unixnu build payload --unique-chip-id 00000001
./unixnu build firmware --uefi ../uefi-aston
./unixnu bootimg --uefi ../uefi-aston
```

Linux 主机还需要一些核心侧补丁（Mach-O objcopy 替代、source-storage 脚本调整等）；它们属于构建环境本地修改，不是本设备仓库的一部分。macOS / GitHub Actions 使用上游原始构建脚本，不需要这些补丁。

## 已知限制

- 显示/GPU 内核组件（`GopFramebuffer`、`Adreno740`、`NativeMetal`、`NativeIOA2Audio`）和触摸（Synaptics S3910）、Wi‑Fi/BT（WCN6855/QCA6490）尚未启用；即使根镜像和 Data seed 就绪，USB/显示/GPU 用户态仍可能停在半路。
- `drivers/ShengUfs` 的 `RootLayout.h` 已改为 `unixnu`；上游 sheng 的 `userdata` 名不再适用。
- `macos-build` 分支的 `package/BootDiagExport.c` 是空 stub（sheng 的诊断导出依赖本机未构建的显示/GPU/触摸全局符号）；`BootUiTraceProbe.c` 保留，相关弱默认在 `patches/xnu-12377/aston-*stubs.patch`。
- 预链接的 `regression_policy` 为空，`kernel.json` 中 479 个 missing site / 2356 个 stubbed site 需要在补齐驱动后恢复门禁。
- 真机测试前请保留 Android `userdata` 备份；双系统分区当前偏移只适用于本机这台 12 GiB PJE110。

## 参考

- [UniXNU 移植文档](https://unixnu.com/porting/)
- 固件仓库：[PAIC41/uefi-aston](https://github.com/PAIC41/uefi-aston)
- 移植记录：`porting.toml`（`python3 scripts/porting-record.py check --device .` 校验）
