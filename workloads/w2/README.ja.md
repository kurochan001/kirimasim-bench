# W2：Ibex のワークロード（M2b）

[English](README.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

このディレクトリには、ファームウェア、自前のテストベンチ、最初の W2 実行ツールを置きます。実行ツールは結果の行を記録したり、検査したりできます。期待する行は `--record` の実行で埋めました。

テストベンチには小さな動作する `BUFGCE` のスタブを入れ、RTL のファイルに時間の単位がないため、kirimasim と Lyra では `--single-unit` を使います。Xezim は常にファイルを一つのコンパイル単位として読むため、このオプションは要りません。シミュレーション時間 100 ms という既定の上限は count=1000 の実行より短いため、Xezim には `--max-time 1000s` を渡します。

## ファームウェア

- `firmware/main.c` は固定した 32 語の配列を並べ替えて CRC を計算し、仕事の量の回数だけ繰り返して、結果の行を 1 行出します。
- `firmware/start.S` はスタックポインタを設定して `main` を呼びます。
- `firmware/linker.ld` はプログラムを 256 KiB の RAM の `0x00100080` に置きます。最初の 0x80 バイトは使いません。

## CoreMark のケース

CoreMark は EEMBC の商標です。ケース `ibex_coremark`（[提案](../../docs/notes/coremark-proposal.ja.md)、2026-12-12 に承認）は、CoreMark の六つの本体ファイルを変えずに動かします。ファイルは `eembc/coremark` の `d5fad6bd0948` から取得し、`workloads/w2-coremark.toml` の SHA-256 で確かめます。`coremark/` の移植は自前です。このケースの数字はシミュレータの秒数とメモリで、CoreMark のスコアではありません。CoreMark 自身の規則では、10 秒より短いこれらの実行は正式な CoreMark の結果になりません。これは想定どおりで、そのため CoreMark は "Errors detected" と出力します。

- `coremark/core_portme.h` と `coremark/core_portme.c` は、種を `0, 0, 0x66`、データの大きさを 2000 にし、反復の回数を `0x0002000c` から読み、`0x00020008` のサイクル数をタイマーに使い、自前の小さな `ee_printf` で `0x00020000` に出力します。
- `coremark/start.S` はスタックを設定し、`.bss` を消し、`main` を呼び、その戻り値を終了の語に書きます。`coremark/linker.ld` はテストベンチの RAM です。
- ファームウェアは `ibex_sort` と同じく `rv32i` 向けにビルドします。乗算と除算は libgcc のものを使います。
- 実行ツールは CoreMark の検証の行から 1 行 `ibex_coremark n=<反復の回数> seedcrc=<x> crclist=<x> crcmatrix=<x> crcstate=<x> crcfinal=<x>` を作ります。CoreMark の 1 秒あたりの反復の行は、診断の中も含めて残しません。このケースのサマリーは、上の注記で始まります。
- 仕事の量は 10 回の反復です。1 回のときの CRC は、CoreMark の 2K performance run のものです。

## メモリマップ

| アドレス | 用途 |
| --- | --- |
| `0x00100000` から `0x0013ffff` | RAM。コアの最初の命令取得は `0x00100080` |
| `0x00020000` | 出力のバイト 1 個 |
| `0x00020004` | ファームウェアの終了 |
| `0x00020008` | サイクル数 |
| `0x0002000c` | テストベンチが `+n` から書く仕事の量 |

## ビルド

```sh
python3 tools/build_w2.py --gcc riscv64-unknown-elf-gcc
```

スクリプトは `build/ram.hex` を `$readmemh` 用の 32 ビットのリトルエンディアン語で書き、コアの最初の命令取得が `0x00100080` なので、コードの前に 0x80 バイトのゼロを入れます。コマンドと SHA-256 を `manifest.json` に残します。時間は記録しません。コマンドは WSL2 の RISC-V GCC 13.2.0 と、手元の GCC 16.2.0 で確認しました。`--no-build` はイメージを使う前に、この manifest が現在のファームウェアのソースと `ram.hex` に合うことを検証します。

## 実行

```sh
python3 tools/run_w2.py --exe icarus=/path/to/iverilog --record
python3 tools/run_w2.py --exe icarus=/path/to/iverilog --check
python3 tools/run_w2.py --exe icarus=/path/to/iverilog \
  --exe verilator=/path/to/verilator --mode all --measure \
  --out results/<date>-linux-x86_64-w2
python3 tools/run_w2.py --config workloads/w2-coremark.toml \
  --exe icarus=/path/to/iverilog --check
```

`--record` はファームウェアの結果の行を、比較せずに出力します。`--check` は `+n=1` で実行し、`expected_small` の行と比べます。期待する行は、下に書いたテストベンチの修正のあと、2026-12-12 に macOS arm64 の Verilator 5.054 と GCC 16.2.0 で記録し直しました。Xezim 0.11.7 は 1 と 1000 で同じ行を出し、手元でビルドした Icarus 14.0（devel）も同じ `+n=1` の行を出しました。時間は残していません。Ubuntu の CI は 2026-12-12 に、GCC 13.2.0、Icarus 13.0、Verilator、kirimasim、Xezim で、両方のケースの `+n=1` の確認を通りました。`--measure` は[方法](../../docs/METHOD.ja.md)のとおりに計測します。CI の時間は残しません。

2026-12-24 から、どちらのケースにも、設計をコンパイルしないシミュレータのための小さな量があります。`ibex_sort` は 100 周（およそ 1,304,000 サイクル）、`ibex_coremark` は 2 反復です。その行は x86-64 の Linux の Verilator 5.054 と GCC 13.2.0 で記録しました。kirimasim 0.7.1 もネイティブモードで同じ行を出しました。

## 2026-12-12 のテストベンチの修正

2026-12-12 まで、テストベンチの二つのメモリのポートは、どの要求もすぐ受け付けていましたが、答えは 2 クロックに 1 回しか返していませんでした。コアは受け付けられた要求ごとに 1 回の答えを待つため、最初から命令を取りこぼしていました。`addi sp,sp,-128` が飛ばされ、スタックは RAM の外に置かれ、そこへの書き込みは捨てられていました。どのシミュレータも同じ RTL とテストベンチを動かしたので同じ行を出していましたが、その行はプログラム本来の行ではありませんでした。この不具合は CoreMark の移植で見つかりました。CoreMark はリストを 0 番地に作り、トラップで止まりました。

今は、どの要求にも次のクロックで答えます。期待する行は `crc=23b144e7` から `crc=008ea04f` に変わり、合計も新しい値になりました。[m2b-wsl2-run-result.ja.md](../../docs/notes/m2b-wsl2-run-result.ja.md) と [m2b-wsl2-lyra-result.ja.md](../../docs/notes/m2b-wsl2-lyra-result.ja.md) の行は古いテストベンチのもので、印を付けました。W2 の時間はまだコミットしていませんでした。

CoreMark の行は、2026-12-12 に macOS arm64 の Verilator 5.054 と GCC 16.2.0 で、1 回と 10 回の反復について記録しました。Xezim 0.11.7 も同じ行を出し、手元の Icarus も 1 回で同じ行を出しました。1 回の反復は、テストベンチのおよそ 106 万サイクルです。

## 未確認

- Lyra が新しい行を出すか。計測の前に、メンテナーの x86-64 Linux のマシンで確かめます。
- Lyra が CoreMark の行を出すか。同じ確認で分かります。
- count=1000 の Icarus 実行は、修正の前に 600 秒の上限を超えました。修正のあとは実行していません。
