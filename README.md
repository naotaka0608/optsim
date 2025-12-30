# OptSim - 光学シミュレーター

球体に対するレーザー光のレイトレーシングシミュレーションを行うPythonアプリケーションです。

## 特徴

- 斜め方向からのレーザー光線の追跡
- 球体での屈折・反射の物理シミュレーション
- 3D可視化（上からのカメラビューを含む）
- PyQt6によるGUIインターフェース
- **リアルタイム更新**: パラメータを変更すると即座にシミュレーション結果が更新
- 球体の透明度調整機能
- 様々な材質（ガラス、水、ダイヤモンドなど）のシミュレーション

## インストール

### 必要要件
- Python 3.12以上
- uv（Pythonパッケージマネージャー）

### セットアップ

1. 仮想環境を作成（既に作成済み）:
```bash
uv venv
```

2. 仮想環境をアクティベート:
```bash
# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate
```

3. 依存パッケージをインストール（既にインストール済み）:
```bash
uv pip install -r requirements.txt
```

## 使い方

### インタラクティブモード（推奨）

```bash
uv run main_interactive.py
```

または

```bash
python main_interactive.py
```

ウィンドウが開き、左側のパラメータパネルと右側の3Dビューが表示されます。
パラメータを変更すると、**リアルタイムで3D表示が自動更新されます**。

調整可能なパラメータ：
- 球体の位置 (x, y, z) と半径
- 材質の選択と屈折率
- 球体の透明度（スライダー）
- レーザー光源の位置と方向
- カメラビュー（上から、横から、正面、斜め）

### 従来のGUIモード

```bash
uv run main.py
```

または

```bash
python main.py
```

パラメータを設定後、「シミュレーション実行」ボタンをクリックすると、3D可視化がブラウザで開きます。

### サンプルスクリプト

簡単な例を実行:
```bash
uv run examples/simple_sphere.py
```

または

```bash
python examples/simple_sphere.py
```

## プロジェクト構造

```
OptSim/
├── main.py                       # 従来のGUIモード
├── main_interactive.py           # インタラクティブモード（推奨）
├── requirements.txt              # 依存パッケージ
├── src/
│   ├── core/                     # コア計算ロジック
│   │   ├── ray.py               # 光線クラス
│   │   ├── sphere.py            # 球体クラス
│   │   └── raytracer.py         # レイトレーシングエンジン
│   ├── gui/                      # GUI関連
│   │   ├── main_window.py       # メインウィンドウ
│   │   ├── interactive_window.py # インタラクティブウィンドウ
│   │   └── visualizer.py        # 3D可視化
│   └── utils/
│       └── constants.py          # 物理定数
└── examples/
    └── simple_sphere.py          # サンプルスクリプト
```

## 実装された物理

- **スネルの法則**: 屈折率の異なる媒質間での光の屈折
- **全反射**: 臨界角を超えた場合の反射
- **フレネル反射**: 界面での反射率の計算
- **光線追跡**: 光線が球体を通過する際の経路計算

## 技術スタック

- **NumPy**: 数値計算
- **Plotly**: インタラクティブな3D可視化
- **PyQt6**: デスクトップGUI
- **PyQt6-WebEngine**: Webビューの埋め込み（インタラクティブモード）
- **SciPy**: 科学計算ライブラリ

## ライセンス

このプロジェクトは教育目的で作成されました。
