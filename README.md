# RGB Screen / LED シェーダー for TouchDesigner

[「【Unity】LEDっぽい画面を作る」(LOGIC＆MAGIC STUDIO)](https://note.com/logic_magic/n/n7d615b7838e7) で紹介されている
LED／RGBスクリーン風シェーダーを、TouchDesigner の GLSL TOP に移植したものです。

| ファイル | 内容 |
|---|---|
| `rgbScreen_demo.toe` | **デモファイル**。TouchDesigner で開くだけで動きます |
| `rgb_screen_core.glsl` | シェーダーの共通部分（画素の計算はすべてここ）。TOP 版・MAT 版の両方が `#include` する |
| `rgb_screen_pixel.glsl` | GLSL TOP 用のピクセルシェーダー（2D 版） |
| `rgb_screen_mat_vertex.glsl` / `rgb_screen_mat_pixel.glsl` | GLSL MAT 用のシェーダー（3D 版） |
| `build_rgb_screen.py` | TD の中で `rgbScreen`（TOP 版）/ `rgbScreenMAT`（3D 版）コンポーネントを組み立てるスクリプト |
| `build_rgb_screen_demo.py` | デモネットワークを組み立てるスクリプト（`rgbScreen_demo.toe` はこれで作成） |

## デモファイル (`rgbScreen_demo.toe`)

TouchDesigner 2025.32280 で作成・動作確認済みです。開いたら `controls` を選んで、パラメータで表示を切り替えます。
F1 でパフォームモード（全画面）、Esc で戻ります。

| View | 内容 |
|---|---|
| Grid 2x2 | LCD（RGB ストライプ）/ LED ドット / CRT（RGB トライアド）/ Shape Texture（記事の方式）の比較 |
| 3D (GLSL MAT) | 3D のモニターに RGB スクリーンを貼り、カメラが斜めから画面すれすれまで寄っていくアニメーション |
| Zoom | 画面にカメラで寄ったり引いたりするアニメーション。寄ると RGB のサブピクセル、引くと普通の映像に見える |
| LCD / LED / CRT / Texture | それぞれを単体で表示 |

Source では、ランプとテキストのアニメーションか、TD 付属のサンプル画像（Jellybeans）を選べます。
`screen_texture` には記事のおまけにある「R/G/B に分けた画素形状」(`shape_rgb`) を入れてあります。
自分の映像で試すときは、`source` (Null TOP) の手前に映像をつないでください。

## 3D 版 (`rgbScreenMAT`)

3D 空間のジオメトリに RGB スクリーンを貼るマテリアルです。画素の計算は TOP 版と同じですが、
カメラの遠近や角度がそのまま反映されます。

- 引くと普通の映像に見え、寄ると RGB のサブピクセルが見える（モアレ抑制も距離・角度に応じて自動）
- 斜めから見ると粒が遠近でつぶれ、画面が暗くなる（Angle Falloff）
- 裏側は画面ではなく筐体の色になる（Back Color）

### 使い方
1. Textport で次を実行すると、いま開いているネットワークに `rgbScreenMAT` ができる

   ```python
   RGB_SCREEN_NO_AUTORUN = True
   exec(open('/Users/keishu/TD/rgbScreen/build_rgb_screen.py').read())
   build_rgb_screen_mat()
   ```

2. `rgbScreenMAT` の **Screen** ページで **Source TOP** に元映像の TOP を指定する
3. Geometry COMP の **Material** に `rgbScreenMAT/mat` を指定する
4. ジオメトリにはテクスチャ座標 (uv) が必要（Rectangle SOP なら Texture Coordinates = Face。既定で ON）
5. 画面の縦横比（横/縦）を **Screen Aspect** に入れる（Square Cells のとき縦の粒数の計算に使う）

デモの `screen_mat` を右クリック > Save Component .tox... で保存して使っても同じです。

### 3D 版だけのパラメータ（Screen ページ）
| パラメータ | 説明 |
|---|---|
| Source TOP | 元映像 |
| Shape TOP | 画素形状テクスチャ（Mode = Shape Texture のとき。空なら丸） |
| Screen Aspect | 画面の横/縦の比率（初期値 16:9） |
| Angle Falloff | 斜めから見たときに暗くなる量（0 で無効） |
| Back Color | 裏面の明るさ |

RGB Screen ページのパラメータは TOP 版と同じです（Zoom も使えます）。グローは Render TOP の後ろで付けてください。

## 元記事の仕組みと、この移植版で足したもの

元記事の手法（Unity / Built-in RP）:
1. `uv * 解像度` で画面をセルに分け、各セルに「画素の形」の画像（丸い LED ドット）を掛ける
2. 元画像は **セルの中心で 1 回だけ** 読む → 1 セル = 1 色 になり LED らしくなる
3. 画素形状の画像にミップマップを効かせることで、遠くから見たときのモアレを防ぐ
4. おまけ: 形状を R/G/B に分けるとサブピクセル風になるが、暗くなる

この移植版で足したもの:
- **手続き型の画素形状**: LED ドット / RGB 縦ストライプ（液晶風） / RGB トライアド（三角配置）
- **textureGrad** で形状テクスチャを読む → `fract()` したセル境界でもミップ選択が崩れない
- **Far Fade**: セルが数ピクセル以下になったらマスクを平均値に寄せ、モアレを抑える
- **Auto Gain**: マスクで暗くなる分を `1 / マスク平均` で自動補正（元記事の「暗くなる」問題への対処）
- **Black Level**: 消灯している素子がうっすら見える
- **Zoom**: 画面にカメラで寄るようなズーム。シェーダーの中で拡大するので、寄ってもサブピクセルがぼやけない
- **Glow**: 記事で「ポストプロセスでやればいい」とされていた発光を Blur + Add で付ける

## 使い方（自動構築）

1. TouchDesigner でコンポーネントを置きたいネットワークを開く
2. `Dialogs > Textport and DATs` を開き、次を貼り付けて Enter

   ```python
   exec(open('/Users/keishu/TD/rgbScreen/build_rgb_screen.py').read())
   ```

3. `rgbScreen`（本体）、`rgbScreen_src`（Movie File In）、`rgbScreen_view`（Null）ができる
4. `rgbScreen_src` を好きな画像・映像・カメラに差し替える
5. 気に入ったら `rgbScreen` を右クリック > **Save Component .tox...** で保存すると、他のプロジェクトでも使える

### コンポーネントの入力
- 入力 1 (`in1_src`): 元画像
- 入力 2 (`in2_shape`, 任意): 画素形状テクスチャ。何もつながっていなければ内部の Circle TOP を使う。
  Mode を **Shape Texture** にしたときに使われる。RGB に色分けした画像をつなぐと、記事のおまけにあるサブピクセル表現になる。

### パラメータ（RGB Screen ページ）

| パラメータ | 説明 |
|---|---|
| Mode | Shape Texture（記事の方式）/ LED Dot / RGB Stripe / RGB Triad |
| Pixel Num X / Y | セルの数（記事の `_UV_X`, `_UV_Y`）。Square Cells が ON なら Y は出力の縦横比から自動で決まる |
| Intensity | 明るさ（記事の `_Intensity`） |
| Auto Gain | 0 = 補正なし、1 = マスクで暗くなった分を完全に補正 |
| Dot Size | セルに対する素子の大きさ |
| Subpixel Height | RGB Stripe の縦の長さ |
| Roundness | 0 = 四角、1 = 丸 |
| Softness | 素子の縁のボケ |
| Quantize | ON = 1 セル 1 色（記事の 2 章）、OFF = 画素ごとに元画像を読む |
| Row Offset | 1 行おきに半セルずらす（デルタ配列やレンガ状の LED パネル） |
| Black Level | 消灯中の素子の明るさ |
| Far Fade | 遠景でのモアレ抑制の強さ |
| Zoom | 1 = 等倍。大きくするとカメラで寄ったように拡大（寄ってもサブピクセルがぼやけない） |
| Zoom Center X / Y | 寄っていく先の位置（0〜1）。Zoom = 1 のときは画面中央 |

Output ページ: `Resolution`（出力解像度。初期値 1920×1080）、`Glow`、`Glow Size`

## 手動で組む場合

スクリプトがうまく動かないバージョンの TD では、次の手順で組んでください。

1. GLSL TOP を作り、入力 0 に元画像、入力 1 に画素形状（Circle TOP など）をつなぐ
2. 同じネットワークに Text DAT を作って名前を **`rgb_screen_core`** にし、`rgb_screen_core.glsl` の中身を貼る（シェーダーから `#include` される）
3. もう 1 つ Text DAT を作り、`rgb_screen_pixel.glsl` の中身を貼って、GLSL TOP の **Pixel Shader** に指定する
4. GLSL TOP の Common ページで **Input Smoothness = Mipmap Pixels**、**Pixel Format = 16-bit float (RGBA)**、Resolution は大きめ（例: 1920×1080）
5. **Vectors** ページに 4 つの uniform を追加する

   | 名前 | x | y | z | w |
   |---|---|---|---|---|
   | `uA` | Pixel Num X (160) | Pixel Num Y (90) | Mode (0–3) | Intensity (1) |
   | `uB` | Dot Size (0.85) | Roundness (0.5) | Softness (0) | Quantize (1) |
   | `uC` | Auto Gain (1) | Black Level (0.03) | Far Fade (1) | Row Offset (0) |
   | `uD` | Subpixel Height (0.9) | Zoom (1) | Zoom Center X (0.5) | Zoom Center Y (0.5) |

6. 発光させたい場合は GLSL TOP → Blur TOP → Level TOP（Brightness を下げる）を作り、Composite TOP（Add）で元の GLSL TOP に重ねる

3D 版（GLSL MAT）を手動で組む場合:
1. GLSL MAT と、Text DAT 3 つ（`rgb_screen_core`、頂点シェーダー、ピクセルシェーダー）を同じネットワークに置き、`rgb_screen_mat_vertex.glsl` / `rgb_screen_mat_pixel.glsl` を **Vertex Shader / Pixel Shader** に指定する
2. **Samplers** ページ: `sSource` = 元映像の TOP、`sShape` = 画素形状の TOP（どちらも Filter = Mipmap Linear）
3. **Vectors** ページ: 上の表の `uA`〜`uD` に加えて `uE` = (Angle Falloff 0.6, Back Color 0.04, 0, 0)

## 表現のコツ
- **カメラで寄ると RGB が見え、引くと普通の映像に見える** 演出: Zoom をアニメーションさせる（デモの `screen_zoom` は `pow(24, 0.5 - 0.5*cos(t))` で 1〜24 倍を往復）。Far Fade のおかげで引いたときのモアレは出にくい
- **LED ビジョン風**: Mode = LED Dot、Roundness = 1、Dot Size = 0.7、Black Level = 0.05、Glow を強めに
- **液晶のマクロ撮影風**: Mode = RGB Stripe、Dot Size = 0.85、Roundness = 0.3、Glow = 0.2
- **ブラウン管（アパーチャグリル）風**: Mode = RGB Stripe、Subpixel Height = 1、Row Offset = OFF。シャドウマスク風なら RGB Triad + Row Offset = ON
- Pixel Format が 16-bit float なので、Auto Gain で 1.0 を超えた明るい部分が Glow でしっかり光る。後ろに Bloom TOP（TD 2023 以降）をつないでもよい
