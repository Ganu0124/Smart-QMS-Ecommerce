"""
Deterministic Monte Carlo Simulation for Three-Point Estimation (Effort and Schedule).
Supports Beta-PERT and Triangular distributions with configurable seed, run count,
percentile calculation (P50, P80, P90), and histogram generation.
"""

import math
import random
from typing import Dict, Any, List, Optional, Tuple


def _compute_percentile(sorted_samples: List[float], p: float) -> float:
    """Computes the p-th percentile (0 <= p <= 100) from sorted samples."""
    if not sorted_samples:
        return 0.0
    k = (len(sorted_samples) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_samples[int(k)]
    d0 = sorted_samples[int(f)] * (c - k)
    d1 = sorted_samples[int(c)] * (k - f)
    return d0 + d1


def _generate_histogram(samples: List[float], bins_count: int = 10) -> List[Dict[str, Any]]:
    """Divides samples into equal-width bins with frequencies."""
    if not samples:
        return []
    min_val = min(samples)
    max_val = max(samples)

    if math.isclose(min_val, max_val):
        return [{
            "bin_index": 0,
            "bin_start": round(min_val, 2),
            "bin_end": round(max_val, 2),
            "count": len(samples),
            "percentage": 100.0,
            "label": f"{round(min_val, 1)}"
        }]

    bin_width = (max_val - min_val) / bins_count
    bins = [{"bin_index": i,
             "bin_start": round(min_val + i * bin_width, 2),
             "bin_end": round(min_val + (i + 1) * bin_width, 2),
             "count": 0,
             "label": f"{round(min_val + i * bin_width, 1)}-{round(min_val + (i + 1) * bin_width, 1)}"}
            for i in range(bins_count)]

    for s in samples:
        idx = int((s - min_val) / bin_width)
        if idx >= bins_count:
            idx = bins_count - 1
        bins[idx]["count"] += 1

    total = len(samples)
    for b in bins:
        b["percentage"] = round((b["count"] / total) * 100.0, 1)

    return bins


def run_monte_carlo_simulation(
    optimistic_effort: float,
    most_likely_effort: float,
    pessimistic_effort: float,
    optimistic_schedule: Optional[float] = None,
    most_likely_schedule: Optional[float] = None,
    pessimistic_schedule: Optional[float] = None,
    schedule_weeks: Optional[float] = None,
    seed: int = 42,
    method: str = "beta-pert",
    runs: int = 10000,
    bins_count: int = 10,
) -> Dict[str, Any]:
    """
    Executes a seeded, deterministic Monte Carlo simulation using either
    Beta-PERT or Triangular distribution over effort and schedule.
    """
    # Normalize effort bounds
    o_eff = float(optimistic_effort)
    m_eff = float(most_likely_effort)
    p_eff = float(pessimistic_effort)

    if o_eff > m_eff:
        o_eff, m_eff = m_eff, o_eff
    if m_eff > p_eff:
        m_eff, p_eff = p_eff, m_eff
    if o_eff > m_eff:
        o_eff, m_eff = m_eff, o_eff

    # Derive schedule bounds if not explicitly supplied
    if optimistic_schedule is not None and most_likely_schedule is not None and pessimistic_schedule is not None:
        o_sch = float(optimistic_schedule)
        m_sch = float(most_likely_schedule)
        p_sch = float(pessimistic_schedule)
    elif schedule_weeks is not None and schedule_weeks > 0:
        base_sch = float(schedule_weeks)
        ratio_o = (o_eff / m_eff) if m_eff > 0 else 0.8
        ratio_p = (p_eff / m_eff) if m_eff > 0 else 1.3
        o_sch = round(base_sch * ratio_o, 2)
        m_sch = round(base_sch, 2)
        p_sch = round(base_sch * ratio_p, 2)
    else:
        # Default schedule estimation from effort (assuming standard team velocity ~ 4 days/week)
        o_sch = round(o_eff / 4.0, 2)
        m_sch = round(m_eff / 4.0, 2)
        p_sch = round(p_eff / 4.0, 2)

    if o_sch > m_sch:
        o_sch, m_sch = m_sch, o_sch
    if m_sch > p_sch:
        m_sch, p_sch = p_sch, m_sch
    if o_sch > m_sch:
        o_sch, m_sch = m_sch, o_sch

    # Setup seeded random generator
    rng = random.Random(seed)
    norm_method = method.lower().strip()
    if norm_method not in ["beta-pert", "triangular"]:
        norm_method = "beta-pert"

    # PERT parameters calculation
    def sample_distribution(a: float, m: float, b: float) -> float:
        if math.isclose(a, b):
            return a
        if norm_method == "triangular":
            return rng.triangular(a, b, m)
        else:
            # Beta-PERT formulation
            # alpha = 1 + 4 * (m - a) / (b - a)
            # beta = 1 + 4 * (b - m) / (b - a)
            range_val = b - a
            if range_val <= 0:
                return a
            alpha = 1.0 + 4.0 * ((m - a) / range_val)
            beta_param = 1.0 + 4.0 * ((b - m) / range_val)
            beta_sample = rng.betavariate(alpha, beta_param)
            return a + range_val * beta_sample

    effort_samples: List[float] = []
    schedule_samples: List[float] = []

    for _ in range(runs):
        effort_samples.append(sample_distribution(o_eff, m_eff, p_eff))
        schedule_samples.append(sample_distribution(o_sch, m_sch, p_sch))

    effort_samples.sort()
    schedule_samples.sort()

    def summarize(samples: List[float]) -> Dict[str, Any]:
        p50 = _compute_percentile(samples, 50.0)
        p80 = _compute_percentile(samples, 80.0)
        p90 = _compute_percentile(samples, 90.0)
        mean_val = sum(samples) / len(samples)
        variance = sum((x - mean_val) ** 2 for x in samples) / len(samples)
        std_dev = math.sqrt(variance)

        return {
            "p50": round(p50, 2),
            "p80": round(p80, 2),
            "p90": round(p90, 2),
            "mean": round(mean_val, 2),
            "min": round(samples[0], 2),
            "max": round(samples[-1], 2),
            "std_dev": round(std_dev, 2),
            "histogram": _generate_histogram(samples, bins_count=bins_count)
        }

    return {
        "seed": seed,
        "method": norm_method,
        "runs": runs,
        "effort": summarize(effort_samples),
        "schedule": summarize(schedule_samples)
    }
