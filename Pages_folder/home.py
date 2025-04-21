import pydeck as pdk
from streamlit_folium import folium_static
from Pages_folder.dailyData import *
import datetime


def page_home():
    # 初始化session_state存储历史记录
    if 'history' not in st.session_state:
        st.session_state.history = []

    # 标题（左对齐）
    st.markdown('<h1 class="title" style="font-family: 楷体;">🛡️ 新闻可信度检测平台</h1>', unsafe_allow_html = True)
    
    # 标题与卡片之间的间距
    st.markdown('<div style="margin-bottom: 2rem;"></div>', unsafe_allow_html = True)

    # ========== 实时指标看板 ==========
    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        st.markdown(f"""
        <div class="card">
            <p>📊 今日检测量</p>
            <h3>{total_tasks}次</h3>
            <span style="color:green;">12% ↑</span>
        </div>
        """, unsafe_allow_html = True)

    with col2:
        st.markdown("""
        <div class="card">
            <p>📉 平均可信度</p>
            <h3>72%</h3>
            <span style="color:red;">-5% ↓</span>
        </div>
        """, unsafe_allow_html = True)

    with col3:
        st.markdown(
        """
        <div class="card">
            <p>🚨 高风险新闻</p>
            <h3>{}篇</h3>
            <span style="color:red;">紧急</span>
            <br>
        </div>
        """.format(len(radar_RTnews[radar_RTnews['风险等级'] == '高危'])), unsafe_allow_html = True)

    from Components import scroll_news
    st.subheader("🚨 实时风险新闻")
    scroll_news.risk_scroll_banner(radar_RTnews, showItem = 'high')

    # 卡片与分栏之间的间距
    st.markdown('<div style="margin-bottom: 3rem;"></div>', unsafe_allow_html = True)

    # ========== 主体部分（左右结构对齐） ==========
    # 创建四象限布局
    col1, col2 = st.columns(2)

    with st.container():

        # 第一列：左上-快速检测，左下-实时警报
        with col1:
            st.markdown('<div class="padding:200px">', unsafe_allow_html = True)

            # 左上象限：快速检测
            
            with st.container(height = 350):
                st.markdown('<h2 style="font-family: 楷体;">✍️ 快速检测</h2>', unsafe_allow_html = True)

                input_text = st.text_area("", placeholder = "请输入新闻内容", height = 150, key = "quick_input")

                if st.button("立即检测", help = "点击后进行新闻可信度分析"):
                    if not input_text.strip():
                        st.warning("⚠️ 请输入有效的新闻内容")
                    else:
                        with st.spinner("🔍 分析中..."):
                            st.session_state.result = detector.predict(input_text)
                        
                        _result = {
                                'verdict': "❌​ 虚假新闻" if st.session_state.result["label"] == 1 else "✅ 真实新闻",          # 判定结果标签
                                'confidence': st.session_state.result['confidence'],       # 置信度数值
                                'prob_real': st.session_state.result["prob_real"], 
                                'prob_fake': st.session_state.result["prob_fake"],
                                'analysis': None,  # 大模型分析结果
                                'highlight': None
                            }

                        record = {
                                "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                "mode": '文本快速检测',
                                "content": input_text[:100] + "...",
                                "result": _result,
                                "use_llm": False
                            }
                        st.session_state.history.insert(0, record)
                st.markdown('</div>', unsafe_allow_html = True)

            # 左下象限：实时新闻
            with st.container(height = 450):
                    from Components import scroll_news
                    # scroll_news.vertical_scroll_box(df['title'], df['url'])
                    scroll_news.vertical_scroll_box(dect_daily['title'], dect_daily['url'])

        # 第二列：右上-检测结果，右下-风险地图
        with col2:
            st.markdown('<div class="padding:200px">', unsafe_allow_html = True)

            # 右上象限：检测结果
            with st.container(height = 350):
                if "result" in st.session_state:
                    result = st.session_state.result
                    st.markdown('<h3 style="font-family: 楷体;">📑 检测结果</h3>', unsafe_allow_html = True)

                    label_type = "❌ 虚假新闻" if result["label"] == 1 else "✅ 真实新闻"
                    confidence = result["confidence"]

                    result_col1, result_col2 = st.columns([1, 1])
                    with result_col1:
                        st.metric(label = "判定结果", value = label_type, help = "模型综合判断结果")
                    with result_col2:
                        st.metric(label = "置信度", value = f'{confidence * 100:.2f}%',
                                  delta_color = "off", help = "模型预测结果的可信程度")

                    st.progress(result["prob_real"], text = f"🟢 真实概率 {result['prob_real']:.2%}")
                    st.progress(result["prob_fake"], text = f"🔴 虚假概率 {result['prob_fake']:.2%}")
                else:
                    st.markdown("""
                    <div style="height:300px; display:flex; align-items:center; justify-content:center; color:#666;">
                        <h3>👆 检测结果将在此处显示</h3>
                    </div>
                    """, unsafe_allow_html = True)
                # st.markdown('</div>', unsafe_allow_html = True)

            # 右下象限：风险地图
            with st.container(height = 450):
                st.markdown('<h2 style="font-family: 楷体;">🌍 风险地图</h2>', unsafe_allow_html = True)
                from Components.BasicFunction import create_jiangxi_map, create_dynamic_map
                jiangxi_map = create_jiangxi_map()
                # jiangxi_map = create_dynamic_map()
                folium_static(jiangxi_map, width = 450, height = 350)

        # 添加自定义CSS样式
        st.markdown("""
        <style>
        .content-box {
            border: 1px solid #e0e0e0;  /* 设置1px浅灰色边框 */
            border-radius: 10px;        /* 设置10px圆角 */
            padding: 10px;              /* 内边距10px */
            margin-bottom: 1rem;        /* 下边距1rem */
            background: white;         /* 背景颜色为白色 */
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);  /* 添加轻微阴影 */
            transition: all 0.3s ease; /* 所有属性变化时添加0.3s的平滑过渡 */
            position: relative;        /* 相对定位 */
            overflow: hidden;          /* 隐藏溢出内容 */
        }

        .content-box::before {
            content: '';               /* 伪元素内容为空 */
            position: absolute;        /* 绝对定位 */
            top: 0;                    /* 顶部对齐 */
            left: -100%;               /* 初始位置在左侧 */
            width: 100%;               /* 宽度100% */
            height: 100%;              /* 高度100% */
            background: linear-gradient(
                90deg,
                transparent,
                rgba(0, 123, 255, 0.1),  /* 创建蓝色渐变背景 */
                transparent
            );
            transition: 0.5s;         /* 过渡时间0.5s */
        }

        .content-box:hover::before {
            left: 100%;               /* 鼠标悬停时，伪元素移动到右侧 */
        }

        .content-box:hover {
            transform: translateY(-3px);  /* 鼠标悬停时，内容框上移3px */
            box-shadow: 0 4px 8px rgba(0,0,0,0.2);  /* 加深阴影 */
            border-color: #007bff;    /* 边框颜色变为蓝色 */
        }
        </style>
        """, unsafe_allow_html = True)
