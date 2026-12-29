# devtime

ローカルのファイル変更や Git の履歴から、プロジェクトごとの開発時間を推定します。日報を書くときや、1週間の時間配分を振り返るときに使うツールです。

## インストール

Apple Silicon 搭載の macOS 15 以降に対応しています。ビルドには Xcode Command Line Tools が必要です。

```sh
brew install ai1411/tap/devtime
brew test ai1411/tap/devtime
```

Homebrew が Python 3.13 を管理し、Blood 0.0.26 はビルド時だけ使用します。保存先は `~/Library/Application Support/devtime/activity.sqlite` です。`track` は Git 対象ファイルの更新を約1秒ごとに確認します。間隔内に作成・削除されたファイルは検出できません。

<details>
<summary>ソースから開発する場合</summary>

Blood 0.0.26 と Python 3.13 を用意し、リポジトリ直下で実行します。

```sh
make check
```

</details>

## 拡張機能

`./devtime week --idle 30m` で現地時間の月曜から日曜まで、曜日・時間帯別の推定作業時間を分と濃淡で表示します。

## 今日の作業を振り返る

```sh
devtime today
```

```text
Today                   Estimated time
web-app                        2h 15m
api-server                     1h 30m
dotfiles                          15m
─────────────────────────────────────
Total                          4h 00m
```

## 時間の見積もり方

近い時刻に続いた編集を、ひとまとまりの作業として扱います。たとえば、一定時間を超える空白を区切りとした場合、次の記録は2つの作業に分かれます。

| 編集の記録 | 推定時間 |
| --- | ---: |
| 09:00、09:10、09:20 | 20 分 |
| 11:00、11:10 | 10 分 |

合計は 30 分です。編集の記録が残らない設計や調査の時間は集計から漏れることがあります。数値は日々の振り返りの目安です。

## 開発計画

- [x] プロジェクトと変更時刻をローカルの SQLite に記録し、ファイル本文は保存しない
- [x] 作業の区切りとする無操作時間を設定できるようにする
- [x] プロジェクトを切り替えたときに重複する時間を二重に数えないようにする
- [x] 日別・週別の集計と、時間帯ごとのヒートマップを表示する

## 設計と実装タスク

[要件定義](docs/requirements.md) · [詳細設計](docs/design.md) · [Issue 一覧](https://github.com/AI1411/devtime/issues)

P0 は初版、P1 は追加機能です。

<a name="tasks"></a>

| 優先度 | 要件 | タスク | 先行要件 |
| --- | --- | --- | --- |
| P0 | [R01](docs/requirements.md#r01) | [#1 プロジェクト登録と SQLite の保存処理を実装する](https://github.com/AI1411/devtime/issues/1) | なし |
| P0 | [R02](docs/requirements.md#r02) | [#2 track で明示指定した作業ツリーの保存イベントを記録する](https://github.com/AI1411/devtime/issues/2) | R01 |
| P0 | [R03](docs/requirements.md#r03) | [#3 Git 履歴から自分の活動時刻を取り込む](https://github.com/AI1411/devtime/issues/3) | R01 |
| P0 | [R04](docs/requirements.md#r04) | [#4 無操作時間とプロジェクト切替を考慮して区間を計算する](https://github.com/AI1411/devtime/issues/4) | R01 |
| P0 | [R05](docs/requirements.md#r05) | [#5 today で日別のプロジェクト合計を表示する](https://github.com/AI1411/devtime/issues/5) | R02、R03、R04 |
| P1 | [R06](docs/requirements.md#r06) | [#6 週次レポートと時間帯別ヒートマップを追加する](https://github.com/AI1411/devtime/issues/6) | R05 |

## 操作例

### 監視開始時に対象プロジェクトと記録先を確認できるようにする

```sh
devtime track . ../api
```

正規化して重複を除いた対象一覧、DB の場所、停止方法を表示する。

### 前日や過去の日付の作業レポートを表示する

```sh
devtime today --date 2026-04-15
```

指定した現地日付を見出しに示し、その日と重なる作業時間だけを集計する。

### プロジェクトを指定して集計を絞り込む

```sh
devtime week --project ./api
```

today と week の両方で対象の行・合計・時間帯表示が一致する。

### 推定時間の根拠を作業区間ごとに表示する

```sh
devtime today --explain --idle 30m
```

開始・終了・採用分数と、長い空白やプロジェクト切替などの除外理由を表示する。

### 週間ヒートマップに曜日と濃淡の凡例を付ける

```sh
devtime week
```

各行に曜日と日付、上部に時刻の目盛りを付け、濃淡が表す時間の範囲を示す。
