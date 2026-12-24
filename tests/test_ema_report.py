import runpy
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import ema_report

WATCHLIST = pd.DataFrame({"ticker": ["DOWN", "UP", "DOWN", "BAD"], "stock_count": [0, 5, 0, 1],
                          "buy_all_emas": [0, 1, 0, 1]})


def history(ticker, period):
    if ticker == "BAD":
        raise ValueError("bozuk")
    size = 250 if period == "1y" else 1500
    ends = (200.0, 100.0) if ticker == "DOWN" else (100.0, 200.0)
    return pd.DataFrame({"Close": np.linspace(*ends, size)}, index=pd.bdate_range("2020-01-06", periods=size, tz="UTC"))


@pytest.fixture
def discord_channel(monkeypatch):
    """Discord'a bağlanmayan istemci; giden iletiler `sent` listesinde."""
    log = SimpleNamespace(sent=[], channel=None, token=None, closed=False)

    class Client:
        def __init__(self, intents):
            assert intents

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            log.closed = True

        async def login(self, token):
            log.token = token

        async def fetch_channel(self, channel_id):
            log.channel = channel_id

            async def send(text):
                log.sent.append(text)
            return SimpleNamespace(send=send)

    monkeypatch.setattr(ema_report.discord, "Client", Client)
    monkeypatch.setattr(ema_report.yf, "Ticker", lambda t: SimpleNamespace(history=lambda period: history(t, period)))
    monkeypatch.setenv("DISCORD_TOKEN", "jeton")
    return log


@pytest.mark.parametrize("script, channel_env, level", [
    ("notif_to_discord.py", "DAILY_CHANNEL_ID", "EMA250"),
    ("notif_to_discord_weekly.py", "WEEKLY_CHANNEL_ID", "EMA200"),
])
def test_scripts_send_the_stocks_below_their_ema(discord_channel, monkeypatch, tmp_path, script, channel_env, level):
    WATCHLIST.to_csv(tmp_path / "discord.csv", index=False)
    monkeypatch.setattr(ema_report, "WATCHLIST", str(tmp_path / "discord.csv"))
    monkeypatch.setenv(channel_env, "123")
    runpy.run_path(script, run_name="__main__")
    assert discord_channel.channel == 123 and discord_channel.token == "jeton" and discord_channel.closed
    assert len(discord_channel.sent) == 1
    text = discord_channel.sent[0]
    assert text.count("DOWN") == 1 and level in text and "UP" not in text and "BAD" not in text


def test_nothing_below_sends_nothing(discord_channel, monkeypatch, tmp_path):
    WATCHLIST[WATCHLIST.ticker == "UP"].to_csv(tmp_path / "discord.csv", index=False)
    monkeypatch.setattr(ema_report, "WATCHLIST", str(tmp_path / "discord.csv"))
    ema_report.run(ema_report.daily_closes, (50, 100), "YOK")
    assert discord_channel.sent == [] and discord_channel.token is None


def test_long_reports_fit_into_discord_messages(discord_channel):
    rows = [["UZUNSEMBOL.IS", 12345.67, "EMA200"]] * 60
    ema_report.asyncio.run(ema_report.send_rows(rows, 1, "jeton"))
    assert len(discord_channel.sent) == 3 and all(len(text) <= 2000 for text in discord_channel.sent)


def test_shorter_emas_only_when_asked():
    dip = pd.Series([100.0] * 300 + [200.0] * 60 + [150.0])
    assert ema_report.level_below(dip, (50, 100, 300), every_ema=True) == 100
    assert ema_report.level_below(dip, (50, 100, 300), every_ema=False) is None


def test_weekly_closes_are_week_means(monkeypatch):
    frame = pd.DataFrame({"Close": np.arange(1.0, 11.0)}, index=pd.bdate_range("2026-11-02", periods=10, tz="UTC"))
    monkeypatch.setattr(ema_report.yf, "Ticker", lambda _t: SimpleNamespace(history=lambda period: frame))
    assert list(ema_report.weekly_closes("X")) == [3.0, 8.0]
