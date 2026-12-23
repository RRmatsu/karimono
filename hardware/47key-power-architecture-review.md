# 47キー版 電源方式の再設計検討

更新日: 2026-12-23  
対象: 47キー版 USB-C bus-powered 構成  
状態: 降圧方式を第一候補として評価中。部品・回路・PCBは未確定。

## 1. 結論

従来のNCP1117ST33T3G（5V→3.3V LDO）を47キー版の標準電源として採用しない。DRV5055-Q1 Rev.Eの最大電流10mA/個を使うと、Hallセンサー47個だけで470mAとなり、5Vから3.3VへのLDO損失は次の通り。

- センサー電流: 47 × 10mA = 470mA
- LDO損失: (5.0V - 3.3V) × 0.470A = 0.799W
- onsemi NCP1117 SOT-223の最小サイズパッド条件の熱抵抗: 160°C/W
- 単純な接合部温度上昇目安: 0.799W × 160°C/W = 約128°C
- 周囲温度25°C、最大接合温度150°Cと仮定した最小パッド条件の許容損失: (150-25)/160 = 約0.781W
- Hallセンサーだけの0.799Wが上記0.781Wを超える。周囲温度40°Cなら許容損失は約0.688Wまで下がる

この温度上昇はセンサー負荷だけの計算であり、RP2040、Flash、MUX、その他の3.3V負荷は含まない。実際の基板銅箔で熱抵抗は変わるが、熱設計の根拠がない状態でLDOを採用しない。

## 2. 降圧方式の第一候補

| 項目 | 暫定候補 |
|---|---|
| IC | TI TPS62162DSGR |
| 出力 | 固定3.3V |
| 入力範囲 | 3～17V |
| 定格出力電流 | 最大1A |
| パッケージ | 8ピンWSON、2mm×2mm |
| スイッチング周波数 | 代表2.25MHz |
| 状態 | 評価候補。最終選定・採用承認前 |

TI製品ページでTPS62162はActive、3～17V入力、3.3V固定品、最大1A出力として掲載されている。注文型番TPS62162DSGRもActiveとして確認した。WSON露出パッドの実装、放熱、組立性を基板設計で確認する。

## 3. TPS62162の外付け部品初期条件

TIデータシートの推奨・検証済み組合せを初期値とする。実装部品の型番はDCバイアス、許容差、定格電流、温度上昇を確認してから確定する。

| 部品 | 初期条件 | 備考 |
|---|---|---|
| L1 | 3.3µH | USB 5Vの低入力電圧条件を踏まえた暫定優先候補。Coilcraft XFL3012-332MECをBOMに記載。電流・熱・実装検証前につき未確定 |
| CIN | 10µF以上 | 0805、25VのTI例。VIN-PGND直近 |
| COUT | 22µF | 6.3V以上、X5R/X7R。実効容量を確認 |
| FB | 固定3.3V版では内部設定 | FBをAGNDへ接続することを推奨 |
| PG | オープンドレイン | 必要に応じてRP2040へ電源安定通知 |
| EN | 起動制御 | USB VBUSからの初期起動・低電圧時の挙動を設計する |

インダクタは飽和電流に約20%の余裕を設ける。旧BOM候補のTDK VLF3012ST-2R2M1R4は生産中止で、最終出荷は2019年9月30日。TDKの推奨代替候補はVLS3012CX-2R2M-1だが、TDKは互換性を保証していない。代替候補は2.2µH ±20%、L変化による定格電流最大1.7A（30%低下）、温度上昇による定格電流最大2.55A（40°C上昇）、直流抵抗最大74mΩ。旧品と外形幅・推奨ランドパターンが異なるため、旧フットプリントをそのまま流用しない。TPS62162の5V→3.3V、最大負荷、インダクタ電流リップル、ピーク電流を計算し、実装温度を確認してから確定する。コンデンサはDCバイアス後の実効容量で選定する。レイアウトはTIの推奨に従い、入力コンデンサ・IC・インダクタの高di/dtループを最小化する。

### TPS62162の熱条件（データシート値）

TIデータシートRev.EのWSON-8（DSG）熱特性は、JEDEC基板条件でθJA=61.8°C/W、θJB=15.5°C/W、θJC(bottom)=8.6°C/W。推奨動作接合温度範囲は-40～125°Cで、過熱シャットダウンの代表しきい値160°Cを通常運転の設計目標にしてはならない。露出サーマルパッドはAGNDへ接続し、放熱と機械的信頼性のため必ずはんだ付けする。

θJAは規定試験基板での値であり、実際のPCB銅箔面積・層構成・サーマルビア・周囲部品・筐体内温度で変化する。したがって「61.8°C/W」を実基板へそのまま適用して合否を断定しない。さらに、Buck全体の変換損失をすべてIC単体の損失と見なして接合温度を計算することもできない。IC内部損失とインダクタ損失を分け、実基板の熱測定または妥当な熱解析で確認する。

TIのシステム例Figure 35はTPS62162で3.3V/1A、2.2µH、10µF入力、22µF出力を示す。一方、同データシートは入力電圧が低い条件で最大出力電流を確保するには3.3µHを推奨している。USB 5V入力は17V上限に対して低い側なので、2.2µHを無条件に確定せず、3.3µH候補を優先して電流リップル・ピーク電流・過渡応答・効率を比較する。TIの推奨インダクタ一覧にもCoilcraft XFL3012-332MEC（3.3µH）が掲載されている。メーカー公表値はIsat 1.4A（30%インダクタンス低下）、Irms 1.6A（40°C温度上昇）、DCR最大0.13Ω。TIの計算式による最大負荷・最小インダクタンスでのピーク電流と20%余裕を確認し、熱条件も評価してから採否を決める。TDK VLS3012CX-3R3M-1も比較候補だが、L変化定格最大1.39AでCoilcraft候補より飽和電流余裕が小さい。LC安定性表は公称値とインダクタンス/容量の±20%変動を前提としているため、DCバイアス後の実効容量とインダクタの直流重畳特性で確認する。

#### 5V入力でのインダクタ電流リップル概算

TIデータシートの式 `ΔIL = VOUT × (1 − VOUT/VIN) / (Lmin × fSW)` を使い、VIN=5.0V、VOUT=3.3V、fSW=2.25MHz（代表値）、インダクタ公差-20%で比較する。

| 公称インダクタンス | 計算に使う最小L | ΔIL（peak-to-peak） | IOUT=614mA時のピーク | IOUT=682mA時のピーク | IOUT=1A時のピーク |
|---:|---:|---:|---:|---:|---:|
| 2.2µH | 1.76µH | 約0.283A | 約0.756A | 約0.824A | 約1.142A |
| 3.3µH | 2.64µH | 約0.189A | 約0.709A | 約0.777A | 約1.095A |

614mAと682mAは、それぞれUSB入力450mA・500mA、効率90%という仮定から得た3.3V側換算値であり、実測値ではない。TI推奨の飽和電流20%余裕をピーク電流に適用すると、3.3µH案の必要値は614mA負荷で約0.85A、682mA負荷で約0.93A、1A負荷で約1.31A。Coilcraft XFL3012-332MECのIsatは1.4A（30%低下）なので、電源予算上の想定負荷では余裕がある一方、ICの1A全出力能力を使い切る条件では余裕が小さい。したがって本機の実負荷・最小VIN・実際のfSW・温度・過渡ピークで再確認し、1A連続出力を保証できるとまでは判定しない。

この計算は代表周波数・公称VINでの一次比較である。TPS6216xの実スイッチング周波数は入力条件で変化し、実効Lも直流重畳と温度で変わるため、最終設計ではデータシート条件を使った再計算と波形測定が必要。

## 4. USB入力電流の概算枠

USB 2.0 bus-powered機器は構成前100mA以内、構成後も申告・許可された電流上限を超えないこと。47キー版では構成完了後にセンサー電源を有効化するシーケンスを維持する。

TI TPS6216xデータシートRev.EのFigure 12（VOUT=3.3V、VIN=5V）では、出力電流100～300mA付近で効率は概ね92～93%に達し、より大きい負荷では低下する曲線が示されている。今回の47キー負荷点における正確な効率はグラフから断定せず、初期電力予算では90%を保守的な仮定として使用する。実装部品・温度・入力電圧・負荷過渡を含む実測で置き換える。

USB 5V・500mAを最大入力枠としたとき、変換効率90%の仮定では3.3V側に使える電力は2.25W、電流は約682mA。Hallセンサー最大470mAを差し引くと、MCU・Flash・MUX・その他に残るのは約212mA。

設計目標としてUSB入力電流450mA以下を仮置きし、変換効率90%なら3.3V側の総電流は約614mA、Hallセンサー分を差し引いた残りは約144mAとなる。これは効率を仮定した机上値であり、合格判定には使わない。実際の効率・MCU負荷・起動時ピークを測定する。

## 5. 3.3V負荷の暫定内訳

| 負荷 | 最大見積り | 状態 |
|---|---:|---|
| DRV5055 ×47 | 470mA | TIデータシート値に基づく |
| CD74HC4067 ×3 | 未確定 | データシートの電源電流・入力状態を確認 |
| RP2040 | 未確定 | 実動作クロック・USB・ADC・GPIO条件で評価 |
| QSPI Flash | 未確定 | 型番・動作周波数・読み出し条件で評価 |
| その他 | 未確定 | ESD、LED、プルアップ等を含めて確認 |

3.3Vレール総電流を確定するまで、TPS62162の1A定格に対して十分な余裕があるとは判定しない。USB入力側の電流制限・電圧降下も同時に確認する。


## 5.1. データシートから追加した負荷

| 負荷 | 動作条件 | 電流の扱い | 3.3V側の予算 |
|---|---|---|---:|
| CD74HC4067 ×3 | HC版、3.3V動作 | TI Rev.Dの静止電流最大値160µA/個（全温度条件の保守値として採用。実際の3.3V条件は実測で確認） | 0.48mA |
| W25Q128JV ×1 | Quad Read 104MHz | Winbondデータシート最大20mA | 20mA |
| W25Q128JV ×1 | Page Program | Winbondデータシート最大25mA。読み出しと同時加算せず、別の動作状態として扱う | 25mA |
| RP2040 ×1 | 125MHz級、USB・ADC・GPIO・QSPI動作 | 固定の単一最大電流値として扱わない。クロック、処理率、I/O負荷、USB状態で変化するため、実ファームウェアで測定する | 未確定 |

CD74HC4067の160µA/個はTIデータシートの全温度範囲の最大値を使った暫定上限であり、入力切替による動的消費電流やアナログ信号負荷は別途評価する。W25Q128JVの20mA読み出し・25mA書込みは同一時刻に足し合わせる値ではなく、モード別の負荷である。


### RP2040のデータシート測定例

Raspberry Pi公式RP2040データシート Rev. 2025-02-20の5.7節には、典型的なソフトウェア使用例での平均電流測定がある。例としてPopcorn（48MHz）ではDVDDがtyp 10.9mA / max平均16.6mA、IOVDDがtyp 24.8mA / max平均35.5mA。BOOTSEL ActiveではDVDD typ 9.4mA / max平均14.7mA、IOVDD typ 1.2mA / max平均4.3mA、USB_VDD typ 1.4mA / max平均2.0mA。

この表は本機の125MHz・USB HID・47センサー走査ファームウェアの測定値ではない。DVDD、IOVDD、USB_VDDは別の電源端子で測定された値であり、3.3V入力電流を見積もる際は電源接続構成を踏まえて扱う。電源設計の参考値として記録し、実際のファームウェアと実装基板で各電源入力電流・USB VBUS入力電流を測定する。

### RP2040の電源レールと3.3V入力電流の扱い

本機のように単一3.3V電源を使う構成では、RP2040のIOVDD、USB_VDD、ADC_AVDD、VREG_VINを3.3V_MAINへ接続し、DVDDはRP2040内蔵レギュレーターで生成する構成が基本となる。したがって、DVDDは外部3.3Vレールへ直接つながる独立負荷ではない。DVDDの電流を3.3V電流へ換算するときは、VREG_VIN側の内蔵リニアレギュレーター入力電流として概ね同程度の電流が流れることを考慮する。電力（mW）を単純に同じ値として扱うのではなく、電圧と電流を区別する。

単一3.3V電源での外部入力電流の概念式は次のとおり。VREG_VIN入力電流はDVDD負荷電流にレギュレーター自身の消費分を加えた近似値であり、ADC_AVDDの電流も別途必要となる。

`I_3V3_MAIN ≈ I_IOVDD + I_USB_VDD + I_ADC_AVDD + I_VREG_VIN`

`I_VREG_VIN ≈ I_DVDD + I_REGULATOR`

Popcorn（48MHz）の表にある最大平均値を使うと、DVDD 16.6mAとIOVDD 35.5mAから、既知部分だけで約52.1mAとなる。ただしADC_AVDDとレギュレーター自身の消費分はこの概算に含まれず、PopcornではUSB_VDD欄が「-」でありUSB PHY動作時の値でもない。したがって52.1mAは本機の125MHz USB HID動作の上限値でも完成したRP2040電流値でもない。

BOOTSEL ActiveのDVDD 14.7mA、IOVDD 4.3mA、USB_VDD 2.0mAも別の動作例であり、Popcornの値と混ぜて一つの最悪値を作らない。現段階ではRP2040の3.3V入力電流を確定できない。ADC_AVDD、USB_VDD、VREG_VINを含む各レールを実装基板で個別に測定するか、3.3V_MAINのRP2040枝全体を分離して測定する必要がある。

この整理により、USB入力450mA目標の残余枠123.5mAは「RP2040とその他に使えることが確認済みの余裕」ではなく、RP2040を含む未確定負荷に残された机上枠にすぎない。125MHz USB HIDの実測値が得られるまで、電源設計の成立判定には使わない。

### USB入力450mA目標の残余枠（効率90%の仮定）

- 3.3V側総電流の換算値: 約614mA
- Hallセンサー最大: 470mA
- MUX 3個: 0.48mA
- Flash読み出し最大: 20mA
- 上記差引後、RP2040・その他回路に残る値: 約123.5mA
- Flash書込み最大25mAを使う別状態では、RP2040・その他に残る値: 約118.5mA

これは電源設計の合格値ではない。90%効率の仮定、Hall最大電流、Flashのモード別最大値を組み合わせた予算枠であり、TPS62162の実効率、RP2040の実測、GPIO負荷、PTC・ケーブル電圧降下、起動過渡を含めた最終測定が必要。

## 6. 47キー版の暫定電源ブロック

USB-C VBUS → PTC/過電流保護 → TPS62162 3.3V Buck → +3V3_MAIN  
+3V3_MAIN → RP2040 / QSPI Flash  
+3V3_MAIN → TPS22918 load switch → +3V3_SENSOR → DRV5055 ×47 / CD74HC4067 ×3

TPS22918はセンサー側をUSB列挙完了後に投入する用途の候補。Buck自体はUSB接続後にRP2040を起動するため先に動作させる。TPS22918とBuckの起動順、PG、GPIO初期状態、逆流・出力放電の挙動を回路図とファームウェアで検証する。

## 7. 未完了の検証と設計ゲート

1. TPS62162の5V入力・3.3V出力・実負荷に対する効率曲線と温度を確認する。
2. RP2040、Flash、MUXの最大電流をデータシート条件と実機測定で確定する。
3. USB 5V入力電流を通常動作・全センサー起動・全キー連続走査・USB列挙前後で測定する。
4. VBUS最小条件、ケーブル・コネクタ・PTCの電圧降下を確認する。
5. 3.3VリップルがADC/Hallセンサーの測定値へ与える影響を確認する。必要ならアナログ電源フィルタを別途評価する。
6. TPS62162の熱設計、WSON露出パッド、銅箔面積、ビア、実装性を確認する。
7. USB descriptorの最大消費電流申告と実消費電流を一致させる。
8. 上記完了まで回路図・PCB・BOMを製造確定しない。

## 8. 参照資料

- TI TPS62162製品情報: https://www.ti.com/product/TPS62162
- TI TPS6216xデータシート（Rev.E、効率曲線・熱特性）: https://www.ti.com/lit/ds/symlink/tps62162.pdf
- TDK VLS3012CX-2R2M-1製品情報（旧候補の推奨代替品。互換性保証なし）: https://product.tdk.com/ja/search/inductor/inductor/smd/info?part_no=VLS3012CX-2R2M-1
- TDK VLS3012CX-3R3M-1製品情報（3.3µH比較候補）: https://product.tdk.com/ja/search/inductor/inductor/smd/info?part_no=VLS3012CX-3R3M-1
- Coilcraft XFL3012-332MEC製品情報（TI推奨一覧掲載の3.3µH候補）: https://www.coilcraft.com/ja-jp/products/power/shielded-inductors/molded-inductor/xfl/xfl3012/xfl3012-332/
- TDK VLF3012ST-2R2M1R4製品情報（生産中止情報）: https://product.tdk.com/ja/search/inductor/inductor/smd/info?part_no=VLF3012ST-2R2M1R4
- Raspberry Pi RP2040データシート（電源レール・電流測定例）: https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf
- onsemi NCP1117データシート: https://www.onsemi.jp/download/data-sheet/pdf/ncp1117-d.pdf
- TI DRV5055-Q1データシート: https://www.ti.com/lit/ds/symlink/drv5055-q1.pdf

本書は電源方式の再設計検討。Buck候補の選定完了やUSB給電の成立を意味しない。


## 9. Buck入出力コンデンサのDCバイアス確認（未確定）

TPS62162のLC安定性表は公称L/Cの組合せを示し、部品公差・飽和・DCバイアスによる変動を通常±20%として想定している。3.3µHインダクタでは22µFの組合せが検証済みであるため、C59は3.3V印加時の実効容量がこの前提から大きく外れない型番を選ぶ必要がある。TIはMLCCの定格容量と実効容量の差に注意するよう明記している。

村田製作所 GRM21BR61A226ME51L（22µF、10V、X5R、0805）の特性資料では、25°C・DCバイアス3Vで容量変化率は約-40%（代表特性グラフの読み取り）。公称22µFに対する単純換算は約13.2µFであり、TIのLC表が想定する±20%変動の範囲外となる。この型番をC59の単独採用候補として確定しない。これは10V X5R品の特性であり、現在BOMに記載している6.3V X7R品の特性を直接示すものではない。現行6.3V品も型番とメーカーのDCバイアス曲線が未確認のため、採用可否は保留する。

C58についても、10µF・25V・0805という定格だけでは5V印加時の実効容量を確定できない。現時点ではC58/C59とも汎用仕様のままとし、メーカーの型番別特性曲線またはSimSurfing等で実効容量を確認するまで確定部品にしない。C59は必要に応じて、より大きいケースサイズ・高い定格電圧のMLCC、複数個並列などを比較する。ただし並列数を増やす場合も合成公称容量がTIのLC安定性表の範囲と一致するかを再確認する。

確認した資料:
- TI TPS6216xデータシート Rev.E：Table 2のLC組合せと±20%変動前提、出力22µF推奨、入力10µF推奨、DCバイアス注意: https://www.ti.com/lit/ds/symlink/tps62162.pdf
- Murata GRM21BR61A226ME51L特性資料（2021年版、代表特性。最新の正式承認仕様ではない）: https://static.chipdip.ru/lib/971/DOC031971818.pdf
- Murata GRM21BR61A226ME51L製品情報（22µF、10V、X5R、0805）: https://www.murata.com/en-us/products/productdetail?partno=GRM21BR61A226ME51%23

この確認は候補の比較であり、C58/C59の選定完了を意味しない。


## 10. C58/C59の型番候補比較（2026-12-23時点・未確定）

メーカー公式のTDK特性資料と製品ステータスを確認し、次の候補を追加する。いずれも最終採用ではなく、実装面積・入手性・温度条件・TPS62162実機波形の確認が残る。

### C58 入力側候補
- TDK C3225X7R1E106K250AC
- 10µF、25V、X7R、±10%、1210（3225）、3.2×2.5×2.5mm、製品ステータス量産。
- TDK公式特性資料にDCバイアス曲線が掲載されている。5V時の容量変化は曲線からの読み取りが必要であり、今回の文書では正確な実効容量値を断定しない。
- 0805の10µF/25V候補より大きい1210サイズを許容できる場合の比較候補とする。

### C59 出力側候補（候補を更新）
- 第一候補: Murata GCM32ER71C226KE19L
- 22µF、16V、X7R、±10%、1210（3225）。Murata公式SimSurfingの部品一覧でIn Productionとして掲載。
- Murata公式の部品一覧は22µF/16V/X7R/±10%/1210を確認できるが、3.3V印加時の実効容量を示す曲線値は今回まだ取得・確定できていない。DCバイアス後容量と正式承認仕様書を確認するまで未確定。
- TDK C3225X7R1C226K250ACも22µF/16V/X7R/±10%だが、TDK公式製品ページはProduction (NRND)とし、新規設計非推奨・推奨代替は±20%品と明記しているため、新規設計の第一候補から除外。
- 既存のTDK C3225X7R1C226M250AC（±20%）は比較記録として残すが、BOMの優先候補からは外す。
- いずれも公称許容差だけでTI LC安定性への適合は証明できない。温度・個体差・DCバイアス後容量を確認する。

### 選定上の注意
- TDK公式の製品情報では両候補とも量産ステータス。旧C3225X7R1C106K200AB（10µF/16V）は新規設計非推奨（NRND）で代替品案内があるため、C58候補に採用しない。
- C58/C59とも、特性資料のグラフは代表値であり、保証値・ロット保証を意味しない。量産前にメーカーの納入仕様書を取得し、DCバイアス・温度・許容差を含む実効容量を確認する。
- TPS62162の推奨値とLC安定性条件に照らし、候補型番の採用は回路シミュレーションおよび実機の起動・負荷過渡・リップル測定後に判断する。

参照資料:
- TDK C3225X7R1E106K250AC製品情報（量産、10µF/25V/X7R/±10%）: https://product.tdk.com/ja/search/capacitor/ceramic/mlcc/info?part_no=C3225X7R1E106K250AC
- TDK C3225X7R1E106K250AC特性資料（DCバイアス曲線）: https://product.tdk.com/en/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c3225x7r1e106k250ac.pdf
- Murata GCM32ER71C226KE19シリーズ公式部品一覧（22µF/16V/X7R/±10%、生産中）: https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/dynamic-model/component-list-d-mlcc-2608.ashx
- Murata GCM32ER71C226KE19L製品仕様資料（正式承認仕様は発注前に取得）: https://www.murata.com/en-sg/api/pdfdownloadapi?cate=luCeramicCapacitorsSMD&partno=GCM32ER71C226KE19%23
- TDK C3225X7R1C226K250AC製品情報（22µF/16V/X7R/±10%、Production NRND）: https://product.tdk.com/ja/search/capacitor/ceramic/mlcc/info?part_no=C3225X7R1C226K250AC
- TDK C3225X7R1C226M250AC製品情報（量産、22µF/16V/X7R/±20%）: https://product.tdk.com/ja/search/capacitor/ceramic/mlcc/info?part_no=C3225X7R1C226M250AC
- TDK C3225X7R1C226M250AC特性資料（DCバイアス曲線）: https://product.tdk.com/info/en/documents/chara_sheet/c3225x7r1c226m250ac.pdf
- TDK C3225X7R1C106K200AB製品情報（NRNDと代替品案内）: https://product.tdk.com/ja/search/capacitor/ceramic/mlcc/info?part_no=C3225X7R1C106K200AB

この候補比較はC58/C59の選定完了を意味しない。


## 11. C59候補の用途適合性を再確認（2026-12-23）

前節で暫定優先候補としていたMurata GCM32ER71C226KE19Lは、MurataのSimSurfing部品一覧上でPowertrain/Safety for Automotive [AEC-Q200]として分類され、一般用途向けの部品ではない。自作キーボードの一般電子機器用途に対して用途適合性を曖昧にしたまま第一候補に置くのは不適切と判断し、BOMの暫定候補を汎用系列へ変更する。

新しい暫定候補はMurata GRM32ER71C226KEA8L。Murataの公式部品一覧ではGRM32ER71C226KEA8がGeneral Purposeとして掲載され、22µF、16V、X7R、1210、±10%を確認できる。Murataの型番資料も22µF/16V/X7R/±10%を示す。末尾Lは180mmリール包装コード。

ただし、この変更は用途分類と定格の改善であり、C59の採用確定ではない。3.3V DCバイアス後の実効容量曲線・正式承認仕様書の最小容量・ロット供給条件をまだ確認できていない。SimSurfingで対象型番のDC Bias characteristicを3.3V、25°Cおよび想定温度条件で取得し、CSV値を保存する。取得まではBOM状態をprovisionalのままとする。

参照:
- Murata SimSurfing部品一覧（GRM32ER71C226KEA8、General Purpose、22µF/16V/X7R/±10%）: https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-s-mlcc-2506.ashx
- Murata GRM32ER71C226KEA8公式Reference Sheet: https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM32ER71C226KEA8-01A.pdf
- Murata SimSurfingの特性表示機能とDCバイアスCSV出力案内: https://www.murata.com/ja-jp/support/faqs/capacitor/ceramiccapacitor/char/0050


## 12. C59候補の供給ライフサイクルに関する警告（2026-12-23）

Murata GRM32ER71C226KEA8Lは、Murata SimSurfingの部品一覧ではIn Productionと表示される一方、Mouserの製品ページには2025-09-12付のProduct Discontinuation Notification（製品廃止通知）が掲載されている。現時点で公開情報に不一致があるため、単にIn Production表示だけで量産採用可能と判断しない。Murataへ正確な末尾品番Lの供給継続状況、廃止通知の適用範囲、推奨後継品を照会する必要がある。

このためGRM32ER71C226KEA8Lは比較候補としてのみ保持し、量産BOM確定候補とはしない。供給継続が確認できなければ候補から除外し、後継の汎用22µF/16Vまたは25V/X7R/±10%品を再選定する。さらに3.3V DCバイアス後容量のCSVおよび正式承認仕様書を取得するまでC59採用ゲートは閉じたままとする。

参照:
- Murata SimSurfing（In Production表示）: https://ds.murata.com/simsurfing/mlcc.html?oripartnumbers=%5B%22GRM32ER71C226KEA8L%22%5D&partnumbers=%5B%22GRM32ER71C226KEA8%22%5D
- Mouser製品ページ（2025-09-12付EOL通知を掲載）: https://www.mouser.jp/ja/ProductDetail/Murata-Electronics/GRM32ER71C226KEA8L


## 13. コンデンサ候補の再整理（2026-12-23）

BOMの型番候補を次のように更新した。ここでの「候補」は購入・実装前の設計候補であり、メーカー保証の実効容量や基板上の安定動作を確認した最終承認部品ではない。

| 用途 | 暫定型番 | 定格 | 判定 |
|---|---|---|---|
| C58 / VIN入力 | TDK C3225X7R1E106K250AC | 10µF、25V、X7R、±10%、1210 | 候補。5V時の代表DCバイアス曲線は約-3%。公差・温度を含む机上スクリーニングは約7.42µFであり、単独でTI推奨10µFを満たすとは判定しない |
| C59 / VOUT | TDK C3225X7R1E226M250AB | 22µF、25V、X7R、±20%、1210 | 比較候補。3.3V時の実効容量下限・温度特性・正式承認仕様を未確認。TIの3.3µH/22µF安定性条件への適合は未判定 |
| Hall/MUX/RP2040各ローカルバイパス | Murata GRM188R72A104KA35D | 100nF、100V、X7R、±10%、0603 | 候補型番をBOMへ記載。電源ピン直近配置と実機ノイズ確認が必要 |
| RP2040 VREG_VIN/VREG_VOUT | TDK C1608X7R1C105K080AC | 1µF、16V、X7R、±10%、0603 | 候補型番をBOMへ記載。RP2040公式配置条件に従う |

### TPS22918の入力容量案を保留

従来BOMのTPS22918 VIN側47µF×2案は採用しない。TIのTPS22918資料は通常1µFのCINで十分とし、負荷容量CLがCINより大きい場合の電源断時の挙動や、重負荷時の入力電圧降下に注意を求めている。したがってCIN/CLの比、突入電流、電源断時の逆流・VIN droopを回路全体で再設計する。新しい容量値は実測前に確定しない。

### 採用ゲート

1. C58/C59の最新メーカー納入仕様書と、使用電圧・温度での実効容量保証範囲を取得する。
2. TPS62162の入力/出力容量とLC安定性条件を、最悪容量・インダクタンスで照合する。
3. 47キー全センサー同時ON、USB列挙前後、起動/停止、負荷過渡を含む電源波形・リップル・温度を測定する。
4. 測定結果が揃うまで、Buck・コンデンサ・TPS22918周辺回路は製造承認しない。

参照: TI TPS62162 https://www.ti.com/lit/ds/symlink/tps62162.pdf / TI TPS22918 https://www.ti.com/lit/ds/symlink/tps22918.pdf / RP2040 hardware design guide https://datasheets.raspberrypi.com/rp2040/hardware-design-with-rp2040.pdf
