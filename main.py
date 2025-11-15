import logging
import asyncio

from weather_loader import WeatherLoader
from weather_stat_calculator import WeatherStatCalculator
from weather_stat_reporter import WeatherStatReporter
from wind_gust_analysis import main as gust_analysis_main
from async_fetch import fetch_weather_parts
from parallel_stats import run_parallel_stats

# Setup for logging
root_logger = logging.getLogger()
if not root_logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        filename="weather_app.log",
        filemode="a"
    )
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter("%(levelname)s - %(message)s"))
    root_logger.addHandler(console)

logger = logging.getLogger(__name__)


def main():
    file_name = "AustraliaWeatherData/Weather Training Data.csv"
    column = "MaxTemp"

    try:
        # Load CSV
        loader = WeatherLoader(file_name)
        df = loader.file_load()

        print("Available columns:", list(df.columns))

        # Column Validation
        if column not in df.columns:
            logger.error(f"Column '{column}' not found in dataset")
            raise ValueError(f"Column '{column}' not found in dataset")

        # Stats
        calculator = WeatherStatCalculator(df[column])
        reporter = WeatherStatReporter(column, calculator)
        reporter.report()
        logger.info("Report successfully generated")

        # generator demo
        print("\nFirst 5 values from generator:")
        gen = calculator.row_generator()
        for _ in range(5):
            print(next(gen))

        # run the wind-gust visuals/summary
        gust_analysis_main()

        # async fetch
        try:
            asyncio.run(fetch_weather_parts(df))
        except RuntimeError:
            logger.warning("Async fetch skipped (event loop already running)")

        # multiprocessing on a couple of columns
        run_parallel_stats(df)

    except Exception as e:
        logger.exception("An error occurred")
        print(f"An error occurred: {e}")


if __name__ == "__main__":
    main()
