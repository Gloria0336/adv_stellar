class_name TopDownFigure
extends RefCounted
## 俯視太空衣人形（佔位外觀・主角與船員共用）。正式角色圖完成後由 Sprite 取代。

static func draw(ci: CanvasItem, radius: float, suit: Color, facing: Vector2) -> void:
	var ang := facing.angle()
	var dark := suit.darkened(0.55)
	ci.draw_circle(Vector2(0, radius * 0.18), radius * 1.02, Color(0, 0, 0, 0.35))   # 落影
	ci.draw_set_transform(Vector2.ZERO, ang)
	# 背包（在身後）
	ci.draw_rect(Rect2(-radius, -radius * 0.45, radius * 0.6, radius * 0.9), dark)
	# 肩膀（橫向橢圓：深色外緣＋太空衣色）
	ci.draw_set_transform(Vector2.ZERO, ang, Vector2(0.62, 1.0))
	ci.draw_circle(Vector2.ZERO, radius, dark)
	ci.draw_circle(Vector2.ZERO, radius * 0.86, suit)
	# 頭盔＋面罩（面罩朝前）
	ci.draw_set_transform(Vector2.ZERO, ang)
	ci.draw_circle(Vector2(radius * 0.08, 0), radius * 0.56, dark)
	ci.draw_circle(Vector2(radius * 0.08, 0), radius * 0.46, Color(0.93, 0.95, 0.97))
	ci.draw_arc(Vector2(radius * 0.08, 0), radius * 0.36, -0.95, 0.95, 12,
		Color(0.10, 0.22, 0.32), radius * 0.24)
	ci.draw_set_transform(Vector2.ZERO)
