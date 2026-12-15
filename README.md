# RGB Screen for TouchDesigner

映像を、液晶・LED ビジョン・ブラウン管のような「RGB の粒でできた画面」に変換する GLSL シェーダーです。
2D 用 (GLSL TOP) と 3D 用 (GLSL MAT) があります。TouchDesigner 2025.32280 で動作確認しています。

## 機能

- **4 種類の画素配列**: RGB ストライプ（液晶）/ LED ドット / RGB トライアド（ブラウン管）/ 画像で粒の形を指定
- **寄ると粒、引くと普通の映像**: 粒が細かくなるとモアレを抑えて平均色に寄せる
- **Zoom**: 画面にカメラで寄るような拡大。寄ってもサブピクセルがぼやけない
- **3D 版**: 3D のモデルに貼れるマテリアル。遠近や視野角（斜めから見ると暗くなる）も反映
- **Glow**: 発光のにじみ（2D 版）

## デモ

`rgbScreen_demo.toe` を開き、`controls` の **View** で表示を切り替えます（F1 で全画面、Esc で戻る）。

| View | 内容 |
|---|---|
| Grid 2x2 | 4 種類の画素配列を並べて比較 |
| 3D (GLSL MAT) | 3D のモニターにカメラが寄っていくアニメーション |
| Zoom | 2D 版で寄ったり引いたりするアニメーション |
| LCD / LED / CRT / Texture | それぞれを単体で表示 |

**Source** で元映像（アニメーション / サンプル画像）を選べます。自分の映像は `source` (Null TOP) の手前につないでください。

## 使い方

スクリプトは TouchDesigner の Textport（`Dialogs > Textport and DATs`）で実行します。
以下の `/path/to/rgbScreen` は、このフォルダの場所に置き換えてください。

### 2D 版 (`rgbScreen`)

1. コンポーネントを置きたいネットワークを開き、Textport で次を実行する

   ```python
   RGB_SCREEN_DIR = '/path/to/rgbScreen'
   exec(open(RGB_SCREEN_DIR + '/build_rgb_screen.py', encoding='utf-8').read())
   ```

2. `rgbScreen` と、テスト用の入力 (`rgbScreen_src`)・出力 (`rgbScreen_view`) ができる
3. `rgbScreen` の入力 1 に元映像をつなぐ
   （入力 2 は任意。Mode = Shape Texture のときの粒の形の画像）

### 3D 版 (`rgbScreenMAT`)

1. Textport で次を実行する

   ```python
   RGB_SCREEN_DIR = '/path/to/rgbScreen'
   RGB_SCREEN_NO_AUTORUN = True
   exec(open(RGB_SCREEN_DIR + '/build_rgb_screen.py', encoding='utf-8').read())
   build_rgb_screen_mat()
   ```

2. `rgbScreenMAT` の **Screen** ページで **Source TOP** に元映像を指定する
3. Geometry COMP の **Material** に `rgbScreenMAT/mat` を指定する
4. ジオメトリにはテクスチャ座標 (uv) が必要（Rectangle SOP なら既定で付いている）
5. 画面の縦横比を **Screen Aspect** に入れる

できたコンポーネントは右クリック > **Save Component .tox...** で保存すれば、他のプロジェクトでも使えます。
デモの中の `screen_*` / `screen_mat` を保存して使っても同じです。

## パラメータ

### RGB Screen ページ（2D / 3D 共通）

| パラメータ | 説明 |
|---|---|
| Mode | Shape Texture / LED Dot / RGB Stripe / RGB Triad |
| Pixel Num X / Y | 横・縦の粒の数。Square Cells が ON なら Y は自動 |
| Intensity | 明るさ |
| Auto Gain | 粒のすき間で暗くなる分の補正（0〜1） |
| Dot Size | 粒の大きさ（小さいほどすき間が広い） |
| Subpixel Height | RGB Stripe の縦の長さ |
| Roundness | 粒の角の丸さ（0 = 四角、1 = 丸） |
| Softness | 粒のふちのぼかし |
| Quantize | ON = 1 粒 1 色、OFF = 粒の中も元映像の細部を出す |
| Row Offset | 1 行おきに半分ずらす |
| Black Level | 消えている粒がうっすら見える明るさ |
| Far Fade | 粒が細かいときのモアレ抑制の強さ |
| Zoom / Zoom Center X, Y | 拡大率と、寄っていく先の位置 |

### Output ページ（2D 版）

| パラメータ | 説明 |
|---|---|
| Resolution | 出力解像度 |
| Glow / Glow Size | 発光の強さと広がり |

### Screen ページ（3D 版）

| パラメータ | 説明 |
|---|---|
| Source TOP | 元映像（空のときは暗いグレーで、粒の形だけ表示） |
| Shape TOP | Mode = Shape Texture のときの粒の形（空なら丸） |
| Screen Aspect | 画面の横/縦の比率 |
| Angle Falloff | 斜めから見たときに暗くなる量 |
| Back Color | 裏面の明るさ |

3D 版の発光は、Render TOP の後ろに Blur や Bloom を足してください。

## ファイル

| ファイル | 内容 |
|---|---|
| `rgbScreen_demo.toe` | デモ |
| `rgb_screen_core.glsl` | シェーダーの本体（2D / 3D 共通） |
| `rgb_screen_pixel.glsl` | 2D 版 (GLSL TOP) |
| `rgb_screen_mat_vertex.glsl` / `rgb_screen_mat_pixel.glsl` | 3D 版 (GLSL MAT) |
| `build_rgb_screen.py` | コンポーネントを作るスクリプト |
| `build_rgb_screen_demo.py` | デモを作るスクリプト |
