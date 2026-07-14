import streamlit as st
import os
import requests
import re
import pandas as pd
import matplotlib.pyplot as plt
from wordcloud import WordCloud
from googleapiclient.discovery import build

# --- 페이지 기본 설정 ---
st.set_page_config(page_title="유튜브 댓글 분석기", page_icon="☁️", layout="wide")

# --- 한국어 폰트 자동 다운로드 설정 ---
# 기존에 잘못 다운받아진 파일을 피하기 위해 파일명을 v2로 변경
FONT_PATH = "NanumGothic_v2.ttf" 
# 확실하게 다운로드되는 네이버 공식 웹폰트 링크로 변경
FONT_URL = "https://hangeul.pstatic.net/hangeul_static/webfont/NanumGothic/NanumGothic.ttf"

@st.cache_resource
def load_font():
    if not os.path.exists(FONT_PATH):
        response = requests.get(FONT_URL)
        with open(FONT_PATH, "wb") as f:
            f.write(response.content)
    return FONT_PATH

font_path = load_font()

# --- 유튜브 API 설정 ---
# 스트림릿 클라우드 Secrets에서 키를 가져옴
try:
    API_KEY = st.secrets["YOUTUBE_API_KEY"]
except KeyError:
    st.error("⚠️ Streamlit Cloud의 Secrets에 'YOUTUBE_API_KEY'를 설정해주세요!")
    st.stop()

youtube = build('youtube', 'v3', developerKey=API_KEY)

# --- URL에서 비디오 ID 추출 함수 ---
def get_video_id(url):
    if "youtu.be/" in url:
        return url.split("youtu.be/")[1].split("?")[0]
    elif "v=" in url:
        return url.split("v=")[1].split("&")[0]
    return None

# --- 댓글 가져오기 함수 ---
def get_comments(video_id, max_results=100):
    comments = []
    try:
        request = youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=max_results,
            textFormat="plainText"
        )
        response = request.execute()

        for item in response['items']:
            comment = item['snippet']['topLevelComment']['snippet']['textDisplay']
            comments.append(comment)
            
    except Exception as e:
        st.error(f"댓글을 가져오는 중 오류가 발생했습니다: {e}")
        
    return comments

# --- 텍스트 전처리 함수 ---
def clean_text(text):
    # 특수문자, ㅋㅋ, ㅎㅎ 등 무의미한 자음/모음 제거
    text = re.sub(r'[^가-힣a-zA-Z0-9\s]', ' ', text)
    text = re.sub(r'[ㄱ-ㅎㅏ-ㅣ]+', ' ', text)
    
    # 단어 단위로 분리하고 길이가 2 이상인 단어만 추출 (간단한 형태소 분석 대체)
    words = text.split()
    cleaned_words = [word for word in words if len(word) > 1]
    return " ".join(cleaned_words)

# --- 메인 UI ---
st.title("☁️ 유튜브 댓글 워드클라우드 분석기")
st.markdown("유튜브 영상 URL을 입력하면, 댓글을 분석해 가장 많이 언급된 키워드를 멋진 워드클라우드로 만들어줍니다.")

# 사용자 입력
video_url = st.text_input("유튜브 영상 URL을 입력하세요:", placeholder="https://www.youtube.com/watch?v=...")
analyze_button = st.button("댓글 분석하기", type="primary")

if analyze_button and video_url:
    video_id = get_video_id(video_url)
    
    if not video_id:
        st.warning("유효한 유튜브 URL이 아닙니다. 다시 확인해주세요.")
    else:
        with st.spinner("유튜브 댓글을 수집하고 분석하는 중입니다... ⏳"):
            # 1. 댓글 수집
            comments = get_comments(video_id, max_results=100) # 더 많이 원하면 숫자 변경
            
            if comments:
                st.success(f"성공적으로 {len(comments)}개의 댓글을 가져왔습니다!")
                
                # 2. 텍스트 병합 및 전처리
                all_text = " ".join(comments)
                cleaned_text = clean_text(all_text)
                
                if not cleaned_text.strip():
                    st.warning("분석할 만한 의미 있는 텍스트가 부족합니다.")
                else:
                    st.markdown("### 🎨 댓글 워드클라우드")
                    
                    # 3. 워드클라우드 생성 (디자인 커스텀)
                    wc = WordCloud(
                        font_path=font_path,
                        width=1000, 
                        height=500,
                        background_color='#1E1E1E', # 세련된 다크 그레이 배경
                        colormap='magma',          # 화려하고 대비가 강한 컬러맵
                        max_words=150,
                        contour_width=3,
                        contour_color='steelblue',
                        prefer_horizontal=0.8
                    ).generate(cleaned_text)
                    
                    # 4. 화면에 그리기
                    fig, ax = plt.subplots(figsize=(12, 6), facecolor='#1E1E1E')
                    ax.imshow(wc, interpolation='bilinear')
                    ax.axis('off') # 축 숨기기
                    fig.tight_layout(pad=0)
                    
                    # 스트림릿에 이미지로 출력
                    st.pyplot(fig)
                    
                    # 5. 원본 댓글 데이터 확인 (옵션)
                    with st.expander("수집된 원본 댓글 데이터 보기 📊"):
                        df = pd.DataFrame(comments, columns=["댓글 내용"])
                        st.dataframe(df, use_container_width=True)
