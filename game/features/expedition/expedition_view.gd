class_name ExpeditionView
extends SceneView3D
## 遠征 3D 畫面（規格：docs/art3d/EXPEDITION_3D_SPEC.md）。只負責呈現：移動、戰鬥、感知都在
## expedition.gd 與 CombatSystem 用 2D 座標計算，這裡換算成公尺（40 單位＝1 公尺，障礙一格 1.5 公尺）。

const DIR := "res://assets/expedition3d/"
const UNIT_M := 1.0 / 40.0
const PITCH := 55.0
const VIEW_H := 14.0                  # 畫面中央處涵蓋的高度（公尺）
const FOLLOW_RATE := 6.0
const EDGE_SHOWN := 2.5               # 鏡頭最多照到邊界外多少（公尺）
const GROUND_M := 6.0
const CLIFF_M := 3.0
const OUTER_TILES := 3                # 邊界外多鋪幾片地面
const SKY := Color("26301f")
const AIM_HEIGHT := 0.4               # 滑鼠瞄準的高度：生物身體中段
const SHOT_HEIGHT := 0.6
const FADE_ALPHA := 0.28
const FADE_RATE := 8.0
const BODY_LINGER := 1.6              # 倒地後多久消失（秒）
const PICKUP_MODELS := {
	&"res.alloy": "pickups/pick_alloy", &"specialty.bio_sample": "pickups/pick_bio",
	&"specialty.food_stock": "pickups/pick_food",
}
const CREATURE_MODELS := {
	&"ambusher": "creatures/cre_ambusher", &"pack": "creatures/cre_pack", &"symbiont": "creatures/cre_symbiont",
}

var _region: Vector2                  # 區域大小（2D 單位）
var _focus := Vector2.INF             # 鏡頭目前對準的 2D 點
var _canopies: Array = []             # {pos, alpha, parts:[{mesh, solid, faded}]}
var _beacon: Node3D
var _beasts: Array = []               # {data, fig, last, cd, gone}
var _pickups: Array = []              # {data, node}
var _shots: Array[MeshInstance3D] = []
var _weapons: Array[Node3D] = []
var _fx := MeshInstance3D.new()       # 視野、攻擊範圍等貼地圖形，每幀重建
var _fx_pos := PackedVector3Array()
var _fx_col := PackedColorArray()

func setup(region: Vector2) -> void:
	_region = region
	setup_scene(DIR, UNIT_M, Vector2.ZERO, SKY)
	_fx.mesh = ArrayMesh.new()
	_fx.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := _clear_mat(Color.WHITE)
	mat.vertex_color_use_as_albedo = true
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_fx.material_override = mat
	add_child(_fx)

# --- 每層的場景 ---

## 重建一層的地形、設施與生物。
func rebuild(layer: int, field: ObstacleField, exit: Vector2, landing: Vector2, descent: Vector2, has_descent: bool, creatures: Array) -> void:
	for n in _root.get_children():
		n.queue_free()
	for b in _beasts:
		b.fig.queue_free()
	_canopies.clear()
	_beasts.clear()
	_pickups.clear()
	_focus = Vector2.INF
	_queue_ground(layer)
	_queue_cliffs()
	_queue_outer_trees()
	_queue_obstacles(layer, field, [exit, landing, descent])
	_flush_all()
	_beacon = null
	if exit == landing:
		_place("props/evac_pod", exit)
	else:
		_beacon = _place("props/evac_beacon", exit)
		set_beacon_lit(false)
	if has_descent:
		_place("props/descent", descent)
	for e in creatures:
		var fig := Figure3D.create(self, DIR + CREATURE_MODELS[e.arch])
		if fig:
			fig.rotation.y = atan2(e.facing.x, e.facing.y)
			_beasts.append({"data": e, "fig": fig, "last": e.pos, "cd": 0.0, "gone": 0.0})

func _place(path: String, at: Vector2) -> Node3D:
	var n := _model(path)
	if n:
		_light(n, true)
		n.position = to_3d(at)
		_root.add_child(n)
	return n

func set_beacon_lit(on: bool) -> void:
	if _beacon and _beacon.get_meta("lit", not on) != on:
		_beacon.set_meta("lit", on)
		_light(_beacon, on)

## 同一格每次都選到一樣的外觀；不用遊戲的亂數，才不會改變關卡內容。
static func _pick(x: int, y: int, salt: int) -> int:
	return absi(hash(Vector3i(x, y, salt)))

func _queue_ground(layer: int) -> void:
	var size := _region * UNIT_M
	for z in range(-OUTER_TILES, ceili(size.y / GROUND_M) + OUTER_TILES):
		for x in range(-OUTER_TILES, ceili(size.x / GROUND_M) + OUTER_TILES):
			var kind := "ground_deep" if layer >= 3 else ["ground_a", "ground_b"][_pick(x, z, 0) % 2] as String
			_queue("terrain/" + kind, Vector3(x + 0.5, 0, z + 0.5) * GROUND_M)

## 山壁沿著區域外緣；畫面下緣用矮款，才不會擋住玩家。
func _queue_cliffs() -> void:
	var size := _region * UNIT_M
	var out := 0.75
	for i in roundi(size.x / CLIFF_M):
		var x := (i + 0.5) * CLIFF_M
		_queue("terrain/cliff", Vector3(x, 0, -out))
		_queue("terrain/cliff_low", Vector3(x, 0, size.y + out))
	for i in roundi(size.y / CLIFF_M):
		var z := (i + 0.5) * CLIFF_M
		_queue("terrain/cliff", Vector3(-out, 0, z), 90.0)
		_queue("terrain/cliff", Vector3(size.x + out, 0, z), -90.0)
	for x: float in [-out, size.x + out]:
		for z: float in [-out, size.y + out]:
			_queue("terrain/cliff_corner", Vector3(x, 0, z))

## 邊界外的樹林，只在上、左、右三側，不擋玩家。
func _queue_outer_trees() -> void:
	var step := 1.9
	var size := _region * UNIT_M
	for r in range(-5, ceili(size.y / step) + 1):
		for c in range(-5, ceili(size.x / step) + 6):
			var at := Vector3(c, 0, r) * step
			if at.z > -2.4 and at.x > -2.4 and at.x < size.x + 2.4:
				continue
			var k := _pick(c, r, 7)
			at += Vector3(k % 7 - 3, 0, k / 7 % 7 - 3) * 0.12
			_queue("terrain/tree_a" if k % 2 == 0 else "terrain/tree_b", at, k % 4 * 90.0)

func _queue_obstacles(layer: int, field: ObstacleField, clear_of: Array) -> void:
	for y in field.rows:
		for x in field.cols:
			var p := Vector2(x + 0.5, y + 0.5) * ObstacleField.TILE
			var at := to_3d(p)
			var k := _pick(x, y, layer)
			var yaw := k / 97 % 4 * 90.0
			match field.grid[y][x]:
				ObstacleField.WALL:
					var roll := k % 100
					if roll < (layer - 1) * 25:
						_queue("terrain/tree_root", at, yaw)
					elif roll < 45 + (layer - 1) * 15:
						_queue("terrain/" + ["rock_a", "rock_b", "rock_c"][k / 7 % 3], at, yaw)
					else:
						_add_tree("terrain/tree_a" if k / 7 % 2 == 0 else "terrain/tree_b", at, yaw)
				ObstacleField.SLOW:
					_queue("terrain/" + ["mud_a", "mud_b"][k % 2], at, yaw)
				_:
					if k % 100 < 9 and clear_of.all(func(c: Vector2) -> bool: return p.distance_to(c) > 110.0):
						_queue("terrain/" + ["shrub_a", "shrub_b"][k / 7 % 2], at + Vector3(k % 5 - 2, 0, k / 5 % 5 - 2) * 0.15, yaw)

## 樹幹合併繪製；樹冠分開放，才能個別變半透明。
func _add_tree(path: String, at: Vector3, yaw: float) -> void:
	_queue(path, at, yaw, "trunk")
	var n := _model(path)
	if n == null:
		return
	n.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), at)
	var parts: Array = []
	for mi: MeshInstance3D in _meshes(n):
		if mi.name == "canopy":
			parts.append(mi)
		else:
			mi.free()
	_root.add_child(n)
	_canopies.append({"pos": at, "alpha": 1.0, "parts": parts})

# --- 每幀 ---

func follow(at: Vector2, delta: float) -> void:
	var half_w := VIEW_H * 0.5 * get_viewport().get_visible_rect().size.aspect()
	var half_d := VIEW_H * 0.5 / sin(deg_to_rad(PITCH))
	var margin := (Vector2(half_w, half_d) - Vector2.ONE * EDGE_SHOWN) / UNIT_M
	margin = margin.min(_region * 0.5)      # 超寬視窗：停在正中央
	at = at.clamp(margin, _region - margin)
	_focus = at if _focus == Vector2.INF else _focus.lerp(at, 1.0 - exp(-FOLLOW_RATE * delta))
	aim_camera(_focus, VIEW_H / UNIT_M, PITCH)

## 滑鼠指到的 2D 位置。
func aim_point(screen: Vector2) -> Vector2:
	return to_ground(screen, AIM_HEIGHT)

func sync_creatures(delta: float) -> void:
	for i in range(_beasts.size() - 1, -1, -1):
		var b: Dictionary = _beasts[i]
		var e: Dictionary = b.data
		var fig: Figure3D = b.fig
		if e.hp <= 0:
			if b.gone == 0.0:
				if not fig.fall():
					b.gone = BODY_LINGER    # 共生種沒有倒地動作：直接消失
			b.gone += delta
			if b.gone > BODY_LINGER:
				fig.queue_free()
				_beasts.remove_at(i)
			continue
		var moving: bool = e.pos.distance_to(b.last) > 0.2
		fig.gait = "run" if e.state in [CombatSystem.St.CHASE, CombatSystem.St.FLEE] else "walk"
		fig.sync(e.pos, e.facing, moving, delta)
		if e.hit_cd > b.cd:                 # 剛造成接觸傷害
			fig.act("attack")
		b.cd = e.hit_cd
		b.last = e.pos

## 採集物：地上有的才顯示；掃描時放大。color(id)->Color 給沒有模型的種類用。
func sync_pickups(list: Array, highlight: bool, color: Callable) -> void:
	for i in range(_pickups.size(), list.size()):
		_pickups.append({"data": list[i], "node": _make_pickup(list[i], color)})
	var t := Time.get_ticks_msec() * 0.001
	for i in _pickups.size():
		var p: Dictionary = _pickups[i]
		var n: Node3D = p.node
		n.visible = not p.data.taken
		if n.visible:
			n.position.y = 0.06 + 0.05 * sin(t * 2.0 + i)
			n.rotation.y = t * 0.6 + i
			n.scale = Vector3.ONE * (1.6 if highlight else 1.15)

func _make_pickup(data: Dictionary, color: Callable) -> Node3D:
	var n: Node3D = _model(PICKUP_MODELS[data.id]) if PICKUP_MODELS.has(data.id) else null
	if n:
		_light(n, true)
	else:
		n = _box(Vector3(0.36, 0.36, 0.36), color.call(data.id))
		(n as MeshInstance3D).mesh.center_offset.y = 0.18
	n.position = to_3d(data.pos)
	_root.add_child(n)
	return n

func sync_shots(list: Array) -> void:
	while _shots.size() < list.size():
		var n := _box(Vector3(0.1, 0.1, 0.45), GLOW_COLORS["glow_cyan"])
		add_child(n)
		_shots.append(n)
	for i in _shots.size():
		_shots[i].visible = i < list.size()
		if i < list.size():
			_shots[i].position = to_3d(list[i].pos, SHOT_HEIGHT)
			_shots[i].rotation.y = atan2(list[i].vel.x, list[i].vel.y)

static func _box(size: Vector3, col: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	box.material = _flat_mat(col)
	mi.mesh = box
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi

## 樹冠後面有主角、生物或採集物就變半透明。
func fade_canopies(hidden: Array[Vector2], delta: float) -> void:
	var behind: Array[Vector3] = []
	for p in hidden:
		behind.append(to_3d(p))
	for c in _canopies:
		var want := 1.0
		for p in behind:
			var d: Vector3 = c.pos - p
			if absf(d.x) < 1.35 and d.z > -0.6 and d.z < 2.7:
				want = FADE_ALPHA
				break
		if is_equal_approx(c.alpha, want):
			continue
		c.alpha = move_toward(c.alpha, want, FADE_RATE * delta * (1.0 - FADE_ALPHA))
		for mi: MeshInstance3D in c.parts:
			for s in mi.mesh.get_surface_count():
				if c.alpha > 0.99:
					mi.set_surface_override_material(s, null)
					continue
				var mat: StandardMaterial3D = mi.get_surface_override_material(s)
				if mat == null:
					mat = mi.mesh.surface_get_material(s).duplicate()
					mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
					mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_ALWAYS   # 樹冠自己的背面不要透出來
					mi.set_surface_override_material(s, mat)
				mat.albedo_color.a = c.alpha

# --- 主角 ---

func make_hero(weapons: Array[WeaponData]) -> Figure3D:
	var fig := Figure3D.create(self, Figure3D.HEROINE)
	if fig == null:
		return null
	fig.gait = "run"
	for w in weapons:
		var n := _model("props/wpn_blaster" if w.is_ranged else "props/wpn_blade")
		if n:
			_light(n, true)
			fig.hold(n)
		_weapons.append(n)
	return fig

func show_weapon(index: int) -> void:
	for i in _weapons.size():
		if _weapons[i]:
			_weapons[i].visible = i == index

# --- 貼地圖形 ---

func fx_begin() -> void:
	_fx_pos.clear()
	_fx_col.clear()

## 扇形或圓環：半徑 r0～r1，角度 a0～a1（2D 的角度），離地 height 公尺。
func fx_sector(center: Vector2, r0: float, r1: float, a0: float, a1: float, col: Color, height := 0.04) -> void:
	var steps := maxi(2, ceili(absf(a1 - a0) / 0.13))
	for i in steps:
		var u := Vector2.from_angle(lerpf(a0, a1, float(i) / steps))
		var v := Vector2.from_angle(lerpf(a0, a1, float(i + 1) / steps))
		var q: Array[Vector3] = [to_3d(center + u * r0, height), to_3d(center + u * r1, height),
			to_3d(center + v * r1, height), to_3d(center + v * r0, height)]
		for k: int in [0, 1, 2, 0, 2, 3]:
			_fx_pos.append(q[k])
			_fx_col.append(col)

func fx_end() -> void:
	var mesh: ArrayMesh = _fx.mesh
	mesh.clear_surfaces()
	if _fx_pos.is_empty():
		return
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = _fx_pos
	arrays[Mesh.ARRAY_COLOR] = _fx_col
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
