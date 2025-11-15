
import asyncio
import logging

logger = logging.getLogger(__name__)


async def _fake_fetch(name: str, delay: float):
    """ helper function: simulates async fetch of part of my weather data """
    await asyncio.sleep(delay)
    logger.info(f"async fetch finished for: {name}")
    return name


async def fetch_weather_parts(df):
    """  simple async, non-blocking fetch:  demonstrates async data fetching  """


    wanted = []
    for col in ["MaxTemp", "MinTemp", "Rainfall"]:
        if col in df.columns:
            wanted.append(col)

    if not wanted:
        logger.info("no known columns to async-fetch; skipping")
        return

    tasks = []
    delay = 0.4
    for col in wanted:
        tasks.append(asyncio.create_task(_fake_fetch(col, delay)))
        delay += 0.2

    logger.info("starting async weather fetch tasks...")
    await asyncio.gather(*tasks)
    logger.info("all async weather fetch tasks completed")
