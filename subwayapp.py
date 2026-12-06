import datetime
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import streamlit as st


인증키 = st.secrets["seoulkey"]

plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False

st.set_page_config(layout="wide")

rainbow_colors = ["#FF0000", "#FF7F00", "#FFD700", "#008000", "#0000FF", "#4B0082", "#9400D3"]


def rainbow_text(text, offset=0):
    spans = []
    idx = offset
    for ch in text:
        if ch == " ":
            spans.append("&nbsp;")
        else:
            color = rainbow_colors[idx % len(rainbow_colors)]
            spans.append(f"<span style='color:{color};'>{ch}</span>")
            idx += 1
    return "".join(spans)


today = datetime.date.today()

with st.sidebar:
    selected_date = st.date_input("사용일자를 선택하세요", value=today)

st.markdown("<h1 style='text-align: center;'>서울 지하철 승하차 인원 분석</h1>", unsafe_allow_html=True)

with st.expander("프로젝트 설명서 보기(클릭해보세요)"):
    line1 = "서울 열린데이터광장의 CardSubwayStatsNew API를 활용해 선택한 일자의 지하철 승하차 인원을 조회하고 분석합니다."
    line2 = "데이터 기본 정보와 총승객수 통계 요약, 그리고 역명 기준 상위 3개 역 순위를 한눈에 보여줍니다."
    line3 = "역명(호선명) 기준 상위 10개 항목의 총승객수와 승·하차 승객수를 결합한 시각화 차트를 출력합니다."
    st.markdown(
        f"<p>{rainbow_text(line1, 0)}</p>"
        f"<p>{rainbow_text(line2, 2)}</p>"
        f"<p>{rainbow_text(line3, 4)}</p>",
        unsafe_allow_html=True,
    )

st.divider()

use_ymd = selected_date.strftime("%Y%m%d")
url = f"http://openapi.seoul.go.kr:8088/{인증키}/json/CardSubwayStatsNew/1/1000/{use_ymd}"
response = requests.get(url)
data = response.json()

if (
    "CardSubwayStatsNew" not in data
    or "row" not in data["CardSubwayStatsNew"]
    or len(data["CardSubwayStatsNew"]["row"]) == 0
):
    st.warning("해당 사용일자의 데이터가 없습니다. 다른 날짜를 선택해주세요.")
    st.stop()

rows = data["CardSubwayStatsNew"]["row"]
df = pd.DataFrame(rows)
df["GTON_TNOPE"] = pd.to_numeric(df["GTON_TNOPE"], errors="coerce")
df["GTOFF_TNOPE"] = pd.to_numeric(df["GTOFF_TNOPE"], errors="coerce")

st.subheader("데이터 기본 정보")
col1, col2, col3 = st.columns(3)
col1.metric("총 수집된 역/노선 수", f"{len(df):,} 개")
col2.metric("결측치", f"{df.isnull().sum().sum():,} 개")
col3.metric("중복 행", f"{df.duplicated().sum():,} 개")

df["총승객수"] = df["GTON_TNOPE"] + df["GTOFF_TNOPE"]

st.subheader("총승객수 통계 요약")
s_col1, s_col2, s_col3 = st.columns(3)
s_col1.metric("최대 총승객수", f"{df['총승객수'].max():,.0f} 명")
s_col2.metric("최소 총승객수", f"{df['총승객수'].min():,.0f} 명")
s_col3.metric("평균 총승객수", f"{df['총승객수'].mean():,.0f} 명")

st.subheader("역명별 총승객수 상위 3개 역")
top3 = df.groupby("SBWY_STNS_NM")["총승객수"].sum().sort_values(ascending=False).head(3)
top3_df = pd.DataFrame(
    [
        {"순위": f"{rank}위", "역명": station, "총승객수": f"{total:,.0f}명"}
        for rank, (station, total) in enumerate(top3.items(), start=1)
    ]
)
st.dataframe(top3_df, use_container_width=True, hide_index=True)

df["역명(호선명)"] = df["SBWY_STNS_NM"] + "(" + df["SBWY_ROUT_LN_NM"] + ")"
grouped = df.groupby("역명(호선명)", as_index=False)[["GTON_TNOPE", "GTOFF_TNOPE", "총승객수"]].sum()
top10 = grouped.sort_values(by="총승객수", ascending=False).head(10)

st.subheader("역명(호선명) 기준 승하차 인원 상위 10개 항목 시각화")
fig, ax1 = plt.subplots(figsize=(14, 7))

x = np.arange(len(top10))
bars = ax1.bar(x, top10["총승객수"], width=0.8, color="skyblue", label="총승객수")
ax1.set_ylabel("총승객수")
ax1.yaxis.grid(True)

ax2 = ax1.twinx()
line1 = ax2.plot(x, top10["GTON_TNOPE"], marker="o", color="darkorange", label="승차총승객수")
line2 = ax2.plot(x, top10["GTOFF_TNOPE"], marker="s", color="blue", label="하차총승객수")
ax2.set_ylabel("승하차 승객수")
ax2.set_yticks(np.arange(0, 140001, 20000))
ax2.set_ylim(0, 140000)

ax1.set_xticks(x)
ax1.set_xticklabels(top10["역명(호선명)"], rotation=45, ha="right")

handles1, labels1 = ax1.get_legend_handles_labels()
handles2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(handles1 + handles2, labels1 + labels2, loc="upper right")

formatted_date = f"{use_ymd[:4]}년 {use_ymd[4:6]}월 {use_ymd[6:8]}일"
plt.title(f"[{formatted_date}] 지하철 역명(호선명) 기준 승하차 인원 상위 10개 항목")

plt.tight_layout()
st.pyplot(fig)