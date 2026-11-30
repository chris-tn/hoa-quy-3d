# Review log – WC5 R2 (25/11/2026)

Each review item was checked against `wc_site.json`, `scene.json`, `new_thoat/new_cap/new_dien/new_dh.json`. Every fix is in `tools/wc_layout.py` / `tools/wc_draw.py`; outputs were regenerated, not hand-edited.
✔ = accepted, ✘ = rejected, ◐ = partly accepted.

## Changes for all WCs
- Toilet rough-in designed at 310 to the 20 mm tile face (from E's tolerance point) ✔. A 300 rough-in still fits with wall finish up to 30 mm. This moves all cores: A (0,48; −4,56), B 1,39, D (0,62; −4,62), E 6,33, G −9,47. B's false wall is now 70.
- Levels: the "±0 = room FFL" assumption was wrong. Fixed in layout `levels.zero_cases`, the sheet side panels, tom_tat, and mep_changes ✔.
  - T3: the scene slab and the ALC are at +7,200, so D and E are ~+65 and G is ~+31 (ALC thin-bed).
  - T2: slab must be ≤ +3,536 (A) / +3,541 (B); otherwise steps of 9–34 mm.
- ◐ Room finish "+7,212" for the threshold: rejected as a fact. Every room, including the T2 WCs whose info says "cốt +3,600", carries the 12 mm display offset. The rule "threshold ≥ outside floor + 3" was still added.
- Pack: cut edges against walls are 4 mm short (perimeter gap) ✔. E 15 → 14. Total stays 47 net / 52 / 14 boxes.
- Grate notches: tile polygons now exclude the 120 grate ✔. The area check reports tile + grout/grate.
- Plan (b) dimensions are net pieces, not 602 pitch ✔. Labels show "cắt chéo", "cắt 4 tam giác" and "khấc".
- More spot levels ✔: polygon corners, fold-line/wall meets, box corners.
- Drain mount now shows the drain level (A −22,5 …) instead of +0,00 ✔.
- Basin supplies are at basin centre ±100, hot on the left ✔. They are drawn in (c) from the data, no longer hard-coded.
- No-drill bands (±50) for every concealed riser are drawn on the elevations ✔. A fixing-vs-riser check was added; minimum is now ≥ 80 mm.
- Shower risers jog (±150 above +1,30) so the column bracket is clear ✔ (MEP item).
- Heater stubs: +1,60 for A, D, G ✔. B and E heaters are raised, so their +1,76 stubs keep ≥ 190.
- Seat height is +0,41 everywhere. "móc treo gương" label. Comma decimals and "−" in all drawn and generated text (JSON scan clean). PDF uses TrueType fonts and is searchable ✔.
- Phone PNGs ✔:
  - headline "cần N viên – mua chung 14 hộp"
  - overall and key dimensions
  - drain distances to the nearest walls
  - colour legend
  - label offsets so nothing is hidden
- Threshold/door leaf: note "đáy cánh ≥ ngạch + 8" ✔, added to mep_changes as a 3D item.
- Slip resistance: question + fallback (300×300 in the shower) ✔.
- Toilet on sloped floor: legend now shows the warp under each toilet + "kê phẳng" ✔.

## A
1. ✔ Seat zone 220 to the box; tom_tat wording was wrong. Toilet re-centred to y −4,56 (core 0,48; −4,56). Clearances are now 300 to the box (LƯU Ý) and 395 to the S wall. Wording fixed.
   - ◐ T-valve to −4,82 rejected, because the rack fixings would then hit its riser. Instead the valve moved to the S wall (0,25; −4,955), which clears the back wall for the rack.
2. ✔ dx-thoat-14 crosses the shower screed. Added to the note, mep_changes and tom_tat, with the condition (slab ≤ ±0 − 85) and options (corner plinth / Ø34 / raise floor). Moving LK2-03 to the wall is not possible: it would sit over the T1 wall/bedroom (dx-thoat-93 note).
3. ✔ Build-up risk: cases table + owner question 4.
4. ✔ Lavabo hot/cold: swap + ±100 (hot 1,975 / cold 2,175).
5. ✔ dx-thoat-12 start point is in mep_changes (auto-found from new_thoat). Tile note says the plan is valid only with the HG-K2-T2 extension.
6. ✔ OT-A-WC overlap: 3D item, window narrowed to y −4,70…−4,25.
7. ✔ Drain mount −22,5.
8. ✔ Overlaps: c1/c2 moved to x 214, (b) placed lower, labels offset (A06, door text). Checked visually.
9. ✔ Spot levels added (−6, −12,8, −14,1, −14,6 …).
10. ✔ Heater stubs → +1,60.
11. ✔ Threshold/leaf note.
12. ✔ No-drill bands. Mirror hook is now 100 from the risers; the rack's riser was removed from the back wall.
13. ✔ Cosmetics: net dims, A07 label, comma decimals, +0,41.
14. ✔ Phone headline/dims.
15. ◐ Setting-out dims: counter 700, glass 500 (+20), drain 525, rough-in, top chain, and the T-valve/holder note were added. The rack has no dimension line; its coordinates are in the legend and json.
- Tile origin: reviewer agrees the current one is acceptable; kept.

## B
1. ◐ Core move instead of the false wall. Rejected as the drawn default: LK2-07 is a re-drill of the old WC3 drain hole BIT-28. A core 80 mm away would overlap the plugged hole's edge, and XI-B would pass about 10 mm from C-A-RUA. Accepted as owner question 5 (a/b) and wording fixed ("khoan mở rộng đúng lỗ cũ").
2. ✔ Basin supplies run horizontally through the counter-bracket zone: MEP item, vertical drops at −8,32 / −8,52. Bands drawn.
3. ✔ 380 < 381: toilet x 1,39 (390 / 386). Hidden 5 mm tolerance removed (ok ≥ 381).
4. ✔ Rack vs column 1/A: rack x 1,07–1,67. T-valve riser goes down wall A at x 1,40, between the rack brackets.
5. ✔ Glass vs false wall: false wall starts at x 1,03, so the glass runs full height.
6. ✔ Heater over the shower: bottom +2,00, IPX4. A check row was added.
7. ✔ Entry 530: glass G08a shortened to x 0,65, entry 570. Entry check added.
8. ✔ Front clearance ignored the door swing: a row "tới cung cánh cửa" was added (438, LƯU Ý) + door question.
9. ✔ Build-up fallback: cases table (thin build-up included).
10. ✔ c1 valves drawn from data (hot −8,52 left).
11. ✔ Trap/condensate: bottle trap with floor exit; condensate drops at x 0,45 in the N wall and runs straight under the counter (MEP item).
12. ✔ PT-B: LK2-08 + dx-thoat-17 listed.
    - Drain moved to (0,597; −9,378) per the reviewer's better origin: smallest piece 171, full door column.
13. ✔ Cosmetics: shower "830 × 530 + hốc 380 × 300", "cùng tường, cách 350", B06/B07 labels, comma decimals, rough-in text.
14. ✔ False-wall label, bubble 9, phone headline, colour legend.
15. ◐ Counter tight to the N wall: rejected, because the basin would then be 350 from the wall (< 381) and the stone has a centred hole. Note "chèn đá khe 50" added instead.
    - Mirror lowered to centre +1,48 ✔.
16. ✔ Spot levels.

## D
1. ✔ T3 levels: case table (+7,265 at slab +7,200), owner question, MEP/concept item.
2. ✔ Shower inaccessible: glass KT-WC-D shortened to 200 (y −3,77). Entry check 500.
3. ✔ Front clearance is 545 to the mixer; the 740-deep variant fails (455). Check rows + "bồn cầu sâu ≤ 660" in notes and questions.
4. ✔ Exposed basin waste: counter moved 325 to x 1,20–1,90, basin straight over LK3-03. East bracket on C5. Supplies 1,45 / 1,65; condensate drop x 1,33 (MEP item).
5. ✔ c1 valves from data.
6. ✔ Inconsistent numbers regenerated (400 left seat zone; door/rack 80; shower spacing 160 → 150 + swap; comma decimals).
7. ✔ Door: switch y −4,47 (MEP), floor stop note, undercut, outward/sliding question.
8. ✔ Parapet waterproofing note.
9. ✔ Counter fixing note (C5 + WC-side anchors, no through-bolts into E).
10. ✔ Slip resistance question.
11. ✔ Phone/labels (D05 "cắt chéo", spot levels, headline).
12. ✔ Origin x 0,565 → full 600 door column; cutting-tool note.

## E
1. ✔ Basin waste clash: 100×100 skirting box + LK3-09 moved to (6,60; −8,385), drawn in (a) and (c1). New check row "Hộp/lõi ống lavabo ↔ thân bồn cầu" = 0 (LƯU Ý). Alternative (80 false wall) in mep_changes and Q9. "Đạt hết" removed.
2. ✔ Level datum: cases (+7,266).
3. ✔ Fixings vs risers:
   - holder y −8,20 (120 from the riser)
   - basin risers −7,71 / −7,91
   - shower jog
   - rack ends ≥ 120 from the kitchen risers
4. ✔ Counter fixing: through-bolts M10 + plates. TĐ-C (dx-dien-25) is at y −7,45…−6,95, +1,25 up, so it is not behind the brackets.
5. ✔ Condensate riser: counter −30 (y −8,16…−7,46); riser drawn in plan and elevation.
6. ✔ Rough-in tolerance: 310 → core 6,33.
7. ✘ Toilet axis −8,59: rejected. It would push the toilet 10 mm further onto the LK3-09 corner box, and 396 already meets the 381 minimum.
8. ◐ Fold under toilet: plane restructure rejected (5-diagonal scheme kept for all WCs). Warp 4,1 mm shown with "kê phẳng".
9. ✔ mep_changes: XI-E dx-thoat-31 start point, dx-cap-121 move, LK3-09/box, condensate, basin hot/cold swap.
10. ✔ Slip resistance.
11. ✔ Pack 4 mm → E 14 tiles; phone headline.
12. ✔ Dims: R-wall chain on A3, chain + drain distances on phone.
13. ✔ Rack y −8,85…−8,25; heater bottom +1,95.
14. ✔ Cosmetics:
    - bubble 4 moved
    - −12,5 printed
    - "móc treo gương"
    - bubble 7 in c1
    - E07 "cắt chéo"
    - drain notches
    - TrueType PDF
    - Open corner T3-W29/W30 left as in the scene data.

## G
1. ✔ ALC strip at +7,200: ±0 = +7,231 (thin-bed on ALC, fill poured to ≤ +7,165). Alternatives: lower the ALC 32 mm, or keep the step. Mesh at the joint x 8,10 shown on (b).
2. ✔ Shower entry: fixed glass replaced by a 600 hinged glass door (hinge y −8,32, opens to +x, arc ends at x 8,10, clear of cu_5). Entry check.
3. ✔ Rack over switches: switches moved to the living-room side, socket to wall A x 8,47 (MEP item).
4. ✔ Basin waste: trap down at (7,85; −9,62), pipe in the gutter fill to LK3-16 (or LK3-16 inside K3).
5. ◐ Heater vs K3: the reviewer's shift to x 7,10 was rejected, because the heater hook would then be 50 mm from the T-valve riser x 6,90. Used their alternative: heater ≤ 440 wide at x 7,19 (10 mm clear of K3).
6. ◐ Basin side clearance: counter butted to K3 (no dirt gap). Check now scans the counter depth: 350 at the rear half (LƯU Ý), 670 at the front. 381 is not reachable without a gap or an off-centre basin.
7. ✔ Table: seat-zone value is the main value (min noted). Toilet–K3 40 gap in notes. "cùng tường trục A, cách 340".
8. ✔ c1 valves from data (hot 8,15 left).
9. ✔ Mirror on face A (ALC above +1,00).
10. ✔ mep_changes: dx-thoat-38 / dx-thoat-39 start points (auto), heater, electrical, basin waste, "chưa khoan".
11. ✘ Drain y −8,75: rejected. Same 12 tiles, same smallest cut 317, and it adds a y-move to PT-G for a cosmetic gain only.
12. ✔ Grate notches + area check.
13. ✔ Labels:
    - G05 "cắt chéo"
    - glass under labels
    - net 517 everywhere
    - comma decimals
    - 440 / 500 chain moved off the shower edge
14. ✔ Toilet on slope (9,4 mm): "kê phẳng".
