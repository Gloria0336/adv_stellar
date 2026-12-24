class_name ShipArt
extends RefCounted
## 母船像素圖（規格：docs/art/MOTHERSHIP_ART_SPEC.md）。圖檔存在就用，還沒交付的用同尺寸色塊代替，
## 所以美術放進 assets/ship/ 後不必改程式。座標一律以「美術像素」計，1 格＝96 px。

const DIR := "res://assets/ship/"
const CELL_PX := 96
const WALL_N := 32          # 上牆高
const WALL := 8             # 其餘牆厚
const DOOR := 32            # 門寬（四邊皆置中）
const HULL := 16            # 船殼邊寬
const LIGHT_FRAMES := 2
const LIGHT_FPS := 2.0

# 缺圖時的色塊（取自規格色盤）
const C_LINE := Color("1c1f26")
const C_WALL := Color("625f5d")
const C_WALL_TOP := Color("a8a09d")
const C_HULL := Color("33455a")
const C_SEALED := Color("2b2d33")
const ZONE_FLOOR := {
	&"core": Color("837f7b"), &"middle": Color("6f7d70"), &"outer": Color("8c7d66"),
}

static var _cache: Dictionary = {}

## 取圖；尚未交付回 null。path 相對於 assets/ship/、不含副檔名。
static func tex(path: String) -> Texture2D:
	if not _cache.has(path):
		var full := DIR + path + ".png"
		_cache[path] = load(full) if ResourceLoader.exists(full) else null
	return _cache[path]

static func light_frame() -> int:
	return int(Time.get_ticks_msec() / 1000.0 * LIGHT_FPS) % LIGHT_FRAMES

## 畫一張圖（多格動畫取第 frame 格）。at＝左上角世界座標，unit＝每美術像素的世界長度。有圖回 true。
static func blit(ci: CanvasItem, path: String, at: Vector2, unit: float, frame := 0, frames := 1) -> bool:
	var t := tex(path)
	if t == null:
		return false
	var sz := Vector2(t.get_width() / float(frames), t.get_height())
	ci.draw_texture_rect_region(t, Rect2(at, sz * unit), Rect2(Vector2(sz.x * frame, 0), sz))
	return true

static func _fill(ci: CanvasItem, at: Vector2, unit: float, r: Rect2, col: Color) -> void:
	ci.draw_rect(Rect2(at + r.position * unit, r.size * unit), col)

static func floor_tile(ci: CanvasItem, zone: StringName, at: Vector2, unit: float) -> void:
	if blit(ci, "shell/floor_" + String(zone), at, unit):
		return
	_fill(ci, at, unit, Rect2(0, 0, CELL_PX, CELL_PX), ZONE_FLOOR.get(zone, C_WALL))
	for i in range(0, CELL_PX, 24):
		_fill(ci, at, unit, Rect2(i, 0, 1, CELL_PX), Color(C_LINE, 0.35))
		_fill(ci, at, unit, Rect2(0, i, CELL_PX, 1), Color(C_LINE, 0.35))

## 一面牆。side＝n/s/w/e；door＝中央開門。
static func wall(ci: CanvasItem, side: String, door: bool, at: Vector2, unit: float, lit: bool) -> void:
	var r := wall_rect(side)
	var path := "shell/wall_%s_%s" % [side, "door" if door else "solid"]
	if not blit(ci, path, at + r.position * unit, unit):
		var gap := DOOR if door else 0
		var horiz := side == "n" or side == "s"
		var half := (CELL_PX - gap) / 2.0
		for start: float in [0.0, half + gap]:
			var part := Rect2(r.position + (Vector2(start, 0) if horiz else Vector2(0, start)),
				Vector2(half, r.size.y) if horiz else Vector2(r.size.x, half))
			_fill(ci, at, unit, part, C_LINE)
			_fill(ci, at, unit, part.grow(-1), C_WALL)
			if side == "n":
				_fill(ci, at, unit, Rect2(part.position + Vector2(1, 1), Vector2(half - 2, 7)), C_WALL_TOP)
	if lit:
		blit(ci, path + "_light", at + r.position * unit, unit, light_frame(), LIGHT_FRAMES)

static func wall_rect(side: String) -> Rect2:
	match side:
		"n": return Rect2(0, 0, CELL_PX, WALL_N)
		"s": return Rect2(0, CELL_PX - WALL, CELL_PX, WALL)
		"w": return Rect2(0, 0, WALL, CELL_PX)
		_:   return Rect2(CELL_PX - WALL, 0, WALL, CELL_PX)

static func sealed(ci: CanvasItem, cell: Vector2i, at: Vector2, unit: float) -> void:
	var kind: String = ["a", "b", "c"][posmod(cell.x * 7 + cell.y * 5, 3)]
	if blit(ci, "shell/sealed_" + kind, at, unit):
		return
	_fill(ci, at, unit, Rect2(0, 0, CELL_PX, CELL_PX), C_LINE)
	_fill(ci, at, unit, Rect2(4, 4, CELL_PX - 8, CELL_PX - 8), C_SEALED)
	for y in [32, 60]:
		_fill(ci, at, unit, Rect2(12, y, CELL_PX - 24, 6), Color("44464b"))

static func elevator(ci: CanvasItem, at: Vector2, unit: float) -> void:
	if not blit(ci, "shell/elevator", at, unit):
		_fill(ci, at, unit, Rect2(0, 0, CELL_PX, CELL_PX), Color("12404f"))
		_fill(ci, at, unit, Rect2(20, 38, 56, 44), Color("1f7f91"))
		for i in 8:      # 上下箭頭
			_fill(ci, at, unit, Rect2(47 - i, 44 + i, 2 + i * 2, 1), Color("b5f3f2"))
			_fill(ci, at, unit, Rect2(47 - i, 75 - i, 2 + i * 2, 1), Color("b5f3f2"))
	blit(ci, "shell/elevator_light", at, unit, light_frame(), LIGHT_FRAMES)

## 控制台：靠上牆左側的設備區。
static func console(ci: CanvasItem, at: Vector2, unit: float, near: bool) -> void:
	var p := at + Vector2(8, 8) * unit
	if not blit(ci, "shell/console_ai", p, unit):
		_fill(ci, p, unit, Rect2(0, 0, 24, 32), C_LINE)
		_fill(ci, p, unit, Rect2(2, 16, 20, 14), Color("44464b"))
		_fill(ci, p, unit, Rect2(3, 3, 18, 11), Color("45c6d8") if near else Color("1f7f91"))
	blit(ci, "shell/console_ai_light", p, unit, light_frame(), LIGHT_FRAMES)

## 模塊設備。dims＝佔用格數（已含旋轉）；horizontal＝用橫向圖。
static func module(ci: CanvasItem, m: ModuleData, dims: Vector2i, horizontal: bool,
		at: Vector2, unit: float, online: bool) -> void:
	var path := "modules/mod_%s_%s" % [m.id, "h" if horizontal else "v"]
	if blit(ci, path, at, unit):
		if online:
			blit(ci, path + "_light", at, unit, light_frame(), LIGHT_FRAMES)
		return
	var col := m.color if online else m.color.lerp(Color("44464b"), 0.75)
	for r in device_zones(dims):
		_fill(ci, at, unit, r.grow(-2), C_LINE)
		_fill(ci, at, unit, r.grow(-3), col.darkened(0.45))
		_fill(ci, at, unit, Rect2(r.position + Vector2(5, 5), Vector2(r.size.x - 10, 5)), col)

## 規格的設備區（走道以外可放設備的範圍）。
static func device_zones(dims: Vector2i) -> Array[Rect2]:
	var out: Array[Rect2] = []
	for x: Vector2 in _spans(dims.x, 8, 64):
		for y: Vector2 in _spans(dims.y, 8, 72):
			out.append(Rect2(x.x, y.x, x.y, y.y))
	return out

## 沿一軸的設備區段（起點, 長度）：頭、各格之間、尾。
static func _spans(n: int, start: int, mid: int) -> Array[Vector2]:
	var out: Array[Vector2] = [Vector2(start, 32 if mid == 72 else 24)]
	for i in n - 1:
		out.append(Vector2(i * CELL_PX + 64, mid))
	out.append(Vector2(n * CELL_PX - 32, 24))
	return out

## 船殼外框。is_cell(col,row)->bool 描述甲板形狀；逐格補直邊、外角與內角。
static func hull(ci: CanvasItem, cols: int, rows: int, is_cell: Callable, origin: Vector2, unit: float) -> void:
	for r in range(-1, rows + 1):
		for c in range(-1, cols + 1):
			if is_cell.call(c, r):
				continue
			var at := origin + Vector2(c, r) * CELL_PX * unit
			var far := CELL_PX - HULL
			var n: bool = is_cell.call(c, r + 1)     # 下方是甲板 → 這格底部是上船殼
			var s: bool = is_cell.call(c, r - 1)
			var w: bool = is_cell.call(c + 1, r)
			var e: bool = is_cell.call(c - 1, r)
			if n: _hull_piece(ci, "hull_n", at, unit, Rect2(0, far, CELL_PX, HULL))
			if s: _hull_piece(ci, "hull_s", at, unit, Rect2(0, 0, CELL_PX, HULL))
			if w: _hull_piece(ci, "hull_w", at, unit, Rect2(far, 0, HULL, CELL_PX))
			if e: _hull_piece(ci, "hull_e", at, unit, Rect2(0, 0, HULL, CELL_PX))
			for k: Array in [["nw", n, w, Vector2i(1, 1), Vector2(far, far)], ["ne", n, e, Vector2i(-1, 1), Vector2(0, far)],
					["sw", s, w, Vector2i(1, -1), Vector2(far, 0)], ["se", s, e, Vector2i(-1, -1), Vector2.ZERO]]:
				var box := Rect2(k[4], Vector2(HULL, HULL))
				if k[1] and k[2]:
					_hull_piece(ci, "hull_in_" + k[0], at, unit, box)
				elif not k[1] and not k[2] and is_cell.call(c + k[3].x, r + k[3].y):
					_hull_piece(ci, "hull_out_" + k[0], at, unit, box)

static func _hull_piece(ci: CanvasItem, name: String, at: Vector2, unit: float, r: Rect2) -> void:
	if not blit(ci, "shell/" + name, at + r.position * unit, unit):
		_fill(ci, at, unit, r, C_HULL)
