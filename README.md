# nano-banana-pro

`nano-banana-pro` 是一个 Codex skill，用于调用 Gemini 图片模型进行文生图和图生图，适合做海报、PPT 插图、信息图和图片编辑任务。

当前版本的默认使用策略：

- 优先使用 `gemini-3.1-flash-image-preview-free`
- 不默认使用 `gemini-3-pro-image-preview`
- 支持 AiHubMix / AimixHub 原生 Gemini 网关
- 保留中文重信息图一次性生成规则
- 保留最小结构化日志，方便排查“扣费但未落盘”等问题

## 目录结构

```text
.
├── SKILL.md
├── _meta.json
└── scripts/
    └── generate_image.py
```

## 依赖

- Python 3.10+
- `uv`

脚本通过 `uv run` 自动解析内联依赖，无需手动安装额外包。

## 安装

如果你想把它安装成 Codex skill，推荐直接克隆到本地 skill 目录：

```bash
git clone https://github.com/chuanheyuanyuan/nano-banana-pro-skill.git ~/.codex/skills/nano-banana-pro
```

如果目录已经存在：

```bash
cd ~/.codex/skills/nano-banana-pro
git pull
```

## 环境变量

### AiHubMix / AimixHub

```bash
export AIHUBMIX_API_KEY="your-aihubmix-key"
export AIHUBMIX_BASE_URL="https://aihubmix.com/gemini"
export AIHUBMIX_IMAGE_MODEL="gemini-3.1-flash-image-preview-free"
```

也支持别名：

```bash
export AIMIXHUB_API_KEY="your-aihubmix-key"
export AIMIXHUB_BASE_URL="https://aihubmix.com/gemini"
export AIMIXHUB_IMAGE_MODEL="gemini-3.1-flash-image-preview-free"
```

### 官方 Gemini

```bash
export GEMINI_API_KEY="your-gemini-key"
```

## 使用示例

### 文生图

```bash
uv run ~/.codex/skills/nano-banana-pro/scripts/generate_image.py \
  --prompt "modern business infographic, clean green layout" \
  --filename "2026-03-24-demo.png" \
  --model "gemini-3.1-flash-image-preview-free" \
  --resolution 4K \
  --provider aihubmix
```

### 图生图

```bash
uv run ~/.codex/skills/nano-banana-pro/scripts/generate_image.py \
  --prompt "保持结构不变，升级成更高级的科技商务风信息图" \
  --filename "2026-03-24-edit.png" \
  --input-image "input.png" \
  --model "gemini-3.1-flash-image-preview-free" \
  --resolution 4K \
  --provider aihubmix
```

## 日志

脚本会写入最小结构化日志，默认路径：

```text
~/.codex/skills/nano-banana-pro/logs/generate-image.jsonl
```

用于排查这些问题：

- 请求是否真正发出
- 实际用了哪个模型
- 是否成功落盘
- 失败时抛了什么错误

## 说明

- 这个仓库是 skill 分发版，核心用法以 `SKILL.md` 为准。
- `generate_image.py` 当前是接近原版的薄封装实现，只保留了 `as_image()` 保存兼容修复和最小日志。
