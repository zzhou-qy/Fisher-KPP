"""轻量数值检查：python checks/smoke_check.py。"""

from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fisher_kpp import Config, solve
from fisher_kpp.solver import front_position


def main():
    config = Config(x_min=-10, x_max=20, dx=0.2, t_end=2)
    result = solve(config)
    assert result.dt * (2 * config.D / result.dx**2 + config.r) <= 1
    assert np.all((result.snapshots >= -1e-12) & (result.snapshots <= 1 + 1e-12))
    assert result.positions[-1] > result.positions[0]
    assert np.all(np.diff(result.u) <= 1e-12), "单调初值应保持空间单调性"
    assert np.isclose(result.times[-1], config.t_end)
    assert front_position(np.array([0., 1.]), np.array([1., 0.])) == 0.5
    reference = solve(Config(x_min=-20, x_max=20, dx=0.025, t_end=1, initial="smooth"))
    errors = []
    for dx in [0.4, 0.2, 0.1]:
        computed = solve(Config(x_min=-20, x_max=20, dx=dx, t_end=1, initial="smooth"))
        stride = int(round(computed.dx / reference.dx))
        errors.append(np.sqrt(computed.dx * np.sum((computed.u - reference.u[::stride])**2)))
    assert errors[0] > errors[1] > errors[2]
    orders = np.log2(np.array(errors[:-1]) / errors[1:])
    assert np.all((orders > 1.7) & (orders < 2.3)), orders
    print(f"PASS: CFL, bounds, monotonicity, front tracking, convergence orders {orders}")


if __name__ == "__main__":
    main()
