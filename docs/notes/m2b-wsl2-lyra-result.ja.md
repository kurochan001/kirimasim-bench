# WSL2 マシンでの Lyra の W2 チェック、2026-12-08

[英語](m2b-wsl2-lyra-result.md) · この日本語は英語の複製です。異なる場合は英語が本体です。

2026-12-12 に印を付けました：この確認で使った W2 のテストベンチは命令を取りこぼしていたため、この結果の行はファームウェアの本来の行ではありません。同じ RTL とテストベンチでシミュレータの結果が一致したことは、今も示しています。[W2 の README](../../workloads/w2/README.ja.md) の「2026-12-12 のテストベンチの修正」を見てください。

`handoff/m2a-wsl2` ブランチの [m2b-wsl2-lyra.md](https://github.com/kurochan001/kirimasim-bench/blob/handoff/m2a-wsl2/docs/notes/m2b-wsl2-lyra.md) で依頼されたチェックは成功しました。

## 実行したもの

- コード: `209964a` の `main` をこのブランチにマージしたもの。
- Lyra: コミット `101094e077f965ac867ba15d385b53bd856c50f2`。M2a のビルドを、Bazel の出力ツリーのまま `<lyra>/bazel-bin/lyra` として実行しました。
- ファームウェア: この実行で `riscv64-unknown-elf-gcc` 13.2.0 によりビルドしました。

## コマンド

```sh
.venv/bin/python tools/run_w2.py --gcc riscv64-unknown-elf-gcc \
  --exe lyra=<lyra>/bazel-bin/lyra --check
```

## 出力

出力全体（1 行）です。期待された `expected_small` の行です。

```text
ibex_sort: lyra: ibex_sort n=1 crc=23b144e7 sum=bbe259ff
```

## 実行しなかったもの

- 実測セッションはここでは行っていません。[m2b-wsl2-measure.md](https://github.com/kurochan001/kirimasim-bench/blob/handoff/m2a-wsl2/docs/notes/m2b-wsl2-measure.md) のとおり後続で実行し、結果ノートは別です。
- `--check` はタイミングを記録しません。
