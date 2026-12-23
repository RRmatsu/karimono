// karimono 9-key MX 1U mechanical clearance envelope
// 目的: 19.05 mmピッチの3x3配置で、キーキャップ外形包絡を可視化する。
// 注意: 実キーキャップの曲面・裾・内側リブ・ステム・傾き公差を再現した製品CADではない。
// OpenSCADで開き、F5プレビュー / F6レンダリングできる。

$fn = 48;

// 設計パラメータ（mm）
pitch = 19.05;
cap_xy = 18.20;       // 公開DSA 1U STEPのREADME記載底面寸法。特定市販品の保証値ではない
conservative_xy = 18.50; // 追加の保守包絡。実物の寸法ではない
show_conservative_envelope = true; // 18.50 mmの保守包絡を重ねて表示
cap_height = 10.0;    // 表示用仮値。採用品の高さではない
switch_xy = [15.40, 15.10]; // KS-20U外形図の平面寸法
switch_height = 11.10; // メーカー図面の側面寸法を参考表示。基準面の解釈要確認
plate_z = 0;
show_switches = true;
show_pitch_grid = true;
show_keycaps = true;
show_worst_case_pair = false; // trueで隣接2キーを互いに傾けた簡易ケースを表示
pair_tilt_deg = 1.0; // 感度確認用。KS-20Uの実測許容角ではない

// 中央キーを原点とし、3x3の全キーを配置
module cap_envelope() {
    // 四角い直方体で外形包絡を表す。角Rや上面形状は未再現。
    color([0.15, 0.55, 0.95, 0.35])
        translate([-cap_xy/2, -cap_xy/2, plate_z + switch_height])
            cube([cap_xy, cap_xy, cap_height]);
}

module conservative_cap_envelope() {
    color([0.95, 0.75, 0.10, 0.18])
        translate([-conservative_xy/2, -conservative_xy/2, plate_z + switch_height])
            cube([conservative_xy, conservative_xy, cap_height]);
}

module switch_envelope() {
    color([0.95, 0.55, 0.12, 1.0])
        translate([-switch_xy[0]/2, -switch_xy[1]/2, plate_z])
            cube([switch_xy[0], switch_xy[1], switch_height]);
}

module key_position(ix, iy) {
    translate([ix*pitch, iy*pitch, 0]) {
        if (show_switches) switch_envelope();
        if (show_keycaps) cap_envelope();
        if (show_keycaps && show_conservative_envelope) conservative_cap_envelope();
    }
}

for (ix = [-1:1])
    for (iy = [-1:1])
        key_position(ix, iy);

// ピッチ中心線（XY平面）
if (show_pitch_grid) {
    color([0.2, 0.2, 0.2, 0.35])
    for (i = [-1:1]) {
        translate([i*pitch, -pitch*1.15, plate_z-0.05])
            cube([0.15, pitch*2.3, 0.05]);
        translate([-pitch*1.15, i*pitch, plate_z-0.05])
            cube([pitch*2.3, 0.15, 0.05]);
    }
}

// 寸法確認用の注記用ダミー（形状のみ）
// 公開DSA 1U底面 18.20 mm / ピッチ 19.05 mm → 静止時隙間 0.85 mm
// 保守包絡 18.50 mm / ピッチ 19.05 mm → 静止時隙間 0.55 mm
// どちらも矩形包絡。STEP実形状の傾斜掃引や嵌合判定は未実施。


// 隣接2キーの最悪方向傾斜ケース。
// 左キーは右向き、右キーは左向きに傾ける。
// これは傾き角に対する単純包絡の可視化であり、実スイッチの傾斜機構ではない。
module tilted_cap(x, angle) {
    translate([x, 0, plate_z + switch_height])
        rotate([0, angle, 0])
            translate([-cap_xy/2, -cap_xy/2, 0])
                color([0.9, 0.15, 0.15, 0.45])
                    cube([cap_xy, cap_xy, cap_height]);
}

if (show_worst_case_pair) {
    // 既定の3x3表示と重なるため、ペア確認時はshow_switches/show_keycapsをfalseにする。
    tilted_cap(0, pair_tilt_deg);
    tilted_cap(pitch, -pair_tilt_deg);
}
