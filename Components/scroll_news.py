from streamlit_elements import html,mui
import streamlit as st

# ====== 配置参数 ======
SCROLL_SPEED = 50  # 滚动速度（像素/秒），越大越快
CONTAINER_HEIGHT = 450  # 容器高度（像素）
NEWS_ITEM_HEIGHT = 90  # 每条新闻高度（像素）


# ====== 垂直滚动核心代码 ======
def vertical_scroll_box(news_items):
    """创建垂直滚动容器"""
    total_height = len(news_items) * NEWS_ITEM_HEIGHT
    animation_duration = total_height / SCROLL_SPEED  # 计算动画时间

    st.markdown(f"""
    <style>
    @keyframes scroll {{
        0% {{ transform: translateY(0); }}
        100% {{ transform: translateY(-{total_height}px); }}
    }}

    .scroll-container {{
        height: {CONTAINER_HEIGHT}px;
        overflow: hidden;
        position: relative;
        background: #f8f9fa;
        border-radius: 8px;
        padding: 10px;
    }}

    .scroll-content {{
        animation: scroll {animation_duration}s linear infinite;
        position: absolute;
        width: 100%;
    }}

    .scroll-item {{
        height: {NEWS_ITEM_HEIGHT}px;
        padding: 10px;
        margin: 5px 0;
        background: white;
        border-radius: 6px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        display: flex;
        align-items: center;
    }}

    /* 鼠标悬停暂停动画 */
    .scroll-container:hover .scroll-content {{
        animation-play-state: paused;
    }}
    </style>

    <div class="scroll-container">
        <div class="scroll-content">
            {"".join([
        f'<div class="scroll-item">📰 {item}</div>' for item in news_items * 2
    ])}
        </div>
    </div>
    """, unsafe_allow_html = True)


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
        df (pd.DataFrame): 包含风险等级和标题的DataFrame
        showItem (str): 显示的风险等级，可选值为'all', 'high', 'medium', 'low', 'none'
    """
    # 样式配置参数
    STYLE_CONFIG = {
        'container_height': 350,  # 容器高度
        'item_height': 36,  # 单行高度
        'scroll_speed': 24,  # 滚动速度(像素/秒)
        'risk_colors': {  # 风险等级配色
            '高危': '#ff4d4f',
            '中危': '#fa8c16',
            '低危': '#52c41a',
            '无风险': '#8c8c8c'
        },
        'font_sizes': {  # 字号配置
            'title': 14,
            'tag': 12,
            'time': 12
        }
    }

    # 过滤数据
    risk_mapping = {
        'high': '高危',
        'medium': '中危',
        'low': '低危',
        'none': '无风险'
    }
    _df = df if showItem == 'all' else df[df['风险等级'] == risk_mapping[showItem]]

    # 生成滚动项
    items = [
        f'''<div class="scroll-item">
            <span class="risk-tag" style="background:{STYLE_CONFIG['risk_colors'][row['风险等级']]}">
                {row["风险等级"]}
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
            {' '.join(items * 2)}  <!-- 复制内容实现无缝滚动 -->
        </div>
    </div>
    """, unsafe_allow_html = True)
