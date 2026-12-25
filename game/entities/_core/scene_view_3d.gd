class_name SceneView3D
extends Node3D
## 3D 畫面的共用部分（母船 ShipView、遠征 ExpeditionView）：鏡頭、光線、座標換算、模型與材質。
## 只負責呈現：遊戲邏輯仍用 2D 座標（2D 的 x,y → 3D 的 x,z）。

const FOV := 34.0
const SHADOW_DIST := 45.0
const GLOW_COLORS := {
	"glow_warm": Color("ffd79a"), "glow_orange": Color("ff9a3c"), "glow_cyan": Color("6fe0ea"),
	"glow_green": Color("8fd0a0"), "glow_red": Color("e8554a"), "glow_purple": Color("9a62d6"),
}

var _dir: String                 # 模型資料夾
var _unit: float                 # 每 2D 單位的公尺數
var _origin: Vector2             # 3D 原點對應的 2D 座標
var _cam := Camera3D.new()
var _sun := DirectionalLight3D.new()
var _root := Node3D.new()        # 重建畫面時會整個清掉的內容
var _batch: Dictionary = {}      # [模型路徑, 物件名稱] -> Array[Transform3D]，同模型合併繪製

static var _scenes: Dictionary = {}
static var _mats: Dictionary = {}

func setup_scene(dir: String, unit: float, origin: Vector2, sky: Color) -> void:
	_dir = dir
	_unit = unit
	_origin = origin
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("b9b4c4")
	env.ambient_light_energy = 0.5
	_cam.environment = env
	_cam.fov = FOV
	_cam.near = 2.0      # 拉遠近平面，避免貼近的面互相閃爍
	_cam.far = 200.0
	add_child(_cam)
	_cam.make_current()
	_sun.rotation_degrees = Vector3(-62, -35, 0)
	_sun.light_color = Color("fff0d8")
	_sun.light_energy = 0.55
	_sun.shadow_enabled = true
	_sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	add_child(_sun)
	add_child(_root)

# --- 座標換算 ---

func to_3d(p: Vector2, height := 0.0) -> Vector3:
	var m := (p - _origin) * _unit
	return Vector3(m.x, height, m.y)

## 2D 座標（可帶高度）在螢幕上的位置。
func to_screen(p: Vector2, height := 0.0) -> Vector2:
	return _cam.unproject_position(to_3d(p, height))

## 螢幕位置對應的 2D 座標；height＝要對準離地多高的平面（公尺）。
func to_ground(screen: Vector2, height := 0.0) -> Vector2:
	var from := _cam.project_ray_origin(screen)
	var dir := _cam.project_ray_normal(screen)
	if dir.y > -0.01:
		return Vector2.INF
	var hit := from - dir * ((from.y - height) / dir.y)
	return _origin + Vector2(hit.x, hit.z) / _unit

## 鏡頭對準地面上的一點，往下俯 pitch 度；view_h＝畫面中央處涵蓋的 2D 高度。
func aim_camera(center: Vector2, view_h: float, pitch_deg: float) -> void:
	_cam.rotation_degrees = Vector3(-pitch_deg, 0, 0)
	_sun.directional_shadow_max_distance = maxf(SHADOW_DIST, view_h * _unit * 2.4)   # 拉遠時影子不消失
	_cam.position = to_3d(center) + _cam.basis.z * (view_h * _unit * 0.5 / tan(deg_to_rad(FOV * 0.5)))

# --- 合併繪製 ---

## 排入一個模型；part 有給時只畫模型裡那個名稱的物件。
func _queue(path: String, at: Vector3, yaw := 0.0, part := "") -> void:
	var key := [path, part]
	if not _batch.has(key):
		_batch[key] = []
	_batch[key].append(Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), at))

func _flush_all() -> void:
	for key: Array in _batch:
		_flush(key[0], key[1], _batch[key])
	_batch.clear()

func _flush(path: String, part: String, xforms: Array) -> void:
	var src := _model(path)
	if src == null:
		return
	_light(src, true)
	for mi: MeshInstance3D in _meshes(src):
		if part != "" and mi.name != part:
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = mi.mesh.duplicate()
		for s in mm.mesh.get_surface_count():
			var mat: Material = mi.get_surface_override_material(s)
			if mat:
				mm.mesh.surface_set_material(s, mat)
		mm.instance_count = xforms.size()
		for i in xforms.size():
			mm.set_instance_transform(i, xforms[i] * mi.transform)
		var node := MultiMeshInstance3D.new()
		node.multimesh = mm
		_root.add_child(node)
	src.free()

# --- 模型 ---

## 取模型實例；尚未交付回 null。path 相對於本畫面的模型資料夾、不含副檔名。
func _model(path: String) -> Node3D:
	return load_model(_dir + path)

static func load_model(path: String) -> Node3D:
	if not _scenes.has(path):
		var full := path + ".glb"
		_scenes[path] = load(full) if ResourceLoader.exists(full) else null
	return _scenes[path].instantiate() if _scenes[path] else null

static func _meshes(n: Node) -> Array:
	var out := n.find_children("*", "MeshInstance3D", true, false)
	if n is MeshInstance3D:
		out.append(n)
	return out

static func _flat_mat(col: Color) -> StandardMaterial3D:
	var key := "flat" + col.to_html()
	if not _mats.has(key):
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = col
		_mats[key] = mat
	return _mats[key]

## 發光材質：通電時顯示原色，斷電時變暗。回傳這個模型的主要燈色。
static func _light(n: Node3D, on: bool) -> Color:
	var glow: Color = GLOW_COLORS["glow_warm"]
	for mi: MeshInstance3D in _meshes(n):
		for s in mi.mesh.get_surface_count():
			var mat := mi.mesh.surface_get_material(s)
			if mat and GLOW_COLORS.has(mat.resource_name):
				glow = GLOW_COLORS[mat.resource_name]
				mi.set_surface_override_material(s, _flat_mat(glow if on else glow.darkened(0.72)))
	return glow

static func _clear_mat(col: Color, on_top := false) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = col
	mat.no_depth_test = on_top
	mat.render_priority = 1 if on_top else -1
	return mat
