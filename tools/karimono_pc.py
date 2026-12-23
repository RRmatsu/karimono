#!/usr/bin/env python3
"""karimono Windows向けPCツール。

USB機器情報、Release確認、キーごとのセンサー校正、校正ウィザードを行う。
Flash保存とWindowsのBOOTSELドライブへのUF2書き込みを実装済み。実機更新・復旧試験は未実施。
"""

import queue
import threading
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import karimono_update
from karimono_calibrate import (
    Karimono,
    CMD_GET_CALIBRATION,
    CMD_GET_STATUS,
    CMD_SET_CALIBRATION,
    CMD_SAVE_SETTINGS,
    CMD_LOAD_SETTINGS,
    get_u16,
)


HID_KEY_USAGE = {
    "未割当": 0,
    "A": 0x04, "B": 0x05, "C": 0x06, "D": 0x07, "E": 0x08,
    "F": 0x09, "G": 0x0A, "H": 0x0B, "I": 0x0C, "J": 0x0D,
    "K": 0x0E, "L": 0x0F, "M": 0x10, "N": 0x11, "O": 0x12,
    "P": 0x13, "Q": 0x14, "R": 0x15, "S": 0x16, "T": 0x17,
    "U": 0x18, "V": 0x19, "W": 0x1A, "X": 0x1B, "Y": 0x1C, "Z": 0x1D,
    "1": 0x1E, "2": 0x1F, "3": 0x20, "4": 0x21, "5": 0x22,
    "6": 0x23, "7": 0x24, "8": 0x25, "9": 0x26, "0": 0x27,
    "Enter": 0x28, "Esc": 0x29, "Backspace": 0x2A, "Tab": 0x2B,
    "Space": 0x2C, "-": 0x2D, "=": 0x2E, "[": 0x2F, "]": 0x30,
    "\\": 0x31, "Non-US #": 0x32, ";": 0x33, "'": 0x34, "`": 0x35, ",": 0x36,
    ".": 0x37, "/": 0x38, "Caps Lock": 0x39,
    "F1": 0x3A, "F2": 0x3B, "F3": 0x3C, "F4": 0x3D, "F5": 0x3E,
    "F6": 0x3F, "F7": 0x40, "F8": 0x41, "F9": 0x42, "F10": 0x43,
    "F11": 0x44, "F12": 0x45, "Print Screen": 0x46, "Scroll Lock": 0x47,
    "Pause": 0x48, "Insert": 0x49, "Home": 0x4A, "Page Up": 0x4B,
    "Delete": 0x4C, "End": 0x4D, "Page Down": 0x4E, "Right": 0x4F,
    "Left": 0x50, "Down": 0x51, "Up": 0x52, "Num Lock": 0x53,
    "Keypad /": 0x54, "Keypad *": 0x55, "Keypad -": 0x56,
    "Keypad +": 0x57, "Keypad Enter": 0x58,
    "Keypad 1": 0x59, "Keypad 2": 0x5A, "Keypad 3": 0x5B,
    "Keypad 4": 0x5C, "Keypad 5": 0x5D, "Keypad 6": 0x5E,
    "Keypad 7": 0x5F, "Keypad 8": 0x60, "Keypad 9": 0x61,
    "Keypad 0": 0x62, "Keypad .": 0x63, "Non-US \\": 0x64,
    "Application": 0x65, "Power": 0x66, "Keypad =": 0x67,
    "F13": 0x68, "F14": 0x69, "F15": 0x6A, "F16": 0x6B,
    "F17": 0x6C, "F18": 0x6D, "F19": 0x6E, "F20": 0x6F,
    "F21": 0x70, "F22": 0x71, "F23": 0x72, "F24": 0x73,
}
KEY_LABELS = [
    "ESC", "1", "2", "3", "4", "5", "6", "7", "8", "9", "0",
    "Tab", "Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P",
    "Caps Lock", "A", "S", "D", "F", "G", "H", "J", "K", "L",
    "左Shift", "Z", "X", "C", "V", "B", "N", "M", "Enter",
    "左Ctrl", "左Win", "左Alt", "Space", "右側1Uキー1", "右側1Uキー2",
]
KEY_SELECTOR_VALUES = [str(index) + ": " + label for index, label in enumerate(KEY_LABELS)]


HID_MODIFIERS = {
    "なし": 0, "左Ctrl": 0x01, "左Shift": 0x02, "左Alt": 0x04,
    "左GUI": 0x08, "右Ctrl": 0x10, "右Shift": 0x20,
    "右Alt": 0x40, "右GUI": 0x80,
}


class KarimonoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("karimono PCツール")
        self.root.geometry("760x650")
        self.root.minsize(620, 540)
        self.results = queue.Queue()
        self.busy = False
        self.rest_value = None
        self.bottom_value = None
        self.wizard_key = None
        self.wizard_rest = None
        self.wizard_state = "idle"
        self.action_buttons = []
        self.last_device_info = None
        self.last_release_result = None
        self.downloaded_update = None

        outer = ttk.Frame(root, padding=16)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="karimono PCツール", font=("", 18, "bold")).pack(anchor="w")
        ttk.Label(
            outer,
            text="USB機器情報・ファームウェア確認・47キーのセンサー校正を行います。",
            wraplength=700,
        ).pack(anchor="w", pady=(4, 12))

        tabs = ttk.Notebook(outer)
        tabs.pack(fill="both", expand=True)

        device_tab = ttk.Frame(tabs, padding=14)
        tabs.add(device_tab, text="機器情報")
        self.build_device_tab(device_tab)

        calibration_tab = ttk.Frame(tabs, padding=14)
        tabs.add(calibration_tab, text="センサー校正")
        self.build_calibration_tab(calibration_tab)

        rt_tab = ttk.Frame(tabs, padding=14)
        tabs.add(rt_tab, text="Rapid Trigger")
        self.build_rt_tab(rt_tab)

        keymap_tab = ttk.Frame(tabs, padding=14)
        tabs.add(keymap_tab, text="キーマップ")
        self.build_keymap_tab(keymap_tab)

        self.status = tk.StringVar(value="USBケーブルでkarimonoを接続してください。")
        ttk.Label(outer, textvariable=self.status, wraplength=700).pack(
            anchor="w", pady=(10, 4)
        )
        ttk.Label(
            outer,
            text="注意：校正値は「Flashへ保存」を実行するまでRAM上のみです。"
                 "Flash保存後の電源断確認と、ファームウェア更新の実機試験は未実施です。",
            wraplength=700,
        ).pack(anchor="w")

        self.root.after(100, self.poll_results)
        self.root.after(1200, self.check_latest_release)

    def add_button(self, parent, text, command):
        button = ttk.Button(parent, text=text, command=command)
        button.pack(anchor="e", pady=(8, 0))
        self.action_buttons.append(button)
        return button

    def build_device_tab(self, parent):
        device = ttk.LabelFrame(parent, text="接続機器", padding=12)
        device.pack(fill="x", pady=(0, 12))
        self.device_text = tk.StringVar(value="未取得")
        ttk.Label(device, textvariable=self.device_text, justify="left").pack(anchor="w")
        self.add_button(device, "USB機器情報を読み取る", self.read_device)

        release = ttk.LabelFrame(parent, text="ファームウェア", padding=12)
        release.pack(fill="x")
        self.release_text = tk.StringVar(value="未確認")
        ttk.Label(release, textvariable=self.release_text, justify="left").pack(anchor="w")
        self.add_button(release, "接続機器の現在版と最新版を比較", self.check_release)
        self.update_text = tk.StringVar(value="更新ファイル未取得")
        ttk.Label(release, textvariable=self.update_text, wraplength=650).pack(anchor="w", pady=(8, 0))
        self.add_button(release, "適合確認済みUF2をダウンロード・検証", self.download_update)
        self.add_button(release, "BOOTSELドライブへ書き込む", self.write_update)
        self.add_button(release, "更新後のバージョンを確認", self.verify_update)
        ttk.Label(
            release,
            text="書き込み手順：機器のUSBを抜き、BOOTSELボタンを押したままUSBを接続します。PCに「RPI-RP2」ドライブが表示されたら書き込みを実行してください。",
            wraplength=650,
        ).pack(anchor="w", pady=(8, 0))

    def build_calibration_tab(self, parent):
        ttk.Label(
            parent,
            text="各キーについて、解放位置と底打ち位置を測定して校正値を設定します。",
            wraplength=680,
        ).pack(anchor="w", pady=(0, 12))

        selector = ttk.Frame(parent)
        selector.pack(fill="x", pady=(0, 12))
        ttk.Label(selector, text="キーID：").pack(side="left")
        self.key_var = tk.StringVar(value=KEY_SELECTOR_VALUES[0])
        self.key_select = ttk.Combobox(
            selector, textvariable=self.key_var,
            values=KEY_SELECTOR_VALUES, state="readonly", width=28
        )
        self.key_select.pack(side="left")
        self.key_select.bind("<<ComboboxSelected>>", self.reset_capture)

        readings = ttk.LabelFrame(parent, text="測定値（ADC 0〜4095）", padding=12)
        readings.pack(fill="x", pady=(0, 12))
        self.raw_text = tk.StringVar(value="現在値：未取得")
        ttk.Label(readings, textvariable=self.raw_text).pack(anchor="w")
        self.rest_text = tk.StringVar(value="解放位置：未測定")
        ttk.Label(readings, textvariable=self.rest_text).pack(anchor="w", pady=(5, 0))
        self.bottom_text = tk.StringVar(value="底打ち位置：未測定")
        ttk.Label(readings, textvariable=self.bottom_text).pack(anchor="w", pady=(5, 0))

        controls = ttk.LabelFrame(parent, text="校正操作", padding=12)
        controls.pack(fill="x", pady=(0, 12))
        self.add_button(controls, "現在のADC値を取得", self.read_raw)
        self.add_button(controls, "解放位置を記録（キーから手を離す）", self.capture_rest)
        self.add_button(controls, "底打ち位置を記録（キーを押し切る）", self.capture_bottom)
        self.add_button(controls, "このキーの校正値を設定", self.apply_calibration)
        self.add_button(controls, "47キーの校正値をFlashへ保存", self.save_settings)
        self.add_button(controls, "Flashから校正値を読み込む", self.load_settings)

        wizard = ttk.LabelFrame(parent, text="47キー校正ウィザード", padding=12)
        wizard.pack(fill="x", pady=(0, 12))
        self.wizard_text = tk.StringVar(
            value="未開始：開始するとキーID 0から順番に校正します。"
        )
        ttk.Label(wizard, textvariable=self.wizard_text, wraplength=660).pack(anchor="w")
        self.wizard_start_button = self.add_button(
            wizard, "ウィザード開始（キーID 0から）", self.start_calibration_wizard
        )
        self.wizard_rest_button = self.add_button(
            wizard, "解放位置を測定", self.wizard_capture_rest
        )
        self.wizard_bottom_button = self.add_button(
            wizard, "底打ち位置を測定して登録", self.wizard_capture_bottom
        )
        self.wizard_cancel_button = self.add_button(
            wizard, "ウィザード中止", self.cancel_calibration_wizard
        )

        self.calibration_status = tk.StringVar(value="校正状態：未取得")
        self.update_wizard_controls()
        ttk.Label(parent, textvariable=self.calibration_status).pack(anchor="w")

    def build_rt_tab(self, parent):
        ttk.Label(parent, text="キーごとに作動点・固定リセット点・Rapid Trigger幅を設定します。").pack(anchor="w")
        self.rt_key_var = tk.StringVar(value="0")
        self.rt_enabled_var = tk.BooleanVar(value=False)
        self.rt_actuation_var = tk.IntVar(value=500)
        self.rt_release_var = tk.IntVar(value=400)
        self.rt_distance_var = tk.IntVar(value=30)
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=8)
        ttk.Label(row, text="キーID").pack(side="left")
        ttk.Combobox(row, textvariable=self.rt_key_var, values=[str(i) for i in range(47)], state="readonly", width=6).pack(side="left")
        ttk.Checkbutton(parent, text="Rapid Trigger有効", variable=self.rt_enabled_var).pack(anchor="w")
        for label, variable in (("作動点", self.rt_actuation_var), ("固定リセット点", self.rt_release_var), ("Rapid Trigger幅", self.rt_distance_var)):
            line = ttk.Frame(parent)
            line.pack(anchor="w", pady=3)
            ttk.Label(line, text=label, width=20).pack(side="left")
            ttk.Spinbox(line, from_=1, to=1000, textvariable=variable, width=8).pack(side="left")
        self.rt_status = tk.StringVar(value="設定未取得")
        ttk.Label(parent, textvariable=self.rt_status, wraplength=650).pack(anchor="w", pady=8)
        self.add_button(parent, "選択キーの設定を読み込む", self.read_rt_config)
        self.add_button(parent, "選択キーへ設定して読み戻す", self.apply_rt_config)
        self.add_button(parent, "全キー設定をFlashへ保存", self.save_rt_settings)

    def selected_rt_key(self):
        key = int(self.rt_key_var.get())
        if not 0 <= key < 47:
            raise RuntimeError("キーIDは0〜46で指定してください")
        return key

    def read_rt_config(self):
        key = self.selected_rt_key()
        def show(config):
            self.rt_actuation_var.set(config["actuation"])
            self.rt_release_var.set(config["release"])
            self.rt_distance_var.set(config["rapid_trigger"])
            self.rt_enabled_var.set(config["enabled"])
            self.rt_status.set("キーID " + str(key) + " の設定を読み込みました")
        self.start_task("Rapid Trigger設定を読み込み中…", self.board_task(lambda board: board.get_rt_config(key)), show)

    def apply_rt_config(self):
        key = self.selected_rt_key()
        actuation = int(self.rt_actuation_var.get())
        release = int(self.rt_release_var.get())
        distance = int(self.rt_distance_var.get())
        enabled = self.rt_enabled_var.get()
        def show(config):
            self.rt_status.set("キーID " + str(key) + " の設定を読み戻し確認しました。Flash保存前のRAM設定です。")
        self.start_task("Rapid Trigger設定を送信・照合中…", self.board_task(lambda board: board.set_rt_config(key, actuation, release, distance, enabled)), show)

    def save_rt_settings(self):
        if not messagebox.askyesno("Rapid Trigger設定を保存", "全キーの現在の校正値とRapid Trigger設定をFlashへ保存しますか？"):
            return
        def task(board):
            board.request(CMD_SAVE_SETTINGS)
            return board.request(CMD_GET_STATUS)
        def show(_status):
            self.rt_status.set("全キー設定をFlashへ保存しました。電源断・再起動後の復元は実機確認が必要です。")
        self.start_task("Rapid Trigger設定をFlashへ保存中…", self.board_task(task), show)

    def build_keymap_tab(self, parent):
        ttk.Label(
            parent,
            text="47キーそれぞれにHIDキーコードと修飾キーを割り当てます。変更後はFlash保存してください。",
            wraplength=680,
        ).pack(anchor="w", pady=(0, 12))
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(0, 10))
        ttk.Label(row, text="キーID").pack(side="left")
        self.keymap_key_var = tk.StringVar(value=KEY_SELECTOR_VALUES[0])
        ttk.Combobox(
            row, textvariable=self.keymap_key_var,
            values=KEY_SELECTOR_VALUES, state="readonly", width=24
        ).pack(side="left", padx=(6, 0))

        usage_row = ttk.Frame(parent)
        usage_row.pack(fill="x", pady=5)
        ttk.Label(usage_row, text="割り当てるキー", width=18).pack(side="left")
        self.keymap_usage_var = tk.StringVar(value="未割当")
        ttk.Combobox(
            usage_row, textvariable=self.keymap_usage_var,
            values=list(HID_KEY_USAGE.keys()), state="readonly", width=24
        ).pack(side="left")

        modifier_row = ttk.Frame(parent)
        modifier_row.pack(fill="x", pady=5)
        ttk.Label(modifier_row, text="修飾キー", width=18).pack(side="left")
        self.keymap_modifier_var = tk.StringVar(value="なし")
        ttk.Combobox(
            modifier_row, textvariable=self.keymap_modifier_var,
            values=list(HID_MODIFIERS.keys()), state="readonly", width=24
        ).pack(side="left")

        self.keymap_status = tk.StringVar(value="キーマップ未取得")
        ttk.Label(parent, textvariable=self.keymap_status, wraplength=680).pack(anchor="w", pady=8)
        self.add_button(parent, "選択キーの割当を読み込む", self.read_keymap)
        self.add_button(parent, "選択キーへ割当を設定", self.apply_keymap)
        self.add_button(parent, "全キーの設定をFlashへ保存", self.save_keymap)

    def selected_keymap_key(self):
        try:
            key = int(self.keymap_key_var.get().split(":", 1)[0])
        except (ValueError, IndexError) as exc:
            raise RuntimeError("キーマップのキーを選択してください") from exc
        if not 0 <= key < 47:
            raise RuntimeError("キーIDは0〜46で指定してください")
        return key

    def read_keymap(self):
        key = self.selected_keymap_key()
        def show(entry):
            usage_name = next(
                (name for name, value in HID_KEY_USAGE.items() if value == entry["usage"]),
                "未割当",
            )
            modifier_name = next(
                (name for name, value in HID_MODIFIERS.items() if value == entry["modifier"]),
                "なし",
            )
            self.keymap_usage_var.set(usage_name)
            self.keymap_modifier_var.set(modifier_name)
            self.keymap_status.set(
                KEY_LABELS[key] + "（キーID " + str(key) + "）：HID usage 0x"
                + format(entry["usage"], "02X") + "、修飾キー " + modifier_name
            )
        self.start_task(
            "キーマップを読み込んでいます…",
            self.board_task(lambda board: board.get_keymap(key)),
            show,
        )

    def apply_keymap(self):
        key = self.selected_keymap_key()
        usage = HID_KEY_USAGE[self.keymap_usage_var.get()]
        modifier = HID_MODIFIERS[self.keymap_modifier_var.get()]
        def show(_entry):
            self.keymap_status.set(
                KEY_LABELS[key] + "（キーID " + str(key) + "）の割当を設定・読み戻し確認しました。Flash保存前のRAM設定です。"
            )
        self.start_task(
            "キーマップを設定・照合しています…",
            self.board_task(lambda board: board.set_keymap(key, usage, modifier)),
            show,
        )

    def save_keymap(self):
        if not messagebox.askyesno(
            "キーマップを保存",
            "全キーのキーマップ、校正値、Rapid Trigger設定を内蔵Flashへ保存しますか？",
        ):
            return
        def task(board):
            return board.request(CMD_SAVE_SETTINGS)
        def show(_result):
            self.keymap_status.set("キーマップを含む全設定をFlashへ保存しました。再起動後の復元は実機確認が必要です。")
        self.start_task(
            "全キーの設定をFlashへ保存しています…",
            self.board_task(task),
            show,
        )

    def selected_key(self):
        try:
            key = int(self.key_var.get().split(":", 1)[0])
        except (ValueError, IndexError) as exc:
            raise RuntimeError("キーを選択してください") from exc
        if not 0 <= key < 47:
            raise RuntimeError("キーIDは0〜46で指定してください")
        return key

    def reset_capture(self, _event=None):
        self.rest_value = None
        self.bottom_value = None
        self.rest_text.set("解放位置：未測定")
        self.bottom_text.set("底打ち位置：未測定")
        self.calibration_status.set("校正状態：測定値を取得してください")

    def board_task(self, operation):
        def task():
            board = Karimono()
            try:
                return operation(board)
            finally:
                board.close()
        return task

    def start_task(self, label, function, success):
        if self.busy:
            return
        self.busy = True
        for button in self.action_buttons:
            button.configure(state="disabled")
        self.status.set(label)

        def worker():
            try:
                self.results.put((True, function(), success))
            except Exception as exc:
                self.results.put((False, str(exc), None))

        threading.Thread(target=worker, daemon=True).start()

    def show_device(self, info):
        revision = info["hardware_revision"] or "未確定"
        self.device_text.set(
            f"機種：{info['hardware_model']}\n"
            f"ファームウェア：{info['firmware_version']}\n"
            f"基板リビジョン：{revision}\n"
            f"キー数：{info['key_count']}\n"
            f"USB VID/PID：{info['vid']:04X}:{info['pid']:04X}"
        )

    def read_device(self):
        def show(info):
            self.last_device_info = info
            self.show_device(info)
            self.status.set("USB機器情報を取得しました。")
        self.start_task("USB機器情報を取得しています…", karimono_update.read_device_info, show)

    def check_latest_release(self):
        def task():
            try:
                return True, karimono_update.check_release()
            except Exception as exc:
                return False, str(exc)

        def show(result):
            ok, value = result
            if not ok:
                self.release_text.set("最新Releaseを確認できませんでした：" + value)
                self.status.set("Release確認は未完了です。ネットワーク接続と公開状態を確認してください。")
                return
            self.last_release_result = value
            self.release_text.set(
                "最新Release：" + value["version"] + "\n"
                + "対象：" + value["hardware"]["model"] + "\n"
                + "適合性：" + ("確認済み" if value["compatible"] else "未確認のため更新停止") + "\n"
                + "Release：" + (value["release_url"] or "URLなし")
            )
        self.start_task("GitHubの最新安定版Releaseを確認しています…", task, show)

    def check_release(self):
        def task():
            info = karimono_update.read_device_info()
            result = karimono_update.check_release(info["firmware_version"])
            return info, result

        def show(data):
            info, result = data
            self.last_device_info = info
            self.last_release_result = result
            self.show_device(info)
            revision_ok = (
                info["hardware_model"] == result["hardware"]["model"]
                and info["hardware_revision"] is not None
                and karimono_update.revision_in_range(
                    info["hardware_revision"],
                    result["hardware"].get("revision_min") or "",
                    result["hardware"].get("revision_max") or "",
                )
            )
            compatible = (
                "更新適合性確認済み"
                if result["compatible"] and revision_ok
                else "更新停止（実機適合性または基板リビジョンが未確認・対象外）"
            )
            self.release_text.set(
                f"状態：{result['state']}\n"
                f"最新版：{result['version']}\n"
                f"対象：{result['hardware']['model']}\n"
                f"判定：{compatible}\n"
                f"Release：{result['release_url'] or 'URLなし'}"
            )
            self.status.set("Release情報を確認しました。")
        self.start_task("USB機器とGitHub Releaseを確認しています…", task, show)

    def download_update(self):
        info = self.last_device_info
        result = self.last_release_result
        if info is None or result is None:
            messagebox.showwarning("先に確認してください", "接続機器の現在版と最新版を比較してください。")
            return
        revision_ok = (
            info["hardware_model"] == result["hardware"]["model"]
            and info["hardware_revision"] is not None
            and karimono_update.revision_in_range(
                info["hardware_revision"],
                result["hardware"].get("revision_min") or "",
                result["hardware"].get("revision_max") or "",
            )
        )
        if not result["compatible"] or not revision_ok:
            messagebox.showwarning(
                "更新を停止しました",
                "実機適合性または基板リビジョンが未確認です。安全のためUF2の取得・書き込みを停止します。"
            )
            return
        if result["state"] != "更新あり":
            messagebox.showinfo("更新不要", "接続機器はすでに最新バージョンです。")
            return
        destination = Path(tempfile.gettempdir()) / ("karimono_firmware_" + result["version"] + ".uf2")

        def task():
            return karimono_update.download_verified(destination, info["hardware_revision"])

        def show(data):
            version, path, digest = data
            self.downloaded_update = {"version": version, "path": path, "sha256": digest}
            self.update_text.set(
                "取得・SHA-256検証完了：" + version + "\n"
                + str(path) + "\nSHA-256：" + digest
            )
            self.status.set("UF2を取得し、SHA-256を照合しました。")

        self.start_task("ReleaseからUF2を取得し、SHA-256を検証しています…", task, show)

    def write_update(self):
        update = self.downloaded_update
        if update is None:
            messagebox.showwarning("UF2未取得", "先に適合確認済みUF2をダウンロードしてください。")
            return
        drives = karimono_update.find_bootsel_drives()
        if not drives:
            if (
                self.last_device_info is None
                or self.last_device_info["hardware_model"] != karimono_update.HARDWARE_MODEL
                or not (self.last_device_info["capabilities"] & 0x0008)
            ):
                messagebox.showwarning(
                    "BOOTSELドライブが見つかりません",
                    "接続機器がソフトウェアBOOTSEL移行に対応していません。"
                    "BOOTSELボタンを押したままUSBを接続してください。"
                )
                return
            if messagebox.askyesno(
                "BOOTSELへ自動移行",
                "接続中のkarimonoへROM BOOTSEL移行要求を送信します。"
                "USB接続が一度切れ、RPI-RP2ドライブが表示されます。続行しますか？"
            ):
                self.start_task(
                    "karimonoをBOOTSELへ移行し、RPI-RP2ドライブを待っています…",
                    karimono_update.enter_bootsel_and_wait,
                    lambda _drive: self.write_update(),
                )
            return
        if len(drives) != 1:
            messagebox.showerror("書き込み先を特定できません", "RPI-RP2ドライブが複数見つかりました。1台だけ接続してください。")
            return
        drive = drives[0]
        if not messagebox.askyesno(
            "ファームウェアを書き込みます",
            "書き込み先：" + drive + "\n"
            + "ボリューム名：RPI-RP2\n"
            + "ファームウェア：" + update["version"] + "\n\n"
            + "SHA-256検証済みUF2を書き込みます。続行しますか？"
        ):
            return

        def task():
            return karimono_update.install_uf2_to_bootsel(
                update["path"], drive, update["sha256"]
            )

        def show(destination):
            self.update_text.set(
                "BOOTSELドライブへの書き込み完了：" + str(destination)
                + "\n機器が再起動したら通常USB接続に戻し、「更新後のバージョンを確認」を実行してください。"
            )
            self.status.set("UF2を書き込みました。再接続後のバージョン確認が必要です。")

        self.start_task("RPI-RP2ドライブへUF2を書き込んでいます…", task, show)

    def verify_update(self):
        update = self.downloaded_update
        if update is None:
            messagebox.showwarning("更新情報がありません", "更新ファイルを取得してから実行してください。")
            return

        def task():
            return karimono_update.read_device_info()

        def show(info):
            self.last_device_info = info
            self.show_device(info)
            expected = update["version"].lstrip("v")
            if info["firmware_version"] != expected:
                self.update_text.set(
                    "更新後の版が一致しません。期待：" + expected
                    + " / 実機：" + info["firmware_version"]
                )
                self.status.set("ファームウェアのバージョン確認に失敗しました。")
                return
            self.update_text.set("更新確認完了：" + info["firmware_version"])
            self.status.set("更新後のファームウェアバージョンを確認しました。")

        self.start_task("USB再接続後のファームウェア情報を確認しています…", task, show)

    def read_raw(self):
        key = self.selected_key()
        def show(value):
            self.raw_text.set(f"キーID {key} の現在値（9回測定の中央値）：{value}")
            self.status.set("ADC値を取得しました。")
        self.start_task(
            f"キーID {key} のADC値を測定しています…",
            self.board_task(lambda board: board.raw(key)),
            show,
        )

    def capture_rest(self):
        key = self.selected_key()
        def show(value):
            self.rest_value = value
            self.rest_text.set(f"解放位置：{value}")
            self.status.set("解放位置を記録しました。")
        self.start_task(
            f"キーID {key} の解放位置を測定しています…",
            self.board_task(lambda board: board.raw(key)),
            show,
        )

    def capture_bottom(self):
        key = self.selected_key()
        def show(value):
            self.bottom_value = value
            self.bottom_text.set(f"底打ち位置：{value}")
            self.status.set("底打ち位置を記録しました。")
        self.start_task(
            f"キーID {key} の底打ち位置を測定しています…",
            self.board_task(lambda board: board.raw(key)),
            show,
        )

    def apply_calibration(self):
        key = self.selected_key()
        if self.rest_value is None or self.bottom_value is None:
            messagebox.showwarning("校正値が不足しています", "解放位置と底打ち位置の両方を測定してください。")
            return
        if abs(self.rest_value - self.bottom_value) < 32:
            messagebox.showwarning("測定範囲が不足しています", "解放位置と底打ち位置のADC差が32未満です。測定し直してください。")
            return
        rest, bottom = self.rest_value, self.bottom_value

        def task(board):
            board.request(CMD_SET_CALIBRATION, key, rest, bottom)
            verify = board.request(CMD_GET_CALIBRATION, key)
            status = board.request(CMD_GET_STATUS)
            if get_u16(verify, 4) != rest or get_u16(verify, 6) != bottom:
                raise RuntimeError("校正値の読み戻し結果が一致しません")
            return get_u16(status, 4)

        def show(count):
            self.calibration_status.set(f"校正状態：設定済み（全47キー中 {count} キー）")
            self.status.set(
                f"キーID {key} の校正値をRAMに設定しました。電源を切ると失われます。"
            )
        self.start_task(
            f"キーID {key} の校正値を設定・照合しています…",
            self.board_task(task),
            show,
        )


    def update_wizard_controls(self):
        if self.busy:
            for button in self.action_buttons:
                button.configure(state="disabled")
            self.key_select.configure(state="disabled")
            return

        active = self.wizard_key is not None
        # ウィザード中は手動校正・Flash読込などの操作を止め、手順の混在を防ぐ。
        for button in self.action_buttons:
            button.configure(state="disabled" if active else "normal")
        self.wizard_start_button.configure(state="disabled" if active else "normal")
        self.wizard_rest_button.configure(
            state="normal" if active and self.wizard_state == "rest" else "disabled"
        )
        self.wizard_bottom_button.configure(
            state="normal" if active and self.wizard_state == "bottom" else "disabled"
        )
        self.wizard_cancel_button.configure(state="normal" if active else "disabled")
        self.key_select.configure(state="disabled" if active else "readonly")

    def start_calibration_wizard(self):
        if self.busy:
            return
        if not messagebox.askyesno(
            "47キー校正ウィザード",
            "キーID 0から46まで順番に校正します。各キーについて、解放位置と底打ち位置を測定してください。開始しますか？",
        ):
            return
        self.wizard_key = 0
        self.wizard_rest = None
        self.wizard_state = "rest"
        self.key_var.set(KEY_SELECTOR_VALUES[0])
        self.rest_value = None
        self.bottom_value = None
        self.rest_text.set("解放位置：未測定")
        self.bottom_text.set("底打ち位置：未測定")
        self.wizard_text.set("キーID 0 / 46：キーから手を離し、「解放位置を測定」を押してください。")
        self.status.set("47キー校正ウィザードを開始しました。")
        self.update_wizard_controls()

    def wizard_capture_rest(self):
        if self.wizard_key is None or self.wizard_state != "rest" or self.busy:
            return
        key = self.wizard_key

        def show(value):
            self.wizard_rest = value
            self.rest_value = value
            self.rest_text.set(f"解放位置：{value}")
            self.wizard_state = "bottom"
            self.wizard_text.set(
                f"キーID {key} / 46：解放位置={value}。キーを底まで押し、"
                "「底打ち位置を測定して登録」を押してください。"
            )
            self.status.set(f"キーID {key} の解放位置を記録しました。")
            self.update_wizard_controls()

        self.start_task(
            f"キーID {key} の解放位置を測定しています…",
            self.board_task(lambda board: board.raw(key)),
            show,
        )

    def wizard_capture_bottom(self):
        if self.wizard_key is None or self.wizard_state != "bottom" or self.busy:
            return
        key = self.wizard_key
        rest = self.wizard_rest
        if rest is None:
            self.wizard_state = "rest"
            self.update_wizard_controls()
            return

        def task(board):
            bottom = board.raw(key)
            if abs(rest - bottom) < 32:
                raise RuntimeError(
                    f"キーID {key} のADC差が32未満です。押し込み量と測定位置を確認し、再測定してください。"
                )
            board.request(CMD_SET_CALIBRATION, key, rest, bottom)
            verify = board.request(CMD_GET_CALIBRATION, key)
            if get_u16(verify, 4) != rest or get_u16(verify, 6) != bottom:
                raise RuntimeError(f"キーID {key} の校正値読み戻しが一致しません")
            status = board.request(CMD_GET_STATUS)
            return bottom, get_u16(status, 4)

        def show(result):
            bottom, count = result
            self.bottom_value = bottom
            self.bottom_text.set(f"底打ち位置：{bottom}")
            self.calibration_status.set(f"校正状態：設定済み（全47キー中 {count} キー）")
            if key == 46:
                self.wizard_key = None
                self.wizard_rest = None
                self.wizard_state = "complete"
                self.wizard_text.set("完了：47キーすべての校正値を設定しました。Flash保存は別途必要です。")
                self.status.set("47キーの校正値を設定し、読み戻し確認まで完了しました。")
                self.update_wizard_controls()
                if messagebox.askyesno(
                    "47キー校正完了",
                    "47キーすべての校正が完了しました。校正値を内蔵Flashへ保存しますか？",
                ):
                    self.save_settings(confirm=False)
                return

            self.wizard_key = key + 1
            self.wizard_rest = None
            self.wizard_state = "rest"
            self.key_var.set(KEY_SELECTOR_VALUES[self.wizard_key])
            self.rest_value = None
            self.bottom_value = None
            self.rest_text.set("解放位置：未測定")
            self.bottom_text.set("底打ち位置：未測定")
            self.wizard_text.set(
                f"キーID {self.wizard_key} / 46：キーから手を離し、「解放位置を測定」を押してください。"
            )
            self.status.set(f"キーID {key} の登録完了。次はキーID {self.wizard_key} です。")
            self.update_wizard_controls()

        self.start_task(
            f"キーID {key} の底打ち位置を測定・登録しています…",
            self.board_task(task),
            show,
        )

    def cancel_calibration_wizard(self):
        if self.busy:
            return
        self.wizard_key = None
        self.wizard_rest = None
        self.wizard_state = "cancelled"
        self.wizard_text.set("中止しました。途中まで設定した校正値はRAM上に残っています。")
        self.status.set("47キー校正ウィザードを中止しました。")
        self.update_wizard_controls()

    def save_settings(self, confirm=True):
        if confirm and not messagebox.askyesno(
            "校正値を保存",
            "現在の校正値を内蔵Flashへ保存します。保存領域を書き換えます。続行しますか？",
        ):
            return

        def task(board):
            board.request(CMD_SAVE_SETTINGS)
            status = board.request(CMD_GET_STATUS)
            return get_u16(status, 4)

        def show(count):
            self.calibration_status.set(f"Flash保存完了：校正済み {count} / 47 キー")
            self.status.set("Flashへの保存要求が成功しました。電源断後の復元は実機で確認してください。")

        self.start_task(
            "校正値をFlashへ保存しています…",
            self.board_task(task),
            show,
        )

    def load_settings(self):
        if not messagebox.askyesno(
            "校正値を読み込み",
            "Flashに保存されている校正値で、現在のRAM上の校正値を置き換えます。続行しますか？",
        ):
            return

        def task(board):
            board.request(CMD_LOAD_SETTINGS)
            status = board.request(CMD_GET_STATUS)
            return get_u16(status, 4)

        def show(count):
            self.calibration_status.set(f"Flash読み込み完了：校正済み {count} / 47 キー")
            self.status.set("Flashから校正値を読み込みました。")

        self.start_task(
            "Flashから校正値を読み込んでいます…",
            self.board_task(task),
            show,
        )

    def poll_results(self):
        try:
            while True:
                ok, value, callback = self.results.get_nowait()
                self.busy = False
                for button in self.action_buttons:
                    button.configure(state="normal")
                if ok:
                    callback(value)
                else:
                    self.status.set("処理を完了できませんでした。")
                    messagebox.showerror("karimono PCツール", value)
                self.update_wizard_controls()
        except queue.Empty:
            pass
        self.root.after(100, self.poll_results)


def main():
    root = tk.Tk()
    KarimonoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
