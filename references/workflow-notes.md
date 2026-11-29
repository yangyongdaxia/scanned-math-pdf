# 实现细节与故障排查

## API 选择

### Moonshot / Kimi

- Endpoint：`https://api.moonshot.cn/v1/chat/completions`
- 模型：`kimi-k3`（默认，中文扫描件稳）、`kimi-k3.1-pro-highspeed`（更快）
- `temperature` 只能为 `1`（部分模型）。
- 这些模型会先产生 reasoning tokens，再输出正文；`max_tokens` 太小会得到空字符串。
- 经验值：普通页 `8192`；公式密集页 `32768`；仍失败则拆页。

### SiliconFlow / Qwen3-VL

- Endpoint：`https://api.siliconflow.cn/v1/chat/completions`
- 模型：`Qwen/Qwen3-VL-32B-Instruct`、`Qwen/Qwen3-VL-8B-Instruct`
- 余额不足返回 HTTP 402 / code 30001；脚本会提示切换 provider。

## 页面拆分

整页超时或输出被截断时：

- 上半页：0–55% 高度
- 下半页：45–100% 高度（保留 10% 重叠）
- 分别转写为 `page-XX-a.md` / `page-XX-b.md`，合并时去掉重复段落。
- 拆分不要切断公式；若切断，保留重叠区并在合并时人工对齐。

## KaTeX 校验

- `validate_katex.mjs` 会分别检查 `$$...$$` 与 `$...$`。
- `\tag{}` 必须在 display mode 中使用。
- KaTeX 不支持的命令会直接报错；不要用 MathJax 专有宏。

## 宽度/裁切检测

- `measure_overflow.mjs` 用 Edge/Chrome + Playwright 渲染，测量每个 `.katex-display` 的 `scrollWidth - clientWidth`。
- Markmira 常见编辑栏宽约 560–600px；目标是在 560px 下 0 溢出。
- 左侧文件树与右侧大纲会压缩编辑区；不要只看窗口总宽度。
- 视觉模型对“是否裁切”的判断不稳定，以 DOM 测量为准。

## Markmira 图片路径

- 标准 Markdown 相对路径以笔记所在目录为基准。
- 笔记在 `论文/`，图片放 `论文/assets/<paper>/fig1.png`，写 `assets/<paper>/fig1.png`。
- 用同目录最小测试笔记验证图片能否显示，再批量放图。
- 不要把图片只放在工作区根目录而用相对路径引用。

## Markmira 写入

```powershell
mira write "论文/标题.md" --content (Get-Content .\note.md -Raw) --no-backup
mira open "论文/标题.md"
```

写入后检查：

- 公式不是源码文本。
- 图片可见。
- 长公式没有被右边缘裁切。
- 当前活动文件确实是新笔记。

## 成本控制

- 只转写需要的页；先转 1–2 页确认模型与提示词。
- 页面 200–220 DPI 通常足够；再高会增加图像 token。
- 公式密集页才用 32768；普通文本页 8192。
- 不要对同一页反复全文重转；用定点裁剪修正单个公式。
