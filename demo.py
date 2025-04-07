# -*- coding: utf-8 -*-
''''上面的内容请不要删除！！'''
import streamlit as st
import datetime

st.set_page_config(
    page_title = "NewsGuard",
    layout = "wide",
    page_icon = "🛡️",
    initial_sidebar_state = "expanded"  # 确保侧边栏默认展开
)

from pages_data.home import *

# 自定义 CSS 样式，让看板更有质感
st.markdown("""
    <style>
        /* 调整主标题字体 */
        .title {
            font-size: 36px;
            font-family: 楷体;
            font-weight: bold;
            color: #333333;
        }

        /* 实时指标卡片样式 */
        .card {
                border: 1px solid #e6e6e6;
                border-radius: 15px;
                padding: 20px;
                box-shadow: 0 4px 8px rgba(0,0,0,0.1);
                background-color: white;
                margin: 5px 0;
                text-align: center;
            }

        /* 指标标题 */
        .metric-label {
            font-size: 18px;
            font-weight: bold;
            color: #333333;
        }

        /* 让左右两侧模块对齐 */
        .st-emotion-cache-1kyxreq {
            align-items: start;
        }

        .content-box {
        height: 10vh; /* 设置固定高度以匹配另一侧的地图 */
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        }
        .map-container {
            margin-top: 20px;
            height: 10vh; /* 确保地图容器有固定高度 */
        }
        /* 设定特定元素为隶书 */
        .special-font {
        font-family: "LiSu", "隶书", sans-serif;
        text-align: center;
        }
    </style>
""", unsafe_allow_html = True)


# 侧边栏
with st.sidebar:
    # 添加标题到侧边栏顶部
    st.markdown(
        "<h1 class='special-font' style='font-size:36px; text-align:left; font-family: \"KaiTi\", \"楷体\";color:#00BFFF;'>赣舆智鉴</h1>",
        unsafe_allow_html = True)

    st.markdown("<h2 style='margin-bottom: 10px; font-family: \"KaiTi\", \"楷体\", sans-serif;'>📌 功能导航</h2>",
                unsafe_allow_html = True)

    # 不显示pages
    hide_pages_style = """
        <style>
            /* 隐藏自动生成的导航栏 */
            [data-testid="stSidebarNav"] {
                display: none;
            }
        </style>
    """
    st.markdown(hide_pages_style, unsafe_allow_html = True)

    # 页面选择
    page = st.selectbox(
        "选择页面",
        ["主界面", "新闻检测", "江西雷达", "数据洞察"],
        index = 0
    )

    st.markdown("---")  # 分割线

    # 今日检测数据
    st.subheader("📊 今日检测统计")
    st.metric("今日检测数", f"{completed_tasks}/{total_tasks}", delta = f"+{random.randint(1, 5)}")
    st.metric("准确率", f"{random.uniform(85, 99):.2f}%", delta = f"+{random.uniform(0.1, 1.5):.2f}%")

    # 进度条
    st.progress(progress_percentage)

    st.markdown("---")  # 分割线

    # 系统时间
    st.markdown(
        f"<p style='font-size: 14px; color: gray; font-family: \"KaiTi\", \"楷体\", sans-serif;'>🕒 系统时间：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}</p>",
        unsafe_allow_html = True
    )


@st.cache_resource(show_spinner = False)
def render_radar():
    from pages_data.radar import page_radar
    return page_radar()


# 页面逻辑
if page == "主界面":
    page_home()
elif page == "新闻检测":
    from pages_data.newsDetection import page_dect
    page_dect()
elif page == "江西雷达":
    render_radar()
elif page == "数据洞察":
    from pages_data.dataInsights import page_dataInsights
    page_dataInsights()