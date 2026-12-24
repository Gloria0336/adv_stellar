class_name Figure3D
extends Node3D
## 3D 角色（規格：docs/art3d/MOTHERSHIP_3D_SPEC.md「角色」）。模型面向 +Z，含 idle 與 walk 動畫。
## 由持有者（主角／船員的 2D 節點）每幀呼叫 sync，本身不含邏輯。

const HEIGHT := 1.1
const TURN_RATE := 14.0

var _anim: AnimationPlayer
var _view: ShipView

## 建立並掛到母船畫面；模型未交付回 null。suit 有給才換制服色。
static func create(view: ShipView, model: String, suit: Variant = null) -> Figure3D:
	var body := ShipView._model("characters/" + model)
	if body == null:
		return null
	var f := Figure3D.new()
	f._view = view
	f.add_child(body)
	f._anim = body.find_children("*", "AnimationPlayer", true, false)[0]
	for a: String in ["idle", "walk"]:
		f._anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
	if suit != null:
		for mi: MeshInstance3D in ShipView._meshes(body):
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
	rotation.y = lerp_angle(rotation.y, atan2(facing.x, facing.y), 1.0 - exp(-TURN_RATE * delta))
	var want := "walk" if moving else "idle"
	if _anim.current_animation != want:
		_anim.play(want, 0.12)
