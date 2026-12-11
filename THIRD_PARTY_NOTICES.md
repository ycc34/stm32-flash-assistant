# 第三方组件说明

Windows 打包版本使用 xPack OpenOCD 0.12.0，包括 OpenOCD、libusb、libftdi 等组件。

OpenOCD 标记为 `GPL-2.0-or-later`。xPack OpenOCD 发行包包含组件许可文件，构建配置会将 `distro-info\licenses` 目录放入程序包。不同组件可能采用不同许可，分发 EXE 时应保留随包携带的许可文件，并按相应许可提供对应源代码或源码获取方式。

本仓库不包含 OpenOCD 二进制文件。构建者需自行获取 xPack OpenOCD，并按其发行包提供的许可和来源说明使用。
