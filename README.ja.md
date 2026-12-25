[English](README.md) · [한국어](README.ko.md) · [中文](README.zh.md) · **日本語**

# Claude Code マスタークラス

インストールからコンテキストエンジニアリングまでを、静的 HTML ファイル 1 つで学べる無料の韓国語講座です。

[講座を開く](https://claude-code-tutorial-ko.vercel.app) · [リポジトリ](https://github.com/lsszz2100/claude-code-master-class)

## 講座の概要

全 17 章、クイズ 15 セット（計 45 問）、プレイグラウンド、修了証、全文検索、章のブックマークを収録しています。

| 機能 | 内容 |
|---|---|
| 講義 | 権限、モデル、コマンド、プロジェクトの指示、サブエージェント、スキル、フック、MCP |
| クイズ | 各 3 問。間違えると正解と解説を表示 |
| プレイグラウンド | 模擬ターミナル、拡張機能の選択ガイド、モデル料金計算機 |
| 修了証 | ブラウザで名前を入力し、PNG 形式で保存 |
| 全文検索 | Ctrl/⌘ + K で見出しと本文を検索し、該当の段落に移動 |
| 章のブックマーク | ☆ を押した章だけを目次に表示できます。保存先はブラウザ内のみです |

## ビルドと回帰テスト

Python Markdown、Node.js、Playwright、Chromium が必要です。事前レンダリング後は閲覧時の外部リクエストがゼロになります。最後のコマンドでブックマークの保存と絞り込みを含む 33 項目を検査します。

```sh
python3 build_course.py && node tools/prerender.mjs
node tools/regress.mjs
```

## ブラウザに保存するデータ

| キー | 内容 |
|---|---|
| `cc-theme` | ライト・ダークの選択 |
| `cc_read` | 既読の章 |
| `cc_quiz` | 各問題で選んだ回答 |
| `cc_bookmarks` | ブックマークした章の番号 |
| `cc_prefs` | 保存設定 |

## ライセンスと免責事項

コードは [MIT](LICENSE)、講義本文は [CC BY-NC-ND 4.0](LICENSE-CONTENT.md) です。

本講座は非公式の教材です。Anthropic PBC との提携関係はなく、同社の後援や承認も受けていません。
