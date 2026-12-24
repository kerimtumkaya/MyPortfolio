"""discord.csv'deki hisseler EMA seviyelerinin altındaysa Discord kanalına tablo gönderir.

`notif_to_discord.py` günlük, `notif_to_discord_weekly.py` haftalık ortalamalara bakar; ikisinin ortak kodu burada.
"""
import asyncio
import os
from typing import Callable

import discord
import pandas as pd
import yfinance as yf
from tabulate import tabulate

WATCHLIST = "discord.csv"
ROWS_PER_MESSAGE = 25           # Discord iletisi en çok 2000 karakter


def daily_closes(ticker: str) -> pd.Series:
    return yf.Ticker(ticker).history(period="1y")["Close"].dropna()


def weekly_closes(ticker: str) -> pd.Series:
    """Her ISO haftasının ortalama kapanışı, eskiden yeniye."""
    closes = yf.Ticker(ticker).history(period="max")["Close"].dropna()
    iso = pd.to_datetime(closes.index).isocalendar()
    return closes.groupby([iso.year.values, iso.week.values]).mean().sort_index()


def level_below(closes: pd.Series, windows: tuple[int, ...], every_ema: bool) -> int | None:
    """Son fiyatın altında kaldığı en uzun EMA. every_ema kapalıysa yalnızca en uzununa bakılır."""
    longest_first = sorted(windows, reverse=True)
    for window in longest_first if every_ema else longest_first[:1]:
        if closes.iloc[-1] < closes.ewm(span=window, adjust=False).mean().iloc[-1]:
            return window
    return None


def build_rows(watchlist: pd.DataFrame, closes_of: Callable[[str], pd.Series],
               windows: tuple[int, ...]) -> list[list]:
    rows = []
    for stock in watchlist.drop_duplicates("ticker").itertuples():
        try:
            closes = closes_of(stock.ticker)
            window = level_below(closes, windows, stock.buy_all_emas == 1)
        except Exception as e:  # pylint: disable=broad-exception-caught  # bir hisse ötekileri durdurmaz
            print(f"{stock.ticker}: {type(e).__name__}: {e}")
            continue
        if window:
            rows.append([stock.ticker, round(float(closes.iloc[-1]), 2), f"EMA{window}"])
    return rows


async def send_rows(rows: list[list], channel_id: int, token: str) -> None:
    async with discord.Client(intents=discord.Intents.default()) as client:
        await client.login(token)
        channel = await client.fetch_channel(channel_id)
        for start in range(0, len(rows), ROWS_PER_MESSAGE):
            table = tabulate(rows[start:start + ROWS_PER_MESSAGE], ["Ticker", "Current Price (TL)", "EMA"], "github")
            await channel.send(f"```\n{table}\n```")


def run(closes_of: Callable[[str], pd.Series], windows: tuple[int, ...], channel_env: str) -> None:
    rows = build_rows(pd.read_csv(WATCHLIST), closes_of, windows)
    if rows:
        asyncio.run(send_rows(rows, int(os.environ[channel_env]), os.environ["DISCORD_TOKEN"]))
