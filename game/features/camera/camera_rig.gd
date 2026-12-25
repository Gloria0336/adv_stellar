extends Camera2D
class_name CameraRig
## 母船鏡頭：玩家移動時平滑跟隨；滑鼠移到畫面邊緣可暫時平移查看，
## 再次移動或按中鍵即回到玩家身上。

const EDGE := 28.0          # 邊緣感應像素
const PAN_SPEED := 1100.0   # 螢幕像素/秒（換算縮放，遠近手感一致）
const FOLLOW_RATE := 10.0

var home: Node2D            # 跟隨對象（玩家）
var bounds := Rect2()       # 邊緣平移的範圍（目前甲板），避免把整艘船移出畫面
var _mouse_inside := true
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
	global_position = p

func _process(delta: float) -> void:
	var dir := _edge_dir()
	if dir != Vector2.ZERO:
		var to := global_position + dir.normalized() * PAN_SPEED / zoom.x * delta
		center_on(to.clamp(bounds.position, bounds.end) if bounds.has_area() else to)
		_tracking = false
	if home == null:
		return
	if home.global_position != _last_home:
		_last_home = home.global_position
		_tracking = true
	if _tracking:
		center_on(global_position.lerp(home.global_position, 1.0 - exp(-FOLLOW_RATE * delta)))

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_MOUSE_ENTER:
		_mouse_inside = true
	elif what == NOTIFICATION_WM_MOUSE_EXIT:
		_mouse_inside = false

## 滑鼠貼近哪一側邊緣；滑鼠離開遊戲畫面或指著按鈕時不平移。
func _edge_dir() -> Vector2:
	var vp := get_viewport().get_visible_rect().size
	var m := get_viewport().get_mouse_position()
	var dir := Vector2.ZERO
	if not _mouse_inside or not Rect2(Vector2.ZERO, vp).has_point(m) \
			or get_viewport().gui_get_hovered_control() is BaseButton:
		return dir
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
