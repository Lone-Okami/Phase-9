import logging
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy

from weather_loader import WeatherLoader
from weather_stat_calculator import WeatherStatCalculator

CSV_PATH = "AustraliaWeatherData/Weather Training Data.csv"

# logging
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

# Flask + SQLAlchemy: setup

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///weather_app.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

app.config["SECRET_KEY"] = "change-me-for-class"

db = SQLAlchemy(app)



# ORM model

class WeatherRun(db.Model):
    """
    Stores a single run of stats for a single column of the Weather CSV
    """
    __tablename__ = "weather_runs"

    id = db.Column(db.Integer, primary_key=True)
    column_name = db.Column(db.String(80), nullable=False)
    mean = db.Column(db.Float, nullable=False)
    median = db.Column(db.Float, nullable=False)
    data_range = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def __repr__(self):
        return f"<WeatherRun {self.column_name} @ {self.created_at}>"


# Helper functions

def load_weather_dataframe():
    """
    Loads the main Australia weather CSV using WeatherLoader wrapper.

    Raises whatever WeatherLoader.file_load() raises so the caller
    can log it.
    """
    loader = WeatherLoader(CSV_PATH)
    df = loader.file_load()
    return df


def get_numeric_columns(df):
    """
    Returns a list of columns that can be treated as numeric

    Example:
    >>> import pandas as pd
    >>> from app import get_numeric_columns
    >>> df = pd.DataFrame({"A": [1, 2], "B": ["x", "y"]})
    >>> get_numeric_columns(df)
    ['A']
    """
    numeric_cols = []
    for c in df.columns:
        try:
            df[c].astype(float)
            numeric_cols.append(c)
        except Exception:
            continue
    return numeric_cols


# Routes


@app.route("/", methods=["GET", "POST"])
def index():
    """
    GET shows the form and history of previous runs from SQLite.
    POST computes stats for the selected column and saves a WeatherRun.
    """
    try:
        df = load_weather_dataframe()
    except Exception as e:
        logger.exception("Failed to load weather CSV")
        return render_template(
            "error.html",
            message=f"Failed to load CSV: {e}"
        ), 500

    numeric_cols = get_numeric_columns(df)
    if not numeric_cols:
        logger.error("No numeric columns found in CSV.")
        return render_template(
            "error.html",
            message="No numeric columns found in CSV."
        ), 500

    last_stats = None

    if request.method == "POST":
        column = request.form.get("column")

        if column not in df.columns:
            flash("Invalid column selected.", "danger")
            logger.warning("User selected invalid column: %s", column)
            return redirect(url_for("index"))

        try:
            calc = WeatherStatCalculator(df[column])
            mean_val = float(calc.mean())
            median_val = float(calc.median())
            range_val = float(calc.data_range())
        except Exception as e:
            logger.exception("Error computing statistics")
            flash(f"Error computing statistics: {e}", "danger")
            return redirect(url_for("index"))

        # saves useful data in SQLite through SQLAlchemy
        run = WeatherRun(
            column_name=column,
            mean=mean_val,
            median=median_val,
            data_range=range_val,
        )
        db.session.add(run)
        db.session.commit()
        logger.info("Saved WeatherRun for column=%s", column)

        last_stats = {
            "column": column,
            "mean": mean_val,
            "median": median_val,
            "data_range": range_val,
        }

    # to show a history of the runs
    past_runs = WeatherRun.query.order_by(WeatherRun.created_at.desc()).all()

    return render_template(
        "index.html",
        numeric_cols=numeric_cols,
        past_runs=past_runs,
        last_stats=last_stats,
    )


@app.get("/api/runs")
def api_runs():
    """
    JSON endpoint for returning save runs
    REST-style API
    """
    runs = WeatherRun.query.order_by(WeatherRun.created_at.desc()).all()
    payload = [
        {
            "id": r.id,
            "column_name": r.column_name,
            "mean": r.mean,
            "median": r.median,
            "data_range": r.data_range,
            "created_at": r.created_at.isoformat(),
        }
        for r in runs
    ]
    return {"runs": payload}


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)
