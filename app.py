"""실습 13.3 - 서울 공공자전거 대여소 현황 앱 (Streamlit).

실행:  streamlit run app.py
인증키: .env 에 SEOUL_API_KEY=발급받은키 를 적는다(.env.example 참고).
        Streamlit Community Cloud 에서는 Secrets 칸에 SEOUL_API_KEY = "발급받은키" 를 적는다.
        키가 없으면 sample 키로 대여소 5곳만 받는다.
"""

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st
from dotenv import load_dotenv

from bike_api import SAMPLE_KEY, BikeApiError, fetch_stations, search, summarize

# ===================== 학생이 바꿔 볼 값 =====================
APP_TITLE = "지금 따릉이 남은 대여소 찾기"
APP_LIMITS = [
    "이 앱은 AI 예측이나 추천을 하지 않고, 서울시 API가 돌려준 대여소 현황을 그대로 보여 준다.",
    "자전거 수는 조회 시점의 값이다. 화면을 본 뒤 대여소에 도착했을 때도 자전거가 있다는 보장은 없다.",
    "이름 검색과 0대 필터는 현재 받은 자료만 거른다. 새 자료를 받으려면 '새로 받기'를 누른다.",
]
# ============================================================

st.set_page_config(page_title=APP_TITLE, page_icon="🚲")
st.title(APP_TITLE)

load_dotenv(Path(__file__).parent / ".env")       # .env 의 값을 환경변수로 읽는다
key = os.getenv("SEOUL_API_KEY") or SAMPLE_KEY   # 키가 없으면 5곳만 받는다


@st.cache_data(ttl=60)  # 1분 동안은 API를 다시 호출하지 않는다
def load(api_key: str):
    return fetch_stations(api_key), datetime.now(ZoneInfo("Asia/Seoul"))


if st.button("새로 받기"):
    load.clear()

try:
    df, fetched_at = load(key)
except BikeApiError as exc:
    st.error(f"데이터를 받지 못했다. {exc}")
    st.stop()

if key == SAMPLE_KEY:
    st.warning("인증키가 없어 sample 키로 대여소 5곳만 받았다.")

word = st.text_input("대여소 이름 검색 (예: 합정역)", help="대여소 이름만 적는다. 이름·전화번호 같은 개인정보는 적지 않는다.")
found = search(df, word)
zero_only = st.checkbox("남은 자전거가 0대인 대여소만 보기")
if zero_only:
    found = found[found["남은 자전거"] == 0]

cols = st.columns(3)
for col, (label, value) in zip(cols, summarize(found).items()):
    col.metric(label, value)

if found.empty:
    st.info("조건에 맞는 대여소가 없다.")
else:
    st.dataframe(found[["대여소", "남은 자전거", "거치대 수"]], hide_index=True, width="stretch")
    st.map(found, latitude="lat", longitude="lon", size=30)

st.caption(f"받은 시각: {fetched_at:%Y-%m-%d %H:%M:%S} (한국 시각)")
st.caption("출처: 서울 열린데이터광장, 서울시 공공자전거 실시간 대여정보")
with st.expander("이 화면의 한계"):
    for line in APP_LIMITS:
        st.write("- " + line)
    st.caption("처음 보는 사람에게 안내를 보여 주고, 앱 숫자를 볼 때 무엇을 조심해야 하는지 자기 말로 설명해 달라고 하세요.")
with st.expander("입력과 개인정보 처리 (표 13.6)"):
    st.write("**꼭 필요한 입력:** 대여소 이름 검색은 선택 사항이다. 이름·연락처 같은 개인정보는 필요 없다.")
    st.write("**입력이 가는 곳:** 검색어는 앱을 실행하는 Streamlit 서버로 전송되어 검색에 쓰인다. 대여소 자료는 앱 서버가 서울시 API에서 받으며, 검색어 자체는 API에 보내지 않는다.")
    st.write("**저장 여부:** 앱 코드는 검색어를 파일이나 데이터베이스에 영구 저장하지 않는다. 다만 배포 플랫폼의 서버 처리·로그 보관은 Streamlit 정책을 따른다. 대여소 API 응답은 앱 서버에서 60초 동안 캐시한다.")
    st.write("**사람에 대한 판정:** 사람을 평가하지 않는다. 공개된 대여소별 자전거 현황만 표시한다.")
    st.caption("배포 앱에서는 검색어가 Streamlit 서버로 전송된다. 검색 칸에는 개인정보를 입력하지 않는다.")
