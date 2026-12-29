class_name ShipView
extends SceneView3D
## 母船 3D 畫面（規格：docs/art3d/MOTHERSHIP_3D_SPEC.md）。只負責呈現：遊戲邏輯仍用 2D 座標，
## 這裡把它換算成公尺（1 格＝3 公尺；2D 的 x,y → 3D 的 x,z）。模型照檔名放進 assets/ship3d/
## 就會出現；還沒交付的模塊先顯示色塊。

const DIR := "res://assets/ship3d/"
const CELL_M := 3.0
const WALL_HALF := 0.15          # 牆厚的一半
const AISLE := Vector2(1.0, 2.0) # 每格的走道與門口範圍
const ZONE_EDGE := 0.25          # 設備區離格線的距離
const WALL_H := 1.1
const PITCH := 65.0              # 鏡頭往下俯的角度（90＝正上方）
const SKY := Color(0.025, 0.035, 0.065)
const STARS_BG := preload("res://assets/ship/backdrop/bg_space.png")
const STARS_DIST := 150.0
const STARS_SIZE := Vector2(320, 180)   # 夠大，超寬螢幕也填得滿
const LOWER_DECKS := 3           # 往下最多顯示幾層船體
const STARS_REPEAT := Vector2(2, 2)
const STARS_DRIFT := 0.0006      # 鏡頭移動時星空位移的比例
const LOWER_STEP := 2.6          # 每層的高低差
const GHOST_OK := Color("7fe8ff")
const GHOST_BAD := Color("ff4d42")

var pitch := PITCH
var _stars := StandardMaterial3D.new()
var _build_area := MultiMeshInstance3D.new()   # 藍圖模式：還能蓋的格子
var _ghost := Node3D.new()       # 藍圖模式：選中模塊的半透明預覽
var _ghost_key: Array = []       # 目前預覽的 [模塊, 可否放置]

func setup(cell_size: float, origin: Vector2) -> void:
	setup_scene(DIR, CELL_M / cell_size, origin, SKY)
	_add_stars()
	var tile := PlaneMesh.new()
	tile.size = Vector2.ONE * (CELL_M - 0.5)
	tile.material = _clear_mat(Color(GHOST_OK, 0.2))
	_build_area.multimesh = MultiMesh.new()
	_build_area.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_build_area.multimesh.mesh = tile
	_build_area.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_build_area.visible = false
	add_child(_build_area)
	add_child(_ghost)

## 星空：掛在鏡頭後方遠處的大片貼圖，隨鏡頭微幅位移。
func _add_stars() -> void:
	_stars.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_stars.albedo_texture = STARS_BG
	_stars.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	var quad := QuadMesh.new()
	quad.size = STARS_SIZE
	quad.material = _stars
	var mi := MeshInstance3D.new()
	mi.mesh = quad
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position.z = -STARS_DIST
	_cam.add_child(mi)

## 對準地面上的一點；view_h＝畫面中央處涵蓋的 2D 高度。
func look_at_ground(center: Vector2, view_h: float) -> void:
	aim_camera(center, view_h, pitch)
	_stars.uv1_scale = Vector3(STARS_REPEAT.x, STARS_REPEAT.y, 1)
	_stars.uv1_offset = Vector3(center.x, center.y, 0) * STARS_DRIFT

# --- 甲板 ---

## 重建一層甲板。online(placement)->bool 決定模塊燈光；console＝控制台所在格（無則 (-1,-1)）。
func rebuild(d: int, grid: GridModel, same_room: Callable, online: Callable, console: Vector2i) -> void:
	for n in _root.get_children():
		n.queue_free()
	for r in DeckLayout.deck_rows(d):
		for c in DeckLayout.deck_cols(d):
			var mid := Vector3(c + 0.5, 0, r + 0.5) * CELL_M
			if DeckLayout.is_fixed(d, c, r):
				_queue("shell/sealed_" + ["a", "b", "c"][posmod(c * 7 + r * 5, 3)], mid)
			elif DeckLayout.is_elevator(d, c, r):
				_queue("shell/elevator", mid)
			elif DeckLayout.is_cell(d, c, r):
				_queue("shell/floor_" + String(DeckLayout.zone_at(d, c, r)), mid)
	_queue_walls(d, same_room)
	_queue_hull(d)
	_mark_build_area(d, grid)
	_flush_all()
	_add_lower_decks(d)
	for p in grid.placements:
		_add_module(p, online.call(p))
	if console.x >= 0:
		var n := _model("shell/console_ai")
		if n:
			n.position = Vector3(console.x * CELL_M + 0.625, 0, console.y * CELL_M + 0.625)
			_light(n, true)
			_root.add_child(n)
			_add_pool(n.position + Vector3(0, 0, 0.5), Vector2(2.4, 2.4), GLOW_COLORS["glow_cyan"], 0.22)

## 每條格線一面牆：同房間不畫、兩側都可走開門、其餘實牆；有牆的格線交點放牆柱。
func _queue_walls(d: int, same_room: Callable) -> void:
	var posts: Dictionary = {}
	for r in DeckLayout.deck_rows(d) + 1:
		for c in DeckLayout.deck_cols(d) + 1:
			var here := Vector2i(c, r)
			for horizontal: bool in [true, false]:
				var other := here + (Vector2i.UP if horizontal else Vector2i.LEFT)
				var a := DeckLayout.is_cell(d, here.x, here.y)
				var b := DeckLayout.is_cell(d, other.x, other.y)
				if not a and not b:
					continue
				var door := a and b and not DeckLayout.is_fixed(d, here.x, here.y) \
					and not DeckLayout.is_fixed(d, other.x, other.y)
				if door and same_room.call(here, other):
					continue
				var along := Vector3(0.5, 0, 0) if horizontal else Vector3(0, 0, 0.5)
				_queue("shell/wall_door" if door else "shell/wall_solid",
					(Vector3(c, 0, r) + along) * CELL_M, 0.0 if horizontal else 90.0)
				posts[here] = true
				posts[here + (Vector2i.RIGHT if horizontal else Vector2i.DOWN)] = true
	for v: Vector2i in posts:
		_queue("shell/wall_post", Vector3(v.x, 0, v.y) * CELL_M)

## 船殼：模型是左上方向，其他方向旋轉。直邊沿格線，外角與內角在格線交點。
func _queue_hull(d: int) -> void:
	for r in DeckLayout.deck_rows(d) + 1:
		for c in DeckLayout.deck_cols(d) + 1:
			var se := DeckLayout.is_cell(d, c, r)
			var ne := DeckLayout.is_cell(d, c, r - 1)
			var sw := DeckLayout.is_cell(d, c - 1, r)
			var nw := DeckLayout.is_cell(d, c - 1, r - 1)
			var at := Vector3(c, 0, r) * CELL_M
			if se != ne:
				_queue("shell/hull_edge", at + Vector3(CELL_M * 0.5, 0, 0), 0.0 if se else 180.0)
			if se != sw:
				_queue("shell/hull_edge", at + Vector3(0, 0, CELL_M * 0.5), 90.0 if se else -90.0)
			var count := int(se) + int(ne) + int(sw) + int(nw)
			if count == 1:
				_queue("shell/hull_out", at, 0.0 if se else (-90.0 if sw else (90.0 if ne else 180.0)))
			elif count == 3:      # 空的那一角決定方向
				_queue("shell/hull_in", at, 0.0 if not nw else (-90.0 if not ne else (90.0 if not sw else 180.0)))

## 下方各層的船體輪廓：越深越暗，靠透視自然縮小。
func _add_lower_decks(d: int) -> void:
	var center := Vector3(DeckLayout.deck_cols(d), 0, DeckLayout.deck_rows(d)) * CELL_M * 0.5
	for k in range(1, mini(LOWER_DECKS, DeckLayout.deck_count() - 1 - d) + 1):
		var low := d + k
		var off := center - Vector3(DeckLayout.deck_cols(low), 0, DeckLayout.deck_rows(low)) * CELL_M * 0.5
		var box := BoxMesh.new()
		box.size = Vector3(CELL_M + 1.3, 1.0, CELL_M + 1.3)
		box.material = _flat_mat(Color("1c2733").darkened(0.28 * k))
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = box
		var cells: Array[Vector3] = []
		for r in DeckLayout.deck_rows(low):
			for c in DeckLayout.deck_cols(low):
				if DeckLayout.is_cell(low, c, r):
					cells.append(off + Vector3((c + 0.5) * CELL_M, -LOWER_STEP * k, (r + 0.5) * CELL_M))
		mm.instance_count = cells.size()
		for i in cells.size():
			mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, cells[i]))
		var node := MultiMeshInstance3D.new()
		node.multimesh = mm
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_root.add_child(node)

# --- 模塊 ---

func _add_module(p: Dictionary, online: bool) -> void:
	var m: ModuleData = p.module
	var size := Vector2(m.w, m.h) * CELL_M
	var spot := _module_spot(m, p.origin, p.rot)
	var n := _model("modules/mod_" + String(m.id))
	var glow: Color = GLOW_COLORS["glow_warm"]
	if n:
		glow = _light(n, online)
	else:
		n = _stand_in(m, size, online)
		glow = m.color
	n.transform = spot
	_root.add_child(n)
	if online:
		var foot := Vector2(size.y, size.x) if p.rot % 2 == 1 else size
		_add_pool(spot.origin, foot * 1.05, glow, 0.2)

## 模塊中心的位置與方向；origin 是佔地的左上格，rot 奇數＝轉 90 度。
func _module_spot(m: ModuleData, origin: Vector2i, rot: int) -> Transform3D:
	var turned := rot % 2 == 1
	var foot := Vector2(m.h, m.w) if turned else Vector2(m.w, m.h)
	return Transform3D(Basis(Vector3.UP, deg_to_rad(90.0) if turned else 0.0),
		Vector3(origin.x + foot.x * 0.5, 0, origin.y + foot.y * 0.5) * CELL_M)

## 尚未交付的模塊：設備區放類別色的方塊。
func _stand_in(m: ModuleData, size: Vector2, online: bool) -> Node3D:
	var root := Node3D.new()
	var col := m.color if online else m.color.lerp(Color("44464b"), 0.75)
	for x: Vector2 in _zone_spans(m.w):
		for z: Vector2 in _zone_spans(m.h):
			for part: Array in [[0.0, 0.55, 0.06, Color("35363c")], [0.55, 0.12, 0.12, col]]:
				var mi := MeshInstance3D.new()
				var box := BoxMesh.new()
				box.size = Vector3(x.y - x.x - part[2] * 2, part[1], z.y - z.x - part[2] * 2)
				var mat := StandardMaterial3D.new()
				mat.albedo_color = part[3]
				mat.roughness = 0.85
				box.material = mat
				mi.mesh = box
				mi.position = Vector3((x.x + x.y - size.x) * 0.5, part[0] + part[1] * 0.5, (z.x + z.y - size.y) * 0.5)
				root.add_child(mi)
	return root

## 沿一軸的設備區段（起, 迄）：頭、各格之間、尾。
static func _zone_spans(cells: int) -> Array[Vector2]:
	var out: Array[Vector2] = [Vector2(ZONE_EDGE, AISLE.x)]
	for i in cells - 1:
		out.append(Vector2(i * CELL_M + AISLE.y, (i + 1) * CELL_M + AISLE.x))
	out.append(Vector2((cells - 1) * CELL_M + AISLE.y, cells * CELL_M - ZONE_EDGE))
	return out

## 地上的光暈。用加色貼片代替點光源：燈再多也不受每個物件的光源數上限影響。
func _add_pool(at: Vector3, size: Vector2, col: Color, strength: float) -> void:
	var key := "pool" + col.to_html()
	if not _mats.has(key):
		var g := GradientTexture2D.new()
		g.fill = GradientTexture2D.FILL_RADIAL
		g.fill_from = Vector2(0.5, 0.5)
		g.fill_to = Vector2(1.0, 0.5)
		g.width = 64
		g.height = 64
		g.gradient = Gradient.new()
		g.gradient.set_color(0, Color.WHITE)
		g.gradient.set_color(1, Color.BLACK)
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		mat.albedo_texture = g
		mat.albedo_color = Color(col.r * strength, col.g * strength, col.b * strength)
		mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
		_mats[key] = mat
	var quad := PlaneMesh.new()
	quad.size = size
	quad.material = _mats[key]
	var mi := MeshInstance3D.new()
	mi.mesh = quad
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = at + Vector3(0, 0.03, 0)
	_root.add_child(mi)

# --- 藍圖模式 ---

func show_build_area(on: bool) -> void:
	_build_area.visible = on

func _mark_build_area(d: int, grid: GridModel) -> void:
	var cells: Array[Vector3] = []
	for r in DeckLayout.deck_rows(d):
		for c in DeckLayout.deck_cols(d):
			if DeckLayout.is_buildable(d, c, r) and not grid.is_occupied(Vector2i(c, r)):
				cells.append(Vector3(c + 0.5, 0, r + 0.5) * CELL_M + Vector3(0, 0.04, 0))
	_build_area.multimesh.instance_count = cells.size()
	for i in cells.size():
		_build_area.multimesh.set_instance_transform(i, Transform3D(Basis.IDENTITY, cells[i]))

func hide_ghost() -> void:
	_ghost.visible = false

## 半透明預覽：能放時保留模塊原色，不能放時整個轉紅。
func show_ghost(m: ModuleData, origin: Vector2i, rot: int, ok: bool) -> void:
	if _ghost_key != [m, ok]:
		_ghost_key = [m, ok]
		for n in _ghost.get_children():
			n.free()
		_build_ghost(m, ok)
	_ghost.transform = _module_spot(m, origin, rot)
	_ghost.visible = true

func _build_ghost(m: ModuleData, ok: bool) -> void:
	var size := Vector2(m.w, m.h) * CELL_M
	var tint := GHOST_OK if ok else GHOST_BAD
	var n := _model("modules/mod_" + String(m.id))
	if n:
		_light(n, true)
	else:
		n = _stand_in(m, size, true)
	for mi: MeshInstance3D in _meshes(n):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for s in mi.mesh.get_surface_count():
			var mat: BaseMaterial3D = mi.get_active_material(s).duplicate()
			mat.albedo_color = Color(mat.albedo_color.lerp(tint, 0.12 if ok else 0.65), 0.72)
			mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_ALWAYS   # 模型自己的背面不要透出來
			mi.set_surface_override_material(s, mat)
	_ghost.add_child(n)
	# 佔地範圍：底色＋外框，外框不被牆擋住
	_ghost_plane(Vector3(0, 0.05, 0), size - Vector2.ONE * 0.1, Color(tint, 0.3), false)
	for side: float in [-1.0, 1.0]:
		_ghost_plane(Vector3(0, 0.06, side * (size.y * 0.5 - 0.06)), Vector2(size.x, 0.12), Color(tint, 0.9), true)
		_ghost_plane(Vector3(side * (size.x * 0.5 - 0.06), 0.06, 0), Vector2(0.12, size.y - 0.24), Color(tint, 0.9), true)

func _ghost_plane(at: Vector3, size: Vector2, col: Color, on_top: bool) -> void:
	var plane := PlaneMesh.new()
	plane.size = size
	plane.material = _clear_mat(col, on_top)
	var mi := MeshInstance3D.new()
	mi.mesh = plane
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = at
	_ghost.add_child(mi)

