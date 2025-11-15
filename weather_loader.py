import pandas as pd
import os
import logging

logger = logging.getLogger(__name__)

# doctest inside the docstring
class WeatherLoader:
    """ Loads weather data CSV file.

        Example:
        >>> import pandas as pd
        >>> import tempfile
        >>> from weather_loader import WeatherLoader
        >>> tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".csv")
        >>> _ = tmp.write(b"Temp\\n25\\n30\\n")
        >>> tmp.close()
        >>> df = WeatherLoader(tmp.name).file_load()
        >>> int(df['Temp'].mean())
        27
        """

    def __init__(self, file_name):
        self.file_name = file_name

    def file_load(self):
        logger.info(f"Attempting to load file: {self.file_name}")

        if not os.path.exists(self.file_name):
            logger.error(f"File not found: {self.file_name}")
            raise FileNotFoundError(f"File not found: {self.file_name}")

        if not self.file_name.endswith(".csv"):
            logger.error("File must be a CSV file")
            raise ValueError("File must be a CSV file")

        try:
            df = pd.read_csv(self.file_name)
            logger.info(f"Successfully loaded file: {self.file_name}")
            return df
        except pd.errors.EmptyDataError:
            logger.error("The CSV file is empty")
            raise ValueError("The CSV file is empty")
        except pd.errors.ParserError:
            logger.error("The CSV file is not formatted correctly")
            raise ValueError("The CSV file is not formatted correctly")
        except PermissionError:
            logger.error("Permission denied while reading the file")
            raise PermissionError("Permission denied while reading the file")
