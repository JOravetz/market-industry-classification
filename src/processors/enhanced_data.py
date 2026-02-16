"""
Historical Data Fetching Module

Asynchronous historical market data fetching from Alpaca API.

This module provides:
- Historical bar data fetching
- Asynchronous batch processing
- Pagination handling
"""

import asyncio
from datetime import datetime, timedelta

import aiohttp
import pandas as pd
import pandas_market_calendars as mcal


async def fetch_historical_data(
    symbols, timeframe="1Day", trading_days=15, config=None
):
    """Fetch historical data for symbols asynchronously."""
    try:
        if not config:
            raise ValueError("API configuration required")

        base_url = f"{config['BASE_URL']}/v2/stocks/bars"
        headers = {
            "accept": "application/json",
            "APCA-API-KEY-ID": config["APCA_API_KEY_ID"],
            "APCA-API-SECRET-KEY": config["APCA_API_SECRET_KEY"],
        }

        nyse = mcal.get_calendar("NYSE")
        today = pd.Timestamp(datetime.now().date())
        schedule = nyse.valid_days(
            start_date=today - timedelta(days=5000), end_date=today
        )
        end_date = schedule[-1] if today in schedule else schedule[-1]
        start_date = schedule[-trading_days]

        params = {
            "timeframe": timeframe,
            "start": start_date.strftime("%Y-%m-%d"),
            "end": end_date.strftime("%Y-%m-%d"),
            "limit": 10000,
            "adjustment": "split",
            "feed": "sip",
            "sort": "asc",
        }

        chunk_size = max(1, 200 // trading_days)
        symbol_chunks = [
            symbols[i : i + chunk_size] for i in range(0, len(symbols), chunk_size)
        ]

        async with aiohttp.ClientSession() as session:
            tasks = []
            for chunk in symbol_chunks:
                params["symbols"] = ",".join(chunk)
                tasks.append(
                    fetch_symbol_data(session, base_url, params.copy(), headers)
                )

            results = await asyncio.gather(*tasks)

        all_data = {}
        for result in results:
            all_data.update(result)

        return all_data

    except Exception as e:
        print(f"Error fetching historical data: {e}")
        return {}


async def fetch_symbol_data(session, url, params, headers):
    """Fetch historical data for a group of symbols."""
    all_data = {}
    try:
        while True:
            async with session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    for symbol, bars in data.get("bars", {}).items():
                        if symbol not in all_data:
                            all_data[symbol] = []
                        all_data[symbol].extend(bars)

                    next_page_token = data.get("next_page_token")
                    if next_page_token:
                        params["page_token"] = next_page_token
                    else:
                        break
                else:
                    error_text = await response.text()
                    print(f"Error fetching data: {error_text}")
                    break

        return all_data

    except Exception as e:
        print(f"Error in fetch_symbol_data: {e}")
        return {}
