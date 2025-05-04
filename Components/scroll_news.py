from streamlit_elements import html,mui
import streamlit as st

# ====== 配置参数 ======
SCROLL_SPEED = 50  # 滚动速度（像素/秒），越大越快
CONTAINER_HEIGHT = 450  # 容器高度（像素）
NEWS_ITEM_HEIGHT = 90  # 每条新闻高度（像素）


# ====== 垂直滚动核心代码 ======
def vertical_scroll_box(news_items, urls):
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Ma+Shan+Zheng&display=swap');
    </style>
    """, unsafe_allow_html=True)
    
    link_style = """
        <style>
        .news-link {
            color: #34495e;
            text-decoration: none;
            flex-grow: 1;
            margin: 0 12px;
            transition: color 0.3s ease;
        }
        .news-link:hover {
            color: #3498db;
            text-decoration: underline;
        }
        </style>
    """
    st.markdown(link_style, unsafe_allow_html=True)

    st.markdown('<h2 style="font-family: 楷体; color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 8px;">📰 实时新闻速递</h2>', 
                unsafe_allow_html=True)
    
    total_height = len(news_items) * NEWS_ITEM_HEIGHT
    animation_duration = total_height / SCROLL_SPEED

    st.markdown(f"""
    <style>
    @keyframes smooth-scroll {{
        0% {{ transform: translateY(0); }}
        100% {{ transform: translateY(-{total_height}px); }}
    }}

    .enhanced-scroll-container {{
        height: {CONTAINER_HEIGHT}px;
        overflow: hidden;
        position: relative;
        background: linear-gradient(145deg, #f8f9fa 0%, #e9ecef 100%);
        border-radius: 12px;
        box-shadow: 0 8px 30px rgba(0,0,0,0.12);
        border: 1px solid rgba(255,255,255,0.2);
        backdrop-filter: blur(8px);
    }}

    .dynamic-scroll-content {{
        animation: smooth-scroll {animation_duration}s linear infinite;
        position: absolute;
        width: calc(100% - 20px);
        padding: 10px;
    }}

    .premium-news-card {{
        height: {NEWS_ITEM_HEIGHT}px;
        padding: 15px;
        margin: 10px 0;
        background: rgba(255,255,255,0.95);
        border-radius: 8px;
        box-shadow: 0 3px 8px rgba(0,0,0,0.08);
        display: flex;
        align-items: center;
        position: relative;
        overflow: hidden;
        transition: all 0.4s cubic-bezier(0.25, 0.46, 0.45, 0.94) !important;
        cursor: pointer;
    }}

    .premium-news-card::before {{
        content: "";
        position: absolute;
        left: 0;
        top: 0;
        height: 100%;
        width: 4px;
        background: linear-gradient(180deg, #3498db 0%, #9b59b6 100%);
        opacity: 0;
        transition: opacity 0.3s;
    }}

    .premium-news-card:hover {{
        transform: translateY(-5px) scale(1.02);
        box-shadow: 0 12px 24px rgba(52, 152, 219, 0.25);
    }}

    .premium-news-card:hover::before {{
        opacity: 1;
    }}

    .news-content {{
        font-family: 'Ma Shan Zheng', cursive;
        font-size: 16px;
        color: #34495e;
        display: flex;
        align-items: center;
        gap: 12px;
    }}

    .news-badge {{
        background: linear-gradient(45deg, #3498db, #9b59b6);
        color: white;
        padding: 0;  /* 去除内边距 */
        width: 80px;  /* 固定宽度 */
        height: 28px;  /* 固定高度 */
        border-radius: 20px;
        font-size: 13px;
        font-weight: bold;
        display: inline-flex;  /* 改为行内弹性盒子 */
        align-items: center;
        justify-content: center;  /* 内容居中 */
        white-space: nowrap;  /* 强制不换行 */
        flex-shrink: 0;  /* 禁止收缩 */
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }}

    .scroll-container:hover .dynamic-scroll-content {{
        animation-play-state: paused;
    }}

    .timestamp {{
        font-size: 12px;
        color: #95a5a6;
        margin-left: auto;
    }}
    
    .news-content {{
        width: 100%; 
    }}

    /* 链接下划线动画 */
    .news-link::after {{
        content: '';
        display: block;
        width: 0;
        height: 2px;
        background: #3498db;
        transition: width 0.3s ease;
        position: relative;
        bottom: -2px;
    }}

    .news-link:hover::after {{
        width: 100%;
    }}

    /* 时间戳动态效果 */
    .timestamp {{
        transition: transform 0.3s ease;
    }}

    .premium-news-card:hover .timestamp {{
        transform: translateX(5px);
        color: #e74c3c;
    }}

    /* 图标跳动效果 */
    .premium-news-card:hover .news-link::before {{
        animation: bounce 0.5s ease;
    }}

    @keyframes bounce {{
        0%, 100% {{ transform: translateY(0); }}
        50% {{ transform: translateY(-3px); }}
    }}
    </style>

    <div class="enhanced-scroll-container">
        <div class="dynamic-scroll-content">
            {"".join([
                f'''<div class="premium-news-card">
                    <div class="news-content">
                        <div class="news-badge">最新消息</div>
                        <a href="{url}" target="_blank" class="news-link">📰 {item}</a>
                        <div class="timestamp"></div>
                    </div>
                </div>''' 
                for item, url in zip(news_items * 2, urls)
            ])}
        </div>
    </div>
    """, unsafe_allow_html=True)

# 配置参数
ITEM_HEIGHT = 90  # 单条项目高度(px)
RISK_COLORS = {  # 风险等级配色
    "高危": "#ff4b4b",
    "中危": "#ffa500",
    "低危": "#00ff00",
    "无风险": "#0000ff"
}


def risk_scroll_banner(df, showItem = 'all'):
    """
    风险等级滚动播报组件（美化版）
    parameters:
        df (pd.DataFrame): 包含title, risk_level, ctime列的DataFrame
        showItem (str): 显示的风险等级，可选值为'all', 'high', 'medium', 'low', 'none'
    """
    st.markdown(
        '''
        <h3 style="
            color: #FF0000; 
            background-color: #FFEBEE; 
            padding: 12px;
            border-radius: 8px;
            border-left: 6px solid #FF5252;
            box-shadow: 0 2px 4px rgba(255,82,82,0.2);
            display: flex;
            align-items: center;
            gap: 10px;
            padding-left: 20px;
            padding-top: 20px;
            margin-top: 20px;
            margin-bottom: 20px;
        ">
            <span>📰 高危新闻播报</span>
        </h3>
        ''', 
        unsafe_allow_html=True
    )

    # 样式配置参数
    STYLE_CONFIG = {
        'container_height': 350,  # 容器高度
        'item_height': 70, # 单行高度
        'scroll_speed': 24,  # 滚动速度(像素/秒)
        'risk_colors': {  # 风险等级配色
            '高危': '#ff4d4f',
            '中危': '#fa8c16',
            '低危': '#52c41a',
            '无风险': '#8c8c8c'
        },
        'font_sizes': {  # 字号配置
            'title': 20,
            'tag': 16,
            'time': 14
        }
    }

    # 过滤数据
    risk_mapping = {
        'high': '高危',
        'medium': '中危',
        'low': '低危',
        'none': '无风险'
    }
    _df = df if showItem == 'all' else df[df['risk_level'] == risk_mapping[showItem]]

    # 生成滚动项
    items = [
        f'''<div class="scroll-item">
            <span class="risk-tag" style="background:{STYLE_CONFIG['risk_colors'][row['risk_level']]}">
                {row["risk_level"]}
            </span>
            <span class="title">{row["title"]}</span>
            <span class="time">{row["ctime"]}</span>
        </div>'''
        for _, row in _df.iterrows()
    ]

    # 计算动画参数
    total_items = len(items)
    total_height = total_items * STYLE_CONFIG['item_height']
    animation_duration = total_height / STYLE_CONFIG['scroll_speed']

    # 构建样式表
    st.markdown(f"""
    <style>
    /* 容器样式 */
    .risk-container {{
        height: {STYLE_CONFIG['container_height']}px;
        overflow: hidden;
        position: relative;
        background: linear-gradient(145deg, #ffffff 0%, #f8f9fa 100%);
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08);
        border: 1px solid #f0f0f0;
        transition: all 0.3s ease;
    }}

    /* 悬停效果 */
    .risk-container:hover {{
        box-shadow: 0 6px 16px rgba(0,0,0,0.12);
        transform: translateY(-2px);
    }}

    /* 滚动内容 */
    .risk-content {{
        position: absolute;
        width: 100%;
        padding: 8px 16px;
        animation: risk-scroll {animation_duration}s linear infinite;
    }}

    /* 滚动动画 */
    @keyframes risk-scroll {{
        0% {{ transform: translateY(0); }}
        100% {{ transform: translateY(-{total_height}px); }}
    }}

    /* 滚动项样式 */
    .scroll-item {{
        height: {STYLE_CONFIG['item_height']}px;
        display: flex;
        align-items: center;
        padding: 0 12px;
        border-radius: 6px;
        background: rgba(255,255,255,0.9);
        margin: 4px 0;
        box-shadow: 0 2px 6px rgba(0,0,0,0.04);
        transition: all 0.2s ease;
    }}

    .scroll-item:hover {{
        transform: translateX(8px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.08);
    }}

    /* 风险标签 */
    .risk-tag {{
        font-size: {STYLE_CONFIG['font_sizes']['tag']}px;
        color: white;
        padding: 2px 8px;
        border-radius: 4px;
        margin-right: 12px;
        font-weight: 500;
        min-width: 48px;
        text-align: center;
    }}

    /* 标题样式 */
    .title {{
        font-size: {STYLE_CONFIG['font_sizes']['title']}px;
        color: #333;
        flex-grow: 1;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }}

    /* 时间样式 */
    .time {{
        font-size: {STYLE_CONFIG['font_sizes']['time']}px;
        color: #8c8c8c;
        margin-left: 12px;
        min-width: 80px;
    }}

    /* 悬停暂停 */
    .risk-container:hover .risk-content {{
        animation-play-state: paused;
    }}
    </style>
    """, unsafe_allow_html = True)

    # 渲染组件
    st.markdown(f"""
    <div class="risk-container">
        <div class="risk-content">
            {' '.join(items * 2)}
        </div>
    </div>
    """, unsafe_allow_html = True)
