# W2：Ibex のワークロード（M2b）

[English](README.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

このディレクトリには、ファームウェア、自前のテストベンチ、最初の W2 実行ツールを置きます。実行ツールは結果の行を記録したり、検査したりできます。期待する行は `--record` の実行で埋めました。

テストベンチには小さな動作する `BUFGCE` のスタブを入れ、RTL のファイルに時間の単位がないため、kirimasim と Lyra では `--single-unit` を使います。Xezim は常にファイルを一つのコンパイル単位として読むため、このオプションは要りません。シミュレーション時間 100 ms という既定の上限は count=1000 の実行より短いため、Xezim には `--max-time 1000s` を渡します。

## ファームウェア

- `firmware/main.c` は固定した 32 語の配列を並べ替えて CRC を計算し、仕事の量の回数だけ繰り返して、結果の行を 1 行出します。
- `firmware/start.S` はスタックポインタを設定して `main` を呼びます。
- `firmware/linker.ld` はプログラムを 256 KiB の RAM の `0x00100080` に置きます。最初の 0x80 バイトは使いません。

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
  --exe verilator=/path/to/verilator --measure --runs 5 \
  --out results/<date>-linux-x86_64
```

`--record` はファームウェアの結果の行を、比較せずに出力します。`--check` は `+n=1` で実行し、`expected_small` の行と比べます。Ubuntu の CI は GCC 13.2.0、Icarus、Verilator、kirimasim でこの確認を通っています。count=1000 の期待行も Verilator と Xezim 0.11.7 で確認済みで、時間は残していません。Xezim は macOS arm64 で、Lyra はメンテナーの x86-64 Linux のマシンで `+n=1` の確認を通っています。`--measure` はウォームアップと、その量と 1 の `--runs` 組を実行し、`results.json` と `summary.md` を書きます。W1 と同じ計測方法を使い、CI の時間は残しません。

## 未確認

- Lyra と Xezim は CI の外で `+n=1` の確認を通っています。Ubuntu の CI で Xezim が通るかは、最初の実行で分かります。
- count=1000 の Icarus 実行は 600 秒の上限を超えました。期待する行は、確認できた count=1 と count=10 の実行と線形な合計から求めています。長い実行で確認する必要があります。
