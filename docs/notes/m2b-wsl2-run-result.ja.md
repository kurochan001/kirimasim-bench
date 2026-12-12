# WSL2 での M2b 実行結果（2026-12-08）

[English](m2b-wsl2-run-result.md) · 英語版が正本で、これはその日本語版です。食い違ったときは英語版に従います。

2026-12-12 に印を付けました：この確認で使った W2 のテストベンチは命令を取りこぼしていたため、この結果の行はファームウェアの本来の行ではありません。同じ RTL とテストベンチでシミュレータの結果が一致したことは、今も示しています。[W2 の README](../../workloads/w2/README.ja.md) の「2026-12-12 のテストベンチの修正」を見てください。

## 環境

- `main` の `3538874`。
- RISC-V GCC 13.2.0。
- Icarus Verilog と Verilator の両方を実行。
- ファームウェアイメージは `tools/build_w2.py` でビルド。SHA-256 は `0cf37f18831ccba23f23761b262b05c5dd1b1982d3a0e7143d8a11fcc8eafb74`。

## コマンド

非公開の実行ファイルパスはプレースホルダーで書きます。

```sh
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe icarus=<iverilog> --check
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe verilator=<verilator> --check
```

ファームウェアのビルドには次のコマンドを使いました。

```sh
python3 tools/build_w2.py --gcc riscv64-unknown-elf-gcc
```

このスクリプトは `-march=rv32i -mabi=ilp32` でコンパイルし、`riscv64-unknown-elf-objcopy -O binary` を実行します。その後、リンク先の `0x00100080` までゼロ埋めし、`$readmemh` 用の 32 ビット・リトルエンディアン語を書き出します。

## 結果行

| シミュレータ | 結果行 |
| --- | --- |
| Icarus Verilog | `ibex_sort n=1 crc=23b144e7 sum=bbe259ff` |
| Verilator | `ibex_sort n=1 crc=23b144e7 sum=bbe259ff` |

両方のチェックが成功しました。エラーはありません。

## 実行しなかったこと

- 任意実行の count=1000 は実行しませんでした。
- kirimasim と Lyra は実行しませんでした。
- 計測セッションは実行せず、コミットもしませんでした。
- `main`、ロックファイル、ワークロード一覧は変更しませんでした。
