# wind_gust_analysis.py
# Analyzes wind gust data using map/filter/reduce and matplotlib visualization.

from pathlib import Path
from functools import reduce
import pandas as pd
import matplotlib.pyplot as plt
import logging
from weather_loader import WeatherLoader

# Logging setup
logger = logging.getLogger(__name__)
# to avoid duplicate console logs after importation by main.py
if not logging.getLogger().handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        filename="weather_app.log",
        filemode="a"
    )
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter("%(levelname)s - %(message)s"))
    logging.getLogger().addHandler(console)


def main():
    file_name = "AustraliaWeatherData/Weather Training Data.csv"

    try:
        df = WeatherLoader(file_name).file_load()

        # Filter, map, reduce, lambda demo using wind gust data
        strong_gust_days = []
        gust_threshold = None
        rows = df.to_dict(orient="records")

        # Filter: strong gust days that are above 90th percentile
        if "WindGustSpeed" in df.columns:
            s = df["WindGustSpeed"].dropna()
            if not s.empty:
                gust_threshold = float(s.quantile(0.90))
                strong_gust_days = list(
                    filter(
                        lambda r: r.get("WindGustSpeed") is not None
                        and float(r["WindGustSpeed"]) >= gust_threshold,
                        rows,
                    )
                )

        # Map: create (WindGustDir, WindGustSpeed) pairs (normalize types)
        dir_speed_pairs = []
        if {"WindGustDir", "WindGustSpeed"} <= set(df.columns):
            rows = df.to_dict(orient="records")

            def norm_pair(r):
                d = r.get("WindGustDir")
                s = r.get("WindGustSpeed")
                # this treats NaN as missing for direction
                if pd.isna(d):
                    d = None
                else:
                    d = str(d)  # for matplotlib string categories
                # converts speed to float
                try:
                    s = float(s)
                except (TypeError, ValueError):
                    s = None
                return (d, s)

            dir_speed_pairs = list(map(norm_pair, rows))

        # Reduce: computes average gust speed per direction (manual grouping)
        gust_avg_by_dir = {}
        if dir_speed_pairs:
            def step(acc, kv):
                d, s = kv
                if d is None or s is None:
                    return acc
                total, count = acc.get(d, (0.0, 0))
                acc[d] = (total + float(s), count + 1)
                return acc

            totals = reduce(step, dir_speed_pairs, {})
            gust_avg_by_dir = {
                d: (tot / cnt) for d, (tot, cnt) in totals.items() if cnt > 0
            }

        # Charts
        outdir = Path("figures")
        outdir.mkdir(parents=True, exist_ok=True)
        saved = []

        # Histogram of gust speeds
        if "WindGustSpeed" in df.columns:
            plt.figure()
            plt.hist(df["WindGustSpeed"].dropna(), bins=30)
            plt.title("Wind Gust Speed Distribution")
            plt.xlabel("WindGustSpeed (km/h)")
            plt.ylabel("Frequency")
            plt.grid(True)
            p1 = outdir / "gust_speed_hist.png"
            plt.savefig(p1, dpi=150, bbox_inches="tight")
            plt.close()
            saved.append(p1)

        # Bar chart of average gust by direction
        if gust_avg_by_dir:
            dirs_sorted = sorted(gust_avg_by_dir.keys(), key=lambda d: gust_avg_by_dir[d], reverse=True)
            ys = [gust_avg_by_dir[d] for d in dirs_sorted]
            plt.figure()
            plt.bar(dirs_sorted, ys)
            plt.title("Average Wind Gust Speed by Direction")
            plt.xlabel("Wind Direction")
            plt.ylabel("Average Gust Speed (km/h)")
            plt.xticks(rotation=45)
            plt.grid(True)
            p2 = outdir / "avg_gust_by_direction.png"
            plt.savefig(p2, dpi=150, bbox_inches="tight")
            plt.close()
            saved.append(p2)
        elif {"WindSpeed9am", "WindSpeed3pm"} <= set(df.columns):
            plt.figure()
            plt.scatter(df["WindSpeed9am"], df["WindSpeed3pm"], alpha=0.6)
            plt.title("Wind Speed 9am vs 3pm")
            plt.xlabel("WindSpeed9am (km/h)")
            plt.ylabel("WindSpeed3pm (km/h)")
            plt.grid(True)
            p2 = outdir / "wind_speed_scatter.png"
            plt.savefig(p2, dpi=150, bbox_inches="tight")
            plt.close()
            saved.append(p2)

        # summary for screenshot. It describes what's going on
        print("\n=== Execution Summary ===")
        if gust_threshold is not None:
            print(f"Strong-gust threshold (90th percentile): {gust_threshold:.2f} km/h")
            print("Number of strong-gust days:", len(strong_gust_days))
        if gust_avg_by_dir:
            print("Directions analyzed:", list(gust_avg_by_dir.keys()))
        print("Saved charts:", [str(p) for p in saved])
        print("Execution completed successfully.")
        logger.info("Wind gust analysis completed without errors.")

    except Exception as e:
        logger.exception("An error occurred")
        print(f"An error occurred: {e}")


if __name__ == "__main__":
    main()
