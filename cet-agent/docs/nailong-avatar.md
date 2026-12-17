# 奶龙高清形象

口语页和选择器使用[高清全身图](../vocab-frontend/public/models/nailong/full-hd.png)，分辨率为 1076 × 1462。素材由内置 imagegen 以用户视频第 2.30 秒的[原始截图](../vocab-frontend/public/models/nailong/full.png)为参考生成。眼睛、手指和阴影等局部细节经过重建。原图保留供对照。

待机时奶龙会自然眨眼。眼睑使用高清图坐标，页面缩放时与角色保持同一比例。点击奶龙或「捧腹大笑」可播放一次动作，再次点击即可停止。进入语音对话时动作会停止。关闭学习动效可暂停眨眼并隐藏动作入口。

## 捧腹大笑

[动作视频](../vocab-frontend/public/models/nailong/laugh.mp4)取自用户提供的同一段慢放视频。取景区域为从左上角 (454, 66) 开始的 368 × 500 像素。第一轮中被播放器遮挡的动作使用第二轮的对应画面补齐。去掉慢放产生的重复帧后，用 Real-ESRGAN 动画视频模型提高分辨率并调整颜色。原视频在俯身时切换镜头，收尾用同一段素材里的姿势重新编排，衔接回高清站姿。

文件采用 H.264 编码，1076 × 1462 像素，24 帧/秒，共 98 帧。AAC 音轨截取自用户提供的第一段声音素材 3.16 至 6.86 秒。笑声经过音量和时长调整，约在动作开始后 0.35 秒响起，收笑时淡出。播放、重播和停止都由同一视频元素控制。网页只在点击后加载视频，播完恢复眨眼。

试听、自由对话和口语练习使用 `cet-nailong` 音色。原录音只有笑声，对话使用合成语音，参考笑声调整音高和共鸣，不在对话中插入笑声。参数见 [partner_voice.py](../backend/partner_voice.py)。

## 高清图生成提示词

```text
High resolution restoration of the attached low-resolution 3D animation still for an avatar implementation. Use the uploaded image as the exact pixel composition guide, with very high input fidelity. Upscale and deblur the given frame. Render as a crisp high-resolution studio 3D frame with 4K quality, finely antialiased, high definition, clear contours and smooth continuous soft shading on matte surface, no compression artifacts, no grain. Preserve the actual original, slightly awkward character with its distinctive proportions. Identical head, pose, camera angle, scale relative to the frame, character silhouette, facial expression, finger positions, feet, contact shadow and plain clean pure WHITE #ffffff seamless background. Vertical 368:500 (close to 3:4) aspect ratio. The tiny top of the head is at 5% of the image height and feet end at 95%. Keep all the feet and fingers visible, no cropping. Do not reposition limbs or change facial features. It looks LEFT and slightly toward camera, as in the input. Near eye is a small protruding circular muted olive-green eye with black pupil slightly toward viewer-right, very small natural catchlight, located x43.8% y10.4%. The far eye is a narrow sliver on the very left edge of the head. The mouth is the exact very short, straight, thin, horizontal dark line from the input, no smile. No nose or nostrils. Rounded, continuous head, body and soft pot belly. Keep the butter yellow gold skin, very subtle warm cream patch on the upper belly, short soft arms with dark brown fingertips resting precisely on its belly, and short tapered legs with dark brown flat soft three-toed feet. Preserve smooth toy-like animated 3D feature film lighting, no added details. Do not cute-ify, stylize or reinterpret it. No enlarged eyes, no grin, no extra eyebrows, ears, spikes, hair, clothing, accessories, text, symbols, or watermark. Aim for a faithful high resolution restoration of THIS particular single frame, visibly sharp in eyes, fine mouth line, fingers, toes and outer contours.
```
