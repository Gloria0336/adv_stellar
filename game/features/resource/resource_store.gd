class_name ResourceStore
extends RefCounted
## 物理資源庫存（GD §5.6）。直接讀寫傳入的字典；母船用 Save.inventory()，
## 所以建造與遠征帶回的物資是同一份（GD §13-10.A）。

const ALLOY := &"res.alloy"

var _amounts: Dictionary   # 資源 id（String，利於 JSON 存檔）-> 數量

func _init(amounts: Dictionary = {}) -> void:
	_amounts = amounts

func get_amount(id: StringName) -> int:
	return int(_amounts.get(String(id), 0))   # JSON 讀回的數字是 float

func can_afford(id: StringName, cost: int) -> bool:
	return get_amount(id) >= cost

func spend(id: StringName, cost: int) -> bool:
	if not can_afford(id, cost):
		return false
	_amounts[String(id)] = get_amount(id) - cost
	return true

func add(id: StringName, amount: int) -> void:
	_amounts[String(id)] = get_amount(id) + amount
