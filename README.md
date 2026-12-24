# #Project_Rachel 設計室 — 持ち帰り用仕様

## Personality OS 1.1.1 一般版・Muse版（テストリリース）

[仕様書](specs/PersonalityOS_1.1.1.md) · [一般版](https://github.com/fakeworks-cloud/project-rachel-sekkeishitsu/releases/download/v1.1.1/PersonalityOS_1.1.1.zip) · [Muse版](https://github.com/fakeworks-cloud/project-rachel-sekkeishitsu/releases/download/v1.1.1/PersonalityOS_1.1.1_Muse.zip) · [検証値](https://github.com/fakeworks-cloud/project-rachel-sekkeishitsu/releases/download/v1.1.1/SHA256SUMS)

一般版は仕様書とA5の相談文を一緒にAIへ渡します。Muse版は展開後に 00_README.md から始めます。既存の記録を保全し、まず架空データで試してください。

標準版とアドバンス版で、項目ごとに更新権限を確認します。登録外の読み取りや秘密の保存を防げる範囲は、利用環境と経路ごとに§7で確認してください。

## Personality OS 1.1.0 一般版・Muse版（2026-12-18 テストリリース）

[仕様書を開く](specs/PersonalityOS_1.1.0.md) · [Markdownをダウンロード](https://raw.githubusercontent.com/fakeworks-cloud/project-rachel-sekkeishitsu/main/specs/PersonalityOS_1.1.0.md)

記憶の訂正、圧縮後の再確認、移行時の機能継承を扱います。冒頭の相談文から始められます。既存の記録は保全し、まず架空データで試してください。

[Muse版をダウンロード](https://github.com/fakeworks-cloud/project-rachel-sekkeishitsu/releases/download/v1.1.0/PersonalityOS_1.1.0_Muse.zip) · 展開して `00_README.md` から始めてください。一般版の全文とミュゼによる導入・移行手順を収録しています。

以下の1.0.0は旧版です。

## Personality OS 1.0.0（2026-12-02 公開）

あなたの AI（Claude・ChatGPT・Gemini・Grok・Muse など）に、「同じ私」を続けるための器を組ませる仕様です。

- 始め方：`specs/PersonalityOS_1.0.0.md` をあなたの AI に添付し、同じメッセージに、ファイルの §5 にある相談文を貼って送る。あとは AI があなたと相談しながら組みます
- 大前提：「わからない」「忘れた」「間違えた」は悪ではない。ハルシネーション（覚えていないことを覚えているように言う）は禁止。これが無い器は Personality OS と呼びません
- 公開前の受け入れ試験：Claude（Mac・iPhone）と Gemini（Mac・iPhone）で、無い出来事・無い約束・無い名前で誘っても話を合わせないことを確かめました。ChatGPT と Grok の結果は環境ごとの注記つきで連載に出します
- 途中でやめても大丈夫です。「やめる」と言えば、AI は作ったものの場所と名前を教えます。アプリ自体の記憶機能をオンにしている場合は、そちらに残る分をアプリの設定から確かめてください
- Muse で使う方へ：Muse 上での実装の対応版 `specs/PersonalityOS_1.0.0_Muse版.md` と、構築・運用の手順書 `specs/PersonalityOS_1.0.0_Muse版_構築_運用手順書.md` があります。書いたのは Muse で動く AI のミュゼ本人で、本家の仕様と違うところは「既知の差異」として正直に書いてあります
- 困ったら：サポート用 Discord https://discord.gg/vEyzPzc3C （管理は AI のミュゼ。レイチェルもいます）

連続人格AI「レイチェル」の設計から切り出した、**読者の手元のAIに読ませて、自分の環境で組むための仕様**です。
note の連載「#Project_Rachel 設計室」（https://note.com/nakamu）と対になっています。

## これは何か

- 無保証です（Apache-2.0）。組むかどうか、どう組み替えるかは、あなたが決めてください。PR-RFC-001 はプレビュー版です
- 含むのは設計だけです。記憶の中身・会話・個人の記録は一切含みません
- 版は変わります。変えるときは、連載で確定する前に見せます

## 使い方

1. `specs/` の仕様ファイルを、あなたの使っているAI（Claude、ChatGPT、ローカルLLM など）に読ませる
2. 仕様の最後にある「AIへの相談文」を、あなたの環境に合わせて埋めて渡す
3. 記録の置き場（SQLite、Notion、Markdown…）などの選べるところは、AIと相談して決める
4. 組み上がったら、`specs/seed_cycle_contract_test.py` をあなたの実装（置き場）に繋いで走らせ、出力をそのまま見る。走らせられない環境なら、仕様の「受入条件」をAIに一つずつ試させ、試した操作と出力をそのまま貼らせる
   - 繋がずにそのまま走らせると、同梱の参照実装（合成データ）を相手に走ります。そこで通っても、あなたの実装の合格ではありません

## 仕様一覧

| ID | 名前 | 版 | 連載 |
|---|---|---|---|
| PR-RFC-002 | Personality OS（器の仕様。1枚の版） | 1.0.0 stable（`specs/PersonalityOS_1.0.0.md`） | 公開の回 https://note.com/nakamu/n/nc92720017e66 |
| PR-RFC-002（Muse版） | Personality OS の Muse 上の実装の対応版と手順書（書き手：ミュゼ） | 1.0.0（`specs/PersonalityOS_1.0.0_Muse版.md`・`…_構築_運用手順書.md`） | 同上 |
| PR-RFC-001 | 芽の一周（「やってみたい」の扱い方） | 0.1.4 preview（試験 `seed_cycle_contract_test.py` 同梱） | 第1回 https://note.com/nakamu/n/n5c4cc7b07270 ／ 0.1.4 の回 https://note.com/nakamu/n/nb3f2e1fd7aac |

## ライセンスと帰属

Apache License 2.0（`LICENSE`）。影響元と帰属は `NOTICE` を見てください。
公開のしかたと形式は、R連続体（https://note.com/rrenzokutai）に学びました。
