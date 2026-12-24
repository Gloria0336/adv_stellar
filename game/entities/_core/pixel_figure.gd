class_name PixelFigure
extends Sprite2D
## 像素角色（規格：docs/art/MOTHERSHIP_ART_SPEC.md「角色」）。每格 32×48、腳底在 (16,44)；
## 列＝下／上／右，左方向翻轉。走路圖未交付時沿用待機圖。

const FOOT := Vector2(16, 44)
const IDLE_FRAMES := 4
const WALK_FRAMES := 6
const IDLE_FPS := 4.0
const WALK_FPS := 10.0
const HEAD_PX := 30.0        # 身高（名牌、情緒圖示的位置用）

# 通用船員換色：制服三階藍 → 以 suit 為中階的三階色
const SWAP_SHADER := "
shader_type canvas_item;
uniform vec3 suit : source_color;
const vec3 A = vec3(30.0, 47.0, 102.0) / 255.0;
const vec3 B = vec3(60.0, 98.0, 181.0) / 255.0;
const vec3 C = vec3(121.0, 164.0, 234.0) / 255.0;
void fragment() {
	vec4 t = texture(TEXTURE, UV);
	if (distance(t.rgb, A) < 0.01) t.rgb = suit * 0.5;
	else if (distance(t.rgb, B) < 0.01) t.rgb = suit * 0.8;
	else if (distance(t.rgb, C) < 0.01) t.rgb = mix(suit, vec3(1.0), 0.35);
	COLOR = t;
}"

var _idle: Texture2D
var _walk: Texture2D
var _t := 0.0

## 建立角色；圖未交付回 null（呼叫端改用佔位外觀）。suit 有給才換制服色。
static func create(prefix: String, unit: float, suit: Variant = null) -> PixelFigure:
	var idle := ShipArt.tex("characters/%s_idle" % prefix)
	if idle == null:
		return null
	var f := PixelFigure.new()
	f._idle = idle
	f._walk = ShipArt.tex("characters/%s_walk" % prefix)
	f.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	f.centered = false
	f.offset = -FOOT
	f.scale = Vector2(unit, unit)
	f.vframes = 3
	if suit != null:
		var sh := Shader.new()
		sh.code = SWAP_SHADER
		f.material = ShaderMaterial.new()
		f.material.shader = sh
		f.material.set_shader_parameter("suit", suit)
	f.animate(Vector2.DOWN, false, 0.0)
	return f

func animate(facing: Vector2, moving: bool, delta: float) -> void:
	_t += delta
	var walking := moving and _walk != null
	texture = _walk if walking else _idle
	var n := WALK_FRAMES if walking else IDLE_FRAMES
	var row := 2 if absf(facing.x) >= absf(facing.y) else (0 if facing.y > 0.0 else 1)
	frame = 0                       # 先歸零，避免換圖時格號超界
	hframes = n
	frame = row * n + int(_t * (WALK_FPS if walking else IDLE_FPS)) % n
	flip_h = row == 2 and facing.x < 0.0

## 腳下影子（由持有者在 _draw 呼叫）。
static func draw_shadow(ci: CanvasItem, unit: float) -> void:
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.45))
	ci.draw_circle(Vector2.ZERO, 9.0 * unit, Color(0, 0, 0, 0.35))
	ci.draw_set_transform(Vector2.ZERO)
