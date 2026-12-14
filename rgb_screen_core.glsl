// =====================================================================
//  RGB Screen / LED Pixel shader  —  共通部分 (GLSL TOP / GLSL MAT 共用)
//
//  元ネタ: 「【Unity】LEDっぽい画面を作る」(LOGIC＆MAGIC STUDIO / note)
//    - 画像を uv * 解像度 のセルに分割し、各セルに「画素の形」を乗算する
//    - セル中心で色を拾い、1セル = 1色 にする（LEDは1つの色しか出さない）
//    - おまけ: 画素形状を R/G/B に分けるとサブピクセル風になるが暗くなる
//  ここではそれを TouchDesigner 用に移植し、以下を追加している
//    - 手続き型の画素形状 (LEDドット / RGBストライプ / RGBトライアド)
//    - textureGrad によるミップマップ選択（セル境界の継ぎ目を防ぐ）
//    - 遠景でマスクを平均値へフェード（モアレ抑制）
//    - 暗くなる分を自動補正する Auto Gain
//    - 画面にカメラで寄るような Zoom（寄るとサブピクセル、引くと普通の映像）
//
//  使い方: include する前に次の 2 つを #define しておく
//    RGBS_SRC   : 元画像のサンプラー
//    RGBS_SHAPE : 画素形状テクスチャのサンプラー (Mode 0 で使用。ミップマップ推奨)
//  そして rgbScreen(uv) を呼ぶと、その位置の発光色が返る
//
//  Uniforms (Vectors ページ)
//    uA = (Pixel Num X, Pixel Num Y, Mode, Intensity)
//    uB = (Dot Size 0-1, Roundness 0-1, Softness, Quantize 0/1)
//    uC = (Auto Gain 0-1, Black Level, Far Fade 0-1, Row Offset 0/1)
//    uD = (Subpixel Height 0-1, Zoom, Center X, Center Y)
//
//  Mode 0: Shape Texture  (記事の方式。Input 1 の画像を各セルに乗算)
//  Mode 1: LED Dot        (白いドット。Roundness 1 で丸、0 で四角)
//  Mode 2: RGB Stripe     (液晶風の縦ストライプ R|G|B)
//  Mode 3: RGB Triad      (R G / B の三角配置ドット)
// =====================================================================

uniform vec4 uA;
uniform vec4 uB;
uniform vec4 uC;
uniform vec4 uD;

const float PI = 3.14159265;

// 角丸矩形の符号付き距離
float sdRoundBox(vec2 p, vec2 b, float r)
{
	r = min(r, min(b.x, b.y));
	vec2 q = abs(p) - b + r;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

// 角丸矩形の面積
float roundBoxArea(vec2 b, float r)
{
	r = min(r, min(b.x, b.y));
	return 4.0 * b.x * b.y - (4.0 - PI) * r * r;
}

// 距離 -> 被覆率 (w = アンチエイリアス幅)
float cover(float d, float w)
{
	return 1.0 - smoothstep(-w, w, d);
}

// uv: スクリーン面上の UV (0..1)。戻り値は発光色（16bit float 推奨、1.0 を超えることがある）
vec3 rgbScreen(vec2 uv)
{
	vec2  cells = max(uA.xy, vec2(1.0));
	int   mode  = int(uA.z + 0.5);
	float s     = clamp(uB.x, 0.01, 1.0);   // dot size
	float rnd   = clamp(uB.y, 0.0, 1.0);    // roundness
	float subH  = clamp(uD.x, 0.01, 1.0);   // subpixel height

	// ---- ズーム（仮想スクリーンをカメラで覗く） ------------------------
	float zoom = max(uD.y, 0.001);
	// Zoom = 1 のときは画面中央、寄るほど Center X/Y に近づく
	vec2  center = mix(vec2(0.5), uD.zw, clamp(1.0 - 1.0 / zoom, 0.0, 1.0));
	vec2  suv  = (uv - 0.5) / zoom + center;         // スクリーン上の UV
	float inside = step(0.0, suv.x) * step(suv.x, 1.0) * step(0.0, suv.y) * step(suv.y, 1.0);

	// ---- セル座標 ----------------------------------------------------
	vec2  g   = suv * cells;                            // 連続なセル座標
	float row = floor(g.y);
	float off = uC.w * 0.5 * mod(row, 2.0);             // 1行おきに半セルずらす
	vec2  cuv = vec2(g.x + off, g.y);
	vec2  cid = floor(cuv);
	vec2  p   = fract(cuv);                             // セル内 0..1

	// 1ピクセルあたりのセル量（AA 幅やミップ選択に使用）
	vec2  dX = dFdx(g);
	vec2  dY = dFdy(g);
	vec2  fw = abs(dX) + abs(dY);
	float px = max(fw.x, fw.y);
	float w  = max(px * 0.75, uB.z * 0.5);

	// ---- 元画像の色 --------------------------------------------------
	// 記事の「セル中心でサンプリング」+ セル面積ぶんのミップで平均色を取る
	vec2  srcRes   = vec2(textureSize(RGBS_SRC, 0));
	vec2  centerUV = vec2((cid.x + 0.5 - off) / cells.x, (cid.y + 0.5) / cells.y);
	float lod      = max(0.0, log2(max(srcRes.x / cells.x, srcRes.y / cells.y)));
	vec4  cellCol  = textureLod(RGBS_SRC, centerUV, lod);
	vec4  freeCol  = texture(RGBS_SRC, suv);
	vec3  src      = mix(freeCol.rgb, cellCol.rgb, step(0.5, uB.w));

	// ---- 画素マスク --------------------------------------------------
	vec3 mask = vec3(0.0);
	vec3 avg  = vec3(1.0);   // セル全体でのマスク平均（遠景フェード・ゲイン補正用）

	if (mode == 0)
	{
		// 記事の方式: 画素形状テクスチャを各セルに乗算
		// fract した UV でも、連続座標の微分を渡すことでセル境界でミップが壊れない
		vec4 sh = textureGrad(RGBS_SHAPE, p, dX, dY);
		mask = sh.rgb;
		avg  = textureLod(RGBS_SHAPE, vec2(0.5), 16.0).rgb; // 最小ミップ = 平均色
	}
	else if (mode == 1)
	{
		// LED ドット（白）
		vec2  b = vec2(0.5 * s);
		float r = b.x * rnd;
		mask = vec3(cover(sdRoundBox(p - 0.5, b, r), w));
		avg  = vec3(roundBoxArea(b, r));
	}
	else if (mode == 2)
	{
		// RGB 縦ストライプ
		vec2  b = vec2(s / 6.0, 0.5 * subH);
		float r = min(b.x, b.y) * rnd;
		for (int k = 0; k < 3; k++)
		{
			vec2 c = vec2((float(k) + 0.5) / 3.0, 0.5);
			mask[k] = cover(sdRoundBox(p - c, b, r), w);
		}
		avg = vec3(roundBoxArea(b, r));
	}
	else
	{
		// RGB トライアド（R G 上段 / B 下段中央）
		vec2  b = vec2(0.24 * s);
		float r = b.x * rnd;
		vec2 c0 = vec2(0.25, 0.70);
		vec2 c1 = vec2(0.75, 0.70);
		vec2 c2 = vec2(0.50, 0.27);
		mask = vec3(cover(sdRoundBox(p - c0, b, r), w),
		            cover(sdRoundBox(p - c1, b, r), w),
		            cover(sdRoundBox(p - c2, b, r), w));
		avg  = vec3(roundBoxArea(b, r));
	}

	// ---- 遠景フェード（セルが数ピクセル以下になったら平均値へ） -------
	// RGB 分割モードは素子がセルの 1/3 (トライアドは 1/2) の細かさなので、その分早めにフェードする
	float freq = (mode == 2) ? 3.0 : ((mode == 3) ? 2.0 : 1.0);
	float far  = smoothstep(0.3, 0.75, px * freq) * clamp(uC.z, 0.0, 1.0);
	mask = mix(mask, avg, far);

	// ---- 明るさ補正 --------------------------------------------------
	// マスクで暗くなった分を 1/平均 で持ち上げる（記事の「暗くなる」問題への対処）
	// チャンネルごとに補正するので、色付きの形状テクスチャでもホワイトバランスが崩れない
	vec3 gain = mix(vec3(1.0), 1.0 / max(avg, vec3(0.02)), clamp(uC.x, 0.0, 1.0));

	// Black Level: 消灯中の素子がうっすら見える
	return mask * (src * gain * uA.w + uC.y) * inside;
}
