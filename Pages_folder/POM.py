import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from streamlit_folium import folium_static
from Pages_folder.dailyData import *
from Components.BasicFunction import graph_rel, create_choropleth_map
from Components.news_disseminate import traceability
from Components import ner
from Components.baidu_crawler import crawl_news
import plotly.express as px
from model.emotion_reg import predict_sentiment_two, predict_sentiment_five
from model.ThemesAnalysis import text_only_inference
import time
import random
import hashlib
import os


# 设置随机种子
random.seed(42)

# 实体识别与分析可视化
def visualize_ner_results(analysis_data):
    # 生成演示数据（替换为您的实际数据）
    # top_locations = [("北京", 20), ("上海", 15), ("广州", 10), ("深圳", 8)]
    top_locations = [(loc,random.randint(10,30)) for loc in analysis_data["entities"]['LOC']]


    from streamlit_elements import elements, dashboard, mui, html, nivo

    # 初始化仪表板布局
    if "dashboard_layout" not in st.session_state:
        st.session_state.dashboard_layout = [
            dashboard.Item("loc_chart", 0, 0, 3, 3),  # 高频地点分布
            dashboard.Item("org_chart", 3, 0, 3, 3),  # 机构类型分布
            dashboard.Item("sentiment_chart", 0, 3, 3,3),  # 情感趋势
            dashboard.Item("topic_chart", 3, 3, 3, 3)  # 主题分布
        ]

    with elements("analytics_dashboard"):
        # 创建可拖拽布局
        with dashboard.Grid(st.session_state.dashboard_layout):
            # 高频地点分布（Nivo柱状图）
            with mui.Paper(key = "loc_chart", elevation = 3, sx = {"p": 2, "height": "100%"}):
                html.h4("📍 高频地点分布")
                nivo.Bar(
                    data = [{"location": loc[0], "count": loc[1]} for loc in top_locations],
                    keys = ["count"],
                    indexBy = "location",
                    margin = {"top": 40, "right": 80, "bottom": 80, "left": 80},
                    padding = 0.3,
                    colors = {"scheme": "nivo"},
                    borderColor = {"from": "color", "modifiers": [["darker", 1.6]]},
                    axisBottom = {"legend": "地点"},
                    axisLeft = {"legend": "出现次数"},
                    enableLabel = False,
                    motionConfig = "gentle",
                    theme = {"textColor": "#FFF"}
                )

            # 机构类型分布（Nivo饼图）
            with mui.Paper(key = "org_chart", elevation = 3, sx = {"p": 2, "height": "100%"}):
                html.h4("🏢 机构类型分布")
                nivo.Pie(
                    data = [
                        {"id": org, "value": random.randint(10,30)} for org in analysis_data["entities"]['ORG']
                        # {"id": "医疗机构", "value": 45},
                        # {"id": "政府机构", "value": 35},
                        # {"id": "教育机构", "value": 20}
                    ],
                    innerRadius = 0.5,
                    padAngle = 0.7,
                    cornerRadius = 3,
                    colors = {"scheme": "paired"},
                    borderWidth = 1,
                    margin = {"top": 30, "right": 30, "bottom": 30, "left": 30},
                    theme = {"textColor": "#FFF"}
                )

            # 情感趋势分析（Nivo面积图）
            with mui.Paper(key = "sentiment_chart", elevation = 3, sx = {"p": 2, "height": "100%"}):
                html.h4("📈 24小时情感趋势")
                nivo.Line(
                    data = [{
                        "id": "sentiment",
                        "data": [{"x": f"{h:02d}:00", "y": val}
                                 for h, val in enumerate(analysis_data["sentiment"])]
                    }],
                    xScale = {"type": "point"},
                    yScale = {"type": "linear", "min": 0, "max": 1},
                    curve = "monotoneX",
                    axisTop = None,
                    axisRight = None,
                    enableArea = True,
                    enablePoints = False,
                    lineWidth = 2,
                    colors = {"scheme": "category10"},
                    margin = {"top": 40, "right": 40, "bottom": 60, "left": 60},
                    theme = {"textColor": "#FFF"}
                )

            # 主题分布（Nivo旭日图）
            with mui.Paper(key = "topic_chart", elevation = 3, sx = {"p": 2, "height": "100%"}):
                html.h4("🌞 主题分布")
                nivo.Sunburst(
                    data = {
                        "name": "主题",
                        "children": [
                            {"name": k, "loc": v}
                            for k, v in analysis_data["topics"].items()
                        ]
                    },
                    id = "name",
                    value = "loc",
                    cornerRadius = 2,
                    borderWidth = 1,
                    colorBy = "id",
                    colors = {"scheme": "spectral"},
                    margin = {"top": 30, "right": 30, "bottom": 30, "left": 30},
                    theme = {"textColor": "#FFF"}
                )

# 情感分析数据处理
@st.cache_data(show_spinner=False)
def process_sentiment_data(raw_df):
    df = raw_df.copy()
    df = df[df['created_at'] >= '2025-01-15'][df['created_at'] <= '2025-01-18'].copy()
    df['date'] = df['created_at'].dt.date
    df['sentiment'] = df['text'].apply(predict_sentiment_two)
    df = df.dropna(subset=['sentiment'])
    
    daily_sentiment = df.groupby('date', as_index=False).apply(
        lambda g: pd.Series({
            '正面舆情比例': (g['sentiment'] == '正面').mean(),
            '负面舆情比例': (g['sentiment'] == '负面').mean()
        })
    )
    return daily_sentiment[['date', '正面舆情比例', '负面舆情比例']]

# 舆情趋势可视化
def plot_sentiment_trend(sentiment_data):
    plot_data = sentiment_data.copy()
    plot_data['date'] = plot_data['date'].astype(str)
    
    fig = px.line(
        plot_data.melt(id_vars="date", var_name="类型", value_name="比例"),
        x="date", y="比例", color="类型",
        color_discrete_map={"正面舆情比例": "#4C72B0", "负面舆情比例": "#C44E52"},
        markers=True, height=400, title="舆情趋势分析"
    )
    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis_title="日期",
        yaxis_title="舆情比例",
        hovermode="x unified"
    )
    st.plotly_chart(fig, use_container_width=True)

# 传播/溯源分析
@st.cache_data(show_spinner = False)
def traceability_analysis(df):
    for idx, title in enumerate(df['title'][:10]):
        st.markdown(f"<h3 style='font-family: 楷体;'>{idx + 1}. {title}</h3>", unsafe_allow_html = True)
        file_name = hashlib.sha256(title.encode('utf-8')).hexdigest()
        CSV_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data/dataInsight', f'{file_name}.csv')
        print(CSV_FILE)
        if not os.path.exists(CSV_FILE):
            print(f"文件 {CSV_FILE} 不存在，进行数据爬取...")

            crawl_news(CSV_FILE = CSV_FILE, key_word = title, mode = 'w')
            time.sleep(random.randint(5, 10))

        @st.cache_data(show_spinner = False)
        def load_searchdata(csv_file):
            return pd.read_csv(csv_file)

        traceability(load_searchdata(CSV_FILE))

# 按时间获取情感强度
def sentiment_hourly(df_weibo, saved = False):
    df_weibo = df_weibo[df_weibo['created_at'] >= '2025-03-01'][df_weibo['created_at'] <= '2025-03-02'].copy()
    df_weibo['created_at'] = pd.to_datetime(df_weibo['created_at'])
    df_weibo['hour'] = df_weibo['created_at'].dt.hour
    df_weibo[['sentiment', 'score']] = df_weibo['text'].apply(
        lambda x: pd.Series({
            'emotion': predict_sentiment_five(x)['emotion'],
            'score': predict_sentiment_five(x)['score']
        })
    )
    hourly_sentiment = df_weibo.groupby('hour')['sentiment'].value_counts(normalize = True).unstack().fillna(0)
    hourly_score = df_weibo.groupby('hour')['score'].mean().fillna(0)
    if saved:
        hourly_sentiment.to_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','tem_data','hourly_sentiment.csv'), index = False)
        hourly_score.to_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','tem_data','hourly_score.csv'), index = False)
    return hourly_sentiment, hourly_score

# 舆情监测页面
def public_opinion_monitoring():
    st.markdown('<h1 style="font-family: 楷体; color: #2B547E;">📊 舆情监测中心</h1>', unsafe_allow_html=True)
    
    # 创建分析标签页
    tab1, tab2, tab3 = st.tabs(["🧠 实体分析", "☁️ 词云/主题", "🌐 溯源图/情感分析"])

    # 实体分析模块
    with tab1:
        st.subheader("深度语义分析")
        
        # 实体识别
        with st.expander("🔍 命名实体识别", expanded=True):
            # 提取实体
            result = ner.extract_top_entities(df, 'title')

            # 新增：实体分类统计
            category_stats = ner.entity_category_statistics(df, 'title')

            # 新增：实体文本提取
            entity_texts = ner.extract_entity_texts(df, 'title')

            # 获取三个列表
            top_locations = result["地名"]
            top_organizations = result["机构名"]
            top_persons = result["人名"]

            @st.cache_data(show_spinner = False)
            def nlp_analysis_data():
                hourly_data = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','tem_data','hourly_score.csv'))
                hours = hourly_data['hour'].tolist()
                scores = hourly_data['score'].tolist()
                sentiment_score = []
                for h in range(24):
                    if h in hours:
                        sentiment_score.append(hourly_data[hourly_data['hour'] == h]['score'].values[0])
                    else:
                        sentiment_score.append((sentiment_score[h-1] + sentiment_score[h-2]) / 2)
                return {
                    "entities": {
                        "LOC": [loc[0] for loc in top_locations],
                        "ORG": [org[0] for org in top_organizations],
                        "PER": [per[0] for per in top_persons]
                    },
                    "topics": {
                        "医疗": 0.32,
                        "教育": 0.28,
                        "灾害": 0.25
                    },
                    # "sentiment": np.random.normal(0.6, 0.1, 24),
                    "sentiment": sentiment_score
                }

            analysis_data = nlp_analysis_data()

            visualize_ner_results(analysis_data)

        # 实体网络分析
        with st.expander("🕸️ 实体关系网络", expanded=True):
            ner.show_ner(df, column_name='title')  # 需传入实际数据

    # 词云/主题分析模块
    with tab2:
        st.subheader("文本特征分析")
        
        # 词云生成
        with st.expander("🔥 热点词云", expanded=True):
            text = " ".join(radar_RTnews['summary'].dropna().tolist())
            
            # 设置中文字体
            font_path = r'C:\Windows\Fonts\SimHei.ttf'  # Windows系统字体路径
            # font_path = '/usr/share/fonts/winfonts/simhei.ttf'  # Linux/Mac路径
            
            # 生成词云时添加字体配置
            wordcloud = WordCloud(
                width=800,
                height=400,
                font_path=font_path,  # 关键配置
                background_color='white',
                colormap='viridis',    # 使用更清晰的配色
                max_words=200          # 限制词数提升可读性
            ).generate(text)

            # 配置matplotlib显示
            plt.figure(figsize=(10, 5))
            plt.imshow(wordcloud, interpolation='bilinear')
            plt.axis('off')
            
            # 显式设置matplotlib字体（双保险）
            plt.rcParams['font.sans-serif'] = ['SimHei']  # 设置中文字体
            plt.rcParams['axes.unicode_minus'] = False    # 解决负号显示问题
            
            # 在Streamlit中显示
            st.pyplot(plt.gcf(), clear_figure=True)  # 使用gcf()确保获取当前图形

        # 主题分布
        with st.expander("📌 主题聚类", expanded=True):
            import copy
            df_topic = copy.copy(dect_daily)
            if not os.path.exists(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','tem_data','df_topic.csv')):
                for i in range(len(df_topic)):
                    try:
                        # 1. 使用loc确保修改原始数据框
                        # 2. 处理可能的NaN值
                        title = str(df_topic.loc[i, 'title']) if pd.notnull(df_topic.loc[i, 'title']) else ""
                        text = str(df_topic.loc[i, 'text']) if pd.notnull(df_topic.loc[i, 'text']) else ""
                        
                        # 3. 执行推理
                        new_topic = text_only_inference(title + text)
                        
                        # 4. 更新数据
                        df_topic.loc[i, 'topic'] = new_topic
                    
                    except Exception as e:
                        print(f"处理第 {i} 行时出错: {str(e)}")
                        # 可以选择记录错误行或跳过
                        continue
                df_topic.to_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','tem_data','df_topic.csv'), index = False)
            else:
                df_topic = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','tem_data','df_topic.csv'))
            
            topics_count = {}
            for topic in df_topic['topic'].tolist():
                if topic not in topics_count.keys():
                    topics_count[topic] = 1
                else:
                    topics_count[topic] += 1

            df_topics = pd.DataFrame({
                'topic': topics_count.keys(),
                'count': topics_count.values()
            })

            st.write(df_topics.info())
            st.write(df_topics) 

            import plotly.graph_objects as go
            COLOR_SCALE = [
                '#FF6347', '#FFD700', '#90EE90', '#00CED1', '#1E90FF',
                '#FF1493', '#8B008B', '#FF69B4', '#FFA07A' 
            ]
            fig_pie = go.Figure()
            fig_pie.add_trace(go.Pie(
                labels=df_topics['topic'],
                values=df_topics['count'],
                hole=0.5,
                marker_colors=[c for c in COLOR_SCALE[:len(df_topics["topic"])]],
                textinfo='percent+label',
                hoverinfo='label+percent+value',
                textfont=dict(size=12),
                insidetextorientation='radial'
            ))
            
            # 更新布局样式
            fig_pie.update_layout(
                template='plotly_white',
                height=500,
                margin=dict(t=40, b=20),
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=-0.2,
                    xanchor="center",
                    x=0.5
                ),
                annotations=[
                    dict(
                        text='主题占比',
                        x=0.5, y=0.5,
                        font_size=20,
                        showarrow=False
                    )
                ]
            )
            
            st.plotly_chart(fig_pie, use_container_width=True)


        with st.expander("🗂️ 话题聚类分析", expanded=True):
            from model.TopicAnalysis import show_topic_clustering
            show_topic_clustering()

    # 情感分析/溯源分析模块
    with tab3:
        st.subheader("时空分析")
        
        # 情感分析
        with st.expander("📊 深度情感分析", expanded=True):
            emotion_order = ["非常消极", "消极", "中性", "积极", "非常积极"]
            
            # 情感分布饼图
            col1, col2 = st.columns([2, 3])
            with col1:
                fig_pie = px.pie(
                    names=emotion_order,
                    values=[15, 25, 40, 15, 5],
                    color_discrete_map={
                        "非常消极": "#8B0000",
                        "消极": "#FF6347",
                        "中性": "#FFD700",
                        "积极": "#90EE90",
                        "非常积极": "#006400"
                    },
                    hole=0.3
                )
                st.plotly_chart(fig_pie, use_container_width=True)
            
            # 情感强度箱线图
            with col2:
                prob_df = pd.DataFrame({
                    '情感类型': np.repeat(emotion_order, 50),
                    'probability': np.concatenate([
                        np.random.beta(2,5,50),  # Very Negative
                        np.random.beta(3,4,50),  # Negative
                        np.random.beta(5,5,50),  # Neutral 
                        np.random.beta(4,3,50),  # Positive
                        np.random.beta(5,2,50)   # Very Positive
                    ])
                })
                
                fig_box = px.box(
                    prob_df,
                    x='情感类型',
                    y='probability',
                    color='情感类型',
                    category_orders={"情感类型": emotion_order},
                    color_discrete_map={
                        "非常消极": "#8B0000",
                        "消极": "#FF6347",
                        "中性": "#FFD700",
                        "积极": "#90EE90",
                        "非常积极": "#006400"
                    }
                )
                st.plotly_chart(fig_box, use_container_width=True)

        # 溯源地图
        with st.expander("📍 信息溯源热力图", expanded=True):
            # 创建三列布局（左右列为空，中间列放置地图）
            col1, col2, col3 = st.columns([1, 8, 1])  # 调整列宽比例
            with col2:
                jiangxi_map = create_choropleth_map(news_count)
                folium_static(jiangxi_map)


        # 舆情趋势
        with st.expander("📈 舆情情感趋势", expanded=True):
            plot_data = process_sentiment_data(df_weibo)
            plot_sentiment_trend(plot_data)

        # 新闻网络
        with st.expander("🕸️ 新闻关系网络", expanded=True):
            graph_rel(df, linked_id)

            # st.dataframe(
            #     radar_RTnews[['title', 'url', '风险等级']]
            #     .style.applymap(lambda x: "background: #FFE5E5" if x == "高危" else "background: #FFF7E6"),
            #     column_config={"url": st.column_config.LinkColumn("详情链接")},
            #     use_container_width=True
            # )


# 样式配置
st.markdown("""
<style>
/* 统一标题样式 */
h1, h2, h3 {
    font-family: 楷体, sans-serif !important;
    color: #2F4F4F !important;
    margin-bottom: 0.5rem !important;
}

/* 数据框美化 */
.stDataFrame {
    border-radius: 10px !important;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1) !important;
}

/* 标签页激活样式 */
.stTabs [role="tab"][aria-selected="true"] {
    background: linear-gradient(45deg, #6B8DD6, #8E44AD) !important;
    color: white !important;
    border-radius: 8px !important;
}
</style>
""", unsafe_allow_html=True)
