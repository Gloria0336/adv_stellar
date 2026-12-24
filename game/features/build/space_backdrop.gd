class_name SpaceBackdrop
extends Control
## 母船背後的星空（純表現層）。固定種子；隨鏡頭微幅位移，做出遠近感。

const STAR_COUNT := 170
const PARALLAX := 0.12
const SKY := Color(0.025, 0.035, 0.065)

var _stars: Array[Vector3] = []   # x, y（0..1 正規座標）, z＝亮度

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var r := RandomNumberGenerator.new()
	r.seed = 20260614
	for i in STAR_COUNT:
		_stars.append(Vector3(r.randf(), r.randf(), r.randf()))

func _process(_delta: float) -> void:
	queue_redraw()

func _draw() -> void:
	var vp := get_viewport_rect().size
	draw_rect(Rect2(Vector2.ZERO, vp), SKY)
	var cam := get_viewport().get_camera_2d()
	var shift := cam.global_position * PARALLAX if cam else Vector2.ZERO
	for s in _stars:
		var p := Vector2(s.x * vp.x, s.y * vp.y) - shift * (0.4 + s.z)
		draw_circle(Vector2(fposmod(p.x, vp.x), fposmod(p.y, vp.y)),
			0.7 + s.z * 0.9, Color(0.82, 0.90, 1.0, 0.25 + s.z * 0.5))
