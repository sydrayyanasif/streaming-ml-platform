import pandas as pd
import streamlit as st

st.set_page_config(page_title="Taxi fare replay", layout="wide")
st.caption("EXPERIMENT  /  01     •     STREAMING-ML-PLATFORM")
st.title("Taxi fare replay")
df = pd.read_csv("scores.csv")
limit = st.slider("Replay up to batch", 1, len(df), len(df))
data = df.head(limit)
st.metric("Trips scored", f"{data['count'].sum():,}")
st.line_chart(data.set_index("batch")[["MAE", "median_MAE"]])
threshold = st.slider("Distance shift alert (standard deviations)", 0.0, 2.0, 0.25)
st.write("Batches exceeding shift threshold")
st.dataframe(data[data.drift > threshold])
