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
    if 'ocr_text' not in st.session_state:
        st.session_state.ocr_text = ""
    if 'ocr_retry' not in st.session_state:
        st.session_state.ocr_retry = False

    # 修改标题样式
    st.markdown('<h1 class="title" style="font-family: 楷体;">🔍 新闻可信度检测</h1>', unsafe_allow_html=True)
    
    # 创建三个标签页
    tab1, tab2, tab3 = st.tabs(["检测中心", "辟谣专区", "历史记录"])

    with tab1:
        detection_mode = st.radio(
            "选择检测模式",
            ["文字检测", "图片检测"],
            horizontal=True,
            label_visibility="collapsed"
        )

        st.markdown("""
        <style>
        /* 样式保持不变 */
        </style>
        """, unsafe_allow_html=True)

        use_large_model = st.toggle(
            "大模型辅助分析",
            value=False,
            help="开启后，系统将利用大模型对新闻进行深度解析。"
        )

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

        else:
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
                    # OCR处理逻辑
                    if st.session_state.ocr_retry or not st.session_state.ocr_text:
                        with st.spinner("文字识别中..."):
                            st.session_state.ocr_text = extractText(image_rgb)
                            st.session_state.ocr_retry = False

                    # 编辑区域
                    st.write("识别结果：")
                    edited_text = st.text_area(
                        "编辑识别结果",
                        value=st.session_state.ocr_text,
                        height=200,
                        label_visibility="collapsed",
                        key="ocr_editor"
                    )
                    st.session_state.ocr_text = edited_text

                    # 操作按钮
                    but1, but2 = st.columns([1, 1])
                    with but1:
                        if st.button("✅ 使用当前结果", 
                                    help="确认使用编辑后的识别结果",
                                    use_container_width=True):
                            detection_content = st.session_state.ocr_text
                    with but2:
                        if st.button("🔄 重新识别", 
                                    type="secondary",
                                    help="重新进行OCR文字识别",
                                    use_container_width=True):
                            st.session_state.ocr_retry = True
                            st.rerun()

                detection_content = st.session_state.ocr_text

        if st.button("开始检测"):
            if detection_content.strip():
                # 执行检测逻辑
                result = text_anal(detection_content, detector, use_large_model)
                
                # 结果验证
                if not isinstance(result, dict) or 'verdict' not in result:
                    st.error("可信度分析失败，请检查输入内容")
                    result = {'verdict': '未知', 'details': '分析异常'}
                
                # 记录历史
                record = {
                    "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "mode": detection_mode,
                    "content": detection_content[:100] + "...",
                    "result": result,
                    "use_llm": use_large_model
                }
                st.session_state.history.insert(0, record)
                
                # 显示地图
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

    with tab2:  # 辟谣专区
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

    with tab3:
        st.subheader("检测历史")
        if not st.session_state.history:
            st.info("暂无检测记录")
        else:
            for idx, record in enumerate(st.session_state.history):
                with st.expander(f"{record['timestamp']} - {record['mode']}"):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.markdown(f"""
                        ​**检测内容摘要**
                        `{record['content']}`
                        
                        ​**分析模式**
                        {"大模型分析" if record['use_llm'] else "基础分析"}
                        """)
                    with col2:
                        if record['result'].get('error'):
                            st.error("检测失败")
                        else:
                            st.metric(
                                "检测结果", 
                                record['result'].get('verdict', '未知'),
                                help=f"置信度 {record['result'].get('confidence', 0):.2%}"
                            )
