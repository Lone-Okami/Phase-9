import pandas as pd
import logging

logger = logging.getLogger(__name__)

# doctest inside the docstring
class WeatherStatCalculator:
    """ Calculates stats using pandas module.

    Example:
    >>> import pandas as pd
    >>> from weather_stat_calculator import WeatherStatCalculator
    >>> s = pd.Series([1, 2, 3])
    >>> calc = WeatherStatCalculator(s)
    >>> calc.mean()
    2.0
    """

    def __init__(self, series):
        if series is None or series.dropna().empty:
            logger.error("No valid data provided for calculation")
            raise ValueError("No valid data provided for calculation")

        if not pd.api.types.is_numeric_dtype(series):
            logger.error("Series must contain numeric data")
            raise TypeError("Series must contain numeric data")

        self.series = series.dropna()
        logger.info("WeatherStatCalculator initialized successfully")

    # Methods
    def mean(self):
        return self.series.mean()

    def median(self):
        return self.series.median()

    def mode(self):
        return self.series.mode()

    def std_dev(self):
        return self.series.std()

    def data_range(self):
        return self.series.max() - self.series.min()

    # Iterator
    def __iter__(self):
        return WeatherStatIterator(self)

    # Generator
    def row_generator(self):
        for value in self.series:
            yield value


class WeatherStatIterator:
    """ WeatherStatCalculator Iterator """

    def __init__(self, calculator):
        self.stats = [
            ("mean", calculator.mean()),
            ("median", calculator.median()),
            ("mode", calculator.mode().tolist()),
            ("range", calculator.data_range()),
            ("std_dev", calculator.std_dev())
        ]
        self._index = 0
        logger.info("WeatherStatIterator created")

    def __iter__(self):  # <-- add this
        return self

    def __next__(self):
        if self._index >= len(self.stats):
            raise StopIteration
        value = self.stats[self._index]
        self._index += 1
        return value
