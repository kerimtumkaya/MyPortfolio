import runpy
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from pycaret import regression
from streamlit.testing.v1 import AppTest

import pycaret_streamlit as page


def prices(ticker, **_):
    if ticker != "AAPL":
        return pd.DataFrame()
    index = pd.bdate_range("2024-01-01", periods=300)
    columns = pd.MultiIndex.from_product([["Close", "High", "Low", "Open", "Volume"], [ticker]])
    return pd.DataFrame({c: np.linspace(100.0, 200.0, 300) for c in columns}, index=index)


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr(page.yf, "download", prices)
    monkeypatch.setattr(regression, "setup", lambda data, target: None)
    monkeypatch.setattr(regression, "compare_models", lambda: "model")
    monkeypatch.setattr(regression, "predict_model", lambda _model, data: data.assign(prediction_label=data["Close"]))
    return AppTest.from_file("../pycaret_streamlit.py", default_timeout=60)


def test_page_shows_prices_and_predictions(app):
    app.run()
    assert not app.exception and not app.error
    assert [s.value for s in app.subheader] == ["Prices for AAPL", "Price Plot for AAPL", "Predictions for AAPL",
                                                "Results"]


def test_unknown_ticker_is_explained(app):
    app.run()
    app.text_input[0].set_value("YOK").run()
    assert not app.exception and app.error[0].value == "No price data for this ticker."


def test_indicators():
    data = page.add_indicators(page.pd.DataFrame({"High": [2.0] * 200, "Low": [2.0] * 200, "Close": [2.0] * 200,
                                                  "Volume": [10] * 200}))
    last = data.iloc[-1]
    assert last["EMA_200"] == pytest.approx(2) and last["VWMA_100"] == pytest.approx(2)
    assert np.isnan(data["VWMA_200"].iloc[0])


def test_launcher_returns_streamlits_exit_code(monkeypatch):
    calls = []
    monkeypatch.setattr("subprocess.run", lambda args, check: calls.append(args) or SimpleNamespace(returncode=3))
    with pytest.raises(SystemExit) as stop:
        runpy.run_path("run_streamlit.py", run_name="__main__")
    assert stop.value.code == 3 and calls[0][-1].endswith("pycaret_streamlit.py")
