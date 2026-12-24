class_name CrewMember
extends Node2D
## 船員 NPC 控制器（entities/crew・架構決策 3）。
## 多狀態軸(CrewNeeds) ＋ 全域時鐘(ShipClock) ＋ 日程(CrewSchedule) → 情緒(CrewMood) → 行為(BehaviorFSM)。
## 行為含實體尋路：依活動走到對應模塊/地點（MovementCore+NavigationCore），到位才回復需求。
## 跨系統只走 EventBus：訂閱威脅事件、廣播情緒/活動/台詞。對照 GD §10/§13-12。

# 行為狀態（FSM key，也用作 loc：crew.activity.<key>）。
const S_IDLE := &"idle"
const S_WORK := &"work"
const S_EAT := &"eat"
const S_SLEEP := &"sleep"
const S_SOCIALIZE := &"socialize"
const S_RELAX := &"relax"
const S_FLEE := &"flee"
const S_MEDICAL := &"seek_medical"

# 緊急覆寫日程的觸發/回復門檻（hysteresis 遲滯，避免每 tick 抖動）。
const ENERGY_EXHAUSTED := 20.0
const ENERGY_RESTED := 95.0
const SATIATION_FULL := 90.0
const HEALTH_RECOVERED := 90.0

# 各活動對應的目的地模塊 id（取最近一個已放置者）；空缺則原地進行。
const DEST_MODULES := {
	S_EAT: [&"cafeteria"],
	S_SLEEP: [&"crew_quarters"],
	S_SOCIALIZE: [&"morale_bay", &"cafeteria"],
	S_RELAX: [&"morale_bay", &"crew_quarters"],
	S_MEDICAL: [&"medbay"],
}

@export var data: CrewData
@export var schedule: CrewSchedule
@export var assigned_module: StringName = &""   # 派駐模塊 id（§10 派駐）；空＝未派駐

var needs := CrewNeeds.new()
var fsm := BehaviorFSM.new()
var mood: CrewMood.Mood = CrewMood.Mood.NEUTRAL
var _idle_time: float = 0.0      # 連續閒置秒數（餵 BORED）

# 尋路/移動環境（由 base 注入 setup_nav）。
var nav: NavigationCore
var grid: GridModel
var grid_origin := Vector2.ZERO
var cell_size := 48
var elevator_cells: Array = []   # 本層電梯格 Array[Vector2i]（逃竄/跨層 transit 目標）
var move := MovementCore.new()
# 跨層（GD §5/§6）：船員可去別層的模塊，會自己走到電梯、搭電梯切層、再走到模塊。
var home_deck: int = 0           # 船員目前所在層
var world                        # base hub（跨層尋路服務・duck-typed：crew_find_module / crew_enter_deck）
var _transit_deck: int = -1      # >=0：正前往本層電梯，準備搭去此目標層
var _arrived := true             # 是否已抵達目前活動的目的地
var _dest_cell: Variant = null   # 目前鎖定的目的地格（每 tick 重評，回應新建/拆除的模塊）
var facing := Vector2.RIGHT      # 移動朝向（畫朝向指示用）
var _prev_pos := Vector2.ZERO

# 佔位外觀：身體色塊 ＋ 頭頂情緒 emoji ＋ 台詞氣泡。
const BODY_RADIUS := 6.0          # 圖未交付時的佔位外觀（須小於艙門寬）
var figure: Figure3D              # 3D 角色（由 base 建立）；null＝佔位外觀
var flat := true:                 # 畫佔位外觀（藍圖模式）；3D 畫面時關閉
	set(v):
		flat = v
		queue_redraw()
const SPEECH_HOLD := 3.0
var _emoji_lbl: Label
var _name_lbl: Label
var _speech_lbl: Label
var _speech_time := 0.0

func _ready() -> void:
	if data == null:
		data = CrewData.new()
	if schedule == null:
		schedule = CrewSchedule.new()
		schedule.hours = CrewSchedule.default_day()
	move.speed = 70.0
	# 威脅事件 → 恐懼（跨系統一律走 EventBus）。
	EventBus.wave_started.connect(_on_wave_started)
	EventBus.defense_failed.connect(_on_defense_failed)
	EventBus.player_died.connect(_on_player_died)
	EventBus.oxygen_changed.connect(_on_oxygen_changed)
	fsm.change_to(S_IDLE)
	_prev_pos = position
	_setup_visual()

## base 注入尋路環境（在 add_child 之後呼叫）。
func setup_nav(p_nav: NavigationCore, p_grid: GridModel, origin: Vector2, p_cell: int, p_elev_cells: Array) -> void:
	nav = p_nav
	grid = p_grid
	grid_origin = origin
	cell_size = p_cell
	elevator_cells = p_elev_cells

func _process(delta: float) -> void:
	tick(delta)
	_layout_labels()

## 主迴圈。
func tick(delta: float) -> void:
	# 1. 決策（全域時鐘驅動日程；緊急需求/威脅覆寫）。
	var target := _decide_state()
	if fsm.change_to(target):
		EventBus.crew_activity_changed.emit(data.id, target)
	fsm.tick(delta)
	# 2. 目的地：每 tick 重評（回應你新建/拆除的模塊）；有變更才重新規劃路徑。
	_update_destination()
	# 3. 移動（朝目的地推進）＋更新朝向。
	if not _arrived and move.has_path():
		if move.advance(self, delta):
			_arrived = true
	# 3b. 抵達本層電梯且正要跨層 → 搭電梯切到目標層（由 world 重設環境、落在該層電梯格）。
	if _arrived and _transit_deck >= 0 and world != null:
		var here := _current_cell()
		if _is_elevator_cell(here):
			var td := _transit_deck
			_transit_deck = -1
			_dest_cell = null
			world.crew_enter_deck(self, td, here.x)
		else:
			_transit_deck = -1   # 沒走到電梯（無路）→ 放棄跨層，下 tick 重評
	var moved := position - _prev_pos
	_prev_pos = position
	if figure:
		figure.visible = visible
		figure.sync(position, facing, moved.length() > 0.01, delta)
	if moved.length() > 0.01:
		var f := moved.normalized()
		if f.distance_to(facing) > 0.05:
			facing = f
			queue_redraw()
	# 3. 被動軸衰減（真正睡著＝到床且 sleep 才不掉精力）。
	var sleeping := fsm.current == S_SLEEP and _arrived
	needs.tick(delta, data, not sleeping)
	# 4. 活動效果：到位才生效；逃竄則邊跑邊耗。
	if _arrived:
		_apply_activity(delta)
	elif fsm.current == S_FLEE:
		needs.add(&"energy", -2.0 * delta)
		needs.add(&"morale", -1.0 * delta)
	# 5. 閒置計時（餵無聊）。
	if fsm.current == S_IDLE and _arrived:
		_idle_time += delta
	else:
		_idle_time = 0.0
	# 6. 情緒推導 + 廣播 + 更新氣泡。
	var new_mood := CrewMood.derive(needs, _idle_time)
	if new_mood != mood:
		mood = new_mood
		var quip := CrewMood.quip_key(mood)
		if _emoji_lbl != null:
			_emoji_lbl.text = CrewMood.emoji(mood)
			_speech_lbl.text = tr(quip)
			_speech_lbl.visible = true
			_speech_time = SPEECH_HOLD
		EventBus.crew_mood_changed.emit(data.id, mood)
		EventBus.crew_spoke.emit(data.id, quip)
	# 台詞氣泡逾時收起。
	if _speech_time > 0.0:
		_speech_time -= delta
		if _speech_time <= 0.0 and _speech_lbl != null:
			_speech_lbl.visible = false

func current_hour() -> int:
	return ShipClock.hour()

## 目前派駐工作效率（情緒倍率 × 職業基礎）；須在崗位上。供面板/未來生產系統查詢。
func work_efficiency() -> float:
	if fsm.current != S_WORK or not _arrived:
		return 0.0
	return data.base_efficiency * CrewMood.efficiency_mult(mood)

# --- 決策 ---

func _decide_state() -> StringName:
	# 1. 危機：恐懼 → 逃竄。
	if needs.fear >= CrewMood.FEAR_PANIC:
		return S_FLEE
	# 2. 生理紅線：覆寫日程（遲滯：達回復門檻才放手）。
	if needs.health <= CrewMood.HEALTH_HURT or (fsm.current == S_MEDICAL and needs.health < HEALTH_RECOVERED):
		return S_MEDICAL
	if needs.energy <= ENERGY_EXHAUSTED or (fsm.current == S_SLEEP and needs.energy < ENERGY_RESTED):
		return S_SLEEP
	if needs.satiation <= CrewMood.SATIATION_HUNGRY or (fsm.current == S_EAT and needs.satiation < SATIATION_FULL):
		return S_EAT
	# 3. 跟隨日程。
	match schedule.activity_at(current_hour()):
		CrewSchedule.Activity.SLEEP: return S_SLEEP
		CrewSchedule.Activity.EAT: return S_EAT
		CrewSchedule.Activity.SOCIALIZE: return S_SOCIALIZE
		CrewSchedule.Activity.RELAX: return S_RELAX
		CrewSchedule.Activity.WORK:
			return S_WORK if assigned_module != &"" else S_RELAX
		_: return S_IDLE

# --- 移動目的地 ---

## 每 tick 重評目的地（換狀態、模塊新建/拆除才重規劃）。模塊可能在別層：
## 同層 → 走到模塊相鄰存取格；別層 → 先走到本層電梯（tick 3b 到站搭乘切層）。
func _update_destination() -> void:
	var state := fsm.current
	# 逃竄：往本層最近電梯（不搭乘，只躲到垂直動線）。
	if state == S_FLEE:
		_transit_deck = -1
		var cell: Variant = _nearest_elevator_cell()
		if cell == _dest_cell:
			return
		_dest_cell = cell
		if cell == null or nav == null:
			move.clear()
			_arrived = true
		else:
			_set_path(nav.find_path(_current_cell(), cell))
		return
	# 模塊目標：查全船最近者（跨層）。
	var id := _module_id_for_state(state)
	var found: Dictionary = world.crew_find_module(id, home_deck, _current_cell()) if (id != &"" and world != null) else {}
	if found.is_empty():
		if _dest_cell != null:
			_dest_cell = null
			move.clear()
			_arrived = true
		return
	var target_deck: int = int(found["deck"])
	var pl: Dictionary = found["placement"]
	if target_deck == home_deck:
		# 同層：走到模塊相鄰存取格。
		_transit_deck = -1
		var key: Variant = pl.origin
		if key == _dest_cell:
			return
		_dest_cell = key
		_set_path(nav.find_path_to_adjacent(_current_cell(), pl.cells))
	else:
		# 別層：先走到本層最近電梯，標記要搭去 target_deck。
		var ev: Variant = _nearest_elevator_cell()
		var key2: Variant = ["elev", target_deck, ev]
		if key2 == _dest_cell:
			return
		_dest_cell = key2
		_transit_deck = target_deck
		if ev == null or nav == null:
			move.clear()
			_arrived = true
		else:
			_set_path(nav.find_path(_current_cell(), ev))

## 該狀態要前往的模塊 id（全船存在即可，跨層交由 world 判定）；無則 &""。
func _module_id_for_state(state: StringName) -> StringName:
	if state == S_WORK:
		return assigned_module
	if DEST_MODULES.has(state) and world != null:
		for id: StringName in DEST_MODULES[state]:
			if not world.crew_find_module(id, home_deck, _current_cell()).is_empty():
				return id
	return &""

func _set_path(cells: Array) -> void:
	if cells.size() <= 1:
		move.clear()
		_arrived = true
		return
	var points: Array = []
	for c in cells:
		points.append(_cell_center(c))
	move.set_path(points)
	_arrived = false

func _current_cell() -> Vector2i:
	var local := position - grid_origin
	return Vector2i(floori(local.x / cell_size), floori(local.y / cell_size))

func _cell_center(c: Vector2i) -> Vector2:
	return grid_origin + Vector2(c.x * cell_size + cell_size * 0.5, c.y * cell_size + cell_size * 0.5)

## 本層離自己最近的電梯格（Vector2i）；無電梯回 null。
func _nearest_elevator_cell() -> Variant:
	if elevator_cells.is_empty():
		return null
	var here := _current_cell()
	var best: Vector2i = elevator_cells[0]
	var best_d := INF
	for e: Vector2i in elevator_cells:
		var dd := Vector2(e - here).length()
		if dd < best_d:
			best_d = dd
			best = e
	return best

func _is_elevator_cell(c: Vector2i) -> bool:
	return c in elevator_cells

# --- 活動效果 ---

func _apply_activity(delta: float) -> void:
	match fsm.current:
		S_SLEEP:
			needs.add(&"energy", 6.0 * delta)
			needs.add(&"fear", -2.0 * delta)
		S_EAT:
			needs.add(&"satiation", 12.0 * delta)
			needs.add(&"morale", 1.0 * delta)
			_taste_morale(S_EAT, delta)
		S_SOCIALIZE:
			needs.add(&"social", 8.0 * (1.0 + data.trait_social) * delta)
			needs.add(&"morale", 1.5 * delta)
			_taste_morale(S_SOCIALIZE, delta)
		S_RELAX:
			needs.add(&"energy", 2.0 * delta)
			needs.add(&"social", 2.0 * delta)
			needs.add(&"morale", 2.0 * delta)
			_taste_morale(S_RELAX, delta)
		S_WORK:
			needs.add(&"energy", -0.4 * delta)   # 工作額外耗精力（疊加被動）
			needs.add(&"morale", (1.0 if data.trait_workaholic > 0.0 else -0.3) * delta)
			_taste_morale(S_WORK, delta)
		S_MEDICAL:
			needs.add(&"health", 5.0 * delta)
		S_FLEE:
			needs.add(&"energy", -2.0 * delta)
			needs.add(&"morale", -1.0 * delta)
			_taste_morale(S_FLEE, delta)

## 好惡：做喜歡的活動 → 士氣加成；討厭的 → 扣分（個性去模板化）。
func _taste_morale(activity: StringName, delta: float) -> void:
	if activity in data.likes:
		needs.add(&"morale", 1.5 * delta)
	elif activity in data.dislikes:
		needs.add(&"morale", -1.5 * delta)

# --- 佔位外觀 ---

func _setup_visual() -> void:
	_name_lbl = Label.new()
	_name_lbl.text = tr(data.name_key)
	_name_lbl.add_theme_font_size_override("font_size", 12)
	add_child(_name_lbl)
	_emoji_lbl = Label.new()
	_emoji_lbl.add_theme_font_size_override("font_size", 22)
	_emoji_lbl.text = CrewMood.emoji(mood)
	add_child(_emoji_lbl)
	_speech_lbl = Label.new()
	_speech_lbl.add_theme_font_size_override("font_size", 13)
	_speech_lbl.modulate = Color(1, 1, 0.8)
	_speech_lbl.visible = false
	add_child(_speech_lbl)
	_layout_labels()
	queue_redraw()

## 文字維持固定螢幕大小（不隨鏡頭縮放變糊或變大）。
func _layout_labels() -> void:
	var k := 1.0 / get_canvas_transform().get_scale().x
	for l: Label in [_name_lbl, _emoji_lbl, _speech_lbl]:
		l.scale = Vector2(k, k)
	var head := Vector2(0, -BODY_RADIUS)
	var feet := Vector2(0, BODY_RADIUS)
	if not flat and world != null:      # 3D 畫面：依鏡頭投影對到頭頂與腳下
		head = world.view_point(position, Figure3D.HEIGHT + 0.1) - position
		feet = world.view_point(position + Vector2(0, BODY_RADIUS)) - position
	_name_lbl.position = feet + Vector2(-_name_lbl.size.x * 0.5 * k, 1.0)
	_emoji_lbl.position = head + Vector2(-_emoji_lbl.size.x * 0.5 * k, -_emoji_lbl.size.y * k)
	_speech_lbl.position = head + Vector2(BODY_RADIUS + 2.0, -_speech_lbl.size.y * k)

func _draw() -> void:
	if flat or figure == null:
		TopDownFigure.draw(self, BODY_RADIUS, data.portrait_color, facing)

# --- 威脅事件 → 恐懼（勇敢者減免）---

func _spike_fear(amount: float) -> void:
	needs.add(&"fear", amount * (1.0 - data.trait_brave))

func _on_wave_started(_wave_index: int) -> void:
	_spike_fear(70.0)

func _on_defense_failed() -> void:
	_spike_fear(90.0)

func _on_player_died() -> void:
	_spike_fear(50.0)

func _on_oxygen_changed(current: int, max_value: int) -> void:
	if max_value > 0 and float(current) / float(max_value) <= 0.2:
		_spike_fear(40.0)

# --- 存檔序列化（meta/world 層；GD §13-10）---

func serialize() -> Dictionary:
	return {
		"needs": needs.to_dict(),
		"assigned_module": String(assigned_module),
	}

func deserialize(d: Dictionary) -> void:
	needs.from_dict(d.get("needs", {}))
	assigned_module = StringName(d.get("assigned_module", String(assigned_module)))
