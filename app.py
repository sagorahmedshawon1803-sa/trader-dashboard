
import streamlit as st
import pandas as pd
import plotly.express as px
import yfinance as yf

st.set_page_config(
    page_title="Trader Skill",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Trader Skill Dashboard")
st.caption("Educational Market Analysis | Read-only")

st.sidebar.title("Menu")

page = st.sidebar.selectbox(
    "Select a section",
    ["Dashboard", "Stock Screener", "Market News", "Risk Analysis"]
)

st.sidebar.caption("Educational analysis only. Not investment advice.")

@st.cache_data(ttl=300)
def get_stock_data(symbol, period):
    stock = yf.Ticker(symbol)
    data = stock.history(period=period, interval="1d", auto_adjust=True)
    return data

if page == "Dashboard":
    st.header("Stock Market Overview")

    symbols = {
        "Apple": "AAPL",
        "Microsoft": "MSFT",
        "Google": "GOOGL",
        "Amazon": "AMZN",
        "NVIDIA": "NVDA"
    }

    company = st.selectbox("Select Company", list(symbols.keys()))
    period = st.selectbox(
        "Select Time Period",
        ["1mo", "3mo", "6mo", "1y", "2y"]
    )

    symbol = symbols[company]

    with st.spinner("Loading market data..."):
        try:
            data = get_stock_data(symbol, period)

            if data.empty:
                st.warning("No market data available.")
            else:
                latest = data.iloc[-1]
                previous = data.iloc[-2] if len(data) > 1 else latest

                price = float(latest["Close"])
                change = price - float(previous["Close"])
                change_pct = (
                    (change / float(previous["Close"])) * 100
                    if float(previous["Close"]) != 0 else 0
                )

                col1, col2, col3 = st.columns(3)

                col1.metric("Latest Close", f"${price:.2f}")
                col2.metric("Daily Change", f"${change:.2f}")
                col3.metric("Daily Change %", f"{change_pct:.2f}%")

                st.subheader(f"{company} ({symbol}) Price Chart")

                chart = px.line(
                    data,
                    x=data.index,
                    y="Close",
                    title=f"{symbol} Historical Price"
                )

                chart.update_layout(
                    xaxis_title="Date",
                    yaxis_title="Price (USD)"
                )

                st.plotly_chart(chart, use_container_width=True)

                st.subheader("Historical Data")
                st.dataframe(data.tail(10), use_container_width=True)

                st.caption(
                    "Data provided by Yahoo Finance via yfinance. "
                    "Data may be delayed or unavailable."
                )

        except Exception as error:
            st.error("Unable to load market data.")
            st.caption(str(error))

elif page == "Stock Screener":
    st.header("Stock Screener")
    st.info("Stock screening features will be added next.")

elif page == "Market News":
    st.header("Market News")
    st.info("Market news features will be added next.")

elif page == "Risk Analysis":
    st.header("Risk Analysis")
    st.info("Educational risk analysis features will be added next.")

st.divider()
st.caption("Educational analysis only. No trading or order execution.")
