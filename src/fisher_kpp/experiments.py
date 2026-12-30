"""生成可追溯的参数、CSV、图表；不预填实验结果。"""

import csv
import json
from dataclasses import asdict, replace
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .solver import Config, solve, estimate_speed


def write_csv(path, fieldnames, rows):
    with Path(path).open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def save_figure(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def wave_experiment(folder: Path, config: Config):
    folder.mkdir(parents=True, exist_ok=True)
    result = solve(config)
    start = 0.6 * config.t_end
    speed, intercept, r_squared = estimate_speed(result, start)
    theory = 2 * np.sqrt(config.D * config.r)
    summary = {"config": asdict(config), "actual_dx": result.dx, "actual_dt": result.dt,
               "fit_start": start, "fit_end": config.t_end, "speed": speed,
               "theory": float(theory), "relative_error": float(abs(speed / theory - 1)),
               "r_squared": r_squared}
    (folder / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_csv(folder / "trajectory.csv", ["time", "position"],
              ({"time": t, "position": x} for t, x in zip(result.times, result.positions)))
    np.savez_compressed(folder / "solution.npz", x=result.x, final=result.u,
                        snapshot_times=result.snapshot_times, snapshots=result.snapshots)
    fig, ax = plt.subplots()
    for t, u in zip(result.snapshot_times, result.snapshots):
        ax.plot(result.x, u, label=f"t={t:.1f}")
    ax.set(xlabel="x", ylabel="u(x,t)", title="Wave propagation", ylim=(-0.03, 1.08))
    ax.legend()
    save_figure(fig, folder / "wave_profiles.png")
    fig, ax = plt.subplots()
    ax.plot(result.times, result.positions, label="Level-set trajectory")
    fit_times = np.array([start, config.t_end])
    ax.plot(fit_times, speed * fit_times + intercept, "--", label=f"Fit: c={speed:.4f}")
    ax.set(xlabel="t", ylabel=f"Position at u={config.level}", title="Finite-time speed estimate")
    ax.legend()
    save_figure(fig, folder / "trajectory.png")
    return summary


def parameter_experiment(folder: Path, base: Config):
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for D, r in [(0.5, 1), (1, 1), (2, 1), (1, 0.5), (1, 2)]:
        # 保持相同的无量纲区间、网格、终止时间，便于公平比较。
        length_scale = np.sqrt(D / r)
        config = replace(base, D=D, r=r, x_min=base.x_min * length_scale,
                         x_max=base.x_max * length_scale, dx=base.dx * length_scale,
                         t_end=base.t_end / r)
        summary = wave_experiment(folder / f"D_{D:g}_r_{r:g}", config)
        rows.append({"D": D, "r": r, **{k: summary[k] for k in
                     ["speed", "theory", "relative_error", "actual_dx", "actual_dt", "fit_start", "fit_end"]}})
    write_csv(folder / "parameters.csv", list(rows[0]), rows)
    fig, ax = plt.subplots()
    indices = np.arange(len(rows))
    ax.plot(indices, [row["theory"] for row in rows], "o-", label="Minimal speed")
    ax.plot(indices, [row["speed"] for row in rows], "s--", label="Finite-time estimate")
    ax.set_xticks(indices, [f"D={row['D']}, r={row['r']}" for row in rows], rotation=20)
    ax.set(ylabel="Speed", title="Speed versus parameters")
    ax.legend()
    save_figure(fig, folder / "parameter_speeds.png")
    return rows


def convergence_experiment(folder: Path):
    """光滑初值、固定终止时间；嵌套网格与细网格参考解比较。"""
    folder.mkdir(parents=True, exist_ok=True)
    base = Config(x_min=-20, x_max=20, t_end=1, initial="smooth")
    reference = solve(replace(base, dx=0.025))
    rows = []
    for dx in [0.4, 0.2, 0.1]:
        result = solve(replace(base, dx=dx))
        stride = int(round(result.dx / reference.dx))
        if not np.allclose(result.x, reference.x[::stride]):
            raise RuntimeError("收敛实验需要嵌套网格")
        difference = result.u - reference.u[::stride]
        error = float(np.sqrt(result.dx * np.sum(difference**2)))
        order = "" if not rows else float(np.log(rows[-1]["l2_error"] / error) /
                                           np.log(rows[-1]["dx"] / result.dx))
        rows.append({"dx": result.dx, "dt": result.dt, "l2_error": error,
                     "linf_error": float(np.max(np.abs(difference))), "observed_order": order})
    write_csv(folder / "convergence.csv", list(rows[0]), rows)
    (folder / "setup.json").write_text(json.dumps({"config": asdict(base),
        "reference_dx": reference.dx, "reference_dt": reference.dt,
        "tested_dx": [0.4, 0.2, 0.1], "error": "discrete L2 against fine-grid solution",
        "dt_scaling": "O(dx^2)"}, indent=2), encoding="utf-8")
    fig, ax = plt.subplots()
    hs = np.array([row["dx"] for row in rows])
    errors = np.array([row["l2_error"] for row in rows])
    ax.loglog(hs, errors, "o-", label="Discrete L2 error")
    ax.loglog(hs, errors[0] * (hs / hs[0])**2, "--", label="Second-order guide")
    ax.set(xlabel="dx", ylabel="Error", title="Fixed-time solution convergence")
    ax.legend()
    save_figure(fig, folder / "convergence.png")
    return rows
