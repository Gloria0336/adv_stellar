extends Camera2D
class_name CameraRig
## 母船鏡頭：玩家移動時平滑跟隨；滑鼠移到畫面邊緣可暫時平移查看，
## 再次移動或按中鍵即回到玩家身上。follow=false（藍圖總覽）時不跟隨。

const EDGE := 28.0          # 邊緣感應像素
const PAN_SPEED := 1100.0   # 螢幕像素/秒（換算縮放，遠近手感一致）
const FOLLOW_RATE := 10.0

var home: Node2D            # 跟隨對象（玩家）
var follow := true
var _pos := Vector2.ZERO    # 未對齊的實際位置（顯示時對齊螢幕像素，像素圖才不會抖動）
var _tracking := true
var _last_home := Vector2.ZERO

func _ready() -> void:
	make_current()

## 立即對準跟隨對象（切層/切換檢視時用，避免長距離滑動）。
func snap_home() -> void:
	if home:
		center_on(home.global_position)
		_last_home = home.global_position
	_tracking = true

func center_on(p: Vector2) -> void:
	_pos = p
	global_position = _pos.snapped(Vector2.ONE / zoom)

func _process(delta: float) -> void:
	var dir := _edge_dir()
	if dir != Vector2.ZERO:
		center_on(_pos + dir.normalized() * PAN_SPEED / zoom.x * delta)
		_tracking = false
	if home == null:
		return
	if home.global_position != _last_home:
		_last_home = home.global_position
		_tracking = true
	if follow and _tracking:
		center_on(_pos.lerp(home.global_position, 1.0 - exp(-FOLLOW_RATE * delta)))

func _edge_dir() -> Vector2:
	var vp := get_viewport().get_visible_rect().size
	var m := get_viewport().get_mouse_position()
	var dir := Vector2.ZERO
	if m.x < EDGE:
		dir.x -= 1.0
	elif m.x > vp.x - EDGE:
		dir.x += 1.0
	if m.y < EDGE:
		dir.y -= 1.0
	elif m.y > vp.y - EDGE:
		dir.y += 1.0
	return dir

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_MIDDLE:
		snap_home()
