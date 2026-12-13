# 立体绘本动画工作室

**Pop-up Storybook Studio** 是一套可安装的 Codex 技能，也能作为独立 Python 工程使用。把透明剪纸插画、印刷地面与动作时间线放在一本宽幅立体书中，用透视相机拍出短片。

![两个面团 · 两页追逐短片](assets/preview.webp)

*《两个面团》全段低帧率静音预览。小兔赶到船头，刚接住面团就被吹了一鼻子面粉。*

## 复现 13 秒样片

克隆到名为 `pop-up-storybook-studio` 的文件夹。作为技能使用时把该文件夹放在 Codex 的 skills 目录里，入口为 [SKILL.md](SKILL.md)。在仓库根目录、Python 3.10+ 环境中执行以下命令。需要可用的 OpenGL 3.3 上下文和中文字体。

```sh
python -m pip install -r requirements.txt
python scripts/check.py --sheet check.jpg
python scripts/score.py mix.wav
python scripts/render.py assets/story.json --width 1920 --fps 30 --ss 2 --audio mix.wav --out story.mp4
```

低成本试镜可改用 `--width 960 --ss 1`。无需字幕可加 `--no-captions`。含 24 张素材、音效与配乐生成脚本。无需图像生成密钥即可复现本片。生成新故事插画需要另用图像工具。

## 创作入口

- [镜头与素材生产](references/art.md) 说明怎样拆分景物、生成一致角色，附本次新增插画的提示词。
- [可编辑时间线](assets/story.json) 控制两页的走位、机位、姿态与事件。
- [渲染说明与最小场景](references/stage.md) 解释 UV 路径、步距、局部挂点、双面翻页和旧版迁移。
- [实测问题与验收](references/review.md) 记录每段发生过的错误及修正。

这是 [原始技能](https://github.com/bingyuzai/pop-up-storybook-animation) 的独立升级版。书页使用曲面网格，纸景为带背衬的薄片，光影由深度图与着色器生成。角色采用逐帧换图。纸张运动为参数化动画，未做纸材碰撞仿真。

另有 [树后跳出测试](assets/tree.json)。运行 `python scripts/render.py assets/tree.json --width 960 --fps 24 --out tree.mp4` 可复现三秒静音镜头。
