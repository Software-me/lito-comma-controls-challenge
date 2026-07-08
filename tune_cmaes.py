"""CMA-ES tuning for controllers/lito.py (Stage 3)."""
import argparse
import importlib
import numpy as np
import cma
from functools import partial
from pathlib import Path
from tqdm.contrib.concurrent import process_map

from tinyphysics import TinyPhysicsModel, TinyPhysicsSimulator


def rollout_cost(data_path, model_path, params):
  mod = importlib.import_module("controllers.lito")
  ctrl = mod.Controller()
  ctrl.apply_params(params)
  model = TinyPhysicsModel(model_path, debug=False)
  sim = TinyPhysicsSimulator(model, str(data_path), controller=ctrl, debug=False)
  return sim.rollout()["total_cost"]


def mean_cost(params, files, model_path):
  fn = partial(rollout_cost, model_path=model_path, params=list(params))
  costs = process_map(fn, files, max_workers=16, chunksize=5)
  return float(np.mean(costs))


def main():
  parser = argparse.ArgumentParser()
  parser.add_argument("--model_path", default="./models/tinyphysics.onnx")
  parser.add_argument("--data_path", default="./data")
  parser.add_argument("--num_segs", type=int, default=30)
  parser.add_argument("--maxiter", type=int, default=60)
  parser.add_argument("--popsize", type=int, default=12)
  args = parser.parse_args()

  files = sorted(Path(args.data_path).iterdir())[: args.num_segs]
  x0 = importlib.import_module("controllers.lito").Controller.default_params()

  baseline = mean_cost(x0, files, args.model_path)
  print(f"baseline mean cost ({len(files)} segs): {baseline:.3f}")

  lower = [0.05, 0.01, -0.15, 0.05, 0.0, 0.05, -0.10, 0.0]
  upper = [0.40, 0.25, 0.05, 0.40, 0.20, 0.55, 0.10, 0.50]
  bounds = [lower, upper]

  eval_count = [0]

  def objective(params):
    eval_count[0] += 1
    cost = mean_cost(params, files, args.model_path)
    print(f"  eval {eval_count[0]:3d}: cost={cost:.3f}  params={np.round(params, 4)}")
    return cost

  opts = cma.CMAOptions()
  opts.set("bounds", bounds)
  opts.set("maxiter", args.maxiter)
  opts.set("popsize", args.popsize)
  opts.set("verb_disp", 1)
  opts.set("tolfun", 1e-3)

  es = cma.CMAEvolutionStrategy(x0, 0.08, opts)
  es.optimize(objective)

  best = es.result.xbest
  best_cost = es.result.fbest
  print(f"\nCMA-ES best cost ({len(files)} segs): {best_cost:.3f}")
  names = ['p', 'i', 'd', 'k_ff', 'k_roll', 'preview_blend', 'k_dtarget', 'steer_alpha']
  for n, v in zip(names, best):
    print(f"  {n}: {v:.6f}")

  # validate on held-out segments
  held = sorted(Path(args.data_path).iterdir())[args.num_segs : args.num_segs + 30]
  if held:
    holdout = mean_cost(best, held, args.model_path)
    print(f"holdout mean cost ({len(held)} segs): {holdout:.3f}")

  return best


if __name__ == "__main__":
  main()
