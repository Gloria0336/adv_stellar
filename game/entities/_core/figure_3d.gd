class_name Figure3D
extends Node3D
## 3D 角色與生物（規格：docs/art3d/MOTHERSHIP_3D_SPEC.md「角色」、EXPEDITION_3D_SPEC.md）。
## 模型面向 +Z，含 idle 與 walk 動畫；遠征用的另有 run 與單次動作（attack、melee、hurt…）。
## 由持有者每幀呼叫 sync，本身不含邏輯。

const HEROINE := "res://assets/ship3d/characters/chr_heroine"
const CREW := "res://assets/ship3d/characters/chr_crew"
const HEIGHT := 1.1
const TURN_RATE := 14.0
const LOOPS: Array[String] = ["idle", "walk", "run"]

var gait := "walk"               # 移動時播的動畫
var gait_speed := 1.0

var _anim: AnimationPlayer
var _upper: AnimationPlayer      # 單次動作：不含腿部，才能邊跑邊攻擊
var _view: SceneView3D
var _toward := Vector2.ZERO      # 單次動作期間面對的方向；ZERO＝不改朝向

## 建立並掛到畫面；模型未交付回 null。suit 有給才換制服色。
static func create(view: SceneView3D, model: String, suit: Variant = null) -> Figure3D:
	var body := SceneView3D.load_model(model)
	if body == null:
		return null
	var f := Figure3D.new()
	f._view = view
	f.add_child(body)
	SceneView3D._light(body, true)
	f._anim = body.find_children("*", "AnimationPlayer", true, false)[0]
	for a in LOOPS:
		if f._anim.has_animation(a):
			f._anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
	if suit != null:
		for mi: MeshInstance3D in SceneView3D._meshes(body):
			for s in mi.mesh.get_surface_count():
				var mat := mi.mesh.surface_get_material(s)
				if mat and mat.resource_name in ["suit", "suit_dark"]:
					var dyed: StandardMaterial3D = mat.duplicate()
					dyed.albedo_color = suit if mat.resource_name == "suit" else (suit as Color).darkened(0.45)
					mi.set_surface_override_material(s, dyed)
	view.add_child(f)
	f._anim.play("idle")
	return f

func sync(pos: Vector2, facing: Vector2, moving: bool, delta: float) -> void:
	position = _view.to_3d(pos)
	if _upper and _upper.is_playing() and _toward != Vector2.ZERO:
		facing = _toward
	rotation.y = lerp_angle(rotation.y, atan2(facing.x, facing.y), 1.0 - exp(-TURN_RATE * delta))
	var want := gait if moving else "idle"
	if _anim.current_animation != want:
		_anim.play(want, 0.12)
	_anim.speed_scale = gait_speed if moving else 1.0

## 播一次動作（攻擊、受傷），腿照常走。toward 有給就在動作期間面對該方向。
func act(action: String, toward := Vector2.ZERO) -> void:
	if not _anim.has_animation(action):
		return
	if _upper == null:
		_make_upper()
	_toward = toward
	_upper.stop()
	_upper.play(action)

## 倒地：播完停在最後一格。沒有這個動作回傳 false。
func fall() -> bool:
	if not _anim.has_animation("down"):
		return false
	if _upper:
		_upper.stop()
	_anim.speed_scale = 1.0
	_anim.play("down", 0.08)
	return true

## 排在原播放器之後，同一根骨頭以這裡的動作為準。
func _make_upper() -> void:
	_upper = AnimationPlayer.new()
	var lib := AnimationLibrary.new()
	for a in _anim.get_animation_list():
		if a in LOOPS or a == "down" or a == "RESET":
			continue
		var copy: Animation = _anim.get_animation(a).duplicate(true)
		for t in range(copy.get_track_count() - 1, -1, -1):
			if "Leg" in String(copy.track_get_path(t)):
				copy.remove_track(t)
		lib.add_animation(a, copy)
	_upper.add_animation_library("", lib)
	_anim.get_parent().add_child(_upper)
	_upper.root_node = _upper.get_path_to(_anim.get_node(_anim.root_node))

## 把模型掛在手上；沒有 hand_r 掛點就不掛。
func hold(item: Node3D) -> void:
	var skeletons := find_children("*", "Skeleton3D", true, false)
	if skeletons.is_empty():
		return
	var skel: Skeleton3D = skeletons[0]
	var bone := skel.find_bone("hand_r")
	if bone < 0:
		return
	var grip := BoneAttachment3D.new()
	grip.bone_name = "hand_r"
	skel.add_child(grip)
	grip.add_child(item)
	# 規格：射擊時掛點的 +Z（武器前端）朝角色前方、+Y 朝上。實際擺出射擊姿勢來量，哪個方向
	# 相反就轉哪個，所以模型修好後不會轉兩次，不管修的是骨架還是動畫。
	_anim.play("shoot")
	_anim.seek(0.1, true)
	var pose := global_basis.inverse() * skel.global_basis * skel.get_bone_global_pose(bone).basis
	var front := -1.0 if pose.z.z < 0.0 else 1.0
	var up := -1.0 if pose.y.y < 0.0 else 1.0
	item.basis = Basis(Vector3(front * up, 0, 0), Vector3(0, up, 0), Vector3(0, 0, front))
	_anim.play("idle")
