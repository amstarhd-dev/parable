"""Run native circuit safety and deterministic-reset fixtures."""
import argparse
import json
from pathlib import Path

import numpy as np

from compare import render


def test(host, rate):
    n = rate//5
    t = np.arange(n)/rate
    overload = .75*np.sin(2*np.pi*137*t)+.6*np.sin(2*np.pi*7349*t)
    cases = {
        "quiet": np.zeros(n),
        "dc": np.r_[np.zeros(n//4), .5*np.ones(n//4), np.zeros(n//2)],
        "overload": overload,
        "out_of_range": 10*overload,
    }
    results = {}
    for name, source in cases.items():
        output, receipt = render(host, source)
        peak = float(np.max(abs(output[:, :2])))
        results[name] = dict(peak_v=peak, bounded=peak <= 10,
                             no_rejected_ticks=receipt["rejected"] == 0, **receipt)
    results["quiet"]["quiet_gate"] = results["quiet"]["peak_v"] <= 2e-5
    test_input = overload.copy()
    test_input[:3] = [np.nan, np.inf, -np.inf]
    reference = np.r_[np.zeros(3), overload[3:]]
    expected, _ = render(host, reference)
    actual, _ = render(host, test_input)
    results["nonfinite_and_reset"] = bool(np.array_equal(expected, actual))
    clamped, _ = render(host, np.clip(cases["out_of_range"], -2, 2))
    results["input_clamping"] = bool(np.array_equal(clamped, render(host, cases["out_of_range"])[0]))
    results["all_gates"] = (results["quiet"]["quiet_gate"] and results["nonfinite_and_reset"]
                            and results["input_clamping"] and all(results[name]["bounded"]
                            and results[name]["no_rejected_ticks"] for name in cases))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", type=Path)
    parser.add_argument("rate", type=int)
    args = parser.parse_args()
    result = test(args.host, args.rate)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["all_gates"] else 1)
