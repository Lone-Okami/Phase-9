import logging
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

# logging same setup as rest of app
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
logger = logging.getLogger(__name__)


def _get_spark():
    # spark local[*] / virtual cluster on one machine
    return (
        SparkSession.builder
        .appName("weather-spark")
        .master("local[*]")
        .getOrCreate()
    )


def run_spark_weather_job(
    csv_path="AustraliaWeatherData/Weather Training Data.csv",
    cols=None,
):
    if cols is None:
        cols = ["MaxTemp", "MinTemp", "Humidity9am"]

    spark = _get_spark()
    logger.info("spark session started")

    df = (
        spark.read
        .option("header", True)
        .option("inferSchema", True)
        .csv(csv_path)
    )
    logger.info("loaded csv into spark df")

    cols = [c for c in cols if c in df.columns]
    if not cols:
        logger.warning("no numeric weather columns found for spark run; skipping")
        spark.stop()
        return

    for c in cols:
        df = df.withColumn(c, df[c].cast("double"))

    aggs = []
    for c in cols:
        aggs.append(F.mean(c).alias(f"{c}_mean"))
        aggs.append(F.expr(f"percentile_approx({c}, 0.5)").alias(f"{c}_median"))
        aggs.append((F.max(c) - F.min(c)).alias(f"{c}_range"))

    out_df = df.agg(*aggs)
    out_df.show(truncate=False)

    logger.info("spark weather stats done")
    spark.stop()
    logger.info("spark session stopped")
