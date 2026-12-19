import streamlit as st

st.set_page_config(
    page_title="Trader Skill",
    page_icon="📊",
    layout="wide"
)

st.title("Trader Skill Dashboard")
st.write("Welcome to Trader Skill!")

st.sidebar.title("Menu")

page = st.sidebar.selectbox(
    "Select a section",
    ["Dashboard", "Stock Screener", "Market News", "Risk Analysis"]
)

st.header(page)
st.info("This section will be connected to safe, read-only public data.")
st.caption("Educational analysis only. Not investment advice.")
