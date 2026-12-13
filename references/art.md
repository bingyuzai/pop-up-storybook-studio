# 素材生产

先做动作分解表。每行记下镜头、角色意图、视线与朝向、预计像高、手从哪里伸到哪里、遮挡前后顺序、需要的静帧和文件名。按实际成片尺寸检查，不用生成风格大图代替分层素材。

## 可复用提示词

- 角色设定。单个原创 [角色] 全身，严格 [朝向]，头身比 [比例]，固定 [耳形、帽子、领巾、衣服、鞋]，奶油色切边，压纹棉纸，左上暖光。帽顶与脚完整，真实透明，无地面、投影、文字或旁人。将通过的设定图作为所有动作图的参考。
- 独立动作。参考图一为身份基准。保持轮廓比例和衣着，表演 [预备、动作或反应中的一个]。视线落在 [目标]，两手 [各自位置]，身体重心 [支撑脚]。会交接的道具留空。表情变化优先用前一帧作编辑参考，锁定躯干和手的位置。
- 奔跑。参考角色全身，生成规则 4×2 透明动作表，阅读顺序为落地、承重、蹬地、腾空和另一侧循环。每格留透明边距、同一尺度、完整身体、无编号。只将同一连续动作放在一张表里。先循环预览，再重生重复姿势或受损肢体。
- 页面。正上方俯视 [材质与颜色]，横向 2∶1 铺满不透明矩形，路径沿 [坐标]，留出 [接触区]。无主角、动物、可动道具、直立景物、地平线、书框与文字。只描述地貌，避免模型把主角画进地面。实际生成后按成图重新描路。
- 景片。单个能整体移动的 [景物]，按 [正面、侧面、朝向] 生成，真实透明，统一纸纹和光向，完整边缘，底部接地点明确，去掉外投影。前景边草、远山、树干、树冠需要独立运动时分开生成。要进入房屋就分别备门外、门框和室内景片。严格侧面朝右的车要看见车轮，车头在右。
- 交互。桌面近景拆成身体、手持勺的姿态、盆后沿、面团、盆前沿与桌面遮片。桌面落在画面下方，腿藏在后面。先检查勺尖能进入盆，再让面团越过盆沿。树后藏物先被树干全挡住，露头后换表情。独立道具与手持姿势避免重复绘制同一件物品。

运行 `python scripts/extract_sprite_sheet.py sheet.png --columns 4 --rows 2 --output-dir run --gif run.gif`。脚本取主要连通区域，可能丢失分离的纸屑或道具。GIF 只检查节奏。保存原表和逐帧 PNG。渲染器按 alpha 可见区域裁边并用预乘色构建纹理。按基准高度标注每格可见高度比例与腾空高度，不要把伸腿、蹲伏各帧强拉到同高。逐格检查头身、脚底、服饰、是否真的交替迈步。需要精确落脚时还应逐帧调整水平支点。检查白边、棋盘格和半透明光晕。

## 示例资产清单

assets/art 共 24 张 WebP。角色、景物保留 alpha。基准、旧动作与景片从本系列已有插画复用，以下四张新增图由内置 imagegen 生成，原 PNG 在制作工程保留。

| 文件名省略扩展名 | 用途 |
| --- | --- |
| meadow、river_right | 两个不透明跨页 |
| hills、cloud_puff、cherry、tree、willow、bakery | 远景与地标 |
| rocks、bush、flower_border | 前中景遮挡 |
| run_01 至 run_08、hero_reach、laugh | 兔子跑步、伸手、沾粉笑 |
| dough、kiss、boat_eye | 面团表情与叶船 |

## 本次使用的四条完整提示词

### meadow  不透明

An elegant whimsical storybook watercolor PAPER GROUND TEXTURE asset, WIDE RECTANGLE aspect 2:1, orthographic straight down overhead plan view, a full bleed flat illustrated meadow with a broad pale apricot golden sandy path ACROSS the middle from the left edge to the right edge in a very shallow horizontal undulating sine wave, a single GENTLY meandering path left to right, never vertical: enters left edge at 55% of height, at quarter width passes 62%, at half width passes 48%, at three quarters width 55%, exits right edge at 50%. Keep path unobstructed. Sage green, warm spring yellow and muted green meadow with hand-cut paper grass, a scattering of tiny little white and yellow daisy heads, scattered blush petals, tiny clover leaves, sparse and delicate watercolor gouache and softly textured paper fibers. Keep middle quiet, rich details around the edges. No text, no characters, buildings, trees, sky, perspective, book or frame, no path forks, no shadows.

### willow  透明

A single majestic old willow tree cutout for a handcrafted illustrated paper pop up book for children, full tree, gracefully curving trunk growing upward on the right and leaning left over an unseen stream, thick brown sculpted textured wood, long sweeping hanging trails of delicate sage green and jade green leaves cut from layers of watercolor paper with golden sunlit edges. Soft paper grain, delicate shadows within the object. Simple collectible miniature silhouette like an exquisite die cut. A few blades of grass and smooth round river rocks at base only. Warm afternoon light from upper left. Front elevation. Entire independent tree in frame with padding. Transparent background. No platform, horizon, water, text, label, book, other objects, animals or scenery, no cast shadow.

### laugh  透明，参考 hero_reach

An exact adjacent animation cel of this original full body paper rabbit with a simple expression change. Preserve exact same stance, silhouette, proportions, scale and orientation as reference, both arms and paws outstretched toward the right at chest height, same chef hat, red kerchief, same olive apron and soft textured paper. The rabbit now squeezes both eyes CLOSED like happy crescent smiles, joyful laugh, a little dusting of white flour across its brown nose and rosy cheek from a playful puff. Keep hat and complete feet in frame. Nothing in hands. Single clean cutout on fully transparent background. No shadows, no objects, no background patterns, no text.

### kiss  透明，参考 dough

Exact next animation cel of the same original off-white squishy raw flour dough from this image. MATCH OUTLINE SHAPE, SCALE, cream paper die cut border and texture. Change just the face: has turned to face screen LEFT toward a friend, with adorable eyes squeezed shut and little round pursed O mouth on the LEFT side, pink blushing cheeks as it blows a playful kiss to the LEFT. Keep flour dusting on top. One single dough, completely cut out real alpha, no halo, no glow, no shadows, no ground, no powder outside, no text.
