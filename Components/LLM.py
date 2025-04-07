# -*- coding: utf-8 -*-
from zhipuai import ZhipuAI
from newspaper import Article
import streamlit as st
from Components.BasicFunction import generate_pdf
from Components.news_disseminate import traceability

def LLM_summary(api_key, text):
    try:
        client = ZhipuAI(api_key = api_key)
        response = client.chat.completions.create(
            model = "glm-4-flash",  # 替换为你希望调用的模型名称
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
        client = ZhipuAI(api_key = api_key)
        response = client.chat.completions.create(
            model = "glm-4-flash",  # 替换为你希望调用的模型名称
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
            model = "glm-4-flash",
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


def text_anal(input_text,detector,options):
    # 创建进度条组件
    progress_bar = st.progress(0)
    status_text = st.empty()
    api_key = "f2bcae3ffcf39aa734fe05dcf2622d85.TctMRAj63MWaix3n"
    if options:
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

    if options:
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

        if options:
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

    with col2:
        st.metric("历史相似案例", "8例", "↓12%")  ###########################    同数据库相联系

        if options:
            # 风险提示
            data = generate_pdf({
                '汇总': summary,
                '分析': analysis,
                '高亮': highlight
            })
            st.download_button("下载报告", data = data, file_name = "report.pdf")

    # 溯源分析
    with st.spinner("正在进行溯源分析..."):
        from Components.baidu_crawler import crawl_news, CSV_FILE
        import time
        import random
        import pandas as pd

        crawl_news(input_text)
        time.sleep(random.randint(5, 10))
        # @st.cache_data(ttl = 300, show_spinner = False)
        def load_searchdata():
            return pd.read_csv(CSV_FILE)
        traceability(load_searchdata())

    # 实体网络
    from Components.semantic_dependency import SDA
    SDA(input_text)

    return {
        'verdict': label_type,          # 判定结果标签
        'confidence': confidence,       # 置信度数值
        'prob_real': result["prob_real"], 
        'prob_fake': result["prob_fake"],
        'analysis': analysis if options else None,  # 大模型分析结果
        'highlight': highlight if options else None
    }



# if __name__ == '__main__':
#     api_key = "f2bcae3ffcf39aa734fe05dcf2622d85.TctMRAj63MWaix3n"
#     url = '//caijing.chinadaily.com.cn/a/202312/11/WS65767bc5a310c2083e4123e2.html'
#     url = 'https://' + url
#
#     text = fetch_content(url)
#
#     t1 = LLM_summary(api_key,text)
#     t2 = LLM_analysis(api_key,text)
#     t3 = LLM_hightlight(api_key,text)
#
#     print('汇总\n',t1)
#     print('分析\n',t2)
#     print('高亮\n',t3)
#
#     # content = '虽然距离2024年元旦春节还有一段时间，但是对假期出行的关注以及相关预订已经开始悄然升温。元旦春节假期出行预订近期大幅上升记者从在线旅游预订平台了解到，元旦假期的整体旅游预订量同比增长4倍，其中机票订单同比增长4倍，酒店预订量同比增长5倍。根据在线旅游平台数据显示，截至目前，元旦假期旅游热度同比上升181%。进入12月以来，元旦假期出行的旅游产品预订量环比增长57%，玩雪和避寒成为假期出行的两大主题。某在线旅游平台公共事务部总监 刘月：目前“温泉”和“滑雪”关键词搜索热度显著上升，三亚、北海等温度适宜的南方城市也开始迎来避寒游客。今年冬季是北半球观测极光的好机会，极光主题旅游线路热度快速上涨，咨询人数较2019年同期上涨近200%。国内的哈尔滨至漠河旅游线路以及北欧芬兰等国家的极光主题游最受游客欢迎。部分元旦出行的热门极光主题产品已经售罄。国际航线不断新增加密 助力出境游恢复随着出境需求的复苏，国际航班不断新增加密。新增恢复的运力也为出境游复苏提供助力。随着元旦和春节假期临近，旅客国际出行意愿提升明显，近期国际航班也在持续“上新”。南航就计划在12月到1月恢复新增多条国际航线。南方航空销售部收益管理室副经理 于海燕：目前，南航在38个国家和地区运行107条国际及地区航线，每周执行600个往返航班。南航计划于12月12日起，复航郑州—伦敦直飞航线；12月21日起，新开广州-郑州-卢森堡航线。12月至明年1月，东航计划新增恢复上海直飞开罗、福冈、迪拜、布里斯班等多条航线，国际及地区航线有望在年底前达到2019年的80%。东航商务委收入管理部高级航线收益管理专员 唐雨：飞往南半球地区的旅客人数、航班客座率均保持高位。至2024年初，东航运营的国际/地区航线预计将达到146条，平均每周执行国际地区航班1120个，自有航线网络通达33个国家和地区目的地。中国民航高质量发展研究中心专家 綦琦：随着运力的增加，会引起直飞机票价格的普遍下行，这样在一定的程度上就会刺激消费者出境，一个正向的循环。免签政策带动出入境需求进一步恢复12月1日起中国对法、德等6国实施单方面免签入境政策，在此之前，马来西亚、斯里兰卡等国也宣布对中国游客实行免签的便利措施。多项政策措施带动出入境需求进一步恢复提升。根据国内多家在线旅游预订平台数据显示，随着马来西亚、斯里兰卡宣布对中国免签，这两国的旅游热度及机票搜索热度在本周出现明显上涨。需求的增长也将加快航班恢复速度。目前国内多个城市开通了前往马来西亚等地的直飞航班。针对出行需求的增长，航空公司也开始做出运力调整部署。南方航空销售部收益管理室副经理 于海燕：目前南航共执行4条马来西亚航线，每周共执飞38班。结合免签政策及春运需求，春节期间，南航广州至沙巴航线将加密至每天一班。【责任编辑：曹静】'
#     # from demo import generate_pdf
#     #
#     # api_key = "f2bcae3ffcf39aa734fe05dcf2622d85.TctMRAj63MWaix3n"
#     # summary = LLM_summary(api_key = api_key, text = content)
#     # analysis = LLM_analysis(api_key = api_key, text = content)
#     # highlight = LLM_hightlight(api_key = api_key, text = content)
#     # data = generate_pdf({
#     #     '汇总': summary,
#     #     '分析': analysis,
#     #     '高亮': highlight
#     # })
#     # st.download_button("下载报告", data = data, file_name = "report.pdf")