#!/usr/bin/env python3
"""karimono Windows向けPCツール GUI初期版。

USB機器情報の表示とGitHub安定版Releaseの確認を行う。
ファームウェアの書き込み・BOOTSEL移行は実行しない。
"""

import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import karimono_update


class KarimonoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("karimono PCツール")
        self.root.geometry("560x430")
        self.root.minsize(480, 360)
        self.results = queue.Queue()
        self.busy = False

        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="karimono PCツール", font=("", 18, "bold")).pack(anchor="w")
        ttk.Label(
            frame,
            text="機器情報の確認とファームウェア更新情報の取得を行います。",
            wraplength=500,
        ).pack(anchor="w", pady=(4, 14))

        device = ttk.LabelFrame(frame, text="接続機器", padding=12)
        device.pack(fill="x", pady=(0, 10))
        self.device_text = tk.StringVar(value="未取得")
        ttk.Label(device, textvariable=self.device_text, justify="left").pack(anchor="w")
        self.device_button = ttk.Button(
            device, text="USB機器情報を読み取る", command=self.read_device
        )
        self.device_button.pack(anchor="e", pady=(8, 0))

        release = ttk.LabelFrame(frame, text="ファームウェア", padding=12)
        release.pack(fill="x", pady=(0, 10))
        self.release_text = tk.StringVar(value="未確認")
        ttk.Label(release, textvariable=self.release_text, justify="left").pack(anchor="w")
        self.check_button = ttk.Button(
            release, text="接続機器の現在版と最新版を比較", command=self.check_release
        )
        self.check_button.pack(anchor="e", pady=(8, 0))

        self.status = tk.StringVar(value="USBケーブルでkarimonoを接続してください。")
        ttk.Label(frame, textvariable=self.status, wraplength=500).pack(
            anchor="w", pady=(6, 8)
        )
        ttk.Label(
            frame,
            text="注意：この初期版は情報取得のみです。UF2の書き込みや設定保存は行いません。"
                 "基板適合性が未確認のファームウェアは更新できません。",
            wraplength=500,
        ).pack(anchor="w")

        self.root.after(100, self.poll_results)

    def start_task(self, label, function, success):
        if self.busy:
            return
        self.busy = True
        self.device_button.configure(state="disabled")
        self.check_button.configure(state="disabled")
        self.status.set(label)

        def worker():
            try:
                self.results.put((True, function(), success))
            except Exception as exc:  # UIへ安全にエラーを渡す
                self.results.put((False, str(exc), None))

        threading.Thread(target=worker, daemon=True).start()

    def read_device(self):
        def show(info):
            revision = info["hardware_revision"] or "未確定"
            self.device_text.set(
                f"機種：{info['hardware_model']}\n"
                f"ファームウェア：{info['firmware_version']}\n"
                f"基板リビジョン：{revision}\n"
                f"キー数：{info['key_count']}\n"
                f"USB VID/PID：{info['vid']:04X}:{info['pid']:04X}"
            )
            self.status.set("USB機器情報を取得しました。")
        self.start_task("USB機器情報を取得しています…", karimono_update.read_device_info, show)

    def check_release(self):
        def task():
            info = karimono_update.read_device_info()
            result = karimono_update.check_release(info["firmware_version"])
            return info, result

        def show(data):
            info, result = data
            revision = info["hardware_revision"] or "未確定"
            self.device_text.set(
                f"機種：{info['hardware_model']}\n"
                f"ファームウェア：{info['firmware_version']}\n"
                f"基板リビジョン：{revision}\n"
                f"キー数：{info['key_count']}\n"
                f"USB VID/PID：{info['vid']:04X}:{info['pid']:04X}"
            )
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

    def poll_results(self):
        try:
            while True:
                ok, value, callback = self.results.get_nowait()
                self.busy = False
                self.device_button.configure(state="normal")
                self.check_button.configure(state="normal")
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
