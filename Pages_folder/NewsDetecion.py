from Pages_folder.dailyData import *
import pydeck as pdk
from Components.LLM import *
from Components.paddle_OCR import *
import numpy as np
import datetime

def page_dect():
    # 初始化session_state存储历史记录
    if 'history' not in st.session_state:
        st.session_state.history = []

    # 修改标题样式
    st.markdown('<h1 class="title" style="font-family: 楷体;">🔍 新闻可信度检测</h1>', unsafe_allow_html=True)
    
    # 创建三个标签页
    tab1, tab2, tab3 = st.tabs(["检测中心", "历史记录", "辟谣专区"])

    with tab1:
        # 添加检测模式选择滑块
        detection_mode = st.radio(
            "选择检测模式",
            ["文字检测", "图片检测"],
            horizontal=True,
            label_visibility="collapsed"
        )

        # 公共样式
        st.markdown("""
        <style>
        /* 保持原有样式 */
        .stTextArea textarea, .stFileUploader > div {
            border-radius: 10px;
            padding: 15px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border: 1px solid #e0e3e7;
            transition: all 0.3s ease;
        }
        .stButton button {
            border-radius: 8px;
            background: white;
            color: #1E90FF;
            font-weight: bold;
            padding: 10px 20px;
            border: 1px solid #1E90FF;
            transition: all 0.3s ease;
        }
        </style>
        """, unsafe_allow_html=True)

        use_large_model = st.toggle(
            "大模型辅助分析",
            value=False,
            help="开启后，系统将利用大模型对新闻进行深度解析。"
        )

        input_text = ""
        detection_content = ""

        if detection_mode == "文字检测":
            input_text = st.text_area(
                "输入待检测内容",
                height=200,
                placeholder="粘贴新闻内容或输入网址...",
                label_visibility="collapsed"
            )
            if input_text.startswith(('http:', 'https:')):
                input_text = fetch_content(input_text)
            detection_content = input_text

        else:  # 图片检测模式
            uploaded_file = st.file_uploader(
                "上传新闻图片",
                type=["jpg", "png", "jpeg"],
                label_visibility="collapsed"
            )
            
            if uploaded_file is not None:
                file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
                image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
                
                col1, col2 = st.columns([2, 3])
                with col1:
                    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                    st.image(image_rgb, caption="上传的图片", width=300)
                
                with col2:
                    input_text = extractText(image_rgb)
                    st.write("识别结果：")
                    st.code(input_text, language="text")
                detection_content = input_text

        if st.button("开始检测"):
            if detection_content.strip():
                # 执行检测逻辑
                result = text_anal(detection_content, detector, use_large_model)
                
                # +++ 新增结果验证 +++
                if not isinstance(result, dict) or 'verdict' not in result:
                    st.error("可信度分析失败，请检查输入内容")
                    result = {'verdict': '未知', 'details': '分析异常'}
                
                # 记录检测时间和结果
                record = {
                    "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "mode": detection_mode,
                    "content": detection_content[:100] + "...",
                    "result": result,
                    "use_llm": use_large_model
                }
                st.session_state.history.insert(0, record)
                
                # 显示地图（保持原有功能）
                st.subheader("地理位置溯源")
                st.pydeck_chart(pdk.Deck(
                    map_style="mapbox://styles/mapbox/streets-v11",
                    layers=[pdk.Layer(
                        "ScatterplotLayer",
                        data=pd.DataFrame({
                            'lat': [28.68, 25.83],
                            'lon': [115.85, 114.93],
                            'size': [50, 30]
                        }),
                        get_position=["lon", "lat"],
                        get_radius="size",
                        pickable=True
                    )]
                ))
            else:
                st.warning("请先输入检测内容或上传图片！")

    with tab2:  # 历史记录标签页
        st.subheader("检测历史")
        if not st.session_state.history:
            st.info("暂无检测记录")
        else:
            for idx, record in enumerate(st.session_state.history):
                with st.expander(f"{record['timestamp']} - {record['mode']}检测"):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.markdown(f"""
                        ​**检测内容摘要**  
                        `{record['content']}`  
                        
                        ​**分析模式**  
                        { "大模型分析" if record['use_llm'] else "基础分析" }
                        """)
                    with col2:
                        st.metric("检测结果", record['result']['verdict'])

    with tab3:  # 辟谣专区
        st.subheader("近期辟谣信息")


        # ================ 实时新闻流 ================
        with st.expander("📰 实时新闻流（点击展开/折叠）", expanded = True):
            news_data = radar_RTnews.copy()

            # 滚动新闻条
            from Components.scroll_news import risk_scroll_banner
            risk_scroll_banner(news_data)

            # 数据框美化

            st.dataframe(
                # news_data[['title', 'summary', 'ctime', 'source', '风险等级']]
                news_data[['title', 'url', '风险等级']]
                .style
                .applymap(lambda x: "background: #FFE5E5" if x == "高危" else "background: #FFF7E6"),
                # .format({'ctime': lambda x: x.strftime("%Y-%m-%d %H:%M")}),
                column_config = {
                    "title": "新闻标题",
                    # "summary": "内容摘要",
                    # "ctime": st.column_config.DatetimeColumn("发布时间", format = "YYYY-MM-DD HH:mm"),
                    # "source": "来源媒体",
                    "url": st.column_config.LinkColumn("详情链接"),
                    "风险等级": st.column_config.SelectboxColumn("风险级别", options = ["高危", "中危", "低危"])
                },
                hide_index = True,
                use_container_width = True
            )

        # ================ 近期辟谣 ================
        st.markdown(
            '<div style="border-left: 4px solid #FF6B6B; padding-left: 1rem; margin: 2rem 0;">'
            '<h3>🚫 近期辟谣</h3>'
            '</div>',
            unsafe_allow_html = True
        )
        rumor_data = radar_RTnews[['title', 'summary', 'ctime', 'url']]
        st.dataframe(
            rumor_data.style.apply(
                lambda x: ['background: #FFF5F5' if x.name % 2 == 0 else '' for _ in x],
                axis = 1
            ),
            column_config = {
                "title": "谣言标题",
                "summary": "辟谣说明",
                "ctime": "发布时间",
                "url": st.column_config.LinkColumn("详情链接")
            },
            hide_index = True,
            use_container_width = True
        )