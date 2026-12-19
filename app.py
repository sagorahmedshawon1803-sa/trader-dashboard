from datetime import date, timedelta
import requests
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

COMPANIES = {
    "Apple": "AAPL",
    "Microsoft": "MSFT",
    "Google": "GOOGL",
    "Amazon": "AMZN",
    "NVIDIA": "NVDA"
}


@st.cache_data(ttl=300)
def get_stock_data(symbol, period="3mo"):
    stock = yf.Ticker(symbol)
    return stock.history(
        period=period,
        interval="1d",
        auto_adjust=True
    )


@st.cache_data(ttl=300)
def get_screener_data():
    rows = []

    for company, symbol in COMPANIES.items():
        try:
            data = get_stock_data(symbol, "5d")

            if len(data) >= 2:
                latest = float(data["Close"].iloc[-1])
                previous = float(data["Close"].iloc[-2])

                change = latest - previous
                change_pct = (
                    change / previous * 100
                    if previous else 0
                )

                rows.append({
                    "Company": company,
                    "Symbol": symbol,
                    "Latest Close (USD)": round(latest, 2),
                    "Daily Change (USD)": round(change, 2),
                    "Daily Change (%)": round(change_pct, 2)
                })

        except Exception:
            continue

    return pd.DataFrame(rows)

@st.cache_data(ttl=600)
def get_market_news(symbol):
    api_key = st.secrets["FINNHUB_API_KEY"]

    today = date.today()
    from_date = today - timedelta(days=7)

    url = "https://finnhub.io/api/v1/company-news"

    params = {
        "symbol": symbol,
        "from": from_date.isoformat(),
        "to": today.isoformat(),
        "token": api_key
    }

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()
    return response.json()
if page == "Dashboard":

    st.header("Stock Market Overview")

    company = st.selectbox(
        "Select Company",
        list(COMPANIES.keys())
    )

    period = st.selectbox(
        "Select Time Period",
        ["1mo", "3mo", "6mo", "1y", "2y"]
    )

    symbol = COMPANIES[company]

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
                    change / float(previous["Close"]) * 100
                    if float(previous["Close"]) else 0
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

                st.plotly_chart(chart, width="stretch")

                st.subheader("Historical Data")
                st.dataframe(
                    data.tail(10),
                    width="stretch"
                )

        except Exception as error:
            st.error("Unable to load market data.")
            st.caption(str(error))


elif page == "Stock Screener":

    st.header("🔎 Stock Screener")

    st.write(
        "Compare the latest available closing prices "
        "of selected companies."
    )

    if st.button("Refresh Stock Data"):
        get_screener_data.clear()

    with st.spinner("Loading stock information..."):
        try:
            screener = get_screener_data()

            if screener.empty:
                st.warning("No stock data available right now.")

            else:
                search = st.text_input(
                    "Search Company or Symbol"
                )

                if search:
                    screener = screener[
                        screener["Company"].str.contains(
                            search, case=False
                        )
                        | screener["Symbol"].str.contains(
                            search, case=False
                        )
                    ]

                st.metric(
                    "Companies Available",
                    len(screener)
                )

                st.dataframe(
                    screener,
                    width="stretch",
                    hide_index=True
                )

                st.subheader("Daily Percentage Change")

                if not screener.empty:
                    chart = px.bar(
                        screener,
                        x="Symbol",
                        y="Daily Change (%)",
                        color="Daily Change (%)",
                        title="Daily Stock Price Change"
                    )

                    st.plotly_chart(
                        chart,
                        width="stretch"
                    )

        except Exception:
            st.error("Unable to load screener data.")


elif page == "Market News":

    st.header("📰 Real Market News")

    company = st.selectbox(
        "Select Company",
        list(COMPANIES.keys())
    )

    symbol = COMPANIES[company]

    if st.button("Refresh News"):
        get_market_news.clear()

    try:
        with st.spinner("Loading latest news..."):

            news_items = get_market_news(symbol)

        if not news_items:
            st.warning("No news available for this company.")

        else:
            st.success(
                f"{len(news_items)} news articles found."
            )

            for item in news_items[:20]:

                st.subheader(
                    item.get("headline", "No headline")
                )

                st.caption(
                    f"Source: {item.get('source', 'Unknown')}"
                )

                timestamp = item.get("datetime")

                if timestamp:
                    published = pd.to_datetime(
                        timestamp,
                        unit="s",
                        utc=True
                    )

                    st.caption(
                        "Published: " +
                        published.strftime("%Y-%m-%d %H:%M UTC")
                    )

                st.write(item.get("summary", ""))

                news_url = item.get("url")

                if news_url:
                    st.link_button(
                        "Read Full News",
                        news_url
                    )

                st.divider()

    except Exception as error:
        st.error("Unable to load market news.")
        st.caption(str(error))

elif page == "Risk Analysis":

    st.header("📉 Risk Analysis")
    st.info("Educational risk analysis features will be added next.")


st.divider()

st.caption(
    "Data provided by Yahoo Finance via yfinance. "
    "Data may be delayed or unavailable."
)

st.caption(
    "Educational analysis only. "
    "No trading or order execution."
)
