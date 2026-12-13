# 运行与时间线

需要 Python 3.10+、能创建 OpenGL 3.3 独立上下文的驱动、Pillow 的 WebP 支持和带 H.264/AAC 的 FFmpeg。推荐在虚拟环境运行。此版在 Windows、Python 3.14、RTX 3060 实测。Linux 无显示器时可尝试设置环境变量 BOOK_GL=egl，需另备相应驱动。未在 macOS 或 Linux 验证。

从技能根目录运行以下命令。

```sh
python -m pip install -r requirements.txt
python scripts/check.py --sheet sheet.jpg
python scripts/render.py assets/story.json --width 960 --frames 1.2,3,5.82,6,6.18,9.55,9.75,9.85,11.1 --out shots
python scripts/score.py mix.wav
python scripts/render.py assets/story.json --audio mix.wav --fps 30 --width 1920 --ss 2 --out story.mp4
```

脚本按 16∶9 输出，宽度是 32 的倍数。默认 1920、24 fps、单倍采样。双倍采样先在宽高各两倍的帧缓冲绘制，再用 Lanczos 缩回，增加显存和时间。无音频参数时静音。有音频时短则补静音，长则截断。score.py 仅为 13 秒示例编曲。字幕可用 --no-captions 禁用，缺少中文字形时设顶层 font 为相对于清单的字体路径。不得随意分发系统字体。

## 创建自己的工程

复制 assets/story.json 与 assets/art 至新目录，图名相对于清单旁的 art 文件夹。所有时间单位为秒。全片使用同一条透视相机轨迹。以下是只需一张地面和一棵树的独立最小配置。

```json
{
  "turn": 1,
  "camera": [[0,1,8,14,0,1,0,34,0],[3,0,3,9,0,1.4,0,28,0.01]],
  "scenes": [{"end":3,"floor":"meadow.webp","objects":[
    {"id":"oak","art":"tree.webp","x":0,"z":-1,"h":3.1,"sway":1}
  ]}]
}
```

- camera 每项依次是全片时间、机位 XYZ、注视点 XYZ、垂直视场角度、景深强度。相机沿三次 Hermite 曲线行进，可能越过关键值，预览中间帧。焦距平面经过注视点。先调机位以得到真实视差，再调视场角。横移按演员行进方向略留前量，避免跟随脚步上下震动。
- X 向右，Y 向上，Z 朝观众。展开页宽 12、深 6，中心书脊 X=0。地面 UV 从左上到右下，X=12(u−0.5)，Z=6(v−0.5)。end 是该跨页结束的全片时间。turn 围绕分界点对半分配，计入时长。首尾留足收拢和弹起时间。water 可选，按蓝色区域模拟波光。
- objects 中 id 唯一。art 是独立透明图。x、z 是底部支点，h 是可见高度，y 是离地高度。width 缺省按可见宽高比。pin 是水平支点比例。yaw 绕竖轴旋转，tilt 是画面内倾角，sway 是微摆角度，bow 控制纸片弧度，thick 是背衬偏移。cast 控制投影。delay 和 rise 控制立起延迟和时长。
- 对象动作使用页内时间。keys 为属性到 [[时间,数值],…] 的映射。poses 为 [[时间,图名],…]，持续到下一次切换。mirrors 为 [[时间,布尔值],…]。切换到固定姿态会退出步态的高度偏移。遮挡靠深度缓冲，避免同深度重叠。
- paths 以名字对应若干 UV 点。route 引用路径，walk 为 [开始,结束,起点比例,终点比例]，按近似弧长行进并缓入缓出，覆盖 x、z。cycle 的每帧为 [图名,相对高度,离地高度]，stride 是一整套循环前进的世界距离。转弯朝向要另设 mirrors 或补视角图。bounce 为 [弹跳次数,峰高]，ratio 是未压缩宽高比。
- catch 为 [起跳,接住,接收者ID,[局部横向,竖向,深度],抛物线额外峰高]。接收者写在道具之前。偏移从其底部支点量到道具底部，跟随平移和 tilt，未解算 yaw、手形变化和连锁抓取。接收前固定发射点，预测接触时的手位。接收后跟随手位。不要让翻页与抓取重叠。
- captions 是 [[全片开始,全片结束,单行文字],…]。puffs 是 [[全片开始,持续时间,画面横坐标比例,画面纵坐标比例],…]，为屏幕空间粒子，改镜头后重定位。

## 旧工程迁移

旧清单不能直接代入。将 duration 累加为 end，早期 2.5D 脚本中用作前后距离的 y 改成 z，再按新书页实测。jump 对应新 y，height 对应 h。把旧屏幕裁切机位重新设计为透视相机，并重新标注素材锚点。按顺序核对全景、移动、接触和翻页。
