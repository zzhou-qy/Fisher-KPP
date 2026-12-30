"""一维 FTCS 显式格式；左边界 1，右边界 0。"""

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Config:
    D: float = 1.0
    r: float = 1.0
    x_min: float = -60.0
    x_max: float = 180.0
    dx: float = 0.25
    t_end: float = 50.0
    safety: float = 0.8
    level: float = 0.5
    initial: str = "step"
    sample_every: int = 10
    snapshot_count: int = 6

    def __post_init__(self):
        values = (self.D, self.r, self.x_min, self.x_max, self.dx,
                  self.t_end, self.safety, self.level)
        if not all(np.isfinite(v) for v in values):
            raise ValueError("参数必须为有限数值")
        if min(self.D, self.r, self.dx, self.t_end) <= 0:
            raise ValueError("D、r、dx、t_end 必须为正")
        if not self.x_min < 0 < self.x_max:
            raise ValueError("空间区间必须包含初始波前 x=0")
        if not 0 < self.safety <= 1 or not 0 < self.level < 1:
            raise ValueError("要求 0 < safety <= 1，0 < level < 1")
        if self.sample_every < 1 or self.snapshot_count < 2:
            raise ValueError("sample_every >= 1，snapshot_count >= 2")
        if self.initial not in {"step", "smooth"}:
            raise ValueError("initial 仅支持 step 或 smooth")


@dataclass
class Result:
    x: np.ndarray
    u: np.ndarray
    times: np.ndarray
    positions: np.ndarray
    snapshot_times: np.ndarray
    snapshots: np.ndarray
    dx: float
    dt: float


def front_position(x, u, level=0.5):
    """找从上向下穿越 level 的最右位置，作线性插值。"""
    crossings = np.flatnonzero((u[:-1] >= level) & (u[1:] < level))
    if not len(crossings):
        raise ValueError("计算域中没有找到指定水平集")
    i = crossings[-1]
    return float(x[i] + (level - u[i]) * (x[i + 1] - x[i]) / (u[i + 1] - u[i]))


def solve(config: Config) -> Result:
    n = int(round((config.x_max - config.x_min) / config.dx))
    if n < 4:
        raise ValueError("空间网格至少需要 4 个区间")
    x = np.linspace(config.x_min, config.x_max, n + 1)
    dx = float(x[1] - x[0])
    # 此充分条件使更新映射在 [0,1] 上单调，保持 0 <= u <= 1。
    dt_limit = 1.0 / (2 * config.D / dx**2 + config.r)
    steps = int(np.ceil(config.t_end / (config.safety * dt_limit)))
    dt = config.t_end / steps
    alpha = config.D * dt / dx**2
    if config.initial == "step":
        u = (x <= 0).astype(float)
    else:
        u = 1.0 / (1.0 + np.exp(np.clip(x, -700, 700)))
    u[0], u[-1] = 1.0, 0.0
    snapshot_steps = set(np.linspace(0, steps, config.snapshot_count, dtype=int))
    times, positions, snapshot_times, snapshots = [], [], [], []
    for k in range(steps + 1):
        if k % config.sample_every == 0 or k == steps:
            times.append(k * dt)
            positions.append(front_position(x, u, config.level))
        if k in snapshot_steps:
            snapshot_times.append(k * dt)
            snapshots.append(u.copy())
        if k == steps:
            break
        interior = u[1:-1]
        u_next = u.copy()
        u_next[1:-1] = (interior + alpha * (u[2:] - 2 * interior + u[:-2])
                         + dt * config.r * interior * (1 - interior))
        u = u_next
    if not np.all(np.isfinite(u)) or u.min() < -1e-10 or u.max() > 1 + 1e-10:
        raise RuntimeError("数值解越界或含非有限值，请检查离散参数")
    return Result(x, u, np.asarray(times), np.asarray(positions),
                  np.asarray(snapshot_times), np.asarray(snapshots), dx, dt)


def estimate_speed(result: Result, fit_start: float, fit_end: float | None = None):
    """在线性拟合窗口估计速度；R² 仅衡量轨迹线性程度。"""
    end = result.times[-1] if fit_end is None else fit_end
    mask = (result.times >= fit_start) & (result.times <= end)
    if mask.sum() < 3:
        raise ValueError("拟合窗口至少需要 3 个采样点")
    positions = result.positions[mask]
    if np.any(positions >= result.x[-1] - 10 * result.dx):
        raise ValueError("波前过于接近右边界，请扩大计算域")
    speed, intercept = np.polyfit(result.times[mask], positions, 1)
    residual = positions - (speed * result.times[mask] + intercept)
    total = np.sum((positions - positions.mean())**2)
    r_squared = 1 - np.sum(residual**2) / total if total > 0 else float("nan")
    return float(speed), float(intercept), float(r_squared)
