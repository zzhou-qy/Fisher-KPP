"""无需安装项目即可运行：python run.py --experiment all。"""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from fisher_kpp import Config
from fisher_kpp.experiments import wave_experiment, parameter_experiment, convergence_experiment


def main():
    parser = argparse.ArgumentParser(description="Fisher–KPP 毕业论文数值实验")
    parser.add_argument("--experiment", choices=["wave", "parameters", "convergence", "all"], default="wave")
    parser.add_argument("--D", type=float, default=1.0)
    parser.add_argument("--r", type=float, default=1.0)
    parser.add_argument("--dx", type=float, default=0.25)
    parser.add_argument("--t-end", type=float, default=50.0)
    parser.add_argument("--x-min", type=float, default=-60.0)
    parser.add_argument("--x-max", type=float, default=180.0)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "outputs")
    args = parser.parse_args()
    config = Config(D=args.D, r=args.r, dx=args.dx, t_end=args.t_end,
                    x_min=args.x_min, x_max=args.x_max)
    if args.experiment in {"wave", "all"}:
        summary = wave_experiment(args.output / "wave", config)
        print(f"Wave: estimated={summary['speed']:.6f}, theoretical={summary['theory']:.6f}")
    if args.experiment in {"parameters", "all"}:
        # 参数实验自带五组 D,r；其余 CLI 参数作为无量纲基准设置。
        rows = parameter_experiment(args.output / "parameters", config)
        print(f"Parameter comparisons: {len(rows)} cases")
    if args.experiment in {"convergence", "all"}:
        rows = convergence_experiment(args.output / "convergence")
        print(f"Convergence: final observed order={rows[-1]['observed_order']:.4f}")
    print(f"Results: {args.output.resolve()}")


if __name__ == "__main__":
    main()
