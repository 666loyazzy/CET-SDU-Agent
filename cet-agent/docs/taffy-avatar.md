# 塔菲的校园电台形象

在「口语」页面使用「切换角色」选择塔菲。点击塔菲的脸可触发招呼动作。「试听」播放项目内置的合成示例，不请求麦克风。试听、自由对话和口语练习使用 `cet-taffy` 音色。参考用户提供的第二段音频开头较清晰的唱声，调整合成语音的音高和共鸣。合成结果不含唱词、伴奏或额外配音。参数见 [partner_voice.py](../backend/partner_voice.py)。

## 资源与动作

- 参考用户提供的图片，使用内置 imagegen 工具绘制粉色开衫和耳机造型。[透明分层画稿](../vocab-frontend/public/models/taffy/portrait.png)左侧为头部，右侧为颈肩和衣服。角色显示在[校园电台背景](../vocab-frontend/public/models/taffy/studio.svg)中。
- 由 [taffyRig.ts](../vocab-frontend/src/components/speaking/taffyRig.ts) 将两部分分别放在带有曲面的 Three.js 网格上。下巴与领口间距由肩部高度控制，颈部上端延伸到下颌后方，抬头和转头时保持衔接。调整颈长时可以修改 torso.drop，数值越大，领口越低。保留头发和耳机在头部网格中。
- [taffyMotion.ts](../vocab-frontend/src/components/speaking/taffyMotion.ts) 控制眨眼、招呼、呼吸、倾听、思考和发梢回弹。开口幅度与口型宽度取自音频能量和频谱，未使用逐音素对齐。
- 本角色以网页 2.5D 方式渲染，需要 WebGL 支持。原来的露娜继续由 Live2D 驱动。浏览器记住上次选择的内置角色。本地导入的 Live2D 模型和会话记录仅在当前页面保留。
- 本次仅供本地检查。公开发布素材前，请核实相应授权。

## 内置 imagegen 使用的提示词

```text
Use case: illustration-story, a production ready character sprite parts sheet for a wholesome English-learning web application. Use attached input as character design reference for Ace Taffy only, NOT outfit or pose. Draw a new front-facing, fully modest campus radio host costume and a beautiful polished anime character head in two separate aligned cutouts for rigging. EXACTLY TWO ART ELEMENTS, horizontally side by side on one TRANSPARENT canvas, landscape 3:2, with a wide clear vertical gutter. Render large. No text, no samples, no sheet lines, no white sticker edges, no background.
LEFT HALF: Just the complete head including hair and headphones, facing the camera dead center straight-on, neutral angle, awake, soft friendly expression, both eyes fully open and looking at us. NO neck, no torso. Match reference's identity closely: luminous coral pink hair with pale pearlescent highlights, signature rounded side-swept bangs, one playful thick curled ahoge at top, side locks flipping out, long pink tips framing cheeks, gold four-point star and silver clip on viewer left, tiny X shaped black hairpins on viewer right, dark navy padded headphones. Large expressive sparkling honey gold anime eyes, rich layered golden iris highlights, delicate dark brown curved upper lashes, unobscured eyes aligned horizontally, petite nose, gentle blush on fair skin, a very tiny closed smile. Include entire coiffure, ears, and headphones, do not crop a single strand. No microphone over face. Keep face center clean, symmetrical.
RIGHT HALF: ONLY the matching shoulder and upper torso clothing piece for the puppet, frontal symmetrical view from top of an upright short neck to waist, open space above for head attachment. No head, no hair on the torso. Youthful wholesome campus radio presenter, fully buttoned opaque white shirt, oversized soft pastel pink college cardigan with rich detailed ribbed hems, midnight navy sailor collar with cream piping, large flowing navy satin bow at collar with golden star brooch, little gold radio pin on one side. Arms relaxed down out of frame. No hands. No exposed chest or midriff.
Quality: highly polished Japanese VTuber model asset illustration with delicate colored outlines, translucent luminous ambient lighting, subtle pearl gradients, beautiful clean anime cel shading, precise rich detail. No photorealism. Two fully separated modular parts each centered in its own half. All pixels outside both must be fully transparent.
```

## 全身版

全身模式沿用头像与上衣，补充[粉色百褶裙、连裤袜和鞋](../vocab-frontend/public/models/taffy/skirt.png)及[袖口下的手](../vocab-frontend/public/models/taffy/hand.png)。新增图层也由内置 imagegen 根据原来的头像和开衫画稿生成。两侧手腕随衣袖运动，裙腰跟随上衣，脚底保持固定。

### 裙装提示词

```text
Asset extension for an English learning app's wholesome anime mascot. Use the provided two-part illustration as a STYLE & COLOR REFERENCE ONLY. Draw only a NEW separate clothing and leg component, to fit directly BEHIND the existing cardigan from the waist down. Genuinely transparent alpha background, vertical 2:3. One single centered FRONT VIEW lower body costume sprite, starts exactly at waistband, from waistband to complete feet, intended to attach under an oversized waist-length cardigan. No upper body, no hands, no torso, no head, no background, no writing or labels, no frame, no ground shadow.
Pink, neatly pleated A-line skirt with a solid, high, wide, straight waistband, gentle flared hem that reaches just above the knees, soft coral blush pink pleats and luminous lighter pink satin highlights, two slim ivory and dusty rose stripes around the hem, delicate single tiny golden four point star embroidered on one pleat, sophisticated soft folds. Two natural slim straight legs in OPAQUE ivory knitted tights fully covered to meet the skirt, with dainty pairs of tiny navy bows above the ankles and dark midnight navy Mary Jane shoes with gold star buckles and rounded toes. Both feet flat on the same baseline and facing toward the viewer a few degrees outward, ankles slightly apart in a comfortable standing pose. Straight on at eye level. Full complete shoes and skirt outline visible. No other floating pieces or accessories.
Proportions for assembling with the example: skirt flares from a plain waistband of about 62% of the skirt width to its full width, with vertical pleats; waistband-to-hem height approximately 39% of image height. Both feet end close to the bottom of image with a small transparent safety margin. Richly detailed soft anime illustration, pastel color, fine mauve line work and pearly highlights matching the attached pink jacket exactly, professional ready-to-rig clean transparent edges.
```

### 手部提示词

```text
Rigging asset for the uploaded pastel campus radio anime character. The uploaded image is a color, skin, and illustration style reference. Please create ONLY ONE isolated anime hand with a short wrist, extending straight DOWN, to attach under the pink sleeve on the viewer's LEFT side of a standing girl. Wrist at the TOP, fingers pointing DOWN, knuckles facing viewer, thumb on viewer's RIGHT closest to the skirt. Soft relaxed fingers together with natural individual curves and separations at the fingertips. Palm faces slightly inward toward the body. Elegant, delicate relaxed pose. Five anatomically correct fingers total. Creamy fair peach skin, blushed fingertips, soft pink cel shadows, fine delicate muted rose outline, subtle highlights like the face of the reference. Plain bare hand, NO sleeve, no clothing, no accessories, no nail polish, no other objects, no words, no face. Component top should be a straight horizontal cut at the bare wrist. Include the whole silhouette, wrist to finger tips. Slim portrait cutout on completely transparent alpha background, 2:3 aspect. No other elements.
```
