# Weather Data Analysis Project Phase 9 3-tier Web Application

## What’s new

Focus: turn my existing weather pipeline into a 3-tier web application (browser UI → Flask backend → SQLite database)

Function: 

- Browser UI built with Flask + Jinja templates
- User picks a numeric column (e.g., WindGustSpeed, Sunshine) from the weather CSV
- Backend uses program's existing WeatherLoader and WeatherStatCalculator to compute mean, median, range
- Each run is saved in a SQLite database via SQLAlchemy, so there is a history of previous runs
- Simple REST-style JSON endpoint (/api/runs) to show past runs

Environment: local Python + PyCharm on my machine. No cluster required for this phase. The app runs as a normal Flask dev server: http://localhost:5000/.


## Installation (new dependencies):


```bash

pip install flask flask_sqlalchemy


```
You will also need to download a Weather dataset of your choice on a website like kaggle.com

## Usage

There is 1 new file and 3 new html templates:

app.py – Flask web app (3-tier: UI, business logic, data layer)

templates/base.html – shared layout (bootstrap, navbar, container)

templates/index.html – main dashboard: dropdown + latest stats + history table

templates/error.html – simple error display template

All previous Python files (main.py, weather_loader.py, weather_stat_calculator.py, wind_gust_analysis.py, parallel_stats.py, async_fetch.py, weather_spark_app.py, tests, etc.) are unchanged and still work as before.

app.py

```python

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


```

base.html

```python

<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Weather Stats App</title>
    <link
      rel="stylesheet"
      href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
    >
</head>
<body class="bg-light">
<nav class="navbar navbar-expand-lg navbar-dark bg-dark mb-4">
  <div class="container-fluid">
    <span class="navbar-brand mb-0 h1">Weather Stats (Phase 9)</span>
  </div>
</nav>

<div class="container">
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        {% for category, msg in messages %}
          <div class="alert alert-{% if category %}{{ category }}{% else %}info{% endif %} alert-dismissible fade show" role="alert">
            {{ msg }}
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
          </div>
        {% endfor %}
      {% endif %}
    {% endwith %}

    {% block content %}{% endblock %}
</div>

<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>


```

index.html

```python

{% extends "base.html" %}

{% block content %}
<h1 class="mb-3">Weather Statistics Dashboard</h1>

<p class="text-muted">
    Please Select a numeric column from the weather CSV to calculate basic stats.
    Each run is saved in SQLite and displayed on this page.
</p>

<div class="row">
  <div class="col-md-6 mb-4">
    <div class="card">
      <div class="card-header">
        Run new analysis
      </div>
      <div class="card-body">
        <form method="post" action="{{ url_for('index') }}">
          <div class="mb-3">
            <label for="column" class="form-label">Column</label>
            <select class="form-select" id="column" name="column" required>
              {% for c in numeric_cols %}
                <option value="{{ c }}">{{ c }}</option>
              {% endfor %}
            </select>
          </div>
          <button type="submit" class="btn btn-primary">Compute stats</button>
        </form>
      </div>
    </div>

    {% if last_stats %}
      <div class="card mt-4">
        <div class="card-header">
          Latest run (this request)
        </div>
        <div class="card-body">
          <h5 class="card-title">{{ last_stats.column }}</h5>
          <ul>
            <li>Mean: {{ "%.3f"|format(last_stats.mean) }}</li>
            <li>Median: {{ "%.3f"|format(last_stats.median) }}</li>
            <li>Range: {{ "%.3f"|format(last_stats.data_range) }}</li>
          </ul>
        </div>
      </div>
    {% endif %}
  </div>

  <!-- Right: history -->
  <div class="col-md-6 mb-4">
    <div class="card">
      <div class="card-header">
        Previous runs (saved in SQLite)
      </div>
      <div class="card-body">
        {% if past_runs %}
          <div class="table-responsive">
            <table class="table table-sm table-striped align-middle">
              <thead>
                <tr>
                  <th scope="col">When</th>
                  <th scope="col">Column</th>
                  <th scope="col">Mean</th>
                  <th scope="col">Median</th>
                  <th scope="col">Range</th>
                </tr>
              </thead>
              <tbody>
              {% for r in past_runs %}
                <tr>
                  <td>{{ r.created_at.strftime("%Y-%m-%d %H:%M:%S") }}</td>
                  <td>{{ r.column_name }}</td>
                  <td>{{ "%.2f"|format(r.mean) }}</td>
                  <td>{{ "%.2f"|format(r.median) }}</td>
                  <td>{{ "%.2f"|format(r.data_range) }}</td>
                </tr>
              {% endfor %}
              </tbody>
            </table>
          </div>
        {% else %}
          <p class="text-muted mb-0">
            No runs yet. Please submit your first analysis using the form on the left.
          </p>
        {% endif %}
      </div>
    </div>
  </div>
</div>
{% endblock %}


```

error.html

```python

{% extends "base.html" %}

{% block content %}
<div class="alert alert-danger" role="alert">
  {{ message }}
</div>
{% endblock %}


```



## How to run this app

1. Open the project folder that contains app.py

2. Open a terminal in that folder

3. Run: pip install flask flask_sqlalchemy

4. Make sure the weather CSV is in AustraliaWeatherData/Weather Training Data.csv

5. Run the app with: python app.py

6. Wait for the message saying it is running on http://127.0.0.1:5000

7. Open a web browser and go to http://localhost:5000/

8. Select a numeric column and click "Compute stats"

9. View the latest results and the saved history

10. if you would like to see the JSON data: Visit http://localhost:5000/api/runs

## Contributing

Contributions Welcome

## License

[MIT](https://choosealicense.com/licenses/mit/)