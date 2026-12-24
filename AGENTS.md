## Knowledge Base (OKF) 運用ルール

本プロジェクトのドメイン知識・仕様・設計判断は `okf/` ディレクトリに Open Knowledge Format（YAML frontmatter付きMarkdown）で管理されている。

### 1. 実装前の参照（Read）
- 機能追加やバグ修正を行う前に、必ず `okf/index.md` から該当ドメインのインデックスを辿り、関連する仕様・ルールファイルを確認すること。

### 2. 実装後の同期（Write / Update）
- ビジネスルール、データモデル、API仕様、またはシステム制約を変更するコードを実装した場合は、該当する `okf/` 配下のMarkdownファイルも同時に更新すること。
- 新しい独立した概念・ルールを追加した場合は、1概念1ファイルの原則に従い新規 `.md` ファイルを作成し、親ディレクトリの `index.md` にリンクを追記すること。
- 仕様が廃止された場合はファイルを削除せず、frontmatter の `status: active` を `status: deprecated` に変更し、代替仕様へのリンクを記載すること。
