---
name: scanned-math-pdf
description: >-
  把扫描版/图片型技术论文转成带 LaTeX 公式、插图和参考文献的 Markdown 笔记，特别适合中文流体力学论文
  （Navier-Stokes、SNS、边界层、张量/曲线坐标、传热传质）以及公式密集的 PDF。适用于“论文转 Markdown”、
  “PDF 公式识别”、“扫描版 PDF 转笔记”、“流体力学 PDF”、“Markmira/Obsidian 论文笔记”等请求。
  Convert scanned technical PDFs with dense equations into Markdown + LaTeX, with page rendering,
  vision transcription, figure cropping, KaTeX validation, overflow checks, and Markmira delivery.
---

# 扫描版公式论文 → Markdown

## 产出

- 一份 `<论文>.md`：YAML frontmatter、正文、`$...$` / `$$...$$` 公式、图注、参考文献。
- `pages/page-XX.png` 与 `pages/page-XX.md`：逐页渲染与转写中间件。
- `assets/fig*.png`：从原 PDF 裁切的插图。
- 可选：写入 Markmira 工作区并用 `mira open` 打开。

## 何时使用

- PDF 是扫描件，或文字层是旧 OCR，公式大量丢失/乱码。
- 论文含大量数学公式、张量、上下标、希腊字母、积分、分式、矩阵。
- 用户明确要“转成 Markdown / 笔记 / 可编辑公式”，尤其是流体力学、力学、物理、应用数学论文。

不适用或应先走轻量路线：

- 原生数字 PDF 且文字层质量好：先用 `pymupdf`/`pdftotext` 提取，公式能保留就不必逐页视觉转写。
- 只需要摘要/翻译、不需要公式保真：普通文本提取即可。
- 手写稿、低分辨率拍照：仍可尝试，但必须把“可能误读”写进交付说明。

## 前置条件

- Python 3.10+，安装 `pymupdf`（`python -m pip install pymupdf`）。
- Node 20+，用于 KaTeX 语法校验与宽度检测。
- 视觉 API，二选一：
  - `KIMI_API_KEY`（Moonshot，默认 `kimi-k3`，对中文扫描件和公式较稳）
  - `SILICONFLOW_API_KEY`（Qwen3-VL；余额不足时会返回 402）
- 可选：Markmira Bridge 的 `mira` CLI，用于写入/打开笔记。

**隐私**：逐页转写会把页面图片发送到所配置的 API。处理未公开论文、合同或内部资料前，先向用户确认。

## 安装依赖

在本 skill 目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

它会安装 KaTeX / Playwright 相关 npm 包，并检查 PyMuPDF、requests、Pillow 与浏览器路径。

## 客户端调用

- Claude Code：`/scanned-math-pdf`，或直接说“用 scanned-math-pdf 把这篇 PDF 转成 Markdown”。
- Codex：`$scanned-math-pdf`，或直接描述任务。
- WorkBuddy / CodeBuddy：在技能列表中选 “扫描公式论文转 Markdown”，或直接描述任务。

## 工作流

### 1. 体检 PDF

```powershell
python scripts/render_pdf.py "D:\path\paper.pdf" ".\work\pages" --dpi 220
```

也可以一条命令跑完渲染、转写、合并与校验（需要先准备 `spec.json`）：

```powershell
powershell scripts\run_pipeline.ps1 -Pdf "D:\path\paper.pdf" -OutDir ".\work" -Spec ".\work\spec.json" -Pages 1-10
```

查看生成的 `pages.json`：

- `textCharsPerPage` 很高且首尾公式未丢：优先文本路线。
- `textCharsPerPage` 低、`images` 多、公式乱码：走视觉转写。
- 同时渲染第 1 页与一页公式最密的页，确认清晰度。

### 2. 逐页转写

```powershell
$env:KIMI_API_KEY = "..."
python scripts/transcribe_pages.py ".\work\pages" ".\work\pages" --max-tokens 32768
```

要点：

- 公式密集页把 `--max-tokens` 提到 `32768`；推理 token 会吃掉额度，`8192` 常见空输出。
- 某页超时或空输出：加 `--split` 把页面上下切块，或降低 DPI 到 180–200。
- 一次只处理一页，失败重试 2–3 次；不要并发轰炸 API。
- 结果必须保留公式编号；编号重复通常是误读。

### 3. 清理与合并

写一个 `spec.json`（参考 `references/example-spec.json`），描述标题、作者、页序、跨页接续、图、替换和注释，然后：

```powershell
python scripts/assemble_md.py ".\work\pages" ".\work\spec.json" ".\work\note.md"
```

重点处理：

- 页眉、页码、CNKI 页脚、`# 页面转录`、`**转录说明**` 等模型自造内容。
- 跨页断句：如“所以对 NS 方” + “程的简化”应直接拼接。
- 脚注：移到文末“注释”，不要插在跨页句子中间。
- 图：放到正文第一次引用处，而不是机械放在页首。
- 公式编号：保持 1.1、1.2……连续；重复编号要核对。

### 4. 裁图

在 `spec.json` 的 `figures` 中给出页码与 `rect`（PDF pt），或单独用：

```powershell
python scripts/render_pdf.py paper.pdf .\work\pages --figures .\work\figures.json
```

图题按原文；不要用模型编造的“示意图说明”替代原图。

### 5. 质量门禁

```powershell
node scripts/validate_katex.mjs ".\work\note.md"
node scripts/measure_overflow.mjs ".\work\note.md" --widths 600,560,520
```

- **KaTeX errors 必须为 0**。
- 在目标编辑栏宽（Markmira 常见约 560–600px）下，`overflowing` 应为 0。
- 长公式用 `aligned` 拆行；跨行括号用 `\Bigl...\Bigr`，不要用会要求成对的 `\left...\right`。
- 宽公式优先在顶层 `+`、`-`、`=` 处断行；不要切断 `\frac`、上下标或命令名。

### 6. 交付到 Markmira / Obsidian

```powershell
mira write "论文/论文标题.md" --content (Get-Content .\work\note.md -Raw) --no-backup
mira open "论文/论文标题.md"
```

图片放在笔记同级 `assets/` 下，Markdown 用相对路径，例如：

```markdown
![图 1 ...](assets/paper/fig1.png)
```

最后在应用里确认：公式已排版、没有 `$$`/`\frac` 源码、图片可见、长公式不裁切。

## 流体力学专用核对

详细约定见 `references/fluid-mechanics-conventions.md`，至少检查：

- 连续方程：$\partial(\rho u)/\partial x$ 等散度项是否完整。
- 动量方程：压力梯度、粘性扩散、对流项的符号与指标。
- 能量方程：$C_p$、$T$、$P$、$\lambda$、$\mu$ 的位置与量纲。
- 张量：上下标、$\Gamma^i_{jk}$、$g^{ij}$、$g_{ij}$ 是否混用。
- 2D/3D：保留的扩散项是否与坐标轴一致。
- 扫描件常见误读：`D` ↔ `∇`、`ρ` ↔ `p`、`μ` ↔ `u`、`λ` ↔ `α`、`φ` ↔ `ϕ`、`l` ↔ `1`。

## 常见失败模式

| 现象 | 处理 |
| --- | --- |
| 视觉模型返回空内容，completion_tokens 正好等于上限 | 推理吃满额度；提高 `--max-tokens` 或 `--split` |
| API 402 / balance insufficient | 换 `SILICONFLOW_API_KEY` 或充值；脚本会提示 |
| 单页请求超时 | 拆分上下半页，降低 DPI，减少一次输出 |
| 长公式右侧被裁切 | 用 `measure_overflow.mjs` 找具体公式，`aligned` 拆行 |
| 图片不显示 | 用同目录最小测试笔记验证相对路径；确认 `assets/` 在笔记同级 |
| 图 1/2/3 位置错 | 用 PDF 文本块的 y 坐标定位图题，再裁切；不要凭模型描述 |
| 公式编号重复 | 以连续编号和上下文为准；把中间式保留为无编号 |

## 交付说明模板

在笔记末尾写清：

- 原文页数、扫描件/文字层情况。
- 公式总数（display/inline）与 KaTeX 校验结果。
- 哪些符号做了规范化（例如 `D → ∇`）。
- 哪些公式编号或字符不确定，建议对照原 PDF 抽查。
- 图是否裁自原页、是否重绘。
