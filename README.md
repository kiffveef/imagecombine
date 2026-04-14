# imagecombine

複数の画像をグリッド状に結合するWindows向けGUIアプリ。

## 機能

- 複数画像の選択・並び替え・削除
- 横n枚 × 縦n枚のグリッド配置(最大12枚)
- リアルタイムプレビュー
- JPEG / PNG / GIF 形式で保存(デフォルト: PNG)
- **一括保存**: 画像をグリッド枚数ずつ自動グループ化し連番ファイルで保存
- アプリ設定の自動保存・次回起動時の復元

## 一括保存について

選択した画像を `cols × rows` 枚ずつグループに分割し、グループごとに結合・保存します。

ファイル名は選択画像の中で**最終更新日時が最新のファイル名**をベース名として、連番サフィックスを付与します。

```
例) 最新ファイルが photo.jpg の場合
  photo_0.png
  photo_1.png
  photo_2.png
```

**典型的な使い方**: cols=2, rows=1 に設定 → 画像を追加 → 「一括保存」でフォルダを選択 → 2枚ずつペアで結合されたファイルが連番で保存される

## セットアップ

### 必要環境

- Python 3.10以上
- Windows

### インストール

```bash
pip install -r requirements.txt
```

または `uv` を使う場合:

```bash
uv pip install -r requirements.txt
```

### 起動

```bash
python main.py
```

## 依存パッケージ

| パッケージ | 用途 |
|-----------|------|
| customtkinter | モダンGUI(ダークモード対応) |
| Pillow | 画像処理・結合 |

## ファイル構成

```
imagecombine/
├── main.py          # エントリーポイント
├── app.py           # GUIアプリ本体
├── combiner.py      # 画像結合ロジック
├── config.py        # 設定の保存・読み込み
├── requirements.txt
└── settings.json    # ユーザー設定(自動生成、git管理外)
```
