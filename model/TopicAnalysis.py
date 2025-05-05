import jieba, os
from gensim import corpora, models
import json, io
import pyLDAvis.gensim as gensimvis
from pyLDAvis import save_html
import streamlit as st
from zhipuai import ZhipuAI 
from Components.LLM import api_key

def load_data(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    texts = [item.get("title", "") for item in data]
    texts = [text for text in texts if len(text.strip()) > 10]
    return texts

def preprocess(texts, stopwords_path=os.path.join(os.path.dirname(__file__), 'stopwords/cn_stopwords.txt')):
    with open(stopwords_path, 'r', encoding='utf-8') as f:
        stopwords = set([line.strip() for line in f])
    texts_seg = []
    for text in texts:
        words = jieba.lcut(text)
        words = [word for word in words if word not in stopwords and len(word) > 1]
        texts_seg.append(words)
    return texts_seg

def train_lda(texts_seg, num_topics=5):
    dictionary = corpora.Dictionary(texts_seg)
    corpus = [dictionary.doc2bow(text) for text in texts_seg]
    lda_model = models.LdaModel(
        corpus=corpus,
        id2word=dictionary,
        num_topics=num_topics,
        passes=20,
        alpha='auto',
        eta='auto'
    )
    return lda_model, corpus, dictionary

def generate_topic_explanation(lda_model, api_key):
    # 构造主题关键词提示
    topics = lda_model.show_topics(formatted=False, num_words=5)
    
    # 格式化主题信息
    topic_desc = "\n".join(
        [f"主题 {idx+1} 关键词：" + 
         ", ".join([f"{word}({prob:.2f})" for word, prob in topic]) 
         for idx, (topic_num, topic) in enumerate(topics)]
    )
    
    # 构建领域特定的提示词
    prompt = f"""您是一个辟谣新闻分析专家，请基于以下LDA主题模型分析结果：
{topic_desc}

请完成以下专业分析：
1. 解释每个主题可能涉及的谣言类型（用★标记重点）
2. 分析主题之间的关联性和差异
3. 总结整体分布反映的辟谣特征
要求：用中文分点说明，语言简洁专业，每个主题分析不超过100字"""

    try:
        # 调用智普API
        client = ZhipuAI(api_key=api_key)
        response = client.chat.completions.create(
            model="glm-4-plus",
            messages=[
                {"role": "system", "content": "你是一个擅长分析文本主题的数据科学家，专攻谣言识别领域。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )
        
        if response.choices:
            return response.choices[0].message.content
        return "生成解释失败，请检查模型响应"
    except Exception as e:
        print(f"API调用出错: {e}")
        return f"分析生成失败：{str(e)}"

def show_topic_clustering(path=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'daily_crawl/piyao_latest.json')):
    # 数据加载和处理
    texts = load_data(path)
    texts_seg = preprocess(texts)
    lda_model, corpus, dictionary = train_lda(texts_seg)

    # 可视化呈现
    st.markdown("\n### 📊 主题模型可视化 ")

    # 生成动态文字说明
    st.markdown("### 📝 主题深度分析")
    with st.spinner("正在生成专业分析报告..."):
        explanation = generate_topic_explanation(lda_model, api_key)
        st.markdown(explanation)

    with st.spinner("构建交互式可视化..."):
        vis = gensimvis.prepare(lda_model, corpus, dictionary)
        html_buffer = io.StringIO()
        save_html(vis, html_buffer)
        
        # 添加全屏控制代码
        fullscreen_html = f"""
        <div id="visContainer">
            {html_buffer.getvalue()}
        </div>
        <button onclick="toggleFullscreen()" 
                style="position:fixed;right:20px;bottom:20px;z-index:999;
                    padding:10px;background:#f63366;color:white;border:none;">
            全屏切换
        </button>
        <script>
        function toggleFullscreen() {{
            const elem = document.getElementById('visContainer');
            if (!document.fullscreenElement) {{
                elem.requestFullscreen().catch(err => {{
                    alert(`全屏请求失败: ${{err}}`);
                }});
            }} else {{
                document.exitFullscreen();
            }}
        }}
        </script>
        """
        
        st.components.v1.html(
            fullscreen_html,
            # width=1000,
            height=1000,
            scrolling=True
        )
        html_buffer.close()



if __name__ == "__main__":
    json_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'piyao_all.json')
    show_topic_clustering(json_path)