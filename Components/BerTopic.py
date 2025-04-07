import streamlit as st
import pandas as pd
from bertopic import BERTopic
from sklearn.datasets import fetch_20newsgroups
from umap import UMAP
from hdbscan import HDBSCAN
from sentence_transformers import SentenceTransformer

# 创建 Streamlit 应用
st.title("新闻主题建模分析")
st.markdown("使用BERTopic提取新闻主题并可视化")


# 加载示例数据或上传自定义数据
@st.cache_data
def load_data():
    newsgroups = fetch_20newsgroups(subset = 'all', remove = ('headers', 'footers', 'quotes'))
    df = pd.DataFrame({"text": newsgroups.data, "target": newsgroups.target})
    return df


df = load_data()

# 侧边栏参数设置
st.sidebar.header("模型参数")
top_n_words = st.sidebar.slider("每个主题显示的关键词数量", 3, 10, 5)
nr_topics = st.sidebar.slider("合并相似主题后的主题数量", 5, 50, 20)


# 初始化模型
@st.cache_resource
def create_model():
    # 使用轻量级Sentence Transformer模型
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

    # 配置子模型
    umap_model = UMAP(n_neighbors = 15, n_components = 5, min_dist = 0.0, metric = 'cosine')
    hdbscan_model = HDBSCAN(min_cluster_size = 15,
                            metric = 'euclidean',
                            cluster_selection_method = 'eom',
                            prediction_data = True)

    # 创建BERTopic模型
    topic_model = BERTopic(
        embedding_model = embedding_model,
        umap_model = umap_model,
        hdbscan_model = hdbscan_model,
        top_n_words = top_n_words,
        nr_topics = nr_topics,
        language = "chinese(simplified)"
    )
    return topic_model


topic_model = create_model()

# 运行建模
if st.button("开始分析"):
    with st.spinner('正在分析文档并提取主题...'):
        topics, _ = topic_model.fit_transform(df["text"].tolist())

    st.success("分析完成！")

    # 显示主题信息
    st.subheader("提取的主题列表")
    topic_info = topic_model.get_topic_info()
    st.dataframe(topic_info.head(10))

    # 可视化
    st.subheader("主题可视化")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**主题间距离**")
        fig = topic_model.visualize_topics()
        st.plotly_chart(fig)

    with col2:
        st.markdown("**层次聚类**")
        fig = topic_model.visualize_hierarchy()
        st.plotly_chart(fig)

    st.markdown("**主题关键词**")
    fig = topic_model.visualize_barchart(top_n_topics = 10)
    st.plotly_chart(fig)

# 添加解释说明
st.sidebar.markdown("""
**使用说明：​**
1. 使用默认示例数据（20 Newsgroups数据集）
2. 调整侧边栏参数控制主题数量
3. 点击「开始分析」运行建模
4. 查看下方可视化结果
""")