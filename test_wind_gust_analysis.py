# test_wind_gust_analysis.py
import os
from pathlib import Path
from wind_gust_analysis import main

# checks that the gust analysis script runs and writes charts
def test_analysis_runs_and_writes_figures(tmp_path, monkeypatch):
    # switch to a clean temp working directory
    monkeypatch.chdir(tmp_path)

    # creates the expected data path + minimal CSV for the script
    data_dir = Path("AustraliaWeatherData")
    data_dir.mkdir(parents=True, exist_ok=True)
    csv_path = data_dir / "Weather Training Data.csv"

    # minimal dataset with required columns (include several dirs/speeds)
    csv_path.write_text(
        "WindGustDir,WindGustSpeed,WindSpeed9am,WindSpeed3pm\n"
        "N,30,10,15\n"
        "N,40,12,18\n"
        "E,25,8,12\n"
        "E,35,9,14\n"
        "SW,50,20,25\n",
        encoding="utf-8",
    )

    # runs the analysis
    try:
        main()
    except Exception as e:
        assert False, f"wind gust analysis failed: {e}"

    # assert: figures folder and expected chart files exist
    assert os.path.exists("figures")
    assert os.path.exists("figures/gust_speed_hist.png")
    assert os.path.exists("figures/avg_gust_by_direction.png")
