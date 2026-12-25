extends Node2D
class_name Player
## 玩家佔位格（GD §6 母船可走動 hub）。WASD 移動。鏡頭已獨立為 CameraRig（跟隨＋邊緣捲動）。
## 暫用直接讀鍵；之後改走 entities/_core 的 MovementCore 原語（TECH_ARCHITECTURE §5）。

const SPEED := 280.0
const BODY_RADIUS := 18.0
const SUIT := Color(0.3, 0.7, 1.0)

var speed_scale := 1.0          # 由場景設定（遠征 Shift 衝刺加速 / 減速地形；母船走動較慢）
var collision_resolver := Callable()   # 可選 (from, to) -> 解析後座標（遠征注入障礙碰撞）；母船不設

var figure: Figure3D             # 母船的 3D 角色；null＝佔位外觀（遠征）
var body_radius := BODY_RADIUS   # 佔位外觀的大小
var flat := true:                # 畫佔位外觀（遠征、藍圖模式）；3D 畫面時關閉
	set(v):
		flat = v
		queue_redraw()
var facing := Vector2.RIGHT      # 最近移動朝向（供瞄準/感知參考）

func _process(delta: float) -> void:
	var dir := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_W):
		dir.y -= 1.0
	if Input.is_physical_key_pressed(KEY_S):
		dir.y += 1.0
	if Input.is_physical_key_pressed(KEY_A):
		dir.x -= 1.0
	if Input.is_physical_key_pressed(KEY_D):
		dir.x += 1.0
	if dir != Vector2.ZERO:
		if facing != dir.normalized():
			facing = dir.normalized()
			queue_redraw()
		var to := position + facing * SPEED * speed_scale * delta
		position = collision_resolver.call(position, to) if collision_resolver.is_valid() else to
	if figure:
		figure.sync(position, facing, dir != Vector2.ZERO, delta)

func _draw() -> void:
	if flat or figure == null:
		TopDownFigure.draw(self, body_radius, SUIT, facing)
