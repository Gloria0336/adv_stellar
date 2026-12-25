# 遠征 3D 美術規格：原始叢林星

2026-12-25 專案負責人已核可。第 0 批的風格已同意，第 0 批修正與第 1 批已交付，目前進行「第 1 批修正」。

風格、角色比例、檔案格式與材質規則沿用[母船 3D 美術規格](MOTHERSHIP_3D_SPEC.md)。本文件只寫遠征不同或新增的部分，兩份不同時以本文件為準。

## 已定案

- 低多邊形 3D，遊戲直接顯示模型。
- 透視鏡頭，從水平往下俯 55 度，垂直視角 34 度。母船維持 65 度。

![鏡頭與比例參考。只有主角是正式模型，其餘是暫代方塊](expedition/view_reference.png)

## 畫面原則

- 55 度會同時看到頂面和朝 +Z 的正面，兩面都要有細節。
- 玩家要一眼分出四種東西：能走的地面、會擋路的障礙、會減速的泥地、可以撿的東西。
- 地面顏色最暗、對比最低，角色和採集物才會跳出來。
- 紅色系只給敵人，發光只給採集物和設施。植物與岩石不可使用這兩者。

## 尺寸

1 單位＝1 公尺。障礙的一格是 1.5×1.5 公尺，和母船的 3 公尺格不同。

| 項目 | 尺寸（公尺） |
| --- | --- |
| 擋路障礙 | 佔地 1.3–1.5 見方，貼地處要填滿，看起來不能像有路可鑽 |
| 岩石 | 高 0.8–1.4 |
| 樹 | 總高 2.2–3.0，樹冠寬不超過 2.2 |
| 灌木 | 高 0.4 以下，只是裝飾，不擋路，寬不超過 0.8 |
| 泥地 | 寬 1.7，要蓋滿中央 1.5×1.5，厚度不超過 0.02；相鄰兩格會稍微重疊，看起來連成一片 |
| 邊界山壁 | 寬 3.0、厚 1.5；一般款高 2.0，畫面下緣用的矮款高 0.6 |
| 採集物 | 0.4–0.5 見方，高 0.3–0.5 |
| 野獸 | 身寬 0.7–0.9，身長 1.1–1.4 |

三角面上限：樹、岩石 600，灌木與採集物 300，山壁 800，設施 3,000，野獸與共生種 2,000。

## 新增材質

可用母船材質表的所有材質，另加下表。粗糙度 0.85，金屬度 0。

| 材質名 | 色碼 | 用途 |
| --- | --- | --- |
| `grass` | 4a5a3c | 地面主色 |
| `grass_light` | 5b6b42 | 地面色塊 |
| `grass_dark` | 3c4a34 | 地面色塊、深層地面 |
| `mud` | 5c4a30 | 泥地 |
| `rock` | 77756d | 岩石、山壁 |
| `rock_light` | 8a877c | 岩石頂面 |
| `bark` | 5e4430 | 樹幹、樹根 |
| `leaf_dark` | 3f7044 | 樹冠下層；樹冠上層用既有的 `plant` |
| `beast` | 8e3a2c | 野獸身體 |
| `beast_dark` | 5a241e | 野獸背脊、爪、暗部 |
| `beast_eye` | ffcf4d | 野獸眼睛，不發光 |
| `symbiont` | 6fae8e | 共生種身體 |
| `symbiont_dark` | 3d6b5a | 共生種暗部 |

## 檔案與命名

- 模型放在 `game/assets/expedition3d/` 下的 `terrain/`、`props/`、`pickups/`、`creatures/`。
- 原點在佔地正中心、地面高度（Y＝0），角色與生物面向 +Z。
- 樹要分成兩個物件：`trunk` 和 `canopy`。主角走到樹後時，遊戲只把 `canopy` 變成半透明。樹幹底部加樹根或矮叢，填滿障礙佔地。
- 地形模型會隨機旋轉，四個方向看都要成立。山壁與地面除外。
- 產生模型的 Blender 檔或腳本放在 `tools/art3d/`。

## 第 0 批：確認風格

| 檔案 | 內容 |
| --- | --- |
| `terrain/ground_a.glb` | 6×6 地面，頂面 Y＝0，用不規則色塊拼成。四邊相接時看不出接縫 |
| `terrain/tree_a.glb` | 一般樹 |
| `terrain/rock_a.glb` | 一般岩石 |
| `terrain/mud_a.glb` | 泥地，邊緣不規則 |
| `pickups/pick_alloy.glb` | 合金：船體殘骸碎片，少量 `glow_cyan` |
| `creatures/cre_pack.glb` | 群獵野獸：四足、身形低長，從頭部就能看出面向。動畫 `idle`、`walk`、`run`、`attack`、`down` |

審查圖 `docs/art3d/samples/sample_expedition_0.png`：1280×720，用上述檔案加現有主角排一個小場景。透視，垂直視角 34 度，往下俯 55 度，畫面中央約涵蓋 12 公尺高。

## 第 0 批修正

6 個模型的尺寸、材質、三角面數與動畫都符合規格。放進遊戲引擎後，有 3 件要改：

- [x] `terrain/ground_a.glb`：淺色與深色色塊太大、尖角太多，每 6 公尺重複一次，像迷彩布。改成較小、較圓的多邊形色塊，直徑 0.6–1.5，大小不一、散開分布，合計不超過地面的 35%。
- [x] `pickups/pick_alloy.glb`：米白斜板比發光處更搶眼，看不出是合金。斜板改用 `hull` 或 `dark`，讓 `glow_cyan` 成為唯一的亮色，並讓頂面的發光塊再大一些。
- [x] `terrain/mud_a.glb`：相鄰的泥地是一個個分開的圓餅，但遊戲裡整格都會減速。改成上面「尺寸」表的新大小，外形接近圓角方形；裂紋只留在中央 0.8 公尺內。

## 第 1 批：完成叢林星

| 檔案 | 內容 |
| --- | --- |
| `terrain/ground_b.glb`、`ground_deep.glb` | 地面變化款；深層款以 `grass_dark` 為主 |
| `terrain/tree_b.glb`、`tree_root.glb` | 另一種樹；深層用的巨樹根，擋路但不高過 1.4 |
| `terrain/rock_b.glb`、`rock_c.glb` | 岩石變化款 |
| `terrain/shrub_a.glb`、`shrub_b.glb`、`mud_b.glb` | 灌木與泥地變化款 |
| `terrain/cliff.glb`、`cliff_low.glb`、`cliff_corner.glb` | 邊界山壁的一般款、矮款與轉角 |
| `props/evac_pod.glb` | 母撤離點：直徑 3 的平台，邊緣 `glow_green`，後方是小型撤離艇 |
| `props/evac_beacon.glb` | 撤離信標：高 1.6 的柱狀裝置，頂端 `glow_green`。第二、三層各放一座，啟動後才能從該層撤離。未啟動時的燈由遊戲關掉，不用另做模型 |
| `props/descent.glb` | 往下層的入口：地洞或樹根間的裂口，直徑 2.8，邊緣 `glow_purple` |
| `props/awakening.glb` | 覺醒點：外星風格石座，`glow_purple`，高 1.4 |
| `pickups/pick_bio.glb`、`pick_food.glb` | 生物樣本用 `glow_green`，糧食原料用 `glow_warm`。三種採集物的外形也要不同 |
| `creatures/cre_ambusher.glb` | 伏擊野獸：矮胖、背上有像落葉或岩石的硬殼。動畫同群獵野獸 |
| `creatures/cre_symbiont.glb` | 共生種：直立、友善、和植物共生。不能像野獸，動畫 `idle`、`walk`、`run` |
| `props/wpn_blade.glb`、`wpn_blaster.glb` | 主角的光刃與槍，握把中心在原點，前端朝 +Z |

主角沿用 `game/assets/ship3d/characters/chr_heroine.glb`，保留 `idle`、`walk`，新增 `run`、`melee`、`shoot`、`hurt`、`down`，並在右手加名為 `hand_r` 的掛點，掛點的 +Z 是武器前端的方向、+Y 是武器上方。`run`、`idle`、`walk` 要能循環，其餘播一次；`down` 停在倒地姿勢。

審查圖放在 `docs/art3d/samples/`，1280×720，鏡頭同第 0 批：

- `sample_expedition_1.png`：用修正後的第 0 批加第 1 批，排出表層的一角，包含撤離點、往下層的入口、山壁、三種採集物和三種生物。
- `sample_expedition_1_deep.png`：深層的一角，用 `ground_deep`、`tree_root`、`awakening`。
- `sample_expedition_heroine.png`：主角 5 個新動作各一格，含手持光刃與槍。

## 第 1 批修正

第 0 批的 3 項已修好。第 1 批的尺寸、材質、三角面數與動畫數量都符合規格。放進遊戲引擎後，有 6 件要改：

- [ ] `chr_heroine.glb` 的 `hand_r`：方向前後相反，槍口和刀尖都指向主角自己。把掛點繞自己的 Y 軸轉 180 度（上下方向原本是對的，不要翻）。`shoot` 時掛點的 +Z 要朝角色前方（偏差 15 度內）、+Y 朝上；`melee` 時刀尖要往外揮。修好後重算 `sample_expedition_heroine.png`。
- [ ] `terrain/cliff.glb`、`cliff_low.glb`、`cliff_corner.glb`：平直的牆面和整齊的方格頂，看起來像水泥牆。改成天然岩壁：正面由大小不同的岩塊前後錯落 0.2–0.5，頂緣高低不齊，頂面不要方格。左右兩端的輪廓固定，才能相接。
- [ ] `creatures/cre_ambusher.glb`：背殼是方盒加整齊色塊，看起來像小車。改成不規則的隆起，像一塊長了苔的岩石，由 5–8 個大小不同的岩塊組成。拿掉頂面的長方形色塊。
- [ ] `props/evac_beacon.glb`：發光處被黑色頂蓋遮住，從上方看不出是撤離設施。拿掉頂蓋，讓 `glow_green` 露在最頂端，並在底座加一圈 `glow_green`。
- [ ] `terrain/ground_deep.glb`：棕色色塊會和減速的泥地混淆。只用 `grass_dark` 和 `grass`。
- [ ] `terrain/tree_root.glb`：像一堆鋸好的木材。改成由粗變細、彎曲拱起後鑽回地面的樹根，不要平切的端面。

## 驗收條件

- [ ] 檔名、佔地、原點與朝向正確
- [ ] 只用兩份規格列出的材質，沒有貼圖
- [ ] 三角面在上限內，沒有破面或閃爍的重疊面
- [ ] 用規定鏡頭看，能立刻分出地面、障礙、泥地與採集物
- [ ] 障礙成排放置時，看不出可以穿過的縫
- [ ] 樹的 `trunk` 和 `canopy` 是分開的物件
- [ ] 不看顏色，只看外形也能分出兩種野獸和共生種
- [ ] 武器掛在 `hand_r` 時，前端朝角色前方
- [ ] 沒有文字、標誌或現有作品的角色

若使用 AI 產生模型，請保留使用紀錄，供 Steam 內容問卷使用。
