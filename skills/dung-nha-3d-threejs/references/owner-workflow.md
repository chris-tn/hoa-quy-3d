# Working with the owner (chủ nhà)

The owner (in the worked example, chat handle `chris_tn`) writes short Vietnamese messages through a chat bridge (Telegram / Teams). Messages often have no punctuation, use abbreviations, and contain typos (D↔E).

- The owner reads only what you send through the chat reply tool. Terminal output never reaches them.
- They watch the 3D on a phone and care a lot about cost.
- They ask "sao rồi", "ola" or "đâu" when you are late.

## 1. Classify the request

| Request | Do |
|---|---|
| Fixtures, appliances, furniture, tiles, colours, finishes ("bố trí …", "ốp …", "đổi màu …") | Build it in 3D straight away. The owner judges in 3D ("ủa đưa 3d đi chứ biết gì mà duyệt"). 2D, if needed, goes with it, not before it. |
| Big layout or structural change where you are not sure you understood | Send the plan (mặt bằng) or a quick sketch first. Build 3D after the owner confirms. |
| A position given in a few words ("tủ sát bên giường", "qua đây") | Read it against the image being discussed. If it is still ambiguous, ask one question with a quick sketch, or ask the owner to circle the spot on a screenshot. Don't produce option after option: on 07/11, 10 wrong options came from a literal reading. |
| Several messages contradicting each other within minutes | Wait for the final word (on 26/11 the owner flipped three times in 2 minutes). Then build once. |
| "có" / "ok" answering your question | It approves only the scope you described. Before adding anything outside the owner's words (tiles onto the steel landings, 29/11), describe the scope and send a link, then call it done. |
| Delegation ("bố trí đầy đủ", "em xem") | Choose, then flag the choice in `info` and in the report: "em tự chọn theo ủy quyền – chủ nhà có thể đổi". |
| Question about cost or quantities | Give numbers with their assumptions (e.g. "giả định 8 viên/hộp"). Separate net, waste and offcuts. Mark guesses. |
| Material or structure advice | Check the effect on the existing foundation and columns before comparing prices. Use the owner's fixed designs (Hòa Quý: the owner's steel frame drawing; one ALC panel type 1100×600×100 for the whole house). Never design a replacement on your own. |

## 2. Interpretation rules

- **Dimensions.** "2m5" = 2,5 m, and "2m2" is most likely a length of 2,2 m, not m². Check both readings against the real widths, and ask if it is still unclear. The owner's dimensions are fixed. If one doesn't fit, report the conflict ("thiếu 140 mm") instead of changing it.
- **Left and right** are seen from where the owner stands in their screenshot (Hòa Quý T1 kitchen: from the dining side, left = +x). When it matters, write the reading in `read_as`.
- **"màu bếp", "màu hiện trạng", "như cũ"** mean the colour in the owner's real photo. Measure the hex on the photo; never take it from an old model.
- **"pass basic", "đơn giản"** mean simple to use, not a protocol name. The owner got a two-field HTTP Basic login prompt and was annoyed.
- **Unit and room names** (căn A/B/D/E/G, PN3, WC VP, T2-W04): keep the codes the owner sees on the drawings and in the 3D cards.
- **When the owner circles parts of a 3D screenshot,** identify each circled object by `ref` and list them back in your reply ("T2-W04 + T2-W06-B → tường cũ").

## 3. Record decisions where the model can see them

- **Config `source`:** the exact quote(s) with UTC time and the photo id, e.g. `chủ nhà 29/11/2026 07:47Z (Telegram): "có nâng hết các căn nhé! …" (photo_2648)`.
- **Config `read_as`:** your interpretation, in a sentence the owner would recognise.
- **Object `info`:** append `| dd/mm chủ nhà: <short quote or decision>`. If the choice was yours, add `| em tự chọn …`. If something is open, add `| ⚠ CHỜ chủ nhà: …`.
- **Meta key:** `source`, `read_as` and items, so `scene.json` itself carries the history.
- **Superseded or cancelled blocks** stay in the config (`superseded_1158`, `cancelled_1147`), together with the quote that cancelled them.
- **Never invent a decision.** If the owner hasn't said it, either leave the model as it is, or draw it as "tạm / đề xuất" (`proposal: true`) and ask.

## 4. Report (after live checks pass)

Send the link with a hash plus a few lines, in Vietnamese. No screenshots: the owner said "ko cần chụp ảnh!". Template:

```
Đã cập nhật 3D: https://<public-host>/#bep-a   (#bep-b #bep-d #bep-e #bep-g)
- Quầy A, B nâng 0,90; máy giặt A giữa chậu và bếp từ (em tự chọn theo "bố trí đầy đủ" – đổi được).
- Tủ lạnh D góc cuối quầy, quầy D còn 2,50 m.
- CHỜ: ống hút mùi bếp G ra mái / qua căn E / máy tuần hoàn?
- Chưa sửa theo thay đổi này: khối lượng gạch, báo giá thợ nề.
```

- Use one hash per place the owner should look. Combine with `-vat-lieu` when the change is about finishes.
- Use numbers with a decimal comma, a real minus "−", and mm or m as on the drawings. Leave out internal codes (dx-…, ids).
- Name what you did not update downstream (quantities, 2D drawings, quotes, the PCCC dossier). Never leave the owner to discover it.
- Give promised times in Vietnam time (UTC+7).

## 5. Long jobs: status without being asked

- **When a job will take more than about 15 minutes** (a workflow, a multi-agent review, a render), say upfront what you are doing and when the next update comes.
- **Start a background timer** (`sleep 900` with `run_in_background`). Each time it fires, look at the outputs or journal and send 1–2 lines: which step you are on, what is done, and the estimated time left. Repeat until the job finishes.
- **Reply quickly to a new message even mid-job.** A 40-minute silence earned an "ola".

## 6. After every change

- Add a section to `web3d/PROGRESS.md` covering the owner quote, files, live md5s, backup suffix, checks run, known limits, and what waits for the owner.
- Update the project memory note for the topic (one file per topic, with a one-line entry in the `MEMORY.md` index). Include what is live, the file and config paths, the rebuild command, open questions, and any new lesson as a rule with **Why** and **How to apply**.
- If you made a mistake the owner pointed out, write it up as a feedback memory (`feedback-*.md`): what happened, the owner's words, the rule.

## 7. Never

- Send screenshots instead of links.
- Paste the site password anywhere except one direct message to the owner.
- Ask for sudo or passwords in chat.
- Delete or overwrite owner files or the owner's artifacts. If they ask for a deletion that needs their confirmation, tell them how to do it.
- Say "xong" before the live checks pass.
