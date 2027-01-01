# kirimasim-bench が認めているオープンソースツールと用途

[English](OPEN_SOURCE_TOOLS.md) · [README](../README.ja.md) · [AI 開発方針](../AI_POLICY.ja.md)

負荷ごとの検査に合格した実行について速度とメモリ使用量を比べます。期待出力は負荷の定義に従い、実測と推定を区別します。

表では最低要件（≥）、固定版、動作確認例を区別します。ツールは記載した用途に限って使います。

| ツール | 認められている用途 | 利用条件と制限 | 根拠 |
| --- | --- | --- | --- |
| kirimasim、Icarus Verilog、Verilator | 選択した実行モードで対応する負荷を動かします。 | 実行ファイルのハッシュ、ホスト、コンパイル設定、反復数を記録し、終了コード 0 と期待する出力行を確認します。 | [測定方法](METHOD.ja.md) |
| Lyra、Xezim | 各ランナーが対応するケースを実行します。 | 負荷と環境の対応表を確認します。スキップの理由を示し、測定結果には含めません。 | [README](../README.ja.md) · [simulators.yml](../.github/workflows/simulators.yml) |
| Python ≥ 3.12、unittest、Ruff | 測定用プログラムを検査し、報告書を確認します。 | ランナーの検査と実測を区別します。Linux と macOS ではメモリの集計方法が異なります。 | [local_ci.py](../tools/local_ci.py) · [測定方法](METHOD.ja.md) |

## 一覧にない用途とソースコードの扱い

一覧にないツールや用途は、名前、版、目的、根拠にしたい情報を添えて事前に[保守者に確認](https://github.com/kurochan001/kirimasim-bench/issues/new/choose)してください。CI で使用した実績だけで、出力を期待値の根拠にはできません。

ツールの実行許可はソースの閲覧や移植の許可を含みません。どの版でも GPL・LGPL・EUPL のソースは読みません。[商用 EDA ツールの制限と承認手順](../AI_POLICY.ja.md)に従ってください。
