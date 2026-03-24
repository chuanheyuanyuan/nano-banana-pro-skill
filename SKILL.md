---
name: nano-banana-pro
description: Generate/edit images with Nano Banana Pro. Preferred model order is gemini-3.1-flash-image-preview-free, then gemini-3.1-flash-image-preview. Do not default to gemini-3-pro-image-preview. Use for image create/modify requests incl. edits. Supports text-to-image + image-to-image; 1K/2K/4K; use --input-image.
---

# Nano Banana Pro Image Generation & Editing

Generate new images or edit existing ones using Google's Nano Banana Pro API. Preferred model order: `gemini-3.1-flash-image-preview-free` first, then `gemini-3.1-flash-image-preview`. Do not default to `gemini-3-pro-image-preview`.

AiHubMix adaptation follows the official docs:
- Gemini native endpoint uses `https://aihubmix.com/gemini`
- Image generation uses non-streaming requests
- The script keeps a thin wrapper style and preserves the user's prompt as much as possible
- The script keeps lightweight structured logs at `~/.codex/skills/nano-banana-pro/logs/generate-image.jsonl`

## Hard Rule: Chinese PPT Infographics Must Be One-Shot

For Chinese text-heavy PPT infographics, architecture diagrams, strategy maps, posters, covers, and other designed visuals with embedded labels:

- Default to **one-shot generation**: the model must generate the artwork **and** the Chinese text in the same image.
- Do **not** silently switch to “background first, then overlay Chinese text later”.
- Do **not** propose manual text compositing, post-layout, or image+typesetting fallback unless the **user explicitly asks** for that workflow.
- Prompt refinement and full-image re-generation are allowed; post-processing text onto a generated background is not.
- When there is a tradeoff, optimize for: **correct structure > Chinese text accuracy > readability > decorative complexity**.

This rule exists because some users explicitly want native, all-in-one model output even when Chinese text rendering is imperfect.

## Hard Rule: Model Selection Order

For all normal Nano Banana image generation and editing tasks:

- Never default to `gemini-3-pro-image-preview`.
- First try `gemini-3.1-flash-image-preview-free`.
- If `gemini-3.1-flash-image-preview-free` fails because of quota exhaustion, 429, provider unavailability, timeout, repeated server disconnects, model-not-found, or gateway incompatibility, retry with `gemini-3.1-flash-image-preview`.
- Only use other models when the user explicitly requests a different model.
- When writing commands, prompts, examples, or workflow guidance, treat this fallback order as mandatory rather than optional.

## Usage

Run the script using absolute path (do NOT cd to skill directory first):

**Generate new image:**
```bash
uv run ~/.codex/skills/nano-banana-pro/scripts/generate_image.py --prompt "your image description" --filename "output-name.png" --model "gemini-3.1-flash-image-preview-free" [--resolution 1K|2K|4K] [--api-key KEY]
```

**Edit existing image:**
```bash
uv run ~/.codex/skills/nano-banana-pro/scripts/generate_image.py --prompt "editing instructions" --filename "output-name.png" --input-image "path/to/input.png" --model "gemini-3.1-flash-image-preview-free" [--resolution 1K|2K|4K] [--api-key KEY]
```

**Use a third-party Gemini-compatible gateway:**
```bash
uv run ~/.codex/skills/nano-banana-pro/scripts/generate_image.py \
  --prompt "your image description" \
  --filename "output-name.png" \
  --model "gemini-3.1-flash-image-preview-free" \
  --base-url "https://your-gateway.example.com/" \
  --auth-mode bearer \
  --api-key YOUR_THIRD_PARTY_KEY
```

**Use AiHubMix / AimixHub directly:**
```bash
export AIHUBMIX_API_KEY="your-aihubmix-key"
uv run ~/.codex/skills/nano-banana-pro/scripts/generate_image.py \
  --prompt "modern architecture concept render" \
  --filename "output-name.png" \
  --model "gemini-3.1-flash-image-preview-free" \
  --provider aihubmix
```

**Important:** Always run from the user's current working directory so images are saved where the user is working, not in the skill directory.

## AiHubMix Native Gemini Notes

For AiHubMix image generation, prefer the official Gemini native route:

- Base URL: `https://aihubmix.com/gemini`
- Authentication: pass the AiHubMix key as the Gemini `api_key`
- Image requests must be non-streaming if you want actual image bytes back
- Use `image_size` for `1K` / `2K` / `4K`

## Default Workflow (draft → iterate → final)

Goal: fast iteration without burning time on 4K until the prompt is correct.

- Draft (1K): quick feedback loop
  - `uv run ~/.codex/skills/nano-banana-pro/scripts/generate_image.py --prompt "<draft prompt>" --filename "yyyy-mm-dd-hh-mm-ss-draft.png" --resolution 1K`
- Iterate: adjust prompt in small diffs; keep filename new per run
  - If editing: keep the same `--input-image` for every iteration until you’re happy.
- Final (4K): only when prompt is locked
  - `uv run ~/.codex/skills/nano-banana-pro/scripts/generate_image.py --prompt "<final prompt>" --filename "yyyy-mm-dd-hh-mm-ss-final.png" --resolution 4K`

### Chinese Text-Heavy One-Shot Workflow

For Chinese PPT infographics and other visuals that must contain readable embedded Chinese:

- Draft in `1K` or `2K`, but still generate the **entire final composition in one shot**.
- Iterate by refining the prompt and re-generating the whole image.
- Final in `4K` only after the prompt is stable.
- Never split the job into “generate visual background” and “add Chinese text later” unless the user explicitly requests that fallback.

## Resolution Options

The image generation API supports three resolutions (uppercase K required):

- **1K** (default) - ~1024px resolution
- **2K** - ~2048px resolution
- **4K** - ~4096px resolution

Map user requests to API parameters:
- No mention of resolution → `1K`
- "low resolution", "1080", "1080p", "1K" → `1K`
- "2K", "2048", "normal", "medium resolution" → `2K`
- "high resolution", "high-res", "hi-res", "4K", "ultra" → `4K`

## API + Gateway Config

The script checks for API key in this order:
1. `--api-key` argument
2. `AIHUBMIX_API_KEY` / `AIMIXHUB_API_KEY`
3. `GEMINI_API_KEY`
4. `GOOGLE_API_KEY`
5. `GOOGLE_GENERATIVE_AI_API_KEY`

### Official Gemini

If you are using the official Google Gemini endpoint, no extra configuration is needed beyond the API key.

### Third-Party Gemini-Compatible Gateway

If your provider exposes a Gemini-compatible API via its own gateway, configure these:

- `GEMINI_BASE_URL` or `GEMINI_API_BASE`
- `GEMINI_AUTH_MODE=bearer`
- `GEMINI_API_KEY`

Optional overrides:

- `GEMINI_API_VERSION`
- `GEMINI_AUTH_HEADER`
- `GEMINI_AUTH_PREFIX`
- `GEMINI_IMAGE_MODEL`
- `GEMINI_EXTRA_HEADERS_JSON`

Example:

```bash
export GEMINI_API_KEY="your-third-party-key"
export GEMINI_BASE_URL="https://your-gateway.example.com/"
export GEMINI_AUTH_MODE="bearer"
export GEMINI_IMAGE_MODEL="gemini-3.1-flash-image-preview-free"
```

If your gateway expects a raw token instead of `Bearer <token>`:

```bash
export GEMINI_AUTH_PREFIX=""
```

If it needs extra headers:

```bash
export GEMINI_EXTRA_HEADERS_JSON='{"HTTP-Referer":"https://example.com","X-Title":"Codex"}'
```

### AiHubMix / AimixHub

This skill now supports AiHubMix natively. If it detects `AIHUBMIX_*` or `AIMIXHUB_*` environment variables, it will automatically target the AiHubMix Gemini gateway while keeping Gemini's native API-key authentication flow.

Recommended config:

```bash
export AIHUBMIX_API_KEY="your-aihubmix-key"
export AIHUBMIX_BASE_URL="https://aihubmix.com/gemini"
export AIHUBMIX_IMAGE_MODEL="gemini-3.1-flash-image-preview-free"
```

You can also use the alias variable names:

```bash
export AIMIXHUB_API_KEY="your-aihubmix-key"
export AIMIXHUB_BASE_URL="https://aihubmix.com/gemini"
export AIMIXHUB_IMAGE_MODEL="gemini-3.1-flash-image-preview-free"
```

If you use AiHubMix `APP-Code`, this script also supports it:

```bash
export AIHUBMIX_APP_CODE="your-app-code"
```

When `AIHUBMIX_APP_CODE` is set and no base URL is provided, the script will default to:

```bash
https://api.aihubmix.com/gemini
```

## Preflight + Common Failures (fast fixes)

- Preflight:
  - `command -v uv` (must exist)
  - `test -n \"$AIHUBMIX_API_KEY\"` or `test -n \"$GEMINI_API_KEY\"` (or pass `--api-key`)
  - If editing: `test -f \"path/to/input.png\"`
  - If using third-party gateway: `test -n \"$GEMINI_BASE_URL\"` or `test -n \"$AIHUBMIX_BASE_URL\"`

- Common failures:
  - `Error: No API key provided.` → set `AIHUBMIX_API_KEY` / `AIMIXHUB_API_KEY` / `GEMINI_API_KEY` or pass `--api-key`
  - `Error loading input image:` → wrong path / unreadable file; verify `--input-image` points to a real image
  - “quota/permission/403” style API errors → wrong key, no access, or quota exceeded; try a different key/account
  - Third-party 401/403 → usually wrong `GEMINI_AUTH_MODE`, wrong `GEMINI_BASE_URL` / `AIHUBMIX_BASE_URL`, or gateway requires extra headers
  - Third-party 404/model-not-found → set `--model` or `GEMINI_IMAGE_MODEL` to the provider's model name
  - “token used but no file saved” → in the thin-wrapper version this usually means the provider returned text but not usable image bytes, or the request hung before the response finished

## Logging

The current script preserves a minimal log trail without changing generation behavior:

- Log file: `~/.codex/skills/nano-banana-pro/logs/generate-image.jsonl`
- Events: `request_started`, `request_succeeded`, `request_failed`
- Typical fields: `run_id`, `provider`, `model`, `resolution`, `filename`, `input_image`, `prompt_hash`, `prompt_preview`, `error`

This keeps postmortem visibility when something goes wrong, while preserving the near-original thin-wrapper execution path.

## Filename Generation

Generate filenames with the pattern: `yyyy-mm-dd-hh-mm-ss-name.png`

**Format:** `{timestamp}-{descriptive-name}.png`
- Timestamp: Current date/time in format `yyyy-mm-dd-hh-mm-ss` (24-hour format)
- Name: Descriptive lowercase text with hyphens
- Keep the descriptive part concise (1-5 words typically)
- Use context from user's prompt or conversation
- If unclear, use random identifier (e.g., `x9k2`, `a7b3`)

Examples:
- Prompt "A serene Japanese garden" → `2025-11-23-14-23-05-japanese-garden.png`
- Prompt "sunset over mountains" → `2025-11-23-15-30-12-sunset-mountains.png`
- Prompt "create an image of a robot" → `2025-11-23-16-45-33-robot.png`
- Unclear context → `2025-11-23-17-12-48-x9k2.png`

## Image Editing

When the user wants to modify an existing image:
1. Check if they provide an image path or reference an image in the current directory
2. Use `--input-image` parameter with the path to the image
3. The prompt should contain editing instructions (e.g., "make the sky more dramatic", "remove the person", "change to cartoon style")
4. Common editing tasks: add/remove elements, change style, adjust colors, blur background, etc.

## Prompt Handling

**For generation:** Pass user's image description as-is to `--prompt`. Only rework if clearly insufficient.

**For editing:** Pass editing instructions in `--prompt` (e.g., "add a rainbow in the sky", "make it look like a watercolor painting")

Preserve user's creative intent in both cases.

### Special Rule for Chinese Text-Heavy Visuals

For Chinese PPT infographics, diagrams, posters, strategy maps, or any image where the user wants Chinese text rendered directly by the model:

- Do **not** pass the raw request through unchanged.
- Rewrite the prompt into a structured, model-friendly instruction set optimized for Chinese text accuracy and layout stability.
- Keep the user's exact Chinese wording for titles and body text unless the user asks for copywriting changes.
- Put exact Chinese strings inside quotes.
- Explicitly require:
  - Simplified Chinese
  - correct wording
  - no typos
  - no repeated text
  - no extra placeholder text
  - large readable text
  - unified layout
  - reduced decorative complexity if needed to preserve readability

For this category, prompt optimization is not optional; it is the default behavior.

## Chinese One-Shot Prompt Optimization

Use these rules when generating Chinese text-heavy visuals in a single pass:

1. Start with the artifact type and canvas:
   - example: “一次性生成一张适合PPT的4K高级信息图，9:16竖版”
2. State the visual style before the content:
   - example: “现代科技商务风，绿色主色，简洁高级背景，轻微扁平插画质感”
3. State the composition logic clearly:
   - example: “用一条发光战略路径从上到下串联5个模块，错落排布，层次清晰”
4. Enumerate every module in order using exact Chinese copy.
5. Put every title and description in quotes so the model treats them as fixed strings.
6. Tell the model to preserve the exact wording and sequence.
7. Tell the model to simplify icons/background before changing text.
8. Tell the model to avoid English, gibberish, duplicate lines, placeholder glyphs, and decorative micro-text.
9. Ask for large, high-contrast, presentation-readable Simplified Chinese.
10. If the first result is close but wrong, regenerate the **entire image** with a correction prompt instead of planning manual overlay.

### Recommended Wording for Text Fidelity

Include wording like this in Chinese prompt rewrites when applicable:

- “中文必须使用简体中文”
- “标题与说明文字必须清晰可读”
- “严格保留下列原文，不要改写，不要遗漏，不要重复”
- “如果画面空间不足，优先简化装饰元素，不要改动文字”
- “不要出现英文、乱码、拼写错误、重复文案、占位符文字”
- “适合直接放入商务汇报PPT”

## Prompt Templates (high hit-rate)

Use templates when the user is vague or when edits must be precise.

- Generation template:
  - “Create an image of: <subject>. Style: <style>. Composition: <camera/shot>. Lighting: <lighting>. Background: <background>. Color palette: <palette>. Avoid: <list>.”

- Editing template (preserve everything else):
  - “Change ONLY: <single change>. Keep identical: subject, composition/crop, pose, lighting, color palette, background, text, and overall style. Do not add new objects. If text exists, keep it unchanged.”

### Chinese One-Shot Infographic Template

Use this template for Chinese PPT information graphics that must be generated in one pass:

- “一次性生成一张适合PPT的<resolution>高级信息图，<aspect-ratio>。整体风格：<style>。背景：<background>。构图：<composition>。请严格保留以下中文原文与顺序，不要改写，不要遗漏，不要重复。模块1：标题“<title1>”，说明“<body1>”，视觉隐喻“<metaphor1>”。模块2：标题“<title2>”，说明“<body2>”，视觉隐喻“<metaphor2>”。<...> 中文必须清晰可读，使用简体中文，大字排版，高对比度，适合直接放入商务汇报PPT。不要出现英文、乱码、错字、重复文案、占位符文字。若空间不足，优先减少装饰复杂度，不要改动文字。” 

### Chinese One-Shot Correction Template

Use this when the model got the layout mostly right but the Chinese text is wrong; still regenerate the full image:

- “重新生成同一张信息图，保持整体风格、配色、构图、模块顺序和视觉隐喻不变，只修正以下中文文字错误：<corrections>。严格保留正确原文，不要新增文字，不要重复，不要改写。仍然一次性输出完整成图，不要拆分为底图和后期排版。” 

## Output

- Saves PNG to current directory (or specified path if filename includes directory)
- Script outputs the full path to the generated image
- **Do not read the image back** - just inform the user of the saved path
- For Chinese text-heavy infographics, do not convert the task into manual typography or layered compositing unless the user explicitly requests that workflow.

## Examples

**Generate new image:**
```bash
uv run ~/.codex/skills/nano-banana-pro/scripts/generate_image.py --prompt "A serene Japanese garden with cherry blossoms" --filename "2025-11-23-14-23-05-japanese-garden.png" --resolution 4K
```

**Chinese one-shot infographic:**
```bash
uv run ~/.codex/skills/nano-banana-pro/scripts/generate_image.py --provider aihubmix --prompt "一次性生成一张适合PPT的4K高级信息图，9:16竖版，绿色科技商务风，简洁高级背景。用一条发光战略路径串联5个模块。严格保留下列中文原文与顺序，不要改写，不要遗漏，不要重复。模块1：标题“1个体系”，说明“支持全面创新的基础保障体系”，视觉隐喻“盾牌基座”。模块2：标题“2大方向”，说明“科技和数字化双导向牵引”，视觉隐喻“芯片箭头”。模块3：标题“4链融合”，说明“创新链、产业链、人才链、资金链深度融合”，视觉隐喻“链条融合”。模块4：标题“3级平台”，说明“国家级、省部级、企业级创新平台协同发力”，视觉隐喻“阶梯平台”。模块5：标题“4大产业”，说明“交通运输、城市建设和商业服务、投资与资产管理、新兴产业”，视觉隐喻“高铁城市产业场景”。中文必须清晰可读，适合直接放入商务汇报PPT。不要出现英文、乱码、错字、重复文案、占位符文字。" --filename "2025-11-23-14-24-20-one-shot-infographic.png" --resolution 4K
```

**Edit existing image:**
```bash
uv run ~/.codex/skills/nano-banana-pro/scripts/generate_image.py --prompt "make the sky more dramatic with storm clouds" --filename "2025-11-23-14-25-30-dramatic-sky.png" --input-image "original-photo.jpg" --resolution 2K
```
