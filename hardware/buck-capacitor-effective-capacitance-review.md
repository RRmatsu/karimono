# TPS62162用C58/C59 実効容量の一次評価

更新日: 2026-12-23  
対象: 47キー版のTPS62162DSGR降圧電源  
状態: 一次評価。部品採用・回路安定性の合格判定ではない。

## 1. 今回確認した資料

- TDK C58候補 C3225X7R1E106K250AC 特性資料（2016-01-04）: https://product.tdk.com/en/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c3225x7r1e106k250ac.pdf
- TDK C59候補 C3225X7R1C226M250AC 特性資料: https://product.tdk.com/info/en/documents/chara_sheet/c3225x7r1c226m250ac.pdf
- TI TPS6216x Rev.E: https://www.ti.com/lit/ds/symlink/tps62162.pdf

## 2. C58 入力コンデンサ候補

型番: TDK C3225X7R1E106K250AC  
定格: 10µF、25V、X7R、±10%、1210（3225）

TDK公式DCバイアス曲線を画像上で読み取ると、5V印加時の容量変化はおよそ-3%程度。したがって室温・代表曲線上の容量は約9.7µFと見積もる。これはグラフ読取りの概算であり、保証値ではない。

X7Rの温度特性は-55～125°Cで±15%と記載されている。公差下限・温度変化・DCバイアスを単純に乗算した保守的な机上値は次の通り。

10µF × 0.90 × 0.85 × 0.97 ≈ 7.42µF

この積算は保証最小容量を意味せず、各条件を独立した最悪側として重ねたスクリーニング値である。実際の使用温度範囲・メーカー納入仕様・測定条件を確定して再評価する。

TIは入力容量について「多くの用途で10µFが十分かつ推奨」と記載している。候補C58は定格10µFでも5V印加時の代表値が約9.7µF、保守積算ではさらに低下するため、単独で10µF条件を満たすと断定しない。入力側はより大きい容量の候補または複数個並列を比較し、実効容量と入力リップルを再評価する。

## 3. C59 出力コンデンサ候補

型番: TDK C3225X7R1C226M250AC  
定格: 22µF、16V、X7R、±20%、1210（3225）

TDK公式DCバイアス曲線は3V付近で容量低下がほぼなく、代表曲線の読取りは約+2%程度。ただし代表特性であり保証最小値ではない。

公称許容差の下限、X7R温度特性の下限-15%、DCバイアス代表値+2%を単純に掛ける保守的な机上値は次の通り。

22µF × 0.80 × 0.85 × 1.02 ≈ 15.26µF

これも保証最小容量ではなく、複数の変動要因を重ねたスクリーニング値である。TI Table 2の注記はLC値の変動を「通常±20%」と仮定すると説明しているが、このTDK候補が全温度・全個体でその範囲内に収まることを証明する資料ではない。

したがってC59は22µFという定格だけで採用承認しない。納入仕様・使用温度範囲を確認し、必要なら許容差の小さい部品、複数個並列、容量余裕のある別候補を比較する。最終的にはTIの安定性条件と実機の起動・負荷過渡・リップルを確認する。

## 4. TIデータシートとの照合

TI TPS6216x Rev.EのTable 2は、LC組合せの公称値に対し、部品公差・インダクタ飽和・DCバイアスによる通常±20%の変動を仮定すると記載する。3.3µHと22µFの組合せは安定性確認済みの組合せとして表に掲載されている。

同データシートは出力容量22µFを推奨し、入力容量は多くの用途で10µFを推奨する。また、MLCCのDCバイアスで実効容量が大きく変わるため慎重に選定するよう注意している。

表の「通常±20%」は、任意の22µF部品を選べば全条件で必ず適合するという保証ではない。今回のC59候補は許容差±20%に温度特性などが重なるため、現時点ではTIの変動前提に適合すると判定できない。

## 5. 現時点の判定と次の設計ゲート

| 部品 | 一次評価 | 採用判定 |
|---|---|---|
| C58 TDK C3225X7R1E106K250AC | 5V時の代表曲線は約-3%。実効容量の保証値未確認 | 保留。単独で10µF条件を満たすと断定しない |
| C59 TDK C3225X7R1C226M250AC | 3V付近の代表曲線は容量低下ほぼなし。ただし±20%公差と温度条件が残る | 比較対象。BOM優先候補から除外 |

次に必要な作業:
1. 両候補の最新納入仕様書・温度特性・DCバイアス特性の保証範囲を取得する。
2. 実際のコンデンサ温度範囲を製品の使用条件から定義する。
3. C58は入力リップル・入力過渡を含め、実効容量が不足しない構成を比較する。
4. C59は実効容量の下限とTIのLC安定性資料を照合し、必要なら容量・許容差・並列数を変更する。
5. 実機で起動、負荷過渡、出力リップル、温度を測定する。

本書の計算は一次スクリーニングであり、シミュレーション・実測・メーカー保証値による設計検証の代替ではない。


## 6. C59の±10%品を再調査した結果（2026-12-23）

TDK C3225X7R1C226K250ACは22µF、16V、X7R、±10%、1210であるが、TDK公式製品ページのステータスは「Production (NRND)」で、新規設計非推奨。推奨代替品は±20%のC3225X7R1C226M250ACであり、互換性保証もない。このため、±10%であることだけを理由にNRND品を新規設計の候補へ採用しない。

代わりに、Murata GCM32ER71C226KE19LをC59の暫定優先候補としてBOMへ記載した。Murata公式部品一覧およびSimSurfingの掲載情報で、22µF、16V、X7R、±10%、1210、In Productionを確認した。自動車のPowertrain/Safety用途向けAEC-Q200品であり、一般用途での正式な採用判断には、用途適合性・正式承認仕様書・供給条件を別途確認する。

現時点で確認できたのは定格と生産ステータスまでであり、3.3V DCバイアス後の実効容量の保証値は未確認。したがって、Murata候補も採用確定ではない。SimSurfingの型番別DCバイアス特性、承認仕様書の最小容量、温度範囲を確認し、TI TPS62162の3.3µH/22µF LC安定性前提と照合する必要がある。

参照:
- TDK C3225X7R1C226K250AC（22µF/16V/X7R/±10%、Production NRND）: https://product.tdk.com/ja/search/capacitor/ceramic/mlcc/info?part_no=C3225X7R1C226K250AC
- Murata公式部品一覧・SimSurfing掲載（GCM32ER71C226KE19、In Production）: https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/dynamic-model/component-list-d-mlcc-2608.ashx
- Murata GCM32ER71C226KE19L仕様資料（正式承認仕様は発注前に取得）: https://www.murata.com/en-sg/api/pdfdownloadapi?cate=luCeramicCapacitorsSMD&partno=GCM32ER71C226KE19%23


## 7. C59候補の用途分類を再確認（2026-12-23）

前回の暫定候補Murata GCM32ER71C226KE19Lは、Murata SimSurfing部品一覧上でPowertrain/Safety for Automotive [AEC-Q200]に分類されている。一般用途の機器に対して用途適合性が明確な候補を優先するため、BOMの暫定候補をMurata GRM32ER71C226KEA8Lへ変更した。

GRM32ER71C226KEA8はMurata公式部品一覧でGeneral Purposeとして掲載され、22µF、16V、X7R、1210、±10%。Lは180mmリール包装コードである。公式Reference Sheetにも同じ定格が記載される。

重要: GRM候補の3.3V DCバイアス後容量はまだ読み取れていない。したがってC59は引き続き未承認であり、22µFの公称値や±10%だけでTIの3.3µH/22µF安定性条件を満たすと判断しない。SimSurfingで3.3V・25°Cおよび想定温度条件のDC Bias characteristicを取得し、CSVを保存して評価する。正式承認仕様書の最小容量も入手する。

MurataはSimSurfingでDCバイアス・温度特性の表示とCSV等のデータ出力が可能と案内している。現状のWeb取得では対象品番のグラフ/CSVの数値を取り出せなかったため、容量低下率を推測で記入しない。

参照:
- Murata公式部品一覧（GRM32ER71C226KEA8、General Purpose）: https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-s-mlcc-2506.ashx
- Murata GRM32ER71C226KEA8 Reference Sheet: https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM32ER71C226KEA8-01A.pdf
- Murata SimSurfing DCバイアス特性の取得方法: https://www.murata.com/ja-jp/support/faqs/capacitor/ceramiccapacitor/char/0050


## 8. C59候補の供給ライフサイクル確認

Murata GRM32ER71C226KEA8Lについて、Murata SimSurfing部品一覧はIn Productionと表示するが、Mouserの製品ページには2025-09-12付のProduct Discontinuation Notificationが掲載されている。両者の情報が一致しないため、供給継続を確認できたとは扱わない。MouserのEOL通知が当該品番・包装コードLに適用されるか、Murataの正式な後継品があるかを確認するまで量産採用候補から保留する。

また、旧KEA8型番のDCバイアス特性資料は流通サイトに掲載されているが、古い代表特性資料であり、現行ロットの保証値ではない。3.3V時の容量を曲線から読み取った値を保証値として使用しない。SimSurfingの現行モデルと正式承認仕様書の取得が必要。

参照:
- Murata SimSurfing（GRM32ER71C226KEA8、In Production表示）: https://ds.murata.com/simsurfing/mlcc.html?oripartnumbers=%5B%22GRM32ER71C226KEA8L%22%5D&partnumbers=%5B%22GRM32ER71C226KEA8%22%5D
- Mouser（GRM32ER71C226KEA8L、EOL通知掲載）: https://www.mouser.jp/ja/ProductDetail/Murata-Electronics/GRM32ER71C226KEA8L


## 9. 2026-12-23時点のBOM候補更新と設計判定

過去節に記載したC59のMurata GRM32ER71C226KEA8L案は、供給ライフサイクル情報に不一致（メーカー一覧の生産中表示と販売店のEOL通知）があるため、新規設計の優先候補から外した。現時点のBOMにはTDK C3225X7R1E226M250AB（22µF、25V、X7R、±20%、1210）を比較候補として記載する。TDK公式特性資料にDCバイアス曲線があるが、3.3V時の正確な実効容量下限・温度条件・納入仕様の保証値はまだ確認できていない。したがって、これも採用承認ではない。

C58はTDK C3225X7R1E106K250AC（10µF、25V、X7R、±10%、1210）を継続候補とする。5V時の代表曲線読取りは約-3%。公差-10%、X7R温度変化-15%、DCバイアス-3%を単純積算したスクリーニング値は約7.42µFで、保証最小値ではない。単独でTI推奨10µF条件を満たすと断定せず、並列追加またはより大きい部品を含め入力リップルと過渡応答を評価する。

47キー版のローカルバイパス候補はMurata GRM188R72A104KA35D（100nF、100V、X7R、±10%、0603）、RP2040 VREG用はTDK C1608X7R1C105K080AC（1µF、16V、X7R、±10%、0603）をBOMへ記載した。9キー試作ではHall/MUX用100nF、TPS22919入力1µF、出力4.7µFを候補型番付きで記載する。いずれも正式承認仕様・配置・実装後波形の確認は残る。

TPS22918のVIN側47µF×2案はBOMから採用保留へ変更した。TI資料上は通常1µF CINで十分とされる一方、CIN/CL比、負荷過渡、電源断時の逆流とVIN droopを検討する必要があるため、容量値は回路再設計・測定後に決定する。

### 未完了の合否項目

- C58/C59のメーカー納入仕様書と、実使用電圧・温度での実効容量下限。
- TPS62162の最悪L/C条件における安定性、起動、負荷過渡、出力リップル。
- 47センサー同時ONとRP2040/Flash/MUX動作を含むUSB入力電流・電源レールの実測。
- TPS22918の突入電流、電源断時挙動、CIN/CL再設計。

よって本更新はBOMの候補と保留事項を明確化したものであり、回路・PCBの製造承認ではない。
