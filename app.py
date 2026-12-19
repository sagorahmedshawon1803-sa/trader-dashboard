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
[
    "Dashboard",
    "Stock Screener",
    "Technical Analysis",
    "Company Fundamentals",
    "Market News",
    "Risk Analysis",
    "Portfolio Tracker"
]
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
@st.cache_data(ttl=3600)
def get_company_fundamentals(symbol):

    api_key = st.secrets["FINNHUB_API_KEY"]

    base_url = "https://finnhub.io/api/v1"

    headers = {
        "X-Finnhub-Token": api_key
    }

    profile_response = requests.get(
        f"{base_url}/stock/profile2",
        params={"symbol": symbol},
        headers=headers,
        timeout=20
    )

    profile_response.raise_for_status()
    profile = profile_response.json()

    metric_response = requests.get(
        f"{base_url}/stock/metric",
        params={"symbol": symbol, "metric": "all"},
        headers=headers,
        timeout=20
    )

    metric_response.raise_for_status()
    metrics = metric_response.json().get("metric", {})

    market_cap = profile.get("marketCapitalization")

    return {
        "Company Name": profile.get("name", symbol),
        "Market Cap": market_cap * 1_000_000 if market_cap else None,
        "P/E Ratio": metrics.get("peTTM"),
        "EPS": metrics.get("epsTTM"),
        "Profit Margin": metrics.get("netProfitMarginTTM"),
        "Dividend Yield": metrics.get("dividendYieldIndicatedAnnual"),
        "52 Week High": metrics.get("52WeekHigh"),
        "52 Week Low": metrics.get("52WeekLow")
    }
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

def calculate_indicators(data):

    data = data.copy()

    # Moving Averages
    data["SMA_20"] = data["Close"].rolling(20).mean()
    data["SMA_50"] = data["Close"].rolling(50).mean()

    data["EMA_12"] = data["Close"].ewm(
        span=12,
        adjust=False
    ).mean()

    data["EMA_26"] = data["Close"].ewm(
        span=26,
        adjust=False
    ).mean()

    # MACD
    data["MACD"] = data["EMA_12"] - data["EMA_26"]

    data["Signal"] = data["MACD"].ewm(
        span=9,
        adjust=False
    ).mean()

    # RSI
    delta = data["Close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1/14,
        min_periods=14,
        adjust=False
    ).mean()

    avg_loss = loss.ewm(
        alpha=1/14,
        min_periods=14,
        adjust=False
    ).mean()

    rs = avg_gain / avg_loss.replace(0, float("nan"))

    data["RSI"] = 100 - (100 / (1 + rs))

    data.loc[
        (avg_loss == 0) & (avg_gain > 0),
        "RSI"
    ] = 100

    return data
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

elif page == "Technical Analysis":

    st.header("📈 Technical Analysis")

    company = st.selectbox(
        "Select Company",
        list(COMPANIES.keys()),
        key="technical_company"
    )

    symbol = COMPANIES[company]

    period = st.selectbox(
        "Select Period",
        ["3mo", "6mo", "1y", "2y"],
        key="technical_period"
    )

    try:
        with st.spinner("Calculating indicators..."):

            data = get_stock_data(symbol, period)
            data = calculate_indicators(data)

        if data.empty:
            st.warning("No market data available.")

        else:
            latest = data.iloc[-1]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Latest Close",
                f"${latest['Close']:.2f}"
            )

            col2.metric(
                "RSI (14)",
                f"{latest['RSI']:.2f}"
                if pd.notna(latest["RSI"])
                else "N/A"
            )

            col3.metric(
                "MACD",
                f"{latest['MACD']:.3f}"
                if pd.notna(latest["MACD"])
                else "N/A"
            )

            st.subheader("Moving Average Analysis")

            chart = px.line(
                data,
                x=data.index,
                y=["Close", "SMA_20", "SMA_50"],
                title=f"{symbol} Moving Averages"
            )

            st.plotly_chart(chart, width="stretch")

            st.subheader("MACD Analysis")

            macd_chart = px.line(
                data,
                x=data.index,
                y=["MACD", "Signal"],
                title="MACD and Signal Line"
            )

            st.plotly_chart(
                macd_chart,
                width="stretch"
            )

            st.subheader("RSI Analysis")

            rsi_chart = px.line(
                data,
                x=data.index,
                y="RSI",
                title="Relative Strength Index"
            )

            st.plotly_chart(
                rsi_chart,
                width="stretch"
            )

            st.subheader("Indicator Data")

            st.dataframe(
                data[
                    [
                        "Close",
                        "SMA_20",
                        "SMA_50",
                        "EMA_12",
                        "EMA_26",
                        "MACD",
                        "Signal",
                        "RSI"
                    ]
                ].tail(20),
                width="stretch"
            )

    except Exception as error:
        st.error("Unable to calculate technical indicators.")
        st.caption(str(error))
elif page == "Company Fundamentals":

    st.header("🏢 Company Fundamentals")

    company = st.selectbox(
        "Select Company",
        list(COMPANIES.keys()),
        key="fundamentals_company"
    )

    symbol = COMPANIES[company]

    if st.button("Refresh Fundamentals"):
        get_company_fundamentals.clear()

    try:
        with st.spinner("Loading company information..."):

            info = get_company_fundamentals(symbol)

        st.subheader(info["Company Name"])

        col1, col2, col3 = st.columns(3)

        market_cap = info["Market Cap"]
        pe = info["P/E Ratio"]
        eps = info["EPS"]

        col1.metric(
            "Market Capitalization",
            f"${market_cap:,.0f}"
            if market_cap is not None else "N/A"
        )

        col2.metric(
            "P/E Ratio",
            f"{pe:.2f}"
            if pe is not None else "N/A"
        )

        col3.metric(
            "EPS",
            f"${eps:.2f}"
            if eps is not None else "N/A"
        )

        st.subheader("Additional Financial Information")

        margin = info.get("Profit Margin")
        dividend = info.get("Dividend Yield")
        high = info.get("52 Week High")
        low = info.get("52 Week Low")

        financial_data = {
            "Metric": [
                "Profit Margin",
                "Dividend Yield",
                "52 Week High",
                "52 Week Low"
            ],
            "Value": [
                f"{margin:.2f}%" if margin is not None else "N/A",
                f"{dividend:.2f}%" if dividend is not None else "N/A",
                f"${high:.2f}" if high is not None else "N/A",
                f"${low:.2f}" if low is not None else "N/A"
            ]
        }

    
        st.table(
            pd.DataFrame(financial_data)
        )

        st.caption(
            "Fundamental data may be delayed, incomplete, "
            "or unavailable. Values are not investment recommendations."
        )
    except Exception as error:
        st.error("Unable to load company fundamentals.")
        st.caption(str(error))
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

    st.info(
        "Historical risk measurements for educational purposes only."
    )

    st.subheader("Historical Risk Metrics")

    if st.button("Calculate Risk Metrics"):

        results = []

        try:
            benchmark = yf.Ticker("SPY").history(
                period="1y",
                auto_adjust=True
            )

            benchmark_returns = benchmark["Close"].pct_change().dropna()

            for company, symbol in COMPANIES.items():

                stock = yf.Ticker(symbol).history(
                    period="1y",
                    auto_adjust=True
                )

                if stock.empty:
                    continue

                prices = stock["Close"].dropna()
                returns = prices.pct_change().dropna()

                volatility = returns.std() * (252 ** 0.5) * 100

                cumulative = (1 + returns).cumprod()
                drawdown = (
                    cumulative / cumulative.cummax()
                ) - 1

                max_drawdown = drawdown.min() * 100

                combined = pd.concat(
                    [returns, benchmark_returns],
                    axis=1,
                    join="inner"
                ).dropna()

                beta = None

                if len(combined) > 1 and combined.iloc[:, 1].var() != 0:
                    beta = (
                        combined.iloc[:, 0].cov(combined.iloc[:, 1])
                        / combined.iloc[:, 1].var()
                    )

                results.append({
                    "Company": company,
                    "Symbol": symbol,
                    "Volatility (%)": round(volatility, 2),
                    "Beta vs SPY": round(beta, 2) if beta is not None else "N/A",
                    "Maximum Drawdown (%)": round(max_drawdown, 2)
                })

            if results:
                st.dataframe(
                    pd.DataFrame(results),
                    width="stretch",
                    hide_index=True
                )
            else:
                st.warning("No historical data available.")

        except Exception as error:
            st.error("Unable to calculate risk metrics.")
            st.caption(str(error))

elif page == "Portfolio Tracker":

    st.header("📊 Portfolio Tracker")

    st.info(
        "Paper Portfolio: This is a simulated portfolio. "
        "No real trades or orders are placed."
    )

    st.subheader("Enter Your Simulated Portfolio")

    portfolio = []

    for company, symbol in COMPANIES.items():

        with st.expander(company):

            quantity = st.number_input(
                "Simulated Shares",
                min_value=0.0,
                value=0.0,
                step=1.0,
                key=f"paper_qty_{symbol}"
            )

            buy_price = st.number_input(
                "Average Purchase Price ($)",
                min_value=0.0,
                value=0.0,
                step=1.0,
                key=f"paper_price_{symbol}"
            )

            try:
                history = yf.Ticker(symbol).history(period="5d")

                if not history.empty:
                    current_price = float(
                        history["Close"].dropna().iloc[-1]
                    )

                    market_value = quantity * current_price
                    invested = quantity * buy_price
                    profit_loss = market_value - invested

                    portfolio.append({
                        "Company": company,
                        "Shares": quantity,
                        "Buy Price ($)": buy_price,
                        "Current Price ($)": round(current_price, 2),
                        "Market Value ($)": round(market_value, 2),
                        "Profit/Loss ($)": round(profit_loss, 2)
                    })

            except Exception:
                st.warning(f"Unable to load price for {symbol}")

    if portfolio:

        df = pd.DataFrame(portfolio)

        total_value = df["Market Value ($)"].sum()

        total_invested = (
            df["Shares"] * df["Buy Price ($)"]
        ).sum()

        total_profit = total_value - total_invested

        st.subheader("Portfolio Summary")

        col1, col2, col3 = st.columns(3)

        col1.metric("Portfolio Value", f"${total_value:,.2f}")
        col2.metric("Total Invested", f"${total_invested:,.2f}")
        col3.metric("Simulated Profit/Loss", f"${total_profit:,.2f}")

        st.subheader("Portfolio Allocation")

        allocation_data = df[df["Market Value ($)"] > 0]

        if not allocation_data.empty:

            fig = px.pie(
                allocation_data,
                names="Company",
                values="Market Value ($)",
                title="Portfolio Allocation by Company",
                hole=0.4
            )

            st.plotly_chart(fig, width="stretch")

        else:
            st.info(
                "Enter simulated shares to view portfolio allocation."
            )

        st.subheader("Portfolio Details")

        st.dataframe(
            df,
            width="stretch",
            hide_index=True
        )

    st.caption(
        "Educational simulation only. Historical market prices may be delayed."
    )
