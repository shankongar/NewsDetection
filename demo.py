# -*- coding: utf-8 -*-
import streamlit as st
import datetime

st.set_page_config(
    page_title = "NewsGuard",
    layout = "wide",
    page_icon = "🛡️",
    initial_sidebar_state = "expanded"  # 确保侧边栏默认展开
)


from Pages_folder.home import *

# 初始化会话状态
if 'total_tasks' not in st.session_state:
    st.session_state.total_tasks = 0  # 初始化任务数量为0
    st.session_state.confidence = 0  # 初始化置信度为0
    st.session_state.last_update = datetime.datetime.now()  # 初始化上次更新时间为当前时间

st.session_state.total_tasks = len(dect_daily) + len(df_daily) + len(df_weibo_daily) + len(df)  # 目标检测数量
st.session_state.confidence = (st.session_state.total_tasks - len(df)) / st.session_state.total_tasks  # 计算置信度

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

        /* 卡片样式 */
        .card {
            border: 1px solid #e6e6e6 !important;
            border-radius: 15px !important;
            padding: 20px !important;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1) !important;
            transition: all 0.3s ease !important;
            background: white !important;
        }

        .card:hover {
            transform: translateY(-3px) !important;
            box-shadow: 0 6px 12px rgba(0,0,0,0.15) !important;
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
        /* 选择框优化 */
        .stSelectbox [role="button"] {
            transition: all 0.3s ease;
            border: 1px solid #00BFFF !important;
            border-radius: 8px !important;
        }

        .stSelectbox [role="button"]:hover {
            background-color: #E6F7FF !important;
            transform: scale(1.02);
        }
    </style>
""", unsafe_allow_html = True)

# 侧边栏设置
with st.sidebar:
    # 主标题
    st.markdown("""
        <div style='
            font-size:2.5rem;
            font-family: "KaiTi", cursive;
            color:#00BFFF;
            margin:0 0 2rem 0;
            border-bottom:2px solid #00BFFF;
            padding-top:-2.5rem;
            padding-bottom:0.5rem'>
            赣舆智鉴
        </div>
    """, unsafe_allow_html=True)

    # 功能导航
    st.markdown("<h2 style='margin-bottom: 1rem; font-family:楷体;'>📌 功能导航</h2>", unsafe_allow_html=True)
    page = st.selectbox(
        "选择页面",
        ["首页", "新闻检测", "舆情监测"],
        index=0
    )
    st.markdown("---")

    # 今日数据统计
    st.subheader("📊 今日检测统计")
    st.metric("总检测数", f"{st.session_state.total_tasks}")
    st.metric("平均置信度", f'{round(st.session_state.confidence*100,2)}%')
    st.markdown("---")

    # 动态时间显示
    time_placeholder = st.empty()
    if (datetime.datetime.now() - st.session_state.last_update).seconds > 30:
        st.session_state.last_update = datetime.datetime.now()
        st.rerun()

    time_placeholder.markdown(f"""
        <div style='margin-top:2rem;'>
            <p style='font-size:14px; color:#666; font-family:KaiTi;'>
            🕒 系统时间：{st.session_state.last_update.strftime('%Y-%m-%d %H:%M')}
            </p>
            <p style='font-size:12px; color:#999; font-family:KaiTi;'>
            © 2025 赣舆智鉴
            </p>
        </div>
    """, unsafe_allow_html=True)

# 页面逻辑
if page == "首页":
    page_home()

elif page == "新闻检测":
    from Pages_folder.NewsDetecion import page_dect
    page_dect()
    
elif page == "舆情监测":
    from Pages_folder.POM import public_opinion_monitoring
    public_opinion_monitoring()