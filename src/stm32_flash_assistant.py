# SPDX-License-Identifier: GPL-2.0-or-later
import ctypes
import queue
import re
import shutil
import subprocess
import sys
import threading
from types import SimpleNamespace
from ctypes import wintypes
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


TARGET_CONFIGS = {
    "STM32C0": "target/stm32c0x.cfg",
    "STM32F0": "target/stm32f0x.cfg",
    "STM32F1": "target/stm32f1x.cfg",
    "STM32F2": "target/stm32f2x.cfg",
    "STM32F3": "target/stm32f3x.cfg",
    "STM32F4 / F429": "target/stm32f4x.cfg",
    "STM32F7": "target/stm32f7x.cfg",
    "STM32G0": "target/stm32g0x.cfg",
    "STM32G4": "target/stm32g4x.cfg",
    "STM32H7": "target/stm32h7x.cfg",
    "STM32L0": "target/stm32l0.cfg",
    "STM32L1": "target/stm32l1.cfg",
    "STM32L4": "target/stm32l4x.cfg",
    "STM32L5": "target/stm32l5x.cfg",
    "STM32U5": "target/stm32u5x.cfg",
    "STM32WB": "target/stm32wbx.cfg",
    "STM32WL": "target/stm32wlx.cfg",
    "GD32E23x": "target/gd32e23x.cfg",
}

INTERFACE_CONFIGS = {
    "CMSIS-DAP": "interface/cmsis-dap.cfg",
    "ST-Link": "interface/stlink-dap.cfg",
    "J-Link": "interface/jlink.cfg",
}

DEVICE_ID_GROUPS = {
    0x443: ("STM32C0", "STM32C0"),
    0x440: ("STM32F0", "STM32F030/F070"),
    0x442: ("STM32F0", "STM32F09x"),
    0x444: ("STM32F0", "STM32F03x"),
    0x445: ("STM32F0", "STM32F04x/F07x"),
    0x448: ("STM32F0", "STM32F072"),
    0x410: ("STM32F1", "STM32F10x"),
    0x412: ("STM32F1", "STM32F10x"),
    0x414: ("STM32F1", "STM32F10x high density"),
    0x418: ("STM32F1", "STM32F105/F107"),
    0x420: ("STM32F1", "STM32F10x value line"),
    0x428: ("STM32F1", "STM32F10x value line"),
    0x430: ("STM32F1", "STM32F10x XL density"),
    0x411: ("STM32F2", "STM32F2"),
    0x422: ("STM32F3", "STM32F30x"),
    0x432: ("STM32F3", "STM32F37x"),
    0x438: ("STM32F3", "STM32F3"),
    0x439: ("STM32F3", "STM32F301/F302"),
    0x446: ("STM32F3", "STM32F302"),
    0x449: ("STM32F7", "STM32F74x/F75x"),
    0x451: ("STM32F7", "STM32F76x/F77x"),
    0x413: ("STM32F4 / F429", "STM32F405/F407"),
    0x419: ("STM32F4 / F429", "STM32F427/F429/F437/F439"),
    0x421: ("STM32F4 / F429", "STM32F446"),
    0x423: ("STM32F4 / F429", "STM32F401"),
    0x431: ("STM32F4 / F429", "STM32F411"),
    0x433: ("STM32F4 / F429", "STM32F4"),
    0x434: ("STM32F4 / F429", "STM32F4"),
    0x460: ("STM32G0", "STM32G0"),
    0x466: ("STM32G0", "STM32G0"),
    0x468: ("STM32G4", "STM32G47x/G48x"),
    0x469: ("STM32G4", "STM32G49x/G4Ax"),
    0x417: ("STM32L0", "STM32L0"),
    0x425: ("STM32L0", "STM32L0"),
    0x416: ("STM32L1", "STM32L1"),
    0x415: ("STM32L4", "STM32L4"),
    0x435: ("STM32L4", "STM32L43x/L44x"),
    0x462: ("STM32L4", "STM32L45x/L46x"),
    0x470: ("STM32L4", "STM32L4+"),
    0x472: ("STM32L5", "STM32L5"),
    0x450: ("STM32H7", "STM32H7"),
    0x480: ("STM32H7", "STM32H7"),
    0x483: ("STM32H7", "STM32H7"),
    0x484: ("STM32H7", "STM32H7"),
    0x482: ("STM32U5", "STM32U5"),
    0x495: ("STM32WB", "STM32WB"),
    0x497: ("STM32WL", "STM32WL"),
    0xE23: ("GD32E23x", "GD32E23x"),
}

FAMILY_LABELS = {
    "STM32C0": "STM32C0",
    "STM32F0": "STM32F0",
    "STM32F1": "STM32F1",
    "STM32F2": "STM32F2",
    "STM32F3": "STM32F3",
    "STM32F4 / F429": "STM32F4",
    "STM32F7": "STM32F7",
    "STM32G0": "STM32G0",
    "STM32G4": "STM32G4",
    "STM32H7": "STM32H7",
    "STM32L0": "STM32L0",
    "STM32L1": "STM32L1",
    "STM32L4": "STM32L4",
    "STM32L5": "STM32L5",
    "STM32U5": "STM32U5",
    "STM32WB": "STM32WB",
    "STM32WL": "STM32WL",
    "GD32E23x": "GD32E23x",
}


class STM32Programmer:
    def __init__(self, root):
        self.root = root
        self.root.title("STM32 烧录助手")
        app_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        icon_path = app_dir / "assets" / "daplink.ico"
        if icon_path.is_file():
            self.root.iconbitmap(default=str(icon_path))
        self.root.geometry("420x720")
        self.root.resizable(False, False)
        self.messages = queue.Queue()
        self.process = None
        self.child_processes = set()
        self.child_process_lock = threading.Lock()
        self.closing = False
        self.file_var = tk.StringVar()
        self.file_name_var = tk.StringVar(value="点击选择固件，或将 HEX / BIN 文件拖到这里")
        self.openocd_var = tk.StringVar(value=self.find_openocd())
        self.address_var = tk.StringVar(value="0x08000000")
        self.erase_var = tk.BooleanVar(value=False)
        self.verify_var = tk.BooleanVar(value=True)
        self.reset_var = tk.BooleanVar(value=True)
        self.probe_status_var = tk.StringVar(value="未检测到下载器")
        self.chip_status_var = tk.StringVar(value="未检测到芯片")
        self._drop_window_proc = None
        self._previous_window_proc = None

        self.build_ui()
        self.install_file_drop()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(100, self.poll_messages)

    @staticmethod
    def find_openocd():
        app_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        bundled = app_dir / "openocd" / "bin" / "openocd.exe"
        return str(bundled) if bundled.is_file() else (shutil.which("openocd.exe") or shutil.which("openocd") or "")

    def build_ui(self):
        background = "#eaf0f2"
        panel = "#ffffff"
        green = "#16834f"
        text = "#25343a"
        muted = "#697980"
        log_background = "#f8fafb"

        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TLabel", font=("Segoe UI", 10))
        style.configure("Accent.TButton", background=green, foreground="white", font=("Segoe UI", 11, "bold"), padding=(14, 10), borderwidth=0)
        style.map("Accent.TButton", background=[("active", "#116d42"), ("disabled", "#a8c0b4")])
        style.configure("Connect.TButton", background="#4e5d63", foreground="white", font=("Segoe UI", 11, "bold"), padding=(20, 12), borderwidth=1)
        style.map("Connect.TButton", background=[("active", "#3b484d"), ("disabled", "#9ca9ad")])
        style.configure("Connected.TButton", background="#16834f", foreground="white", font=("Segoe UI", 11, "bold"), padding=(20, 12), borderwidth=1)
        style.map("Connected.TButton", background=[("active", "#116d42"), ("disabled", "#89b69d")])
        style.configure("Small.TButton", font=("Segoe UI", 9), padding=(12, 7))
        style.configure("TCheckbutton", background=panel, foreground=text, font=("Segoe UI", 10))
        style.map("TCheckbutton", background=[("active", panel)])
        style.configure("TEntry", fieldbackground="#ffffff", foreground=text, insertcolor=text)
        style.configure("Horizontal.TProgressbar", background=green, troughcolor="#dce5e8", bordercolor="#dce5e8")

        self.root.configure(bg=background)
        shell = tk.Frame(self.root, bg=background, width=396)
        shell.pack(fill="both", expand=True, padx=12, pady=10)
        shell.pack_propagate(False)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(0, weight=1)

        content = tk.Frame(shell, bg=panel, padx=12, pady=9)
        content.grid(row=0, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)

        header = tk.Frame(content, bg=panel)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        header.columnconfigure(0, weight=1)
        tk.Label(header, text="STM32 DAPLink", bg=panel, fg=green, font=("Segoe UI", 20, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(header, text="自动识别下载器和 STM32", bg=panel, fg=muted, font=("Segoe UI", 10)).grid(row=1, column=0, sticky="w", pady=(1, 0))

        self.detect_button = ttk.Button(header, text="连接", command=self.start_detect, style="Connect.TButton", width=11)
        self.detect_button.grid(row=0, column=1, rowspan=2, sticky="e", padx=(8, 0))

        status_card = tk.LabelFrame(content, text="设备状态", bg=panel, fg=muted, font=("Segoe UI", 10), padx=10, pady=5, bd=1, relief="solid", height=100)
        status_card.grid(row=1, column=0, sticky="ew", pady=(0, 7))
        status_card.grid_propagate(False)
        status_card.columnconfigure(1, weight=1)
        self.probe_status_label = self.make_status_row(status_card, "探针", self.probe_status_var)
        self.chip_status_label = self.make_status_row(status_card, "芯片", self.chip_status_var)

        upload_card = tk.LabelFrame(content, text="固件文件", bg=panel, fg=muted, font=("Segoe UI", 10), padx=8, pady=6, bd=1, relief="solid")
        upload_card.grid(row=2, column=0, sticky="ew", pady=(0, 7))
        upload_card.columnconfigure(0, weight=1)
        self.drop_zone = tk.Frame(upload_card, bg="#eef5f6", height=72, cursor="hand2", highlightthickness=1, highlightbackground="#9bb5b8")
        self.drop_zone.grid(row=0, column=0, sticky="ew")
        self.drop_zone.pack_propagate(False)
        self.file_name_label = tk.Label(self.drop_zone, textvariable=self.file_name_var, bg="#eef5f6", fg="#7a878c", font=("Segoe UI", 11, "bold"), wraplength=320)
        self.file_name_label.pack(fill="x", padx=8, pady=(9, 1))
        self.file_action_label = tk.Label(self.drop_zone, text="点击选择，或拖入 HEX / BIN", bg="#eef5f6", fg="#7a878c", font=("Segoe UI", 10))
        self.file_action_label.pack(pady=(0, 5))
        for widget in (self.drop_zone, self.file_name_label, self.file_action_label):
            widget.bind("<Button-1>", lambda _event: self.choose_file())

        settings = tk.LabelFrame(content, text="参数设置", bg=panel, fg=muted, font=("Segoe UI", 10), padx=9, pady=6, bd=1, relief="solid")
        settings.grid(row=3, column=0, sticky="ew", pady=(0, 7))
        address_row = tk.Frame(settings, bg=panel)
        address_row.pack(fill="x", pady=(0, 4))
        tk.Label(address_row, text="BIN 起始地址", bg=panel, fg=text, font=("Segoe UI", 11)).pack(side="left", padx=(0, 8))
        self.address_entry = ttk.Entry(address_row, textvariable=self.address_var, width=16, state="disabled")
        self.address_entry.pack(side="left")
        tk.Label(address_row, text="HEX 自带地址", bg=panel, fg=muted, font=("Segoe UI", 10)).pack(side="right")
        options = tk.Frame(settings, bg=panel)
        options.pack(fill="x")
        self.make_toggle(options, "全擦 Bank 0", self.erase_var).pack(side="left")
        self.make_toggle(options, "写入后校验", self.verify_var).pack(side="left", padx=(9, 0))
        self.make_toggle(options, "完成后复位", self.reset_var).pack(side="left", padx=(9, 0))

        actions = tk.Frame(content, bg=panel)
        actions.grid(row=4, column=0, sticky="ew", pady=(0, 5))
        self.flash_button = ttk.Button(actions, text="开始烧录", command=self.start_flash, style="Accent.TButton", width=15)
        self.flash_button.pack(side="left", padx=(0, 10))
        self.progress = ttk.Progressbar(actions, mode="determinate", maximum=100, value=0)
        self.progress.pack(side="left", fill="x", expand=True)

        log_panel = tk.LabelFrame(content, text="操作说明与结果", bg=panel, fg=muted, font=("Segoe UI", 10), padx=6, pady=5, bd=1, relief="solid", height=154)
        log_panel.grid(row=5, column=0, sticky="nsew")
        log_panel.grid_propagate(False)
        log_panel.rowconfigure(0, weight=1)
        log_panel.columnconfigure(0, weight=1)
        self.log = tk.Text(log_panel, height=7, wrap="word", state="disabled", font=("Segoe UI", 10), bg=log_background, fg="#33434a", insertbackground=text, relief="flat", padx=6, pady=3)
        self.log.grid(row=0, column=0, sticky="nsew")
        self.log.tag_configure("success", foreground="#16834f")
        self.log.tag_configure("error", foreground="#bd3434")
        self.log.tag_configure("warning", foreground="#a96d00")
        self.log.tag_configure("info", foreground="#176da5")
        self.log.tag_configure("normal", foreground="#33434a")

        usage = tk.Frame(content, bg=panel)
        usage.grid(row=6, column=0, sticky="ew", pady=(7, 0))
        usage.columnconfigure(1, weight=1)
        usage_lines = (
            ("操作", "插入下载器 → 连接 → 选固件 → 设参数 → 烧录"),
            ("地址", "HEX 自动；BIN 需确认起始地址"),
            ("下载器", "CMSIS-DAP / DAPLink · ST-Link · J-Link"),
            ("芯片", "STM32 C0、F0–F7、G0/G4、H7、L0/L1/L4/L5、U5、WB/WL · GD32E23x"),
        )
        for row, (label, description) in enumerate(usage_lines):
            tk.Label(usage, text=label, bg=panel, fg="#7a878c", font=("Segoe UI", 9), width=6, anchor="nw").grid(row=row, column=0, sticky="nw", padx=(0, 3), pady=0)
            tk.Label(usage, text=description, bg=panel, fg="#7a878c", font=("Segoe UI", 9), justify="left", anchor="nw", wraplength=340).grid(row=row, column=1, sticky="ew", pady=0)

        self.append_log("就绪：连接下载器并选择固件。", "info")

    def make_status_row(self, parent, title, value):
        row = 0 if title == "探针" else 1
        tk.Label(parent, text=title, bg=parent.cget("bg"), fg="#697980", font=("Segoe UI", 8), width=6, anchor="w").grid(row=row, column=0, sticky="nw", pady=2)
        label = tk.Label(parent, textvariable=value, bg=parent.cget("bg"), fg="#b42318", font=("Segoe UI", 10), anchor="w", justify="left", wraplength=320)
        label.grid(row=row, column=1, sticky="ew", pady=2)
        return label

    def make_toggle(self, parent, label, variable):
        toggle = tk.Frame(parent, bg=parent.cget("bg"), cursor="hand2")
        box = tk.Canvas(toggle, width=15, height=15, bg=parent.cget("bg"), bd=0, highlightthickness=0)
        box.pack(side="left", padx=(0, 5))
        rectangle = box.create_rectangle(1, 1, 14, 14, fill="#ffffff", outline="#94a2a8", width=1)
        caption = tk.Label(toggle, text=label, bg=parent.cget("bg"), fg="#25343a", font=("Segoe UI", 8), cursor="hand2")
        caption.pack(side="left")

        def redraw(*_args):
            selected = bool(variable.get())
            box.itemconfigure(
                rectangle,
                fill="#16834f" if selected else "#ffffff",
                outline="#16834f" if selected else "#94a2a8",
            )

        def toggle_value(_event=None):
            variable.set(not variable.get())

        variable.trace_add("write", redraw)
        for widget in (toggle, box, caption):
            widget.bind("<Button-1>", toggle_value)
        redraw()
        return toggle

    def choose_file(self):
        path = filedialog.askopenfilename(
            title="选择 STM32 固件",
            filetypes=(("Firmware", "*.hex *.bin"), ("Intel HEX", "*.hex"), ("Binary", "*.bin"), ("All files", "*.*")),
        )
        if path:
            self.set_firmware(path)

    def set_firmware(self, path):
        firmware = Path(path)
        if firmware.suffix.lower() not in (".hex", ".bin"):
            messagebox.showerror("不支持的文件", "请选择 HEX 或 BIN 固件。", parent=self.root)
            return
        self.file_var.set(str(firmware))
        self.file_name_var.set(firmware.name)
        if firmware.suffix.lower() == ".bin":
            self.address_entry.configure(state="normal")
        else:
            self.address_entry.configure(state="disabled")

    def install_file_drop(self):
        if sys.platform != "win32":
            return

        hwnd = self.root.winfo_id()
        user32 = ctypes.windll.user32
        shell32 = ctypes.windll.shell32
        set_window_proc = user32.SetWindowLongPtrW
        set_window_proc.restype = ctypes.c_void_p
        set_window_proc.argtypes = (wintypes.HWND, ctypes.c_int, ctypes.c_void_p)
        call_window_proc = user32.CallWindowProcW
        call_window_proc.restype = ctypes.c_ssize_t
        call_window_proc.argtypes = (ctypes.c_void_p, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

        drag_query_file = shell32.DragQueryFileW
        drag_query_file.restype = wintypes.UINT
        drag_query_file.argtypes = (wintypes.HANDLE, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT)
        drag_finish = shell32.DragFinish
        drag_finish.argtypes = (wintypes.HANDLE,)
        callback_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

        def window_proc(window, message, wparam, lparam):
            if message != 0x0233:
                try:
                    return call_window_proc(self._previous_window_proc, window, message, wparam, lparam)
                except Exception as exc:
                    self.messages.put(("error", f"窗口消息处理失败: {exc}"))
                    return 0

            drop_handle = wintypes.HANDLE(wparam)
            try:
                count = drag_query_file(drop_handle, 0xFFFFFFFF, None, 0)
                paths = []
                for index in range(count):
                    length = drag_query_file(drop_handle, index, None, 0)
                    buffer = ctypes.create_unicode_buffer(length + 1)
                    drag_query_file(drop_handle, index, buffer, length + 1)
                    paths.append(buffer.value)
                self.messages.put(("files_dropped", paths))
            except Exception as exc:
                self.messages.put(("error", f"读取拖入文件失败: {exc}"))
            finally:
                drag_finish(drop_handle)
            return 0

        self._drop_window_proc = callback_type(window_proc)
        self._previous_window_proc = set_window_proc(hwnd, -4, ctypes.cast(self._drop_window_proc, ctypes.c_void_p))
        shell32.DragAcceptFiles(wintypes.HWND(hwnd), True)

    def handle_dropped_files(self, paths):
        firmware = next((path for path in paths if Path(path).suffix.lower() in (".hex", ".bin")), None)
        if firmware:
            self.set_firmware(firmware)
        else:
            messagebox.showerror("不支持的文件", "请拖入 HEX 或 BIN 固件。", parent=self.root)

    def append_log(self, text, level=None):
        self.log.configure(state="normal")
        for line in text.rstrip().splitlines() or [""]:
            current_level = level or self.classify_log_line(line)
            self.log.insert("end", line + "\n", current_level)
        line_count = int(self.log.index("end-1c").split(".")[0])
        if line_count > 25:
            self.log.delete("1.0", f"{line_count - 20}.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    @staticmethod
    def classify_log_line(line):
        normalized = line.lower()
        if line.startswith("✓") or any(word in normalized for word in ("succeed", "verified", "烧录完成")):
            return "success"
        if line.startswith("✗") or any(word in normalized for word in ("error", "failed", "failure", "烧录失败", "烧录停止")):
            return "error"
        if line.startswith("⚠") or "warning" in normalized or "未检测到芯片" in line:
            return "warning"
        if line.startswith("→") or normalized.startswith("info") or line.startswith("> "):
            return "info"
        return "normal"

    def set_probe_connected(self, connected):
        style = "Connected.TButton" if connected else "Connect.TButton"
        self.detect_button.configure(style=style)

    def set_progress_active(self, active, completed=False):
        self.progress.stop()
        if active:
            self.progress.configure(mode="indeterminate", value=0)
            self.progress.start(12)
        else:
            self.progress.configure(mode="determinate", value=100 if completed else 0)

    def make_command(self):
        firmware = Path(self.file_var.get().strip().strip('"'))
        if not firmware.is_file():
            raise ValueError("请选择有效的 HEX 或 BIN 文件。")
        if firmware.suffix.lower() not in (".hex", ".bin"):
            raise ValueError("固件格式仅支持 .hex 和 .bin。")

        return firmware

    def make_openocd_command(self, firmware, family, backend):
        commands = []
        if self.erase_var.get():
            commands.append("init; reset halt; flash erase_sector 0 0 last")

        quoted_firmware = "{" + str(firmware.resolve()).replace("}", "\\}") + "}"
        program = f"program {quoted_firmware}"
        if firmware.suffix.lower() == ".bin":
            address = self.address_var.get().strip()
            try:
                int(address, 0)
            except ValueError as exc:
                raise ValueError("BIN 起始地址格式无效，例如 0x08000000。") from exc
            program += f" {address}"
        if self.verify_var.get():
            program += " verify"
        if self.reset_var.get():
            program += " reset"
        program += " exit"

        args = self.make_base_command(backend, family)
        if commands:
            args.extend(["-c", commands[0]])
        args.extend(["-c", program])
        return args

    def make_base_command(self, backend, family=None):
        executable = self.openocd_var.get().strip().strip('"')
        if not executable or not Path(executable).is_file():
            raise ValueError("找不到 OpenOCD，请选择 openocd.exe。")
        interface_cfg = INTERFACE_CONFIGS[backend]

        args = [executable]
        app_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        scripts_dir = app_dir / "openocd" / "openocd" / "scripts"
        if scripts_dir.is_dir():
            args.extend(["-s", str(scripts_dir)])
        args.extend(["-f", interface_cfg])
        if backend == "J-Link":
            args.extend(["-c", "transport select swd"])
        if family:
            args.extend(["-f", TARGET_CONFIGS[family]])
        return args

    def validated_address(self):
        address = self.address_var.get().strip()
        try:
            int(address, 0)
        except ValueError as exc:
            raise ValueError("BIN 起始地址格式无效，例如 0x08000000。") from exc
        return address

    def make_detect_command(self, backend):
        args = self.make_base_command(backend)
        transport = {
            "CMSIS-DAP": "swd",
            "ST-Link": "dapdirect_swd",
            "J-Link": "swd",
        }[backend]
        if backend != "J-Link":
            args.extend(["-c", f"transport select {transport}"])
        args.extend([
            "-c", "adapter speed 2000",
            "-c", "swd newdap autodetect cpu -irlen 4",
            "-c", "dap create autodetect.dap -chain-position autodetect.cpu",
            "-c", "target create autodetect.cpu cortex_m -endian little -dap autodetect.dap",
            "-c", "init",
            "-c", "mdw 0xE0042000 1",
            "-c", "shutdown",
        ])
        return args

    def run_openocd(self, command, timeout):
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        with self.child_process_lock:
            self.child_processes.add(process)
            closing = self.closing
        if closing:
            process.terminate()
        try:
            stdout, _ = process.communicate(timeout=timeout)
            return SimpleNamespace(returncode=process.returncode, stdout=stdout)
        except subprocess.TimeoutExpired:
            process.kill()
            stdout, _ = process.communicate()
            return SimpleNamespace(returncode=process.returncode, stdout=stdout)
        finally:
            with self.child_process_lock:
                self.child_processes.discard(process)

    def close(self):
        with self.child_process_lock:
            self.closing = True
            processes = tuple(self.child_processes)
        for process in processes:
            if process.poll() is None:
                try:
                    process.terminate()
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    process.kill()
                except OSError:
                    pass

        if self._previous_window_proc:
            try:
                hwnd = wintypes.HWND(self.root.winfo_id())
                ctypes.windll.shell32.DragAcceptFiles(hwnd, False)
                ctypes.windll.user32.SetWindowLongPtrW(
                    hwnd,
                    -4,
                    self._previous_window_proc,
                )
            except (AttributeError, OSError, tk.TclError):
                pass
        self.root.destroy()

    def start_flash(self):
        try:
            firmware = self.make_command()
            detect_commands = {
                backend: self.make_detect_command(backend)
                for backend in INTERFACE_CONFIGS
            }
            flash_commands = {
                (backend, family): self.make_openocd_command(firmware, family, backend)
                for backend in INTERFACE_CONFIGS
                for family in set(device[0] for device in DEVICE_ID_GROUPS.values())
            }
        except ValueError as exc:
            messagebox.showerror("无法开始烧录", str(exc), parent=self.root)
            return

        self.flash_button.configure(state="disabled")
        self.detect_button.configure(state="disabled")
        self.set_probe_connected(False)
        self.set_progress_active(True)
        self.probe_status_var.set("正在检测下载器…")
        self.chip_status_var.set("正在识别芯片…")
        self.probe_status_label.configure(fg="#a96d00")
        self.chip_status_label.configure(fg="#a96d00")
        self.append_log("开始烧录：连接下载器并识别芯片", "info")
        threading.Thread(target=self.run_auto_flash, args=(detect_commands, flash_commands), daemon=True).start()

    def start_detect(self):
        try:
            detect_commands = {
                backend: self.make_detect_command(backend)
                for backend in INTERFACE_CONFIGS
            }
            probe_commands = {
                (backend, family): self.make_base_command(backend, family) + ["-c", "init; targets; flash probe 0; shutdown"]
                for backend in INTERFACE_CONFIGS
                for family in set(device[0] for device in DEVICE_ID_GROUPS.values())
            }
        except ValueError as exc:
            messagebox.showerror("无法检测连接", str(exc), parent=self.root)
            return

        self.flash_button.configure(state="disabled")
        self.detect_button.configure(state="disabled")
        self.set_probe_connected(False)
        self.set_progress_active(True)
        self.probe_status_var.set("正在检测下载器…")
        self.chip_status_var.set("正在识别芯片…")
        self.probe_status_label.configure(fg="#a96d00")
        self.chip_status_label.configure(fg="#a96d00")
        self.append_log("正在连接下载器并识别芯片", "info")
        threading.Thread(target=self.run_detection, args=(detect_commands, probe_commands), daemon=True).start()

    @staticmethod
    def parse_device_id(output):
        match = re.search(r"0x(?:E0042000|5C001000|40015800):\s*(?:0x)?([0-9a-f]{1,8})", output, re.IGNORECASE)
        return int(match.group(1), 16) & 0x0FFF if match else None

    def read_probe_register(self, command, address):
        alternate = list(command)
        alternate[alternate.index("mdw 0xE0042000 1")] = f"mdw {address} 1"
        result = self.run_openocd(alternate, timeout=25)
        return result.stdout

    def probe_gd32e23x(self, backend, output):
        if not re.search(r"Cortex-M23\b", output, re.IGNORECASE):
            return None
        if not re.search(r"0x40015800:\s*(?:0x)?[0-9a-f]{1,8}", output, re.IGNORECASE):
            return None
        command = self.make_base_command(backend, "GD32E23x")
        command.extend(["-c", "init; targets; flash probe 0; shutdown"])
        result = self.run_openocd(command, timeout=25)
        if result.returncode == 0 and re.search(r"flash size\s*=\s*\d+\s*KiB", result.stdout, re.IGNORECASE):
            return result.stdout
        return None

    def detect_probe_and_chip(self, detect_commands):
        for backend, command in detect_commands.items():
            if self.closing:
                return None, None, ""
            result = self.run_openocd(command, timeout=25)
            output = result.stdout
            device_code = self.parse_device_id(output)
            if device_code is None and self.probe_was_opened(backend, output):
                h7_output = self.read_probe_register(command, "0x5C001000")
                output += "\n" + h7_output
                device_code = self.parse_device_id(h7_output)

            if device_code is None and re.search(r"Cortex-M23\b", output, re.IGNORECASE):
                gd32_id_output = self.read_probe_register(command, "0x40015800")
                output += "\n" + gd32_id_output
                gd32_probe = self.probe_gd32e23x(backend, output)
                if gd32_probe:
                    output += "\n" + gd32_probe
                    device_code = 0xE23
            if device_code is not None:
                return backend, device_code, output
            if self.probe_was_opened(backend, output):
                return backend, None, output
        return None, None, ""

    @staticmethod
    def probe_was_opened(backend, output):
        if backend == "J-Link" and "no j-link device found" in output.lower():
            return False
        patterns = {
            "CMSIS-DAP": r"Using CMSIS-DAP|CMSIS-DAP:.*FW Version",
            "ST-Link": r"STLINK|ST-LINK|dapdirect_swd|SWDIO",
            "J-Link": r"J-Link.*(?:found|firmware|serial)|SWD DPIDR",
        }
        return re.search(patterns[backend], output, re.IGNORECASE) is not None

    def run_auto_flash(self, detect_commands, flash_commands):
        try:
            backend, device_code, output = self.detect_probe_and_chip(detect_commands)
            self.messages.put(("connection_result", (backend, device_code, output)))
            device = DEVICE_ID_GROUPS.get(device_code)
            if not device:
                if backend is None:
                    reason = "未检测到下载器"
                elif device_code is None:
                    reason = "下载器已连接，但未检测到目标芯片"
                else:
                    reason = "芯片型号暂不支持，已停止烧录"
                self.messages.put(("auto_flash_done", (False, reason)))
                return

            family, chip_group = device
            self.messages.put(("log", f"已连接 {backend}，识别到 {chip_group}，正在烧录…"))
            command = flash_commands[(backend, family)]
            result = self.run_openocd(command, timeout=300)
            detail = "烧录成功" if result.returncode == 0 else "烧录失败，请检查固件或连接"
            self.messages.put(("auto_flash_done", (result.returncode == 0, detail)))
        except Exception as exc:
            self.messages.put(("error", str(exc)))

    def run_detection(self, detect_commands, probe_commands):
        try:
            backend, device_code, output = self.detect_probe_and_chip(detect_commands)
            device = DEVICE_ID_GROUPS.get(device_code)
            if device:
                family = device[0]
                probe_command = probe_commands[(backend, family)]
                probe_result = self.run_openocd(probe_command, timeout=25)
                output += "\n" + probe_result.stdout
            self.messages.put(("detect_done", (backend, device_code, output)))
        except Exception as exc:
            self.messages.put(("error", str(exc)))

    def update_connection_status(self, backend, device_code, output):
        if backend is None:
            self.probe_status_var.set("未检测到下载器")
            self.probe_status_label.configure(fg="#bd3434")
            self.chip_status_var.set("未检测到芯片")
            self.chip_status_label.configure(fg="#bd3434")
            self.set_probe_connected(False)
            return

        probe_name = backend
        dap_version = re.search(r"Using (CMSIS-DAPv\d+) interface", output, re.IGNORECASE)
        if dap_version:
            probe_name = dap_version.group(1)
            firmware_version = re.search(r"CMSIS-DAP: FW Version\s*=\s*([^\r\n]+)", output, re.IGNORECASE)
            if firmware_version:
                probe_name += f" FW {firmware_version.group(1).strip()}"
        self.probe_status_var.set(f"{probe_name} 已连接")
        self.probe_status_label.configure(fg="#16834f")
        self.set_probe_connected(True)

        if device_code is None:
            self.chip_status_var.set("未检测到芯片\n检查目标板供电和 SWD 接线")
            self.chip_status_label.configure(fg="#a96d00")
            return

        device = DEVICE_ID_GROUPS.get(device_code)
        raw_id = self.parse_full_device_id(output)
        model = "STM32 未收录型号"
        if device:
            model = device[1]
        details = f"ID {raw_id or f'0x{device_code:03X}'}"
        flash_size = re.search(r"flash size\s*=\s*([^\r\n]+)", output, re.IGNORECASE)
        if flash_size:
            details += f"  ·  Flash {flash_size.group(1).strip()}"
        self.chip_status_var.set(f"{model}\n{details}")
        self.chip_status_label.configure(fg="#16834f")

    @staticmethod
    def detection_message(backend, device_code, output):
        if backend is None:
            return "未检测到下载器。检查 USB 连接后重试。", "error"
        if device_code is None:
            return f"已连接 {backend}，但没有检测到芯片。检查目标板供电和 SWD 接线。", "warning"
        device = DEVICE_ID_GROUPS.get(device_code)
        if not device:
            return "检测到芯片，但型号暂未支持，未开始烧录。", "warning"
        flash_size = re.search(r"flash size\s*=\s*([^\r\n]+)", output, re.IGNORECASE)
        message = f"连接成功：{backend} · {device[1]}"
        if flash_size:
            message += f" · Flash {flash_size.group(1).strip()}"
        return message, "success"

    @staticmethod
    def parse_full_device_id(output):
        match = re.search(r"device id\s*=\s*(0x[0-9a-f]+)", output, re.IGNORECASE)
        if match:
            return "0x" + match.group(1)[2:].upper()
        match = re.search(r"0x(?:E0042000|5C001000|40015800):\s*(?:0x)?([0-9a-f]{1,8})", output, re.IGNORECASE)
        return f"0x{match.group(1).upper()}" if match else None

    def run_command(self, command):
        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            with self.child_process_lock:
                self.child_processes.add(process)
                self.process = process
                closing = self.closing
            if closing:
                process.terminate()
            for line in process.stdout:
                self.messages.put(("log", line.rstrip()))
            code = process.wait()
            self.messages.put(("done", code))
        except Exception as exc:
            self.messages.put(("error", str(exc)))
        finally:
            with self.child_process_lock:
                if self.process is process:
                    self.process = None
                if "process" in locals():
                    self.child_processes.discard(process)

    def poll_messages(self):
        if self.closing:
            return
        try:
            while True:
                kind, value = self.messages.get_nowait()
                if kind == "log":
                    self.append_log(value)
                elif kind == "files_dropped":
                    self.handle_dropped_files(value)
                elif kind == "done":
                    self.set_progress_active(False, value == 0)
                    self.flash_button.configure(state="normal")
                    self.detect_button.configure(state="normal")
                    if value == 0:
                        self.append_log("烧录命令完成，OpenOCD 返回成功。")
                    else:
                        self.append_log(f"烧录失败，OpenOCD 退出代码：{value}")
                elif kind == "connection_result":
                    backend, device_code, output = value
                    self.update_connection_status(backend, device_code, output)
                elif kind == "auto_flash_done":
                    success, detail = value
                    self.set_progress_active(False, success)
                    self.flash_button.configure(state="normal")
                    self.detect_button.configure(state="normal")
                    if success:
                        self.append_log("烧录完成，校验/复位操作已按设置执行。")
                    else:
                        self.append_log(f"烧录停止：{detail}")
                elif kind == "detect_done":
                    backend, device_code, output = value
                    self.set_progress_active(False, backend is not None)
                    self.flash_button.configure(state="normal")
                    self.detect_button.configure(state="normal")
                    self.update_connection_status(backend, device_code, output)
                    message, level = self.detection_message(backend, device_code, output)
                    self.append_log(message, level)
                elif kind == "error":
                    self.set_progress_active(False)
                    self.flash_button.configure(state="normal")
                    self.detect_button.configure(state="normal")
                    self.set_probe_connected(False)
                    self.probe_status_var.set("连接检测失败")
                    self.probe_status_label.configure(fg="#bd3434")
                    self.chip_status_var.set("请查看运行日志")
                    self.chip_status_label.configure(fg="#bd3434")
                    self.append_log("操作失败。检查下载器连接、目标板供电和固件文件后重试。", "error")
        except queue.Empty:
            pass
        if not self.closing:
            self.root.after(100, self.poll_messages)


def main():
    root = tk.Tk()
    try:
        ttk.Style(root).theme_use("vista")
    except tk.TclError:
        pass
    STM32Programmer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
