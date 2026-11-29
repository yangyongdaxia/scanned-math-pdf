# scanned-math-pdf

把**扫描版、公式密集的技术论文**转成带 LaTeX 公式、插图和参考文献的 Markdown 笔记。
特别针对中文流体力学论文（Navier–Stokes、SNS、边界层、张量/曲线坐标、传热传质）做了约定，
但流程同样适用于物理、力学、应用数学等扫描件。

这是一个 **Agent Skill**，可用于：

- Claude Code
- Codex
- WorkBuddy / CodeBuddy
- 其他读取 `SKILL.md` + `scripts/` 的 Agent 环境

## 它解决什么

普通 OCR 只能得到一团丢失公式的文字。这个 skill 把完整流程固化下来：

1. 渲染 PDF 页面，并评估文字层质量
2. 用视觉模型逐页转写，保留标题、摘要、公式、脚注、参考文献
3. 清理页眉/页脚、模型自造说明、跨页断句
4. 从原页面裁切插图，放到正文首次引用处
5. 用 KaTeX 校验每个公式
6. 按 Markmira 编辑栏宽检测长公式裁切并自动/手动折行
7. 写入 Markmira / Obsidian 笔记并验证渲染

## 目录

```text
SKILL.md                         Agent 工作流与质量门禁
scripts/render_pdf.py            渲染页面、检查文字层、裁图
scripts/transcribe_pages.py      视觉模型逐页转写（Kimi / Qwen3-VL）
scripts/assemble_md.py           清理、拼接、插图、frontmatter
scripts/validate_katex.mjs       KaTeX 语法校验
scripts/measure_overflow.mjs     按目标栏宽检测公式溢出
scripts/run_pipeline.ps1         一条命令跑完整管线
scripts/setup.ps1                安装 Node 依赖并检查环境
references/                      流体力学约定、故障排查、示例 spec
```

## 安装

以 Codex 为例：

```powershell
git clone https://github.com/yangyongdaxia/scanned-math-pdf.git "$env:USERPROFILE\.codex\skills\scanned-math-pdf"
cd "$env:USERPROFILE\.codex\skills\scanned-math-pdf"
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

Claude Code：

```powershell
git clone https://github.com/yangyongdaxia/scanned-math-pdf.git "$env:USERPROFILE\.claude\skills\scanned-math-pdf"
```

WorkBuddy / CodeBuddy：

```powershell
git clone https://github.com/yangyongdaxia/scanned-math-pdf.git "$env:USERPROFILE\.workbuddy\skills\scanned-math-pdf"
```

`setup.ps1` 会安装 KaTeX、markdown-it、Playwright 相关 npm 包，并检查 PyMuPDF、requests、Pillow
与 Edge/Chrome 路径。

## 依赖

- Python 3.10+
  - `pymupdf`
  - `requests`
  - `Pillow`
- Node.js 20+
- 视觉 API（二选一）
  - `KIMI_API_KEY`（Moonshot，默认 `kimi-k3`）
  - `SILICONFLOW_API_KEY`（Qwen3-VL）
- 可选：Markmira Bridge 的 `mira` CLI

## 快速开始

```powershell
python scripts\render_pdf.py "D:\path\paper.pdf" ".\work\pages" --dpi 220
$env:KIMI_API_KEY = "..."
python scripts\transcribe_pages.py ".\work\pages" --max-tokens 32768
```

写好 `work/spec.json` 后：

```powershell
python scripts\assemble_md.py ".\work\pages" ".\work\spec.json" ".\work\note.md"
node scripts\validate_katex.mjs ".\work\note.md"
node scripts\measure_overflow.mjs ".\work\note.md" --widths 600,560
```

或者：

```powershell
powershell scripts\run_pipeline.ps1 -Pdf "D:\path\paper.pdf" -OutDir ".\work" -Spec ".\work\spec.json" -Pages 1-10
```

## 调用方式

- Claude Code：`/scanned-math-pdf`
- Codex：`$scanned-math-pdf`
- WorkBuddy：技能列表中选择“扫描公式论文转 Markdown”，或直接描述任务

## 质量门禁

- KaTeX 语法错误必须为 0
- 目标栏宽（通常 560–600px）下公式溢出必须为 0
- 公式编号连续；重复编号必须核对原图
- 图必须裁自原页面，不能用模型编造的“示意图说明”替代
- 交付说明中注明 `∇`/`D` 等规范化处理与不确定字符

## 隐私

逐页转写会把页面图片发送到所配置的视觉 API。处理未公开论文、合同或内部资料前，请先确认数据合规性。

## 已验证案例

本仓库的流程来自一篇 10 页中文扫描论文的实际转换：

- 53 个独立公式 + 87 个行内公式
- KaTeX：0 错误
- 560px 栏宽：0 公式溢出
- 图 1–3 从原 PDF 裁切并在 Markmira 中正常显示

## License

暂未添加开源许可证。若需要公开分发或商用，请先补充合适的 `LICENSE`。
