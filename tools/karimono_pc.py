#!/usr/bin/env python3
"""karimono Windows向けPCツール GUI初期版。

USB機器情報、Release確認、キーごとのセンサー校正を行う。
Flashへの保存とファームウェア書き込みは未実装。
"""

import queue
import threading
import tkinter as tk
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
        self.action_buttons = []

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

        self.status = tk.StringVar(value="USBケーブルでkarimonoを接続してください。")
        ttk.Label(outer, textvariable=self.status, wraplength=700).pack(
            anchor="w", pady=(10, 4)
        )
        ttk.Label(
            outer,
            text="注意：校正値は「Flashへ保存」を実行するまでRAM上のみです。"
                 "Flash保存後も実機での電源断・再起動確認が必要です。ファームウェア書き込みは未実装です。",
            wraplength=700,
        ).pack(anchor="w")

        self.root.after(100, self.poll_results)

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

    def build_calibration_tab(self, parent):
        ttk.Label(
            parent,
            text="各キーについて、解放位置と底打ち位置を測定して校正値を設定します。",
            wraplength=680,
        ).pack(anchor="w", pady=(0, 12))

        selector = ttk.Frame(parent)
        selector.pack(fill="x", pady=(0, 12))
        ttk.Label(selector, text="キーID：").pack(side="left")
        self.key_var = tk.StringVar(value="0")
        self.key_select = ttk.Combobox(
            selector, textvariable=self.key_var,
            values=[str(i) for i in range(47)], state="readonly", width=8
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

        self.calibration_status = tk.StringVar(value="校正状態：未取得")
        ttk.Label(parent, textvariable=self.calibration_status).pack(anchor="w")

    def selected_key(self):
        try:
            key = int(self.key_var.get())
        except ValueError as exc:
            raise RuntimeError("キーIDを選択してください") from exc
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
            self.show_device(info)
            self.status.set("USB機器情報を取得しました。")
        self.start_task("USB機器情報を取得しています…", karimono_update.read_device_info, show)

    def check_release(self):
        def task():
            info = karimono_update.read_device_info()
            result = karimono_update.check_release(info["firmware_version"])
            return info, result

        def show(data):
            info, result = data
            self.show_device(info)
            compatible = "更新適合性確認済み" if result["compatible"] else "更新停止（実機適合性／基板リビジョン未確認）"
            self.release_text.set(
                f"状態：{result['state']}\n"
                f"最新版：{result['version']}\n"
                f"対象：{result['hardware']['model']}\n"
                f"判定：{compatible}\n"
                f"Release：{result['release_url'] or 'URLなし'}"
            )
            self.status.set("Release情報を確認しました。")
        self.start_task("USB機器とGitHub Releaseを確認しています…", task, show)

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


    def save_settings(self):
        if not messagebox.askyesno(
            "校正値を保存",
            "現在の47キー分の校正値を内蔵Flashへ保存します。保存領域を書き換えます。続行しますか？",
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
        except queue.Empty:
            pass
        self.root.after(100, self.poll_results)


def main():
    root = tk.Tk()
    KarimonoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
