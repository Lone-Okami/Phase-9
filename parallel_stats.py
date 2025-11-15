import logging
from multiprocessing import Pool, cpu_count

from weather_stat_calculator import WeatherStatCalculator

logger = logging.getLogger(__name__)


def _calc_for_column(args):
    """
    This function is ran by EVERY process in the multiprocessing Pool
    expected arguments: (col_name, series_values_as_list)

    """
    col_name, values = args
    import pandas as pd
    s = pd.Series(values)


    calc = WeatherStatCalculator(s)
    # for logging purposes
    return {
        "column": col_name,
        "mean": float(calc.mean()),
        "median": float(calc.median()),
    }


def run_parallel_stats(df):
    """
    Runs a few numeric columns in parallel to show multiprocessing.

    """

    candidate_cols = [c for c in ["MaxTemp", "MinTemp", "Humidity3pm", "Humidity9am"] if c in df.columns]

    if not candidate_cols:
        logger.info("no numeric weather columns found for multiprocessing; skipping")
        return

    # builds work items
    work = []
    for col in candidate_cols:
        # pass list here not series
        work.append((col, df[col].dropna().tolist()))

    pool_size = min(len(work), max(1, cpu_count() - 1))
    logger.info(f"starting parallel stats on {len(work)} column(s) with pool={pool_size}")

    with Pool(processes=pool_size) as pool:
        results = pool.map(_calc_for_column, work)

    # logs results in main proc
    for r in results:
        logger.info(f"parallel stat -> {r['column']}: mean={r['mean']:.2f}, median={r['median']:.2f}")
