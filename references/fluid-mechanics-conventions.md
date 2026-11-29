# 流体力学论文转写约定

## 方程族与常见符号

- NS / Navier-Stokes：完全方程；SNS：简化 Navier-Stokes；Euler：无粘极限；边界层方程。
- 常用变量：$\rho$ 密度，$p/P$ 压力，$T$ 温度，$u,v,w$ 或 $W^i$ 速度，$\mu$ 粘性系数，$\lambda$ 导热系数，$\alpha$ 导温系数，$C_p$ 定压比热。
- 张量：$W^i$ 逆变速度，$g_{ij}$ 度量，$g^{ij}$ 逆变度量，$\Gamma^i_{jk}$ Christoffel 联络。
- 算子：$\partial_i$、$D/Dt$ 物质导数、$\nabla$ 梯度、$\nabla^2$ 拉普拉斯、$\nabla\cdot$ 散度。

## 扫描件高频误读

| 原字符 | 常见误读 | 处理 |
| --- | --- | --- |
| $\nabla$ | `D`、`▽` | 按物理含义统一为 `\nabla`，并在说明中注明 |
| $\rho$ | `p`、`e` | 用上下文判断：密度/压力 |
| $\mu$ | `u`、`m` | 粘性系数常与 $u$ 同页出现 |
| $\lambda$ | `入`、`A` | 导热系数/特征值 |
| $\alpha$ | `a`、`∝` | 导温系数/角度 |
| $\phi$ / $\varphi$ | `ϕ`、`φ`、`4` | 特征函数常用 $\phi$ |
| $l$ | `1`、`I` | 长度/尺度 |
| $W^i$ | `w^i`、`V^i` | 张量速度分量 |
| $\Gamma^i_{jk}$ | `T^i_{jk}`、`Γ` | Christoffel 联络 |

## 公式核对清单

### 连续方程

- 是否有 $\partial(\rho W^i)/\partial x^i$ 或 $\frac{1}{\sqrt g}\partial(\sqrt g \rho W^i)/\partial x^i$。
- 定常/不可压时是否退化为 $\nabla\cdot\mathbf u=0$。

### 动量方程

- 左端：$\rho D W^i/Dt$ 或 $\rho(\partial_t W^i+W^j\partial_j W^i)$。
- 右端：$-\nabla p$、粘性扩散 $+\mu\nabla^2 W^i$、体积力。
- 张量形式中 $g^{ij}$ 与 $g_{ij}$ 的上下标是否与 $W^i$ / $W_i$ 一致。

### 能量方程

- 左端：$\rho C_p D T/Dt$。
- 右端：$D P/Dt$、$\nabla\cdot(\lambda\nabla T)$、粘性耗散 $\Phi$。
- 注意 $C_p$ 与 $C_v$、$\lambda$ 与 $\alpha$ 不要混。

### 量级与简化

- 大 Reynolds 数：顺流二阶粘性项被删，横向扩散保留。
- 大 Peclet 数：顺流热扩散被删，横向热扩散保留。
- 2D 时保留 $x^2$ 方向扩散；3D 单坐标面附体时保留 $x^3$ 方向；转折壁面保留两个横向方向。

## 排版约定

- 独立公式：`$$ ... $$`，`\tag{1.2}` 放在 `aligned` 外、`$$` 内。
- 多行对齐：`\begin{aligned} ... \end{aligned}`；在顶层 `+`/`-`/`=` 处断行。
- 跨行括号：`\Bigl(`、`\Bigr)`、`\Bigl[`、`\Bigr]`，不要依赖 `\left...\right` 跨行配对。
- 同一个公式内的乘号可省略；不要为了排版把 `\frac{\partial W}{\partial x}\frac{\partial W}{\partial x}` 改成 `(...)^2` 以外的内容。
- 公式编号必须连续；重复编号先怀疑 OCR 误读，再考虑原文确有未编号中间式。

## 图与表

- 图题通常是“图 N ……”一行；用 PDF 文本块的 y 坐标定位图题上方的绘图区。
- 不要把模型生成的“示意图说明”当作原文图注。
- 表格优先 Markdown 表格；复杂跨行表可保留为图片并给图注。
