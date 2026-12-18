# Gemini 网页端生图提示词指南 — 《雨夜暖灯》

按下面 **2 步** 在 Google Gemini 网页端依次生成图片，全部保存为 PNG 放回本项目的 `refs/` 目录即可。

> [!TIP]
> **保持人物一致性的关键**：
> 1. 先在**同一个 Gemini 对话**里生成 Step 1 的角色定妆照并下载保存为 `refs/char_sheet.png`。
> 2. 接下来生成 `shot01.png` ~ `shot06.png` 时，尽量在**同一个对话**中继续发提示词（如果开了新对话，就把 `char_sheet.png` 作为附件上传，并在提示词开头加上「Keep the exact same woman, face, hairstyle, and beige trench coat from the attached reference image.」）。
> 3. 所有分镜图都要求 **16:9 横屏**（对应 MiniMax H3 输出 `960×544`），避免生成竖图导致拉伸或裁切。

---

## Step 1：生成角色定妆照（保存到 `refs/char_sheet.png`）

复制以下提示词到 Gemini：

```text
Create a realistic cinematic character reference sheet of a 25-year-old East Asian woman on a clean neutral studio background, 16:9 aspect ratio. Show three views side by side: front portrait, three-quarter view, and side profile. She has shoulder-length slightly wavy dark brown hair with soft bangs, natural light makeup, gentle expressive eyes, and a calm warm expression. She wears a classic light beige double-breasted trench coat over a soft cream knit turtleneck sweater, with a dark brown canvas tote bag strap over her shoulder. Shot on 35mm film, natural soft lighting, photorealistic, crisp facial features, no text, no watermark.
```

> 生成满意后，下载保存为：`experiments/minimax-h3/projects/rainy-night-warmth/refs/char_sheet.png`

---

## Step 2：依次生成 6 张 16:9 首帧剧照（保存到 `refs/shot01.png` ~ `refs/shot06.png`）

> 下面 6 条提示词均在 Gemini 中带着上面的角色继续生成（如果新开对话，请附带 `char_sheet.png`）。

### 1. `refs/shot01.png` — 雨夜巷口独行

```text
Using the exact same East Asian woman from the character reference (same face, shoulder-length wavy dark brown hair, light beige trench coat over cream knit turtleneck, dark brown canvas tote bag), generate a cinematic 16:9 movie still. Medium wide shot on a quiet rain-soaked East Asian city alley at night. She holds a clear transparent umbrella, walking slightly away and three-quarter toward a cozy small wooden cafe with warm amber glowing windows ahead on the street corner. Wet cobblestones reflect cool blue-gray rain light and warm golden cafe light. Slightly damp hair strands, tired yet gentle expression. Shot on 35mm cinema lens, shallow depth of field, realistic rain streaks, photorealistic film grain, no text, no subtitles.
```

### 2. `refs/shot02.png` — 推开咖啡馆木门

```text
Using the exact same East Asian woman from the character reference (same face, slightly damp shoulder-length wavy dark brown hair, light beige trench coat with light rain droplets on the shoulders, cream knit turtleneck), generate a cinematic 16:9 movie still. Medium close-up shot from inside a cozy wooden late-night cafe looking toward the glass-paneled wooden entrance door. She has just closed her clear umbrella and is pushing the wooden door open, stepping from the cool blue rainy night outside into the warm golden amber interior light. A small brass bell hangs at the top of the door frame. Warm tungsten bokeh inside, raindrops on the door glass, photorealistic 35mm film still, no text, no subtitles.
```

### 3. `refs/shot03.png` — 吧台热拿铁特写（空镜，无需人物）

```text
Generate a cinematic 16:9 close-up movie still inside a cozy quiet late-night wooden cafe on a rainy night. A ceramic mug of freshly poured hot latte with delicate heart latte art rests on a warm dark wooden counter, with soft wisps of white steam rising gently into warm golden tungsten light. In the softly blurred background, a vintage espresso machine glows warmly and raindrops slide down a dark glass window reflecting street bokeh. Rich cinematic textures, shallow depth of field, 35mm film photography, warm healing atmosphere, no text, no watermark.
```

### 4. `refs/shot04.png` — 窗边捧杯闻香

```text
Using the exact same East Asian woman from the character reference (same face, slightly damp shoulder-length wavy dark brown hair, wearing the cream knit turtleneck with the light beige trench coat draped loosely over her shoulders), generate a cinematic 16:9 movie still. Medium close-up of her seated at a wooden table right beside a rain-streaked cafe window at night. She holds the warm ceramic latte mug gently with both hands near her chest, looking slightly down at the steaming coffee with a soft, relieved expression as her shoulders relax. A warm brass table lamp casts golden amber light across her face and hands, while cool blue rainy night bokeh glows outside the glass. 35mm film still, natural skin texture, photorealistic, no text, no subtitles.
```

### 5. `refs/shot05.png` — 轻抿拿铁微笑

```text
Using the exact same East Asian woman from the character reference (same face, slightly damp shoulder-length wavy dark brown hair, cream knit turtleneck and light beige trench coat), generate a cinematic 16:9 movie still. Intimate close-up three-quarter portrait inside the cozy late-night cafe beside the rain-streaked window. She holds the warm ceramic latte mug close to her lips after taking a gentle sip, warm amber table lamp lighting her cheek and eyes, a quiet genuine healing smile forming as she gazes softly toward the rainy window. Soft golden bokeh lights in the cozy wooden interior, 35mm cinema film look, shallow depth of field, photorealistic, no text, no subtitles.
```

### 6. `refs/shot06.png` — 窗外拉远暖灯剪影

```text
Using the exact same East Asian woman from the character reference (same hairstyle, beige trench coat and cream knit turtleneck), generate a cinematic 16:9 movie still. Wide exterior shot looking from outside a rain-soaked street through the large rain-streaked glass window of the cozy wooden corner cafe at night. Inside the warm glowing amber window frame, she is seated peacefully at the window table holding her warm mug, softly illuminated like a warm painting against the cool blue rainy night alley outside. Wet pavement reflects the golden cafe light, gentle rain falling in the air. 35mm cinema still, poetic healing atmosphere, photorealistic, no text, no subtitles.
```

---

## 放回本地后的文件名核对清单

请确保 `experiments/minimax-h3/projects/rainy-night-warmth/refs/` 下包含以下 6 张分镜图（`char_sheet.png` 可选存档，不直接上传 Colab）：

| 文件名                | 用途                           |
| --------------------- | ------------------------------ |
| `refs/char_sheet.png` | 角色定妆照（本地存档参考）     |
| `refs/shot01.png`     | Shot 01 首帧：雨夜巷口独行     |
| `refs/shot02.png`     | Shot 02 首帧：推开咖啡馆木门   |
| `refs/shot03.png`     | Shot 03 首帧：吧台热拿铁特写   |
| `refs/shot04.png`     | Shot 04 首帧：窗边捧杯闻香     |
| `refs/shot05.png`     | Shot 05 首帧：轻抿拿铁微笑     |
| `refs/shot06.png`     | Shot 06 首帧：窗外拉远暖灯剪影 |

全部放好后，运行下面两条命令即可出片并拼接为 30 秒完整短片：

```bash
# 1. Colab L4 批量生成 6 个有声视频镜头（约 20 分钟，预计消耗 ~1.2 CU）
python3 experiments/minimax-h3/run_job.py experiments/minimax-h3/projects/rainy-night-warmth/job.json

# 2. 本地拼接为完整 30 秒短片（将 <run_id> 替换为实际输出目录名）
python3 experiments/minimax-h3/stitch.py experiments/minimax-h3/projects/rainy-night-warmth/job.json outputs/minimax-h3/<run_id>
```
