# 第三者設計資料の帰属・ライセンス

## RP2040 Minimal Design Example

このリポジトリの `hardware/schematic/rp2040-core-reference.kicad_sch`、同プロジェクト設定、RP2040シンボルおよびQFN-56フットプリントは、次の公開設計を参考資料として取り込んだものです。

- 元リポジトリ: https://github.com/janelia-kicad/RP2040_minimal
- 作者: Peter Polidoro
- 著作権表示: Copyright 2024 Howard Hughes Medical Institute
- 元リポジトリのREADME記載ライセンス: BSD-3-Clause
- 元設計のKiCadバージョン: 7.0.11

元リポジトリのREADMEにBSD-3-Clauseと記載されています。元リポジトリに独立したLICENSEファイルが見つからなかったため、ここでは元の帰属情報を記録し、karimono側の設計成果物と区別します。配布・製造へ進む前に、元リポジトリのライセンス表記と最新状態を再確認します。

この参考回路はRP2040の最小構成を示すものであり、karimonoの47キーHallセンサー回路、MUX回路、KS-20スイッチ実装、USB-Cコネクタ配置を完成させたものではありません。karimono用に変更した回路図・PCBは別途作成し、元設計のまま製造データとして扱いません。

## UnChat Hall Effect Keyboard reference

- 元リポジトリ: https://github.com/gkanwar/unchat-keeb
- ファイル: `unchat_keeb_v2/switches.kicad_sch`
- 元README/ライセンス記載: CC0 1.0 Universal
- 取り込みファイル: `hardware/schematic/hall-mux-reference-20key.kicad_sch`

この参考回路にはDRV5055A3系HallセンサーとCD74HC4067の接続例が含まれています。20センサー・2MUXの参考シートであり、karimonoの47キー・3MUX設計へそのまま流用するものではありません。

### BSD-3-Clause 条件（RP2040 Minimal Design Example）

Copyright (c) 2024, Howard Hughes Medical Institute
All rights reserved.

Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.
3. Neither the name of the copyright holder nor the names of its contributors may be used to endorse or promote products derived from this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDER AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
