# -*- coding: utf-8 -*-
from zhipuai import ZhipuAI
from newspaper import Article
import streamlit as st
from Components.BasicFunction import generate_pdf
from Components.news_disseminate import traceability

api_key = "your api key"


def LLM_summary(api_key, text):
    try:
        client = ZhipuAI(api_key = api_key)
        response = client.chat.completions.create(
            model = "glm-4-plus",  # 替换为你希望调用的模型名称
            messages = [
                {"role": "system", "content": "你是一名专业的新闻分析助手。"},
                {"role": "user",
                 "content": "阅读并分析以下新闻内容，根据提供的新闻文本，请对新闻内容进行摘要。只输入摘要内容，除此之外全部不要输出其他内容。\n\n" + text + "\n\n"}
            ],
        )
        if response.choices:
            return response.choices[0].message.content, response.usage.total_tokens
        else:
            print("ask_zhipu 中未找到 choices")
            return ""
    except Exception as e:
        print(f"ask_zhipu 出错: {e}")
        return ""
    except Exception as e:
        print(f"Error in ask_zhipu: {e}")
        return ""


def LLM_analysis(api_key, text):
    try:
        print ("开始调用 LLM_analysis")
        client = ZhipuAI(api_key = api_key)
        print("1")
        
        response = client.chat.completions.create(
            model = "glm-4-plus",  # 替换为你希望调用的模型名称
            messages = [
                {
                    "role": "system",
                    "content": """您是新闻真实性评估专家，需结合以下先验知识进行分析：
            1. 事实核查知识库：比对已知权威数据库（如新华社事实核查平台、腾讯较真等）
            2. 逻辑矛盾检测：识别报道中的时间线冲突、数据矛盾等
            3. 信源可信度评估：评估媒体/作者的权威性（参考《中国媒体融合发展指数报告》）
            4. 情感倾向分析：检测夸张表述、煽动性语言等偏见特征
            5. 跨语言验证：比对多语种权威媒体报道（特别是中文/英文/当地语言版本）
            6. 传播模式分析：检测异常传播路径（如深夜突发、单一信源扩散等）

            请按以下流程分析：
            ① 初步校验：标题与正文一致性、信息要素完整性
            ② 深度分析：信源追踪、数据溯源、多方印证
            ③ 综合判断：概率评估+证据链展示"""
                },
                {
                    "role": "user",
                    "content": f"""请对以下新闻进行真实性评估：
            -------------------------
            {text}
            -------------------------
            请按结构输出：
            【关键证据】
            ✓ 支持证据（至少3项）
            ✗ 可疑点（至少3项） 
            """
                }
            ]
        )
        
        if response.choices:
            return response.choices[0].message.content, response.usage.total_tokens
        else:
            print("ask_zhipu 中未找到 choices")
            return ""
    except Exception as e:
        print(f"ask_zhipu 出错: {e}")
        return ""
    except Exception as e:
        print(f"Error in ask_zhipu: {e}")
        return ""


def LLM_hightlight(api_key, text):
    try:
        client = ZhipuAI(api_key = api_key)
        response = client.chat.completions.create(
            model = "glm-4-plus",
            messages = [
                {"role": "system", "content": "你是一名专业的新闻分析助手。"},
                {"role": "user",
                 "content": "阅读并分析以下新闻内容，根据提供的新闻文本，输出新闻中判断真实性的关键部分。注意，输出部分一定是原文内容，并且输出不要输出其他任何无关内容\n\n" + text + "\n\n"}
            ]
        )
        if response.choices:
            return response.choices[0].message.content, response.usage.total_tokens
        else:
            print("ask_zhipu 中未找到 choices")
            return ""
    except Exception as e:
        print(f"ask_zhipu 出错: {e}")
        return ""
    except Exception as e:
        print(f"Error in ask_zhipu: {e}")
        return ""

def fetch_content(url):
    try:
        article = Article(url, language='zh')  # 指定中文
        article.download()
        article.parse()
        ls = article.text.split('\n')
        content = ''
        for i in ls:
            content += i
        return content
    except Exception as e:
        print(f"Error fetching {url}: {str(e)}")
        return ""


def text_anal(input_text,detector,LLM_analysis1):
    # 创建进度条组件
    progress_bar = st.progress(0)
    status_text = st.empty()
    if LLM_analysis1:
        try:
            # 初始化进度
            progress = 0
            progress_bar.progress(progress)
            status_text.text("🟡 分析流程初始化...")

            # 第一阶段：生成摘要
            status_text.text("🔵 正在生成摘要（1/3）...")
            summary = LLM_summary(api_key = api_key, text = input_text)
            progress += 33
            progress_bar.progress(progress)

            # 第二阶段：生成分析
            status_text.text("🔵 正在深度分析（2/3）...")
            analysis = LLM_analysis(api_key = api_key, text = input_text)
            progress += 33
            progress_bar.progress(progress)

            # 第三阶段：生成高亮
            status_text.text("🔵 正在提取要点（3/3）...")
            highlight = LLM_hightlight(api_key = api_key, text = input_text)
            progress = 100
            progress_bar.progress(progress)
            status_text.text("✅ 分析完成！")

        except Exception as e:
            # 异常处理
            progress_bar.progress(progress, text = f"❌ 分析中断于进度：{progress}%")
            status_text.error(f"发生错误：{str(e)}")
            st.error("""
                ​**可能原因：​**
                1. 网络连接不稳定
                2. API调用频率超限
                3. 输入内容格式异常
                """)
            raise  # 可选：重新抛出异常以便日志记录

        finally:
            # 清理进度条
            import time
            time.sleep(0.5)  # 保留完成状态0.5秒
            progress_bar.empty()
            status_text.empty()

    if LLM_analysis1:
        combined_text = input_text + analysis[0]
    else:
        combined_text = input_text
    # 模型预测新闻真假
    if not input_text.strip():
        st.warning("请输入有效的新闻内容")
    else:
        with st.spinner("分析中..."):
            result = detector.predict(combined_text)

        if result["error"]:
            st.error(f"检测失败：{result['error']}")
        else:
            # 可视化结果
            st.subheader("检测结果")
            label_type = "❌ 虚假新闻" if result["label"] == 1 else "✅ 真实新闻"
            confidence = result["confidence"]

            # 使用新的列变量名避免冲突
            result_col1, result_col2 = st.columns(2)
            with result_col1:
                st.metric(
                    label = "判定结果",
                    value = label_type,
                    # delta = f"{confidence:.2%} 置信度",
                    help = "模型综合判断结果"
                )

            with result_col2:
                st.metric(
                    label = "置信度",  # 指标名称
                    value = f'{confidence * 100:.2f}%',  # 当前值
                    # delta = "+2.4%",  # 变化量（支持数值/字符串）
                    delta_color = "off",  # 颜色模式：normal/off/inverse
                    help = '模型预测结果的可信程度'
                )
                # 添加颜色标识
                real_color = "#28a745" if result["prob_real"] > 0.5 else "#6c757d"  # 绿/灰
                fake_color = "#dc3545" if result["prob_fake"] > 0.5 else "#6c757d"  # 红/灰

                st.progress(
                    result["prob_real"],
                    text = f"真实概率 {result['prob_real']:.2%}"
                    # = "模型判断为真实新闻的可信程度"
                ).container().markdown(
                    f'<style>.stProgress > div > div > div {{background-color: {real_color};}}</style>',
                    unsafe_allow_html = True)

                st.progress(
                    result["prob_fake"],
                    text = f"虚假概率 {result['prob_fake']:.2%}",
                    # help = "模型判断为虚假新闻的可信程度"
                ).container().markdown(
                    f'<style>.stProgress > div > div > div {{background-color: {fake_color};}}</style>',
                    unsafe_allow_html = True)

    # 模拟检测结果
    st.subheader("检测报告")
    col1, col2 = st.columns([3, 1])

    with col1:
        st.metric("综合可信度", f'{confidence * 100:.2f}%',
                  delta = f"{confidence * 100 - 73.86:.2f}%(相对平均水平)")
        st.progress(confidence)

        if LLM_analysis1:
            # 高亮风险 / 关键文本
            if result['label'] == 1:
                st.markdown(f"""
                                               <div style="background: #ffebe9; padding: 15px; border-radius: 5px;">
                                                   <span style="color: #c00">⚠️ 检测到高风险表述：</span>
                                                   "{highlight[0]}"
                                               </div>
                                               """, unsafe_allow_html = True)
            elif result['label'] == 0:
                st.markdown(f"""
                                               <div style="background: #F8F8FF; padding: 15px; border-radius: 5px;">
                                                   <span style="color: #00FF00"> 检测到新闻关键内容：</span>
                                                   "{highlight[0]}"
                                               </div>
                                               """, unsafe_allow_html = True)


    # 溯源分析
    with st.spinner("正在进行溯源分析..."):
        from Components.baidu_crawler import crawl_news, CSV_FILE
        import time
        import random
        import pandas as pd

        crawl_news(key_word=input_text)
        time.sleep(random.randint(5, 10))
        # @st.cache_data(ttl = 300, show_spinner = False)
        def load_searchdata():
            return pd.read_csv(CSV_FILE)
        try:
            source_search = load_searchdata()
        except:
            source_search = pd.DataFrame({'title': [], 'text': [], 'ctime': [], 'url': [], 'source': []})
        traceability(source_search)

    with col2:
        st.metric("历史相似案例", f"{len(source_search)}例", "↓12%")

        if LLM_analysis1:
            # 风险提示
            data = generate_pdf({
                '汇总': summary,
                '分析': analysis,
                '高亮': highlight
            })
            st.download_button("下载报告", data = data, file_name = "report.pdf")

    # 实体网络
    from Components.semantic_dependency import SDA
    SDA(input_text)

    return {
        'verdict': label_type,          # 判定结果标签
        'confidence': confidence,       # 置信度数值
        'prob_real': result["prob_real"], 
        'prob_fake': result["prob_fake"],
        'analysis': analysis if LLM_analysis else None,  # 大模型分析结果
        'highlight': highlight if LLM_analysis else None
    }
