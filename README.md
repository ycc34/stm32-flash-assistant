# STM32 DAPLink 烧录助手

一个基于 Python、Tkinter 和 OpenOCD 的 Windows 图形化固件烧录工具。可选择 HEX 或 BIN 文件，自动探测 CMSIS-DAP、ST-Link、J-Link 探针，并读取目标芯片的 Device ID。

## 当前代码包含的目标配置

STM32C0、F0、F1、F2、F3、F4、F7、G0、G4、H7、L0、L1、L4、L5、U5、WB、WL，以及 GD32E23x。实际识别和烧录能力取决于芯片 ID 映射、OpenOCD 配置和具体硬件。并非每种探针与芯片组合都经过实物验证。

## 使用预编译版本

从 GitHub Releases 下载 Windows EXE。程序会将 OpenOCD 解压到临时目录运行，退出时清理其子进程。

## 从源码运行

- Windows 10 或更新版本
- Python 3，且安装包含 Tkinter
- OpenOCD 可从系统 `PATH` 中找到

```powershell
python .\src\stm32_flash_assistant.py
```

连接探针后点击“连接”，确认界面显示的探针和芯片，再选择 HEX 或 BIN 固件并点击“开始烧录”。BIN 默认地址为 `0x08000000`，HEX 使用文件中记录的地址。

## 构建 Windows EXE

安装 PyInstaller，然后设置 `OPENOCD_ROOT` 为 xPack OpenOCD 的解压目录。该目录需要包含 `bin\openocd.exe`、`openocd\scripts` 和 `distro-info\licenses`。

```powershell
python -m pip install pyinstaller
$env:OPENOCD_ROOT = 'C:\tools\xpack-openocd'
pyinstaller --noconfirm --clean --distpath dist --workpath build .\packaging\stm32-flash-assistant.spec
```

输出文件位于 `dist\STM32 DAPLink 烧录助手.exe`。打包会将 OpenOCD 及其许可文件一并嵌入程序。

## 开源许可

本项目使用 GNU GPL v2 或更高版本。许可文本见 [LICENSE](LICENSE)。OpenOCD 和随包组件的许可信息见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
