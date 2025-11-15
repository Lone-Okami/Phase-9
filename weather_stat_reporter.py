import logging
logger = logging.getLogger(__name__)

# doctest inside the docstring
class WeatherStatReporter:
    """ Prints stats.

    Example:
    >>> import pandas as pd
    >>> from weather_stat_calculator import WeatherStatCalculator
    >>> from weather_stat_reporter import WeatherStatReporter
    >>> s = pd.Series([1, 2, 3])
    >>> calc = WeatherStatCalculator(s)
    >>> rep = WeatherStatReporter("Temp", calc)
    >>> isinstance(rep, WeatherStatReporter)
    True
    """

    def __init__(self, column_name, calculator):
        self.column_name = column_name
        self.calculator = calculator

    def report(self):
        print("Column:", self.column_name)

        try:
            for stat_name, value in self.calculator:
                print(stat_name.capitalize(), value)
        except Exception as e:
            logger.exception("Error while generating report")
            print(f"Error generating report: {e}")




