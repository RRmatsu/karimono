#!/usr/bin/env python3
"""karimono USB HID 校正ツール（開発用VID/PID 0xCAFE:0x4010）。"""

import argparse
import statistics
import sys
import time

import hid

VID = 0xCAFE
PID = 0x4010
REPORT_ID = 2
REPORT_SIZE = 64

CMD_GET_INFO = 0x01
CMD_GET_RAW = 0x02
CMD_SET_CALIBRATION = 0x03
CMD_GET_CALIBRATION = 0x04
CMD_SAVE_SETTINGS = 0x05
CMD_LOAD_SETTINGS = 0x06
CMD_GET_STATUS = 0x07
CMD_GET_RT_CONFIG = 0x08
CMD_SET_RT_CONFIG = 0x09
CMD_ENTER_BOOTSEL = 0x0A
CMD_GET_KEYMAP = 0x0B
CMD_SET_KEYMAP = 0x0C

STATUS_NAMES = {
    0: "成功",
    1: "不明なコマンド",
    2: "キー番号が不正",
    3: "校正値が不正",
    4: "未校正",
    5: "Flash保存・読み込み失敗または保存データなし",
    6: "処理中",
    7: "センサー未準備",
}


def put_u16(buf, offset, value):
    buf[offset] = value & 0xFF
    buf[offset + 1] = (value >> 8) & 0xFF


def get_u16(buf, offset):
    return buf[offset] | (buf[offset + 1] << 8)


class Karimono:
    def __init__(self):
        self.device = hid.device()
        self.device.open(VID, PID)
        self.sequence = 0

    def close(self):
        self.device.close()

    def request(self, command, key=0xFF, value1=0, value2=0):
        payload = bytearray(REPORT_SIZE)
        payload[0] = command
        payload[2] = self.sequence & 0xFF
        payload[3] = key
        put_u16(payload, 4, value1)
        put_u16(payload, 6, value2)
        self.sequence += 1

        # hidapiでは先頭にReport IDを付けて送信する。
        written = self.device.send_feature_report(bytes([REPORT_ID]) + payload)
        if written < REPORT_SIZE + 1:
            raise RuntimeError(f"Feature Report送信長が不正です: {written}")

        response = self.device.get_feature_report(REPORT_ID, REPORT_SIZE + 1)
        if response is None or len(response) < REPORT_SIZE + 1:
            raise RuntimeError("Feature Report応答を取得できません")
        data = response[1:1 + REPORT_SIZE]
        if data[2] != payload[2]:
            raise RuntimeError("応答の連番が要求と一致しません")
        if data[1] != 0:
            raise RuntimeError(f"デバイス応答: {STATUS_NAMES.get(data[1], hex(data[1]))}")
        return data

    def get_rt_config(self, key):
        if not 0 <= key < 47:
            raise ValueError("キーIDは0〜46で指定してください")
        response = self.request(CMD_GET_RT_CONFIG, key)
        return {
            "actuation": get_u16(response, 4),
            "release": get_u16(response, 6),
            "rapid_trigger": get_u16(response, 8),
            "enabled": bool(response[10] & 1),
        }

    def set_rt_config(self, key, actuation, release, rapid_trigger, enabled):
        if not 0 <= key < 47:
            raise ValueError("キーIDは0〜46で指定してください")
        if not 1 <= actuation <= 1000:
            raise ValueError("作動点は1〜1000で指定してください")
        if not 0 <= release < actuation:
            raise ValueError("固定リセット点は0以上かつ作動点未満で指定してください")
        if not 1 <= rapid_trigger <= 1000:
            raise ValueError("Rapid Trigger幅は1〜1000で指定してください")

        payload = bytearray(REPORT_SIZE)
        payload[0] = CMD_SET_RT_CONFIG
        payload[2] = self.sequence & 0xFF
        payload[3] = key
        put_u16(payload, 4, actuation)
        put_u16(payload, 6, release)
        put_u16(payload, 8, rapid_trigger)
        payload[10] = 1 if enabled else 0
        self.sequence += 1
        written = self.device.send_feature_report(bytes([REPORT_ID]) + payload)
        if written < REPORT_SIZE + 1:
            raise RuntimeError(f"Feature Report送信長が不正です: {written}")
        response = self.device.get_feature_report(REPORT_ID, REPORT_SIZE + 1)
        if response is None or len(response) < REPORT_SIZE + 1:
            raise RuntimeError("Feature Report応答を取得できません")
        data = response[1:1 + REPORT_SIZE]
        if data[2] != payload[2]:
            raise RuntimeError("応答の連番が要求と一致しません")
        if data[1] != 0:
            raise RuntimeError(f"Rapid Trigger設定に失敗しました（状態コード: {data[1]}）")
        actual = self.get_rt_config(key)
        expected = {
            "actuation": actuation,
            "release": release,
            "rapid_trigger": rapid_trigger,
            "enabled": bool(enabled),
        }
        if actual != expected:
            raise RuntimeError(f"Rapid Trigger設定の読み戻しが一致しません: {actual}")
        return actual

    def get_keymap(self, key):
        if not 0 <= key < 47:
            raise ValueError("キーIDは0〜46で指定してください")
        response = self.request(CMD_GET_KEYMAP, key)
        return {"usage": response[4], "modifier": response[6]}

    def set_keymap(self, key, usage, modifier):
        if not 0 <= key < 47:
            raise ValueError("キーIDは0〜46で指定してください")
        if usage != 0 and not 0x04 <= usage <= 0x73:
            raise ValueError("HIDキーコードは未割当0または0x04〜0x73で指定してください")
        if not 0 <= modifier <= 0xFF:
            raise ValueError("修飾キーは0〜255で指定してください")
        self.request(CMD_SET_KEYMAP, key, usage, modifier)
        actual = self.get_keymap(key)
        expected = {"usage": usage, "modifier": modifier}
        if actual != expected:
            raise RuntimeError("キーマップ設定の読み戻しが一致しません: " + str(actual))
        return actual

    def raw(self, key, samples=9):
        values = []
        for _ in range(samples):
            response = self.request(CMD_GET_RAW, key)
            values.append(get_u16(response, 4))
            time.sleep(0.01)
        return int(statistics.median(values))

    def calibrate_all(self):
        info = self.request(CMD_GET_INFO)
        key_count = get_u16(info, 6)
        print(f"校正対象キー数: {key_count}")
        if key_count != 47:
            raise RuntimeError("想定しているキー数47と一致しません")

        for key in range(key_count):
            input(f"キーID {key}: キーから手を離してEnterを押してください。")
            rest = self.raw(key)
            input(f"キーID {key}: キーを底まで押したままEnterを押してください。")
            bottom = self.raw(key)
            span = abs(rest - bottom)
            if span < 32:
                print(f"  校正失敗: ADC差が小さすぎます（{span}）。このキーは未登録です。")
                continue
            self.request(CMD_SET_CALIBRATION, key, rest, bottom)
            check = self.request(CMD_GET_CALIBRATION, key)
            if get_u16(check, 4) != rest or get_u16(check, 6) != bottom:
                raise RuntimeError(f"キーID {key} の読み戻し値が一致しません")
            print(f"  登録完了: 解放={rest}, 底打ち={bottom}")

        status = self.request(CMD_GET_STATUS)
        print(f"校正済み: {get_u16(status, 4)} / {key_count}")
        print("校正値はRAM上に設定されています。保存する場合は別途 save コマンドを実行してください。")


def main():
    parser = argparse.ArgumentParser(description="karimono センサー校正")
    parser.add_argument("command", choices=["info", "status", "raw", "calibrate", "save", "load"])
    parser.add_argument("--key", type=int, help="キーID（0〜46）")
    args = parser.parse_args()

    try:
        board = Karimono()
    except Exception as exc:
        print(f"karimonoを開けません: {exc}", file=sys.stderr)
        print("USB接続、開発用VID/PID、HIDアクセス権限を確認してください。", file=sys.stderr)
        return 1

    try:
        if args.command == "info":
            r = board.request(CMD_GET_INFO)
            print(f"プロトコル値: 0x{get_u16(r, 4):04X}")
            print(f"キー数: {get_u16(r, 6)}")
            print(f"機能フラグ: 0x{get_u16(r, 8):04X}")
        elif args.command == "status":
            r = board.request(CMD_GET_STATUS)
            print(f"校正済みキー数: {get_u16(r, 4)}")
            print(f"センサー電源: {'ON' if get_u16(r, 6) else 'OFF'}")
        elif args.command == "raw":
            if args.key is None or not 0 <= args.key < 47:
                parser.error("rawコマンドには --key 0〜46 が必要です")
            print(f"キーID {args.key}: ADC中央値={board.raw(args.key)}")
        elif args.command == "calibrate":
            board.calibrate_all()
        elif args.command == "save":
            board.request(CMD_SAVE_SETTINGS)
            print("校正値をFlashへ保存しました。")
        else:
            board.request(CMD_LOAD_SETTINGS)
            status = board.request(CMD_GET_STATUS)
            print(f"Flashから校正値を読み込みました。校正済みキー数: {get_u16(status, 4)}")
    finally:
        board.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
