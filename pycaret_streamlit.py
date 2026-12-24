"""Bir hissenin fiyat grafiği (EMA, VWMA) ve PyCaret ile eğitilen model."""
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objs as go
import streamlit as st
import yfinance as yf
from pycaret.regression import compare_models, predict_model, setup


def load_prices(ticker: str) -> pd.DataFrame:
    data = yf.download(ticker, period="max", progress=False)
    if data is None or data.empty:
        return pd.DataFrame()
    data.columns = data.columns.get_level_values(0)     # yfinance sütunlara hisse adını da ekler
    return data


def calculate_ema(prices: pd.Series, window: int) -> pd.Series:
    return prices.ewm(span=window, adjust=False).mean()


def calculate_vwma(data: pd.DataFrame, window: int) -> pd.Series:
    traded = data["Typical_Price"] * data["Volume"]
    return traded.rolling(window=window).sum() / data["Volume"].rolling(window=window).sum()


def add_indicators(data: pd.DataFrame) -> pd.DataFrame:
    data = data.copy()
    data["Typical_Price"] = (data["High"] + data["Low"] + data["Close"]) / 3
    for window in (200, 100):
        data[f"EMA_{window}"] = calculate_ema(data["Close"], window)
        data[f"VWMA_{window}"] = calculate_vwma(data, window)
    return data


def price_figure(data: pd.DataFrame, ticker: str) -> go.Figure:
    fig = go.Figure(go.Scatter(x=data.index, y=data["Close"], mode="lines", name="Close Price"))
    for column in ("EMA_100", "VWMA_100", "EMA_200", "VWMA_200"):
        fig.add_trace(go.Scatter(x=data.index, y=data[column], mode="lines", name=column.replace("_", " "),
                                 line={"dash": "dash"}))
    fig.update_layout(title=f"{ticker} Price Plot", xaxis_title="Date", yaxis_title="Price",
                      xaxis_rangeslider_visible=True)
    return fig


def prediction_figure(data: pd.DataFrame, predictions: pd.DataFrame) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(data.index, data["Close"], label="Actual")
    ax.plot(predictions.index, predictions["prediction_label"], label="Predicted", linestyle="--")
    ax.legend(loc="best")
    return fig


def main() -> None:
    st.title("Stock Price Prediction")
    ticker = st.text_input("Please enter the stock's ticker (örneğin: AAPL):", "AAPL").strip()
    st.write(f"{ticker} Data collecting for the stock...")
    data = load_prices(ticker) if ticker else pd.DataFrame()
    if data.empty:
        st.error("No price data for this ticker.")
        return
    st.write("Calculating EMA and VWMA...")
    data = add_indicators(data)
    st.subheader(f"Prices for {ticker}")
    st.write(data.tail())
    st.subheader(f"Price Plot for {ticker}")
    st.plotly_chart(price_figure(data, ticker))

    st.write("ML model training with the stock's prices...")
    setup(data=data, target="Close")
    best_model = compare_models()
    st.write("Making predictions...")
    predictions = predict_model(best_model, data=data)
    st.subheader(f"Predictions for {ticker}")
    st.write(predictions.head())
    st.subheader("Results")
    fig = prediction_figure(data, predictions)
    st.pyplot(fig)
    plt.close(fig)


if __name__ == "__main__":
    main()
