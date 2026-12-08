# W2：Ibex のワークロード（M2b）

[English](README.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

このディレクトリには、ファームウェア、自前のテストベンチ、最初の W2 実行ツールを置きます。実行ツールは結果の行を記録したり、検査したりできます。期待する行は、保守者の Linux で最初の `--record` を実行したあとに埋めます。

## ファームウェア

- `firmware/main.c` は固定した 32 語の配列を並べ替えて CRC を計算し、仕事の量の回数だけ繰り返して、結果の行を 1 行出します。
- `firmware/start.S` はスタックポインタを設定して `main` を呼びます。
- `firmware/linker.ld` はプログラムを 256 KiB の RAM の `0x00100000` に置きます。

## メモリマップ

| アドレス | 用途 |
| --- | --- |
| `0x00100000` から `0x0013ffff` | RAM。コアは `0x00100000` で起動 |
| `0x00020000` | 出力のバイト 1 個 |
| `0x00020004` | ファームウェアの終了 |
| `0x00020008` | サイクル数 |
| `0x0002000c` | テストベンチが `+n` から書く仕事の量 |

## ビルド

```sh
python3 tools/build_w2.py --gcc riscv64-unknown-elf-gcc
```

スクリプトは `build/ram.hex` を `$readmemh` 用の 32 ビットのリトルエンディアン語で書き、コマンドと SHA-256 を `manifest.json` に残します。時間は記録しません。

## 実行

```sh
python3 tools/run_w2.py --exe icarus=/path/to/iverilog --record
python3 tools/run_w2.py --exe icarus=/path/to/iverilog --check
```

`--record` はファームウェアの結果の行を、比較せずに出力します。`--check` は `+n=1` で実行し、`expected_small` の行と比べます。その行を埋めるまでは失敗します。

## 未確認

- RV32I のイメージのコマンドは実装しましたが、保守者の GCC ではまだ実行していません。
- `expected_small` と `expected` の行。最初のシミュレータ実行が必要。
- テストベンチが Icarus、Verilator、kirimasim、Lyra でほかの変更なしにビルドできるか。
