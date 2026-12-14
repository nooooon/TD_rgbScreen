// =====================================================================
//  RGB Screen  —  TouchDesigner GLSL TOP (Pixel Shader)
//  Input 0 : 元画像
//  Input 1 : 画素形状テクスチャ (Mode 0 で使用)
//  同じネットワークに rgb_screen_core.glsl の中身を入れた Text DAT
//  「rgb_screen_core」を置いてください（下の #include で読み込みます）。
//  GLSL TOP の Input Smoothness は "Mipmap Pixel" にするとモアレが減ります。
//  パラメータ (uA〜uD) の意味は rgb_screen_core.glsl の先頭を参照。
// =====================================================================

#define RGBS_SRC   sTD2DInputs[0]
#define RGBS_SHAPE sTD2DInputs[1]
#include <rgb_screen_core>

out vec4 fragColor;

void main()
{
	fragColor = TDOutputSwizzle(vec4(rgbScreen(vUV.st), 1.0));
}
