# Fisher–KPP 方程的行波解与最小波速

根据 `论文题目/论文题目信息整理_Fisher-KPP方程的行波解与最小波速.docx` 搭建的毕业论文研究框架。包含可运行的基础实验；理论证明和论文正文仍需后续完成。

## 快速运行

在本目录打开终端（Python 3.10 及以上）：

```powershell
python -m pip install -r requirements.txt
python run.py --experiment all
```

只做单项实验：

```powershell
python run.py --experiment wave
python run.py --experiment parameters
python run.py --experiment convergence
```

自定义行波实验参数，例如延长观测时间时同步扩大空间区间：

```powershell
python run.py --experiment wave --D 1 --r 1 --dx 0.2 --t-end 100 --x-max 300 --output outputs/long_time
```

输出默认位于项目内 `outputs/`。同一路径重复运行会覆盖同名实验文件，比较不同设置时应使用不同的 `--output`。参数实验固定使用五组 D、r；收敛实验使用独立的固定设置，详见下文。

## 目录

```text
run.py                         命令行入口
src/fisher_kpp/solver.py        参数、显式差分、水平集追踪、波速拟合
src/fisher_kpp/experiments.py   行波、参数、收敛实验与绘图
docs/thesis_outline.md         论文提纲与任务清单
checks/smoke_check.py           核心数值性质检查
outputs/                       运行生成的图、CSV、JSON、NPZ
论文题目/                       原始要求文档
阶段汇报/                       供导师审阅的 Word 和 PDF 阶段报告
scripts/build_progress_report.py 从实验产物生成 Word 阶段报告
```

## 离散方法和默认设置

研究模型为 `u_t = D u_xx + r u(1-u)`，D、r 为正常数。采用时间向前 Euler、空间二阶中心差分：

```text
u_i^(n+1) = u_i^n + a(u_(i+1)^n - 2u_i^n + u_(i-1)^n)
            + r*dt*u_i^n*(1-u_i^n)
a = D*dt/dx²
```

固定边界 `u(left)=1, u(right)=0`。默认阶跃初值为 `x<=0` 时取 1，其余取 0。空间区间 [-60,180]，目标 dx=0.25，终止时间 50，D=r=1。空间网格先取整得到实际 dx，时间步长自动调整以恰好到达终止时间。

步长采用充分条件 `dt <= 1/(2D/dx²+r)` 的 0.8 倍以内，同时满足扩散 CFL 限制。更新映射关于各输入的偏导在 [0,1] 内非负，且常值 0、1 均保持不变，因此该条件可保持数值解落在 [0,1]。代码不通过裁剪结果掩盖不稳定现象。

## 实验及产物

### 行波实验

对 u=0.5 的向下穿越位置作线性插值，使用最后 40% 时间窗口拟合 `position = speed*t + intercept`。

- `wave_profiles.png`：多个时刻的波前剖面。
- `trajectory.png`：水平集位置与线性拟合。
- `trajectory.csv`：采样时间与水平集位置。
- `summary.json`：参数、实际 dx/dt、拟合窗口、数值波速、理论值、相对误差与 R²。
- `solution.npz`：网格、末时刻数值解及少量快照，可用 `numpy.load` 读取。

有限时间拟合速度可能低于渐近最小波速 `2*sqrt(D*r)`，拟合 R² 很高也不能说明已达到渐近速度。应进一步延长时间、检查拟合窗口敏感性，并进行网格和计算域敏感性分析。程序在拟合波前距右端不足十个网格时拒绝估计；这仅是基础保护，不能替代计算域独立性验证。

### 参数实验

使用 (D,r)=(0.5,1)、(1,1)、(2,1)、(1,0.5)、(1,2)。按长度尺度 sqrt(D/r) 和时间尺度 1/r 缩放基准空间区间、网格与终止时间，使比较保持相同的无量纲设置。CLI 的 D、r 不改变这五组参数。

输出 `parameters.csv`、`parameter_speeds.png`，每组另存完整行波实验结果。这个实验主要验证参数尺度关系，还需独立检查离散误差和长时效应。

### 收敛实验

单独使用光滑初值 `1/(1+exp(x))`，区间 [-20,20]，T=1，D=r=1；网格 dx=0.4、0.2、0.1，以 dx=0.025 的嵌套细网格解为参考。时间步长随 dx² 缩小。输出离散 L2、最大模误差和相邻网格观测阶至 `convergence.csv`，绘制 `convergence.png`，设置保存在 `setup.json`。

此实验检验的是固定时间数值解在联合细化下的收敛表现，预期约二阶；时间格式本身仍为一阶。参考解也含数值误差，不能把观测阶当作严格证明，更不能称为波速误差的收敛阶。收敛实验不使用其他实验的 CLI 空间和时间参数。

## 验证

```powershell
python checks/smoke_check.py
```

检查步长约束、解的范围、波前方向及网格加密后的误差表现。完整实验另用 `python run.py --experiment all` 运行。

## 对应论文要求

代码覆盖显式差分、步长条件、阶跃初值、u=0.5 波前追踪、波速对照、参数比较、网格收敛和结果导出。基础结果包含四类不同图形；学校要求的 5—6 幅图表可在此基础上加入理论相图以及 CSV 整理后的收敛阶表。不要把不同参数下的重复图形充作独立研究内容。

待完成：文献核实与综述、相平面和异宿轨分析、最小波速的存在/不存在论证、紧支初值传播理论、边界与拟合窗口敏感性实验，以及按学校模板撰写 8000—10000 字论文。

## 重新生成阶段报告

```powershell
python -m pip install -r requirements-report.txt
python run.py --experiment all
python scripts/build_progress_report.py
```

脚本读取实验产物后生成 Word 文件，PDF 可由 Microsoft Word 导出。报告生成脚本中的汇报日期及文字分析为当前阶段记录，后续实验变更后应一并更新。自动生成的 `outputs/` 不纳入版本控制，可通过运行实验重新生成；IDE 配置、Python 缓存和 Office 临时锁文件也不纳入提交。
