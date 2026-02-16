"""Historical Data Fetching Module.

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
import pandas_market_calendars as mcal  # type: ignore[import]


def _build_api_headers(config):
    """Build API request headers from config."""
    return {
        "accept": "application/json",
        "APCA-API-KEY-ID": config["APCA_API_KEY_ID"],
        "APCA-API-SECRET-KEY": config["APCA_API_SECRET_KEY"],
    }


def _get_trading_date_range(trading_days):
    """Calculate start and end dates based on trading days."""
    nyse = mcal.get_calendar("NYSE")
    today = pd.Timestamp(datetime.now().date())
    schedule = nyse.valid_days(start_date=today - timedelta(days=5000), end_date=today)
    end_date = schedule[-1] if today in schedule else schedule[-1]
    start_date = schedule[-trading_days]
    return start_date, end_date


def _build_request_params(timeframe, start_date, end_date):
    """Build API request parameters."""
    return {
        "timeframe": timeframe,
        "start": start_date.strftime("%Y-%m-%d"),
        "end": end_date.strftime("%Y-%m-%d"),
        "limit": 10000,
        "adjustment": "split",
        "feed": "sip",
        "sort": "asc",
    }


def _create_symbol_chunks(symbols, trading_days):
    """Split symbols into chunks for batch processing."""
    chunk_size = max(1, 200 // trading_days)
    return [symbols[i : i + chunk_size] for i in range(0, len(symbols), chunk_size)]


async def _fetch_all_chunks(session, base_url, params, headers, symbol_chunks):
    """Fetch data for all symbol chunks concurrently."""
    tasks = []
    for chunk in symbol_chunks:
        params["symbols"] = ",".join(chunk)
        tasks.append(fetch_symbol_data(session, base_url, params.copy(), headers))
    return await asyncio.gather(*tasks)


async def fetch_historical_data(
    symbols, timeframe="1Day", trading_days=15, config=None
):
    """Fetch historical data for symbols asynchronously."""
    try:
        if not config:
            raise ValueError("API configuration required")

        base_url = f"{config['BASE_URL']}/v2/stocks/bars"
        headers = _build_api_headers(config)
        start_date, end_date = _get_trading_date_range(trading_days)
        params = _build_request_params(timeframe, start_date, end_date)
        symbol_chunks = _create_symbol_chunks(symbols, trading_days)

        async with aiohttp.ClientSession() as session:
            results = await _fetch_all_chunks(
                session, base_url, params, headers, symbol_chunks
            )

        all_data = {}
        for result in results:
            all_data.update(result)

        return all_data

    except Exception as e:
        print(f"Error fetching historical data: {e}")
        return {}


def _merge_bars_data(all_data, bars_dict):
    """Merge bars data into accumulated data."""
    for symbol, bars in bars_dict.items():
        if symbol not in all_data:
            all_data[symbol] = []
        all_data[symbol].extend(bars)


async def _process_response(response, all_data, params):
    """Process API response and update data."""
    if response.status == 200:
        data = await response.json()
        _merge_bars_data(all_data, data.get("bars", {}))
        next_page_token = data.get("next_page_token")
        if next_page_token:
            params["page_token"] = next_page_token
        return True
    else:
        error_text = await response.text()
        print(f"Error fetching data: {error_text}")
        return False


async def fetch_symbol_data(session, url, params, headers):
    """Fetch historical data for a group of symbols."""
    all_data: dict = {}
    try:
        while True:
            async with session.get(url, headers=headers, params=params) as response:
                has_next_page = await _process_response(response, all_data, params)
                if not has_next_page:
                    break

        return all_data

    except Exception as e:
        print(f"Error in fetch_symbol_data: {e}")
        return {}
