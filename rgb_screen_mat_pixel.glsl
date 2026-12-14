// =====================================================================
//  RGB Screen  —  TouchDesigner GLSL MAT (Pixel Shader)
//  3D のジオメトリ（Rectangle SOP など、テクスチャ座標付き）に
//  RGB スクリーンを貼るマテリアル。カメラの遠近や角度に応じて
//  粒の見え方・モアレ抑制が自動で変わる。
//
//  Samplers ページ
//    sSource : 元画像の TOP        (Filter = Mipmap Linear)
//    sShape  : 画素形状テクスチャ  (Mode 0 で使用)
//  Vectors ページ
//    uA〜uD  : rgb_screen_core.glsl の先頭を参照
//    uE      = (Angle Falloff 0-1, Back Color, -, -)
//  同じネットワークに Text DAT「rgb_screen_core」を置くこと
// =====================================================================

uniform sampler2D sSource;
uniform sampler2D sShape;
uniform vec4 uE;

#define RGBS_SRC   sSource
#define RGBS_SHAPE sShape
#include <rgb_screen_core>

in Vertex
{
	vec4 color;
	vec3 worldSpacePos;
	vec2 texCoord0;
	flat int cameraIndex;
} iVert;

layout(location = 0) out vec4 oFragColor[TD_NUM_COLOR_BUFFERS];

void main()
{
	TDCheckDiscard();

	vec3 col = rgbScreen(iVert.texCoord0.st);

	// 斜めから見ると暗くなる（液晶の視野角）
	// 法線は画面上の微分から求めるので、ジオメトリに法線が無くても動く
	vec3  wp     = iVert.worldSpacePos;
	vec3  N      = normalize(cross(dFdx(wp), dFdy(wp)));
	vec3  camPos = uTDMats[iVert.cameraIndex].camInverse[3].xyz;
	vec3  V      = normalize(camPos - wp);
	float facing = abs(dot(N, V));
	col *= mix(1.0, pow(facing, 1.5), clamp(uE.x, 0.0, 1.0));

	// 裏面は画面ではなく筐体の色
	if (!gl_FrontFacing)
		col = vec3(uE.y);

	vec4 outcol = vec4(col, 1.0);
	TDAlphaTest(outcol.a);
	oFragColor[0] = TDOutputSwizzle(outcol);
	for (int i = 1; i < TD_NUM_COLOR_BUFFERS; i++)
		oFragColor[i] = vec4(0.0);
}
