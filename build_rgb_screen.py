# =====================================================================
#  build_rgb_screen.py
#  TouchDesigner の Textport で実行すると、いま開いているネットワークに
#  RGB スクリーン用コンポーネント (rgbScreen) とデモ入力を作成します。
#
#  使い方 (Textport: Dialogs > Textport and DATs):
#    RGB_SCREEN_DIR = '/path/to/rgbScreen'   # このフォルダの場所
#    exec(open(RGB_SCREEN_DIR + '/build_rgb_screen.py', encoding='utf-8').read())
#
#  できたら rgbScreen を右クリック > Save Component .tox... で保存すれば
#  他のプロジェクトでもドラッグ＆ドロップで使えます。
#
#  3D 用マテリアル版を作るときは:
#    RGB_SCREEN_DIR = '/path/to/rgbScreen'
#    RGB_SCREEN_NO_AUTORUN = True
#    exec(open(RGB_SCREEN_DIR + '/build_rgb_screen.py', encoding='utf-8').read())
#    build_rgb_screen_mat()
# =====================================================================

# 実行前に RGB_SCREEN_DIR が定義されていればそれを使う（無ければ既定値）
RGB_SCREEN_DIR = globals().get('RGB_SCREEN_DIR') or '/Users/keishu/TD/rgbScreen'

import os


def _setp(o, name, value=None, expr=None):
	"""パラメータを安全に設定（TDのバージョン差で無い場合は警告のみ）"""
	p = getattr(o.par, name, None)
	if p is None:
		print('[rgbScreen] skip: {}.par.{} not found'.format(o.name, name))
		return None
	try:
		if expr is not None:
			p.expr = expr
		else:
			p.val = value
	except Exception as e:
		print('[rgbScreen] could not set {}.par.{}: {}'.format(o.name, name, e))
	return p


def _set_vec_uniform(glsl, i, uname, exprs):
	"""GLSL TOP の Vectors ページに vec4 uniform を設定（新旧どちらの TD にも対応）"""
	comps = 'xyzw'
	# TD 2022.24000 以降: sequential parameter (vec0name, vec0valuex ...)
	seq = getattr(getattr(glsl, 'seq', None), 'vec', None)
	if seq is not None:
		if seq.numBlocks < i + 1:
			seq.numBlocks = i + 1
		if getattr(glsl.par, 'vec{}name'.format(i), None) is not None:
			glsl.par['vec{}name'.format(i)].val = uname
			for c, e in zip(comps, exprs):
				glsl.par['vec{}value{}'.format(i, c)].expr = e
			return
	# 旧バージョン: uniname0, value0x ...
	if getattr(glsl.par, 'uniname{}'.format(i), None) is not None:
		glsl.par['uniname{}'.format(i)].val = uname
		for c, e in zip(comps, exprs):
			glsl.par['value{}{}'.format(i, c)].expr = e
		return
	print('[rgbScreen] WARNING: uniform {} を設定できませんでした。手動で Vectors ページに追加してください'.format(uname))


def _unique_name(parent_comp, base):
	name, n = base, 1
	while parent_comp.op(name) is not None:
		n += 1
		name = '{}{}'.format(base, n)
	return name


def _read(fname):
	with open(os.path.join(RGB_SCREEN_DIR, fname), 'r', encoding='utf-8') as f:
		return f.read()


def _param_helpers(pg_holder):
	"""カスタムパラメータ作成用のヘルパー (pg_holder[0] が現在のページ)"""
	def menu(name, label, names, labels, default):
		p = pg_holder[0].appendMenu(name, label=label)[0]
		p.menuNames, p.menuLabels = names, labels
		p.default = default
		p.val = default
		return p

	def num(kind, name, label, default, lo, hi, clamp_lo=None):
		pg = pg_holder[0]
		fn = pg.appendInt if kind == 'int' else pg.appendFloat
		p = fn(name, label=label)[0]
		p.normMin, p.normMax = lo, hi
		if clamp_lo is not None:
			p.min, p.clampMin = clamp_lo, True
		p.default = default
		p.val = default
		return p

	def tog(name, label, default):
		p = pg_holder[0].appendToggle(name, label=label)[0]
		p.default = default
		p.val = default
		return p
	return menu, num, tog


def _append_screen_page(comp):
	"""TOP 版 / MAT 版 共通の「RGB Screen」ページ"""
	pgh = [comp.appendCustomPage('RGB Screen')]
	menu, num, tog = _param_helpers(pgh)
	menu('Mode', 'Mode',
	     ['texture', 'led', 'stripe', 'triad'],
	     ['Shape Texture', 'LED Dot', 'RGB Stripe (LCD)', 'RGB Triad (Delta)'],
	     'stripe')
	num('int', 'Cellsx', 'Pixel Num X', 160, 10, 1600, 1)
	tog('Squarecells', 'Square Cells (Y自動)', True)
	num('int', 'Cellsy', 'Pixel Num Y', 90, 10, 1600, 1)
	num('float', 'Intensity', 'Intensity', 1.0, 0, 4, 0)
	num('float', 'Autogain', 'Auto Gain', 1.0, 0, 1, 0)
	num('float', 'Dotsize', 'Dot Size', 0.85, 0, 1, 0)
	num('float', 'Subheight', 'Subpixel Height', 0.9, 0, 1, 0)
	num('float', 'Roundness', 'Roundness', 0.5, 0, 1, 0)
	num('float', 'Softness', 'Softness', 0.0, 0, 0.5, 0)
	tog('Quantize', 'Quantize (1セル1色)', True)
	tog('Rowoffset', 'Row Offset (1行おきにずらす)', False)
	num('float', 'Blacklevel', 'Black Level', 0.03, 0, 0.3, 0)
	num('float', 'Farfade', 'Far Fade (モアレ抑制)', 1.0, 0, 1, 0)
	num('float', 'Zoom', 'Zoom (カメラで寄る)', 1.0, 0.5, 20, 0.01)
	num('float', 'Centerx', 'Zoom Center X', 0.5, 0, 1)
	num('float', 'Centery', 'Zoom Center Y', 0.5, 0, 1)
	return pgh, menu, num, tog


def _set_screen_uniforms(glsl, aspect_expr):
	"""uA〜uD を設定。aspect_expr は 画面の縦/横 を返す式 (Square Cells 用)"""
	P = 'parent().par.'
	_set_vec_uniform(glsl, 0, 'uA', [
		P + 'Cellsx',
		'max(1, round({0}Cellsx * ({1}))) if {0}Squarecells else {0}Cellsy'.format(P, aspect_expr),
		P + 'Mode.menuIndex',
		P + 'Intensity',
	])
	_set_vec_uniform(glsl, 1, 'uB', [P + 'Dotsize', P + 'Roundness', P + 'Softness', 'float(' + P + 'Quantize)'])
	_set_vec_uniform(glsl, 2, 'uC', [P + 'Autogain', P + 'Blacklevel', P + 'Farfade', 'float(' + P + 'Rowoffset)'])
	_set_vec_uniform(glsl, 3, 'uD', [P + 'Subheight', P + 'Zoom', P + 'Centerx', P + 'Centery'])


def _create_common_children(comp):
	"""共通シェーダー DAT と、既定の画素形状 (Circle TOP)"""
	core = comp.create(textDAT, 'rgb_screen_core')
	core.nodeX, core.nodeY = -600, -550
	core.text = _read('rgb_screen_core.glsl')

	shape_default = comp.create(circleTOP, 'shape_default')
	shape_default.nodeX, shape_default.nodeY = -800, -300
	_setp(shape_default, 'outputresolution', 'custom')
	_setp(shape_default, 'resolutionw', 256)
	_setp(shape_default, 'resolutionh', 256)
	_setp(shape_default, 'radiusx', 0.42)
	_setp(shape_default, 'radiusy', 0.42)
	_setp(shape_default, 'softness', 0.08)
	return core, shape_default


def _apply_values(comp, values):
	for k, v in values.items():
		p = getattr(comp.par, k, None)
		if p is None:
			print('[rgbScreen] unknown parameter: ' + k)
		elif isinstance(v, str) and v.startswith('='):
			p.expr = v[1:]          # '=式' で Python 式として設定
		else:
			p.val = v


def _report(glsl):
	glsl.cook(force=True)
	errs = glsl.errors()
	if errs:
		print('[rgbScreen] GLSL errors in {}:\n{}'.format(glsl.path, errs))


def build_rgb_screen(root=None, name='rgbScreen', demo_io=True, x=200, y=0, res=(1920, 1080), **values):
	"""rgbScreen (TOP 版) コンポーネントを作成して返す。values でカスタムパラメータの初期値を上書きできる
	   例: build_rgb_screen(Mode='led', Cellsx=96, Glow=0.8)"""
	if root is None:
		root = ui.panes.current.owner if ui.panes.current else op('/project1')

	comp = root.create(baseCOMP, _unique_name(root, name))
	comp.nodeX, comp.nodeY = x, y
	comp.color = (0.25, 0.1, 0.35)

	pgh, menu, num, tog = _append_screen_page(comp)
	pgh[0] = comp.appendCustomPage('Output')
	pres = pgh[0].appendInt('Res', label='Resolution', size=2)
	pres[0].default, pres[1].default = 1920, 1080
	pres[0].val, pres[1].val = res
	num('float', 'Glow', 'Glow', 0.35, 0, 2, 0)
	num('float', 'Glowsize', 'Glow Size', 12, 0, 64, 0)

	# -----------------------------------------------------------------
	#  内部ネットワーク
	#   in1_src ─────────────┐
	#   in2_shape ┐          ├─ glsl ─┬────────────── add ─ out
	#   shape_default ─ switch_shape ┘ └─ blur ─ level ─┘
	# -----------------------------------------------------------------
	in_src = comp.create(inTOP, 'in1_src')
	in_src.nodeX, in_src.nodeY = -800, 200
	in_shape = comp.create(inTOP, 'in2_shape')
	in_shape.nodeX, in_shape.nodeY = -800, -100
	# COMP の入力順は In TOP の名前順で決まるので in1_ / in2_ で始める
	if comp.inputConnectors[0].inOP != in_src:
		print('[rgbScreen] WARNING: 入力の順番を確認してください (入力1 = in1_src, 入力2 = in2_shape)')

	core, shape_default = _create_common_children(comp)

	sw = comp.create(switchTOP, 'switch_shape')
	sw.nodeX, sw.nodeY = -600, -200
	sw.inputConnectors[0].connect(shape_default)
	sw.inputConnectors[1].connect(in_shape)
	# コンポーネントの2番目の入力に何か繋がっていれば外部の形状テクスチャを使う
	_setp(sw, 'index', expr="1 if any(c.inOP == op('in2_shape') and len(c.connections) > 0 "
	                         "for c in parent().inputConnectors) else 0")

	dat = comp.create(textDAT, 'rgb_screen_pixel')
	dat.nodeX, dat.nodeY = -400, -550
	dat.text = _read('rgb_screen_pixel.glsl')

	glsl = comp.create(glslTOP, 'glsl')
	glsl.nodeX, glsl.nodeY = -350, 0
	glsl.inputConnectors[0].connect(in_src)
	glsl.inputConnectors[1].connect(sw)
	_setp(glsl, 'pixeldat', dat.name)
	_setp(glsl, 'outputresolution', 'custom')
	_setp(glsl, 'resolutionw', expr='parent().par.Res1')
	_setp(glsl, 'resolutionh', expr='parent().par.Res2')
	_setp(glsl, 'format', 'rgba16float')        # 1.0 超えの値を保持してグローに使う
	_setp(glsl, 'inputfiltertype', 'mipmap')    # 形状テクスチャ/元画像をミップマップで読む
	_set_screen_uniforms(glsl, 'parent().par.Res2 / max(parent().par.Res1, 1)')

	# --- グロー (ぼんやり光る部分) ---
	P = 'parent().par.'
	blur = comp.create(blurTOP, 'glow_blur')
	blur.nodeX, blur.nodeY = -150, -150
	blur.inputConnectors[0].connect(glsl)
	_setp(blur, 'size', expr=P + 'Glowsize')

	level = comp.create(levelTOP, 'glow_level')
	level.nodeX, level.nodeY = 50, -150
	level.inputConnectors[0].connect(blur)
	_setp(level, 'brightness1', expr=P + 'Glow')

	add = comp.create(compositeTOP, 'glow_add')
	add.nodeX, add.nodeY = 250, 0
	add.inputConnectors[0].connect(glsl)
	add.inputConnectors[1].connect(level)
	_setp(add, 'operand', 'add')
	_setp(add, 'format', 'rgba16float')

	out = comp.create(outTOP, 'out1')
	out.nodeX, out.nodeY = 450, 0
	out.inputConnectors[0].connect(add)

	_apply_values(comp, values)
	_report(glsl)

	if not demo_io:
		return comp

	# -----------------------------------------------------------------
	#  デモ入力（外側）
	# -----------------------------------------------------------------
	src = root.create(moviefileinTOP, _unique_name(root, 'rgbScreen_src'))
	src.nodeX, src.nodeY = comp.nodeX - 250, comp.nodeY
	src.par.file.expr = "app.samplesFolder + '/Map/Jellybeans.1.jpg'"
	comp.inputConnectors[0].connect(src)

	view = root.create(nullTOP, _unique_name(root, 'rgbScreen_view'))
	view.nodeX, view.nodeY = comp.nodeX + 250, comp.nodeY
	view.inputConnectors[0].connect(comp.outputConnectors[0])
	view.viewer = True

	print('[rgbScreen] OK: {} を作成しました'.format(comp.path))
	return comp


def build_rgb_screen_mat(root=None, name='rgbScreenMAT', x=200, y=-300, **values):
	"""rgbScreenMAT (3D 用マテリアル版) コンポーネントを作成して返す。
	   中の GLSL MAT (rgbScreenMAT/mat) を Geometry COMP の Material に指定して使う。
	   元画像は「Screen」ページの Source TOP で指定する。
	   例: build_rgb_screen_mat(Source='/project1/moviefilein1', Cellsx=240)"""
	if root is None:
		root = ui.panes.current.owner if ui.panes.current else op('/project1')

	comp = root.create(baseCOMP, _unique_name(root, name))
	comp.nodeX, comp.nodeY = x, y
	comp.color = (0.1, 0.25, 0.4)

	pgh, menu, num, tog = _append_screen_page(comp)
	pgh[0] = comp.appendCustomPage('Screen')
	src_par = pgh[0].appendTOP('Source', label='Source TOP')[0]
	shape_par = pgh[0].appendTOP('Shape', label='Shape TOP (Mode 0, 空なら丸)')[0]
	num('float', 'Aspect', 'Screen Aspect (横/縦)', 16 / 9, 0.2, 4, 0.01)
	num('float', 'Anglefalloff', 'Angle Falloff (視野角)', 0.6, 0, 1, 0)
	num('float', 'Backcolor', 'Back Color (裏面)', 0.04, 0, 1, 0)

	core, shape_default = _create_common_children(comp)

	vdat = comp.create(textDAT, 'rgb_screen_mat_vertex')
	vdat.nodeX, vdat.nodeY = -400, -550
	vdat.text = _read('rgb_screen_mat_vertex.glsl')
	pdat = comp.create(textDAT, 'rgb_screen_mat_pixel')
	pdat.nodeX, pdat.nodeY = -200, -550
	pdat.text = _read('rgb_screen_mat_pixel.glsl')

	# Source TOP が未指定のときの代わり。暗いグレーにして、粒の形だけが見えるようにする
	# （白だと Auto Gain で持ち上がって画面が真っ白に光ってしまう）
	nosrc = comp.create(constantTOP, 'no_source')
	nosrc.nodeX, nosrc.nodeY = -800, 0
	_setp(nosrc, 'outputresolution', 'custom')
	_setp(nosrc, 'resolutionw', 16)
	_setp(nosrc, 'resolutionh', 16)
	for c in ('colorr', 'colorg', 'colorb'):
		_setp(nosrc, c, 0.05)

	mat = comp.create(glslMAT, 'mat')
	mat.nodeX, mat.nodeY = -350, 0
	_setp(mat, 'vdat', vdat.name)
	_setp(mat, 'pdat', pdat.name)
	_setp(mat, 'glslversion', 'glsl460')

	seq = mat.seq.sampler
	seq.numBlocks = 2
	mat.par.sampler0name = 'sSource'
	mat.par.sampler0top.expr = "parent().par.Source.eval() or op('no_source')"
	mat.par.sampler0filter = 'mipmaplinear'
	mat.par.sampler0extendu = mat.par.sampler0extendv = 'hold'
	mat.par.sampler1name = 'sShape'
	mat.par.sampler1top.expr = "parent().par.Shape.eval() or op('shape_default')"
	mat.par.sampler1filter = 'mipmaplinear'
	_setp(mat, 'sampler0anisotropy', '8x')
	_setp(mat, 'sampler1anisotropy', '8x')

	_set_screen_uniforms(mat, '1.0 / max(parent().par.Aspect, 0.01)')
	P = 'parent().par.'
	_set_vec_uniform(mat, 4, 'uE', [P + 'Anglefalloff', P + 'Backcolor', '0', '0'])

	_apply_values(comp, values)
	_report(mat)
	print('[rgbScreen] OK: {} を作成しました。Geometry COMP の Material に {} を指定してください'.format(comp.path, mat.path))
	return comp


# 他のスクリプトから読み込むときは RGB_SCREEN_NO_AUTORUN = True を先に定義する
# （フラグは読んだら消すので、次に exec したときは通常どおり自動で作成される）
if not globals().pop('RGB_SCREEN_NO_AUTORUN', False):
	build_rgb_screen()
