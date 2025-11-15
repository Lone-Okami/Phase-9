import pandas as pd
import pytest
from weather_loader import WeatherLoader
from weather_stat_calculator import WeatherStatCalculator
from weather_stat_reporter import WeatherStatReporter

# LOADER TESTS

# check that a normal csv is loaded into a DataFrame
def test_load_csv_ok(tmp_path):
    p = tmp_path / "ok.csv"
    p.write_text("MaxTemp,MinTemp\n10,2\n11,3\n", encoding="utf-8")
    df = WeatherLoader(str(p)).file_load()
    assert list(df.columns) == ["MaxTemp", "MinTemp"]
    assert len(df) == 2

# makes sure missing file raises the FileNotFoundError
def test_file_missing(tmp_path):
    missing = tmp_path / "nope.csv"
    with pytest.raises(FileNotFoundError):
        WeatherLoader(str(missing)).file_load()

# makes sure non-csv files are rejected
def test_wrong_type(tmp_path):
    p = tmp_path / "data.txt"
    p.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        WeatherLoader(str(p)).file_load()

# makes sure empty csv files raise ValueError
def test_empty_csv(tmp_path):
    p = tmp_path / "empty.csv"
    p.write_text("", encoding="utf-8")
    with pytest.raises(ValueError):
        WeatherLoader(str(p)).file_load()

# check that a poorly formatted csv triggers  parse error
def test_bad_csv(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text('a,b\n1,"2\n3,4\n', encoding="utf-8")
    with pytest.raises(ValueError):
        WeatherLoader(str(p)).file_load()

# CALCULATOR TESTS

# raises ValueError if series is None
def test_none_series():
    with pytest.raises(ValueError):
        WeatherStatCalculator(None)

# raises TypeError if series is non numeric value
def test_non_numeric_series():
    with pytest.raises(TypeError):
        WeatherStatCalculator(pd.Series(["a", "b"]))

# ensures that NaN/missing values are dropped
def test_nan_handling():
    s = pd.Series([1.0, None, 2.0, 3.0])
    calc = WeatherStatCalculator(s)
    assert list(calc.series) == [1.0, 2.0, 3.0]
    assert calc.mean() == pytest.approx(2.0)
    assert calc.median() == 2.0
    assert calc.data_range() == 2.0

# tests the mode and std_dev functions
def test_mode_std():
    s = pd.Series([1, 2, 2, 4])
    calc = WeatherStatCalculator(s)
    assert 2 in calc.mode().tolist()
    assert calc.std_dev() == pytest.approx(pd.Series([1, 2, 2, 4]).std())

# tests that iterator returns the expected keys
def test_iter_keys():
    s = pd.Series([1, 2, 2, 4])
    calc = WeatherStatCalculator(s)
    items = list(iter(calc))
    keys = {k for (k, _v) in items}
    assert {"mean", "median", "mode", "range", "std_dev"}.issubset(keys)

# test that generator yields the values in order
def test_gen_values():
    s = pd.Series([10, 20, 30])
    calc = WeatherStatCalculator(s)
    assert list(calc.row_generator()) == [10, 20, 30]

# REPORTER TESTS

# checks that reporter prints column name and stats
def test_report_output(capsys):
    s = pd.Series([1, 2, 2, 4])
    calc = WeatherStatCalculator(s)
    rep = WeatherStatReporter("MaxTemp", calc)
    rep.report()
    out = capsys.readouterr().out
    assert "Column: MaxTemp" in out
    assert "Mean" in out  # light check

# makes sure reporter handles errors iterator errors
def test_report_error(capsys):
    class BadCalc:
        def __iter__(self):
            raise RuntimeError("error")
    WeatherStatReporter("Any", BadCalc()).report()
    out = capsys.readouterr().out
    assert "Error generating report:" in out

# Parallel Stats Test

def test_parallel_stats_returns_expected():
    from parallel_stats import run_parallel_stats
    df = pd.DataFrame({
        "MaxTemp": [10, 20, 30],
        "MinTemp": [1, 2, 3],
    })
    res = run_parallel_stats(df, ["MaxTemp", "MinTemp"])
    assert "MaxTemp" in res
    assert "MinTemp" in res
    assert res["MaxTemp"]["mean"] == 20

