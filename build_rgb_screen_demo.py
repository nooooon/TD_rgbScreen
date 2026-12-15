# =====================================================================
#  build_rgb_screen_demo.py
#  rgbScreen のデモネットワークを /project1 に作成します。
#  (rgbScreen_demo.toe はこのスクリプトで作ったものです)
#
#  Textport で実行:
#    RGB_SCREEN_DIR = '/path/to/rgbScreen'   # このフォルダの場所
#    exec(open(RGB_SCREEN_DIR + '/build_rgb_screen_demo.py', encoding='utf-8').read())
# =====================================================================

RGB_SCREEN_DIR = globals().get('RGB_SCREEN_DIR') or '/Users/keishu/TD/rgbScreen'
RGB_SCREEN_NO_AUTORUN = True
exec(open(RGB_SCREEN_DIR + '/build_rgb_screen.py', encoding='utf-8').read())


README_TEXT = """RGB Screen デモ
================

映像を RGB の粒でできた画面（液晶 / LED / ブラウン管）に変換するシェーダーのデモです。

■ 見方
  controls を選択して、パラメータの View / Source を切り替えてください。
  F1 でパフォームモード（全画面表示）、Esc で戻ります。

  View
    Grid 2x2   : 4種類の画素配列を並べて比較
    3D         : 3D のモニターに RGB スクリーンを貼り、カメラで寄っていくアニメーション
                 （GLSL MAT 版。遠近や斜めの角度も反映される）
    Zoom       : 画面にカメラで寄ったり引いたりするアニメーション
                 （寄ると RGB のサブピクセル、引くと普通の映像に見える）
    LCD / LED / CRT / Texture : それぞれを単体で表示
  Source
    Animation  : ランプ + テキストのアニメーション
    Image      : TouchDesigner 付属のサンプル画像 (Jellybeans)

■ 4種類のスクリーン
  screen_lcd      Mode = RGB Stripe    液晶のマクロ撮影風
  screen_led      Mode = LED Dot       LED ビジョン風（丸いドット + 強めのグロー）
  screen_crt      Mode = RGB Triad     ブラウン管のシャドウマスク風（Row Offset ON）
  screen_texture  Mode = Shape Texture 画素形状テクスチャを乗算
                  2番目の入力の shape_rgb を差し替えると画素の形が変わる
  screen_zoom     Zoom パラメータをアニメーション
  screen_mat      3D 用マテリアル版。scene_screen (Geometry COMP) の Material に
                  screen_mat/mat を指定している。元映像は Screen ページの Source TOP
  scene_cam       カメラ。Anim ページの T (0=引き, 1=寄り) を式で動かしている

■ 自分の映像に使う
  rgbScreen 系の COMP は同じものです。どれか1つを右クリック >
  Save Component .tox... で保存すれば、他のプロジェクトにドラッグして使えます。
  入力1 = 元映像、入力2 (任意) = 画素形状テクスチャ。
  パラメータは COMP の「RGB Screen」「Output」ページにあります。

■ 3D で自分のモデルに使う
  screen_mat を .tox で保存して読み込み、Geometry COMP の Material に
  <COMP名>/mat を指定します。ジオメトリにはテクスチャ座標 (uv) が必要です
  (Rectangle SOP なら Texture Coordinates = Face)。
  画面の縦横比は Screen ページの Screen Aspect に入れてください。

■ シェーダー
  各 COMP の中の rgb_screen_core (Text DAT) が共通部分、
  rgb_screen_pixel (TOP 版) / rgb_screen_mat_vertex, rgb_screen_mat_pixel (MAT 版) が
  それを #include して使っています。
"""


def _label(root, name, text, x, y):
	t = root.create(textTOP, name)
	t.nodeX, t.nodeY = x, y
	t.par.text = text
	t.par.outputresolution = 'custom'
	t.par.resolutionw, t.par.resolutionh = 960, 540
	t.par.fontsizexunit = 'pixels'
	t.par.fontsizex = 28
	t.par.alignx = 'left'
	t.par.aligny = 'top'
	t.par.bgalpha = 0.0
	return t



def build_3d(root, srcnull):
	"""3D のモニターに rgbScreenMAT を貼ったシーン。グロー付きの TOP を返す"""
	x0, y0 = 0, -900
	matc = build_rgb_screen_mat(root=root, name='screen_mat', x=x0, y=y0,
	                            Source='=me.parent().op("source")', Mode='stripe', Cellsx=240,
	                            Dotsize=0.85, Roundness=0.35, Aspect=16 / 9)

	# --- 画面 (Rectangle SOP 16:9) ---
	geo = root.create(geometryCOMP, 'scene_screen')
	geo.nodeX, geo.nodeY = x0 + 200, y0
	for c in list(geo.children):
		c.destroy()
	rect = geo.create(rectangleSOP, 'screen_rect')
	rect.par.sizex, rect.par.sizey = 1.6, 0.9
	rect.par.texture = 'face'
	rect.render = rect.display = True
	geo.par.material = matc.op('mat').path

	# --- 筐体 (Box SOP) ---
	bezel = root.create(geometryCOMP, 'scene_bezel')
	bezel.nodeX, bezel.nodeY = x0 + 200, y0 - 150
	for c in list(bezel.children):
		c.destroy()
	box = bezel.create(boxSOP, 'bezel_box')
	box.par.sizex, box.par.sizey, box.par.sizez = 1.7, 1.0, 0.06
	box.par.tz = -0.032
	box.render = box.display = True
	bmat = root.create(constantMAT, 'bezel_mat')
	bmat.nodeX, bmat.nodeY = x0 + 400, y0 - 150
	bmat.par.colorr = bmat.par.colorg = bmat.par.colorb = 0.035
	bezel.par.material = bmat.path

	# --- カメラ: T = 0 で全体、T = 1 で画面すれすれまで斜めに寄る ---
	cam = root.create(cameraCOMP, 'scene_cam')
	cam.nodeX, cam.nodeY = x0 + 200, y0 - 300
	pg = cam.appendCustomPage('Anim')
	tp = pg.appendFloat('T', label='T (0=引き 1=寄り)')[0]
	tp.normMin, tp.normMax = 0, 1
	tp.expr = '0.5 - 0.5 * math.cos(absTime.seconds * 0.35)'
	# COMP の式では op() が子を探しに行くので、me.parent() から兄弟を参照する
	T = "me.parent().op('scene_cam').par.T"
	D = '(3.2 * pow(0.02, {}))'.format(T)          # カメラ距離 3.2 -> 0.064 (指数的に寄る)
	TH = '({} * 0.85)'.format(T)                   # 回り込み角 (rad)
	target = root.create(nullCOMP, 'scene_target')
	target.nodeX, target.nodeY = x0 + 400, y0 - 300
	target.par.tx.expr = '0.30 * {}'.format(T)
	target.par.ty.expr = '0.10 * {}'.format(T)
	TX, TY = "me.parent().op('scene_target').par.tx", "me.parent().op('scene_target').par.ty"
	cam.par.tx.expr = '{} + {} * math.sin({})'.format(TX, D, TH)
	cam.par.ty.expr = '{} + {} * 0.12'.format(TY, D)
	cam.par.tz.expr = '{} * math.cos({})'.format(D, TH)
	cam.par.lookat = target.path
	cam.par.near = 0.002
	cam.par.far = 100
	cam.par.fov = 40

	render = root.create(renderTOP, 'scene_render')
	render.nodeX, render.nodeY = x0 + 650, y0
	render.par.camera = cam.name
	render.par.geometry = '{} {}'.format(geo.name, bezel.name)
	render.par.lights = ''
	render.par.outputresolution = 'custom'
	render.par.resolutionw, render.par.resolutionh = 1920, 1080
	render.par.format = 'rgba16float'
	render.par.bgcolorr = render.par.bgcolorg = render.par.bgcolorb = 0.012
	render.par.bgcolora = 1

	# --- グロー ---
	blur = root.create(blurTOP, 'scene_glow_blur')
	blur.nodeX, blur.nodeY = x0 + 850, y0 - 150
	blur.inputConnectors[0].connect(render)
	blur.par.size = 14
	lev = root.create(levelTOP, 'scene_glow_level')
	lev.nodeX, lev.nodeY = x0 + 1050, y0 - 150
	lev.inputConnectors[0].connect(blur)
	lev.par.brightness1 = 0.35
	add = root.create(compositeTOP, 'scene_out')
	add.nodeX, add.nodeY = x0 + 1250, y0
	add.inputConnectors[0].connect(render)
	add.inputConnectors[1].connect(lev)
	add.par.operand = 'add'
	return add


def build_demo(root=None):
	root = root or op('/project1')

	# -------------------------------------------------------------
	#  操作パネル
	# -------------------------------------------------------------
	ctrl = root.create(baseCOMP, 'controls')
	ctrl.nodeX, ctrl.nodeY = -800, 500
	ctrl.color = (0.6, 0.35, 0.1)
	pg = ctrl.appendCustomPage('Demo')
	v = pg.appendMenu('View', label='View')[0]
	v.menuNames = ['grid', '3d', 'zoom', 'lcd', 'led', 'crt', 'texture']
	v.menuLabels = ['Grid 2x2', '3D (GLSL MAT)', 'Zoom', 'LCD (RGB Stripe)', 'LED Dot', 'CRT (RGB Triad)', 'Shape Texture']
	v.default = v.val = 'grid'
	s = pg.appendMenu('Source', label='Source')[0]
	s.menuNames = ['anim', 'image']
	s.menuLabels = ['Animation', 'Image (Jellybeans)']
	s.default = s.val = 'anim'
	ctrl.viewer = False

	readme = root.create(textDAT, 'README')
	readme.nodeX, readme.nodeY = -800, 250
	readme.text = README_TEXT
	readme.viewer = True

	# -------------------------------------------------------------
	#  ソース映像
	# -------------------------------------------------------------
	keys = root.create(tableDAT, 'anim_keys')
	keys.nodeX, keys.nodeY = -1200, 0
	keys.clear()
	keys.appendRow(['pos', 'r', 'g', 'b', 'a'])
	for i, (r, g, b) in enumerate([(1, 0, 0.2), (1, 0.8, 0), (0.1, 1, 0.2), (0, 0.8, 1), (0.3, 0.1, 1), (1, 0, 0.8), (1, 0, 0.2)]):
		keys.appendRow([round(i / 6, 4), r, g, b, 1])

	ramp = root.create(rampTOP, 'anim_ramp')
	ramp.nodeX, ramp.nodeY = -1000, 0
	ramp.par.dat = keys.name
	ramp.par.type = 'horizontal'
	ramp.par.outputresolution = 'custom'
	ramp.par.resolutionw, ramp.par.resolutionh = 1280, 720
	ramp.par.phase.expr = 'absTime.seconds * 0.08'
	ramp.par.extendleft = 'repeat'
	if root.op('anim_ramp_keys'):          # Ramp TOP が自動で作るキー表は使わない
		root.op('anim_ramp_keys').destroy()

	ball = root.create(circleTOP, 'anim_ball')
	ball.nodeX, ball.nodeY = -1000, -150
	ball.par.outputresolution = 'custom'
	ball.par.resolutionw, ball.par.resolutionh = 1280, 720
	ball.par.radiusx = ball.par.radiusy = 0.13
	ball.par.softness = 0.01
	ball.par.centerx.expr = 'math.sin(absTime.seconds * 0.9) * 0.35'
	ball.par.centery.expr = 'math.cos(absTime.seconds * 1.3) * 0.25'

	txt = root.create(textTOP, 'anim_text')
	txt.nodeX, txt.nodeY = -1000, -300
	txt.par.text = 'RGB SCREEN'
	txt.par.outputresolution = 'custom'
	txt.par.resolutionw, txt.par.resolutionh = 1280, 720
	txt.par.fontsizexunit = 'pixels'
	txt.par.fontsizex = 130
	txt.par.bgalpha = 0.0
	try:
		txt.par.font = 'Arial Black'
	except Exception:
		pass

	over1 = root.create(overTOP, 'anim_over1')
	over1.nodeX, over1.nodeY = -800, -100
	over1.inputConnectors[0].connect(ball)
	over1.inputConnectors[1].connect(ramp)

	over2 = root.create(overTOP, 'anim_over2')
	over2.nodeX, over2.nodeY = -650, -200
	over2.inputConnectors[0].connect(txt)
	over2.inputConnectors[1].connect(over1)

	img = root.create(moviefileinTOP, 'src_image')
	img.nodeX, img.nodeY = -800, -450
	img.par.file.expr = "app.samplesFolder + '/Map/Jellybeans.1.jpg'"

	src = root.create(switchTOP, 'src_select')
	src.nodeX, src.nodeY = -450, -250
	src.inputConnectors[0].connect(over2)
	src.inputConnectors[1].connect(img)
	src.par.index.expr = "op('controls').par.Source.menuIndex"

	srcnull = root.create(nullTOP, 'source')
	srcnull.nodeX, srcnull.nodeY = -300, -250
	srcnull.inputConnectors[0].connect(src)

	# R/G/B に色分けした画素形状テクスチャ
	shape_r = root.create(circleTOP, 'shape_r')
	shape_g = root.create(circleTOP, 'shape_g')
	shape_b = root.create(circleTOP, 'shape_b')
	for i, (c, col) in enumerate([(shape_r, (1, 0, 0)), (shape_g, (0, 1, 0)), (shape_b, (0, 0, 1))]):
		c.nodeX, c.nodeY = -650 + i * 0, -650 - i * 120
		c.par.outputresolution = 'custom'
		c.par.resolutionw, c.par.resolutionh = 256, 256
		c.par.radiusunit = 'fraction'
		c.par.radiusx, c.par.radiusy = 0.13, 0.36
		c.par.softness = 0.04
		c.par.fillcolorr, c.par.fillcolorg, c.par.fillcolorb = col
		c.par.centerx = (-1 + i) / 3.0
	shape_add1 = root.create(compositeTOP, 'shape_add1')
	shape_add1.nodeX, shape_add1.nodeY = -450, -700
	shape_add1.par.operand = 'add'
	for c in (shape_r, shape_g, shape_b):
		shape_add1.inputConnectors[len(shape_add1.inputs)].connect(c)
	shape = root.create(nullTOP, 'shape_rgb')
	shape.nodeX, shape.nodeY = -300, -700
	shape.inputConnectors[0].connect(shape_add1)

	# -------------------------------------------------------------
	#  スクリーン 4種 + ズーム
	# -------------------------------------------------------------
	common = dict(root=root, demo_io=False, res=(960, 540))
	screens = [
		build_rgb_screen(name='screen_lcd', x=0, y=300, Mode='stripe', Cellsx=160,
		                 Dotsize=0.85, Roundness=0.35, Glow=0.25, **common),
		build_rgb_screen(name='screen_led', x=0, y=100, Mode='led', Cellsx=96,
		                 Dotsize=0.72, Roundness=1.0, Blacklevel=0.06, Glow=0.8, Glowsize=10, **common),
		build_rgb_screen(name='screen_crt', x=0, y=-100, Mode='triad', Cellsx=120,
		                 Dotsize=0.9, Roundness=1.0, Rowoffset=True, Softness=0.05, Glow=0.5, **common),
		build_rgb_screen(name='screen_texture', x=0, y=-300, Mode='texture', Cellsx=110,
		                 Glow=0.4, **common),
	]
	zoom = build_rgb_screen(name='screen_zoom', x=0, y=-550, root=root, demo_io=False, res=(1920, 1080),
	                        Mode='stripe', Cellsx=320, Dotsize=0.85, Roundness=0.35, Glow=0.3,
	                        Zoom='=pow(24.0, 0.5 - 0.5 * math.cos(absTime.seconds * 0.45))',
	                        Centerx=0.36, Centery=0.55)
	for sc in screens + [zoom]:
		sc.inputConnectors[0].connect(srcnull)
	screens[3].inputConnectors[1].connect(shape)

	labels = ['LCD  /  Mode: RGB Stripe', 'LED  /  Mode: LED Dot', 'CRT  /  Mode: RGB Triad + Row Offset',
	          'Shape Texture  /  RGB split shape']
	labeled = []
	for i, (sc, lab) in enumerate(zip(screens, labels)):
		t = _label(root, 'label{}'.format(i + 1), '  ' + lab, 250, sc.nodeY + 60)
		o = root.create(overTOP, 'labeled{}'.format(i + 1))
		o.nodeX, o.nodeY = 450, sc.nodeY
		o.inputConnectors[0].connect(t)
		o.inputConnectors[1].connect(sc.outputConnectors[0])
		labeled.append(o)

	grid = root.create(layoutTOP, 'grid')
	grid.nodeX, grid.nodeY = 650, 0
	for o in labeled:
		grid.inputConnectors[len(grid.inputs)].connect(o)
	grid.par.align = 'gridrows'
	grid.par.maxcols = 2
	grid.par.outputresolution = 'custom'
	grid.par.resolutionw, grid.par.resolutionh = 1920, 1080
	grid.par.format = 'rgba16float'

	view = root.create(switchTOP, 'view_select')
	view.nodeX, view.nodeY = 850, 0
	scene = build_3d(root, srcnull)
	for t in [grid, scene, zoom] + labeled:
		view.inputConnectors[len(view.inputs)].connect(t.outputConnectors[0])
	view.par.index.expr = "op('controls').par.View.menuIndex"
	view.par.outputresolution = 'custom'
	view.par.resolutionw, view.par.resolutionh = 1920, 1080

	final = root.create(nullTOP, 'final')
	final.nodeX, final.nodeY = 1050, 0
	final.inputConnectors[0].connect(view)
	final.viewer = True
	final.display = True

	out = root.create(outTOP, 'out1')       # /project1 の Top (パフォームモードで表示)
	out.nodeX, out.nodeY = 1250, 0
	out.inputConnectors[0].connect(final)

	root.par.w, root.par.h = 1920, 1080
	print('[rgbScreen] demo built in ' + root.path)
	return final


if not globals().pop('RGB_SCREEN_DEMO_NO_AUTORUN', False):
	build_demo()
