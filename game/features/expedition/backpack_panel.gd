class_name BackpackPanel
extends PanelContainer
## 背包管理（GD §13-9.G）：隨時可開、不暫停，放在畫面右側，不擋住主角。
## 站在可用的撤離處時，下半部同時列出撤離倉，可以裝倉或拿回。
## 只讀 expedition 的狀態並呼叫它的動作，不持有遊戲邏輯。

const WIDTH := 372.0
const BOTTOM_BAR := 112.0             # HUD 底部深色條的高度
const PACK_COL := Color(0.55, 0.75, 1.0)
const POD_COL := Color(0.5, 1.0, 0.6)
const FULL_COL := Color(1.0, 0.6, 0.45)
const DIM := Color(0.66, 0.72, 0.8)

var _exp: Node
var _box := VBoxContainer.new()
var _shown := []                      # 目前畫面對應的內容，有變才重建

func setup(expedition: Node) -> void:
	_exp = expedition
	custom_minimum_size.x = WIDTH
	mouse_filter = MOUSE_FILTER_STOP
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.06, 0.08, 0.11, 0.94)
	style.border_color = PACK_COL
	style.border_width_top = 3
	style.set_corner_radius_all(4)
	style.set_content_margin_all(16)
	add_theme_stylebox_override("panel", style)
	_box.add_theme_constant_override("separation", 8)
	add_child(_box)
	set_anchors_preset(PRESET_BOTTOM_RIGHT)
	grow_horizontal = GROW_DIRECTION_BEGIN
	grow_vertical = GROW_DIRECTION_BEGIN
	offset_left = -24.0
	offset_right = -24.0
	offset_top = -BOTTOM_BAR - 12.0
	offset_bottom = -BOTTOM_BAR - 12.0
	hide()

func toggle() -> void:
	visible = not visible
	refresh()

func _process(_delta: float) -> void:
	refresh()

func refresh() -> void:
	if not visible:
		return
	var at_pod: bool = _exp._on_pad()
	var now := [at_pod, _exp._backpack.items.duplicate(), _exp._pod.items.duplicate()]
	if now == _shown:
		return
	_shown = now
	for c in _box.get_children():
		_box.remove_child(c)
		c.queue_free()
	_head("ui.exp.backpack", _exp._backpack, PACK_COL)
	_rows(_exp._backpack, func(row: HBoxContainer, id: StringName) -> void:
		_button(row, "ui.bag.drop_one", _exp._drop_item.bind(id, 1))
		_button(row, "ui.bag.drop_all", _exp._drop_item.bind(id, _exp._backpack.items[id]))
		if at_pod:
			_button(row, "ui.bag.to_pod", _exp._move_item.bind(id, true)))
	if at_pod:
		_box.add_child(HSeparator.new())
		_head("ui.exp.pod", _exp._pod, POD_COL)
		_rows(_exp._pod, func(row: HBoxContainer, id: StringName) -> void:
			_button(row, "ui.bag.to_pack", _exp._move_item.bind(id, false)))
	_label(_box, "ui.bag.hint_pod" if at_pod else "ui.bag.hint", 12, DIM)

func _head(key: String, inv: RunInventory, col: Color) -> void:
	var row := HBoxContainer.new()
	_box.add_child(row)
	_label(row, key, 18, col).size_flags_horizontal = SIZE_EXPAND_FILL
	_label(row, "", 16, FULL_COL if inv.room() <= 0 else Color.WHITE).text = \
		Localization.t("ui.bag.weight") % [inv.weight(), inv.cap]

func _rows(inv: RunInventory, add_buttons: Callable) -> void:
	if inv.is_empty():
		_label(_box, "ui.result.nothing", 14, DIM)
	for id: StringName in inv.items:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 6)
		_box.add_child(row)
		var text := VBoxContainer.new()
		text.add_theme_constant_override("separation", -2)
		text.size_flags_horizontal = SIZE_EXPAND_FILL
		row.add_child(text)
		var n := int(inv.items[id])
		_label(text, "", 15).text = "%s ×%d" % [Localization.t(id), n]
		_label(text, "", 12, DIM).text = Localization.t("ui.bag.item_weight") % (n * inv.unit_weight(id))
		add_buttons.call(row, id)

func _button(row: HBoxContainer, key: String, action: Callable) -> void:
	var b := Button.new()
	b.text = Localization.t(key)
	b.focus_mode = FOCUS_NONE          # 不搶 Tab、空白鍵等遊戲按鍵
	b.custom_minimum_size = Vector2(56, 34)
	b.size_flags_vertical = SIZE_SHRINK_CENTER
	b.add_theme_font_size_override("font_size", 13)
	for state: String in ["normal", "hover", "pressed"]:
		var style := StyleBoxFlat.new()
		style.bg_color = {"normal": Color(0.17, 0.22, 0.29), "hover": Color(0.26, 0.34, 0.45), "pressed": Color(0.12, 0.16, 0.21)}[state]
		style.set_corner_radius_all(3)
		style.set_content_margin_all(6)
		b.add_theme_stylebox_override(state, style)
	b.pressed.connect(action)
	row.add_child(b)

func _label(parent: Control, key: String, size: int, col := Color.WHITE) -> Label:
	var l := Label.new()
	l.text = Localization.t(key) if key != "" else ""
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	parent.add_child(l)
	return l
