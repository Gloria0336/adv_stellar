class_name ExpeditionResult
extends Control
## 回程結算畫面：成功列出帶回數量、庫存變化與蓋得起的模塊；失敗列出倒下原因與失去的東西。
## 純表現層：入庫與存檔在這之前就已完成，關掉遊戲不會改變結果。

signal closed

const WIDTH := 660.0
const MODULES_SHOWN := 10
const GOOD := Color(0.5, 1.0, 0.6)
const BAD := Color(1.0, 0.5, 0.45)
const DIM := Color(0.66, 0.72, 0.8)

var _box := VBoxContainer.new()

## report：success、cause（loc key）、place、items（id→數量）；成功時另有 before、after（庫存）。
func setup(report: Dictionary) -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP
	var shade := ColorRect.new()
	shade.color = Color(0.01, 0.02, 0.03, 0.6)
	shade.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(center)
	var panel := PanelContainer.new()
	panel.custom_minimum_size.x = WIDTH
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.06, 0.08, 0.11, 0.97)
	style.border_color = GOOD if report.success else BAD
	style.border_width_top = 3
	style.set_corner_radius_all(4)
	style.set_content_margin_all(28)
	panel.add_theme_stylebox_override("panel", style)
	center.add_child(panel)
	_box.add_theme_constant_override("separation", 10)
	panel.add_child(_box)

	_line(_t("ui.result.success" if report.success else "ui.result.failed"), 30, GOOD if report.success else BAD)
	_line(report.place if report.success else "%s · %s" % [_t(report.cause), report.place], 15, DIM)
	_gap()
	_line(_t("ui.result.brought" if report.success else "ui.result.lost"), 17)
	_add_items(report)
	_gap()
	if report.success:
		_add_modules(int(report.before.get("res.alloy", 0)), int(report.after.get("res.alloy", 0)))
	else:
		_line(_t("ui.result.kept"), 15, GOOD)
	_gap()
	var back := Button.new()
	back.text = _t("ui.result.back")
	back.custom_minimum_size = Vector2(220, 44)
	back.size_flags_horizontal = SIZE_SHRINK_CENTER
	back.pressed.connect(func() -> void: closed.emit())
	_box.add_child(back)
	back.grab_focus()

func _add_items(report: Dictionary) -> void:
	if report.items.is_empty():
		_line(_t("ui.result.nothing"), 15, DIM)
		return
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 36)
	grid.add_theme_constant_override("v_separation", 6)
	_box.add_child(grid)
	for id: String in report.items:
		var n: int = report.items[id]
		_label(grid, _t(id), 17).custom_minimum_size.x = 180
		_label(grid, "%s%d" % ["+" if report.success else "−", n], 17, GOOD if report.success else BAD).custom_minimum_size.x = 70
		_label(grid, "%s  %d → %d" % [_t("ui.result.stock"), int(report.before.get(id, 0)), int(report.after.get(id, 0))]
			if report.success else "", 15, DIM)

## 這趟讓哪些模塊從蓋不起變成蓋得起排最前面，其餘由貴到便宜。
func _add_modules(before: int, after: int) -> void:
	DataRegistry.load_category("modules")
	var can: Array = []
	var next: ModuleData = null
	for m: ModuleData in DataRegistry.get_table("modules").values():
		if m.cost <= after:
			can.append(m)
		elif next == null or m.cost < next.cost:
			next = m
	can.sort_custom(func(a: ModuleData, b: ModuleData) -> bool:
		return a.cost > b.cost if a.cost != b.cost else String(a.id) < String(b.id))
	_line("%s（%d）" % [_t("ui.result.affordable"), can.size()], 17)
	var flow := HFlowContainer.new()
	flow.add_theme_constant_override("h_separation", 18)
	flow.add_theme_constant_override("v_separation", 6)
	_box.add_child(flow)
	for m: ModuleData in can.slice(0, MODULES_SHOWN):
		var fresh := m.cost > before
		_label(flow, "%s%s %d" % [_t("ui.result.new") + " " if fresh else "", _t(m.name_key), m.cost], 14,
			GOOD if fresh else Color(0.86, 0.9, 0.95))
	if can.size() > MODULES_SHOWN:
		_label(flow, _t("ui.result.more") % (can.size() - MODULES_SHOWN), 14, DIM)
	if next:
		_line(_t("ui.result.next") % [_t(next.name_key), next.cost - after], 14, DIM)

func _line(text: String, size: int, col := Color.WHITE) -> void:
	_label(_box, text, size, col)

func _gap() -> void:
	var c := Control.new()
	c.custom_minimum_size.y = 4
	_box.add_child(c)

func _label(parent: Control, text: String, size: int, col := Color.WHITE) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	parent.add_child(l)
	return l

static func _t(key: String) -> String:
	return Localization.t(key)
