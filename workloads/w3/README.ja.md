# W3：UVM のケース

[English](README.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

W3 は、UVM を使ってシミュレータを測ります（[提案](../../docs/notes/uvm-proposal.ja.md)、第 1 段は 2026-12-24 に承認）。テストベンチ `uvm_cases.sv` は自前です。ライブラリは Accellera UVM 2020.3.2 を変えずに使います。実行ツールが取得して確かめ、ここには写しを置きません。

## ケース

| ケース | 仕事の 1 単位 | 結果の行が示すもの |
| --- | --- | --- |
| `uvm_empty` | なし。UVM を始める費用を示す | エラーの数 |
| `uvm_bus` | シーケンスから、ドライバ、小さなレジスタファイル、モニタを通り、スコアボードまでの転送 1 回 | 見た転送の数、不一致の数、データのハッシュ、終了の時刻 |
| `uvm_ral` | 64 本のレジスタのうち 1 本の読み書き 1 回。レジスタモデルとアダプタを通し、同じバスを使う | `uvm_bus` と同じ |
| `uvm_config` | ワイルドカードを含む 32 個の設定からの検索 1 回。半分は何も見つからない | 見つけた値のハッシュ |
| `uvm_objects` | ファクトリで作る 2 つのオブジェクトと、コピー、パック、アンパック、比較 | オブジェクトのハッシュ |
| `uvm_reports` | 冗長度で捨てるメッセージ 1 個。10 個ごとに、出力するメッセージが 1 個加わる | 出力したメッセージの数 |
| `uvm_rand` | 制約が 4 つある `randomize` の呼び出し 1 回 | 制約を満たした呼び出しの数 |

- すべてのケースは一つのファイルにあり、ビルドも一つです。`+UVM_TESTNAME=<ケース>` でケースを、`+n=<量>` で仕事の量を選びます。
- 刺激はテストベンチの中の小さな生成器で作ります。同じシードでもシミュレータごとに引く値が違い、`randomize` を使うと仕事が変わってしまうためです。
- `uvm_rand` は例外です。専用の表に載せ、結果の行には引いた値を入れません。
- どの行も `UVM_ERROR` と `UVM_FATAL` の数で終わり、0 でなければなりません。

## 実行

```sh
python3 tools/run_w3.py --exe kirimasim=/path/to/kirimasim --exe verilator=/path/to/verilator --check
python3 tools/run_w3.py --exe kirimasim=/path/to/kirimasim --exe verilator=/path/to/verilator --record
python3 tools/run_w3.py --exe kirimasim=/path/to/kirimasim --exe verilator=/path/to/verilator \
  --mode all --measure --out results/<date>-linux-x86_64-w3
```

- `--check` は各ケースを量 1 で動かし、行を比べます。`--record` は量 1 とモードの量での行を出力します。`--measure` は[方法](../../docs/METHOD.ja.md)のとおりに計測します。
- ライブラリは `.cache/uvm` に入ります。accellera.org に届かないときは、`simulators/lock.toml` が示すアーカイブを手で取得して展開し、そのフォルダを `--uvm` で渡します。
- Verilator で `uvm_rand` を動かすには、`PATH` に z3 のプログラムが要ります。
- `uvm_reports` は、大きいほうの量で 300,000 個のメッセージを出力します。実行ツールはそれをメモリに置き、結果には残しません。

## シミュレータ

| モード | 動かし方 |
| --- | --- |
| `kirimasim` | 毎回ソースから |
| `kirimasim-saved` | `--dump-sir=1` で設計を一度保存し、それをビルドとして数える。実行のたびに保存した設計を読む |
| `verilator` | ライブラリとケースを一度ビルドし、そのプログラムを動かす |
| `lyra` | Verilator と同じ |
| `xezim` | 毎回ソースから |

Icarus Verilog は skip です。固定した版は、kirimasim-uvm-tests のテストを一つもコンパイルできませんでした。

## 確かめたこと

2026-12-24 に、CI の外の x86-64 の Linux で確かめました。その機械からは accellera.org に届かなかったので、UVM は 2020.3.1 です。

- 最初の六つのケースで、Verilator 5.054 と kirimasim 0.7.1 は、量 1 と大きい量のどちらでも、一覧の行を出しました。
- 同じケースで、kirimasim とその保存した設計のモード、Xezim 0.11.8 は、量 1 と小さい量のどちらでも、一覧の行を出しました。
- `uvm_rand` は、どれでも、量 1 と 1,000 で、すべての制約を満たして終わりました。

同じ日の CI の最初の実行では、Ubuntu で UVM 2020.3.2 を使い、量 1 で動かしました。kirimasim とその保存した設計のモード、Verilator、Xezim、Lyra は、どのケースでも一覧の行を出しました。

## 未確認

- UVM 2020.3.2 と Lyra での、大きい量と小さい量の行。`--record` で分かります。
- 量が保守者の機械に合うか。最初の計測で分かります。
