from Pages_folder.dailyData import detector, text_detector, df_daily_risk
import pandas as pd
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
            ["文字检测", "图片检测","AI生成检测"],
            horizontal=True,
            label_visibility="collapsed"
        )

        st.markdown("""
        <style>
        .stTextArea textarea {
            border-radius: 10px;
            padding: 15px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border: 1px solid #e0e3e7;
            transition: all 0.3s ease;
        }
        .stTextArea textarea:focus {
            border-color: #00BFFF;
            box-shadow: 0 4px 8px rgba(0,191,255,0.2);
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
        .stButton button:hover {
            transform: translateY(-2px);
            background: linear-gradient(145deg, #00BFFF, #1E90FF);
            color: white;
            box-shadow: 0 4px 8px rgba(0,191,255,0.3);
        }
            box-shadow: 0 4px 8px rgba(255,255,255,0.3);
        }
        </style>
        """, unsafe_allow_html=True)

        if detection_mode == "文字检测" or detection_mode == "图片检测":    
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

        elif detection_mode == "图片检测":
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

        elif detection_mode == "AI生成检测":
            input_text = st.text_area(
                "输入待检测内容",
                height=200,
                placeholder="粘贴新闻内容或输入网址...",
                label_visibility="collapsed"
            )
            if input_text.startswith(('http:', 'https:')):
                input_text = fetch_content(input_text)
            detection_content = input_text

        if st.button("开始检测"):
            if detection_content.strip():
                # 执行检测逻辑
                if detection_mode == "文字检测" or detection_mode == "图片检测":
                    result = text_anal(input_text=detection_content, detector=detector, LLM_analysis1=use_large_model)
                    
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
                        "use_llm": use_large_model,
                    }
                    st.session_state.history.insert(0, record)

                elif detection_mode == "AI生成检测":
                    Is_ai = text_detector(text=detection_content)
                    if isinstance(Is_ai, tuple):
                        result = {
                                "verdict": Is_ai[0],
                                "confidence": Is_ai[1],
                                }
                        record = {
                            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "mode": 'AI生成检测',
                            "content": detection_content[:100] + "...",
                            "result": result,
                            "use_llm": False, 
                        }
                        st.session_state.history.insert(0, record)
                    else:
                        st.error("可信度分析失败，请检查输入内容")
                        result = {'verdict': '未知', 'details': '分析异常'}

                    # 显示结果
                    st.markdown("""
                            <style>
                            .result-title {
                                font-size:24px !important;
                                color: #2c3e50;
                                border-bottom: 2px solid #3498db;
                                padding-bottom: 8px;
                                margin-bottom: 25px;
                            }
                            </style>
                            """, unsafe_allow_html=True)
                    st.markdown('<div class="result-title">🖥️ AI生成分析结果</div>', unsafe_allow_html=True)

                    # 双列布局
                    res_col1, res_col2 = st.columns([1, 1])
                    with res_col1:
                        # 动态颜色标记
                        verdict_color = "#2ecc71" if result['verdict'] == "真" else "#e74c3c"
                        st.markdown(f"""
                        <div style='
                            padding: 20px;
                            border-radius: 10px;
                            background: #f8f9fa;
                            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                            margin-bottom: 15px;
                            height: 100px;
                        '>
                            <div style='display: flex; align-items: center; gap: 10px;'>
                                <div style='
                                    background: {verdict_color};
                                    width: 80px;
                                    height: 80px;
                                    border-radius: 50%;
                                    display: flex;
                                    align-items: center;
                                    justify-content: center;
                                '>
                                    <span style='color: white; font-size: 48px;'>{"✓" if result['verdict'] == "真" else "✗"}</span>
                                </div>
                                <div>
                                    <div style='font-size: 24px; color: #7f8c8d;'>生成判别</div>
                                    <div style='font-size: 32px; color: {verdict_color}; font-weight: 600;'>{result['verdict']}</div>
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                    with res_col2:
                        if 'confidence' in result:
                            # 动态进度条效果
                            progress_color = ("#27ae60" if result['confidence'] > 0.7 
                                            else "#f1c40f" if result['confidence'] > 0.4 
                                            else "#e74c3c")
                            st.markdown(f"""
                            <div style='
                                padding: 20px;
                                border-radius: 10px;
                                background: #f8f9fa;
                                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                                height: 100px;
                            '>
                                <div style='display: flex; align-items: center; gap: 10px;'>
                                    <div style='
                                        background: {progress_color}22;  /* 添加透明度 */
                                        width: 80px;
                                        height: 80px;
                                        border-radius: 50%;
                                        display: flex;
                                        align-items: center;
                                        justify-content: center;
                                    '>
                                        <span style='color: {progress_color}; font-size: 48px;'>📊</span>
                                    </div>
                                    <div>
                                        <div style='font-size: 24px; color: #7f8c8d;'>置信度</div>
                                        <div style='font-size: 32px; color: #2c3e50; font-weight: 600;'>
                                            {result['confidence']*100:.1f}%
                                        </div>
                                        <div style='
                                            height: 4px;
                                            background: #ecf0f1;
                                            border-radius: 2px;
                                            margin-top: 6px;
                                            overflow: hidden;
                                        '>
                                            <div style='
                                                width: {result['confidence']*100}%;
                                                height: 100%;
                                                background: {progress_color};
                                                transition: width 0.5s ease;
                                            '></div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)

                st.session_state.confidence = (st.session_state.confidence*st.session_state.total_tasks + result['confidence']) / (st.session_state.total_tasks + 1)
                st.session_state.total_tasks += 1

            else:
                st.warning("请先输入检测内容或上传图片！")

    with tab2:  # 辟谣专区
        # ================ 数据预处理 ================
        # 创建数据副本防止污染原始数据
        processed_data = df_daily_risk[df_daily_risk['ctime'] > '2025-04-01'][:50].copy()
        processed_data.rename(columns={'发布时间': 'ctime'}, inplace=True)

        # 处理时间字段
        if 'ctime' in processed_data.columns:
            temp1 = pd.to_datetime(
                processed_data['ctime'], 
                format='%Y-%m-%d %H:%M:%S',  
                errors='coerce'
            )
            
            mask = temp1.isna()
            
            temp2 = pd.to_datetime(
                processed_data.loc[mask, 'ctime'], 
                format='%Y-%m-%d %H:%M',       
                errors='coerce'
            )
            
            processed_data['ctime'] = temp1.fillna(temp2)
        
        # 处理文本字段
        text_fields = ['title', 'summary', 'source']
        for field in text_fields:
            if field in processed_data.columns:
                # 转换类型并处理空值
                processed_data[field] = (
                    processed_data[field]
                    .astype(str)
                    .replace(['nan', 'None', 'NaT'], '暂无信息')
                    .fillna('暂无信息')
                )
        

        # ================ 样式定义 ================
        st.markdown("""
            <style>
            /* 风险标签样式 */
            .risk-tag {
                padding: 0.2rem 0.8rem;
                border-radius: 1rem;
                font-size: 0.85rem;
                font-weight: 500;
            }
            .high-risk { background: #ff4b4b; color: white; }
            .medium-risk { background: #ffa600; color: white; }
            .low-risk { background: #ffd79c; color: #666; }
            
            /* 新闻卡片样式 */
            .news-card {
                border-left: 3px solid #ff6b6b;
                padding-left: 1.2rem;
                margin: 1.2rem 0;
                transition: transform 0.2s;
            }
            .news-card:hover {
                transform: translateX(5px);
            }
            
            /* 按钮悬停效果 */
            .detail-btn {
                transition: all 0.3s !important;
            }
            .detail-btn:hover {
                background: #ff4444 !important;
                box-shadow: 0 2px 6px rgba(255,107,107,0.3);
            }
            </style>
        """, unsafe_allow_html=True)

        # ================ 实时新闻流 ================
        st.subheader("🚨 实时风险新闻监测", divider="red")
        
        with st.expander("📢 展开实时新闻流", expanded=True):
            from Components.scroll_news import risk_scroll_banner
            risk_scroll_banner(processed_data)

            # 新闻条目展示
            for idx, row in processed_data.iterrows():
                with st.container():
                    # 风险等级样式映射
                    risk_style = {
                        "高危": "high-risk",
                        "中危": "medium-risk",
                        "低危": "low-risk"
                    }.get(row.get("风险等级", "低危"), "low-risk")

                    # 安全处理时间显示
                    time_display = (
                        row["ctime"].strftime("%Y-%m-%d %H:%M") 
                        if pd.notnull(row.get("ctime")) 
                        else "时间未知"
                    )

                    st.markdown(f"""
                    <div class="news-card">
                        <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 0.8rem;">
                            <span class="risk-tag {risk_style}">{row.get("风险等级", "低危")}</span>
                            <div style="flex: 1; min-width: 0;">
                                <h3 style="margin: 0; color: #333; 
                                        white-space: nowrap; 
                                        overflow: hidden; 
                                        text-overflow: ellipsis;">
                                    {row["title"]}
                                </h3>
                            </div>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <a href="{row["url"]}" target="_blank" 
                            style="color: #ff6b6b; text-decoration: none;
                                    font-size: 0.95rem;">
                                → 查看完整报道
                            </a>
                            <span style="color: #888; font-size: 0.9rem;">
                                {time_display}
                            </span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

        # ================ 近期辟谣 ================
        st.subheader("📢 已核实辟谣信息", divider="red")
        
        for idx, row in processed_data.iterrows():
            with st.container():
                # 安全处理内容
                safe_title = str(row["title"])[:20].replace("<", "＜").replace(">", "＞") + ("..." if len(str(row["title"])) > 20 else "")
                safe_summary = str(row["summary"])[:50].replace("<", "＜").replace(">", "＞") + ("..." if len(str(row["summary"])) > 50 else "")
                
                st.markdown(f"""
                <div style="padding:1.2rem; margin:0.8rem 0; border-radius:8px; background:#FFF5F5;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <!-- 左侧文字内容 -->
                        <div style="flex:1; margin-right:1.5rem;">
                            <div style="font-size:1.1rem; color:#333; 
                                white-space:nowrap; 
                                overflow:hidden;
                                text-overflow:ellipsis;">
                                {safe_title}
                            </div>
                            <div style="color:#666; margin:0.5rem 0;
                                display:-webkit-box;
                                -webkit-line-clamp:2;
                                -webkit-box-orient:vertical;
                                overflow:hidden;">
                                {safe_summary}
                            </div>
                            <div style="color:#999; font-size:0.85rem;">
                                <span>{row["ctime"].strftime("%Y-%m-%d %H:%M")}</span>
                                <span style="margin:0 0.5rem;">|</span>
                                <span>{row.get("source", "未知来源")}</span>
                            </div>
                            <a href="{row["url"]}" 
                                target="_blank"
                                style="display: inline-flex;
                                    align-items: center;       
                                    padding: 0.5rem 1.2rem;   
                                    border-radius: 25px;
                                    background: #ff6b6b;
                                    color: white;
                                    text-decoration: none !important;
                                    white-space: nowrap;
                                    transition: all 0.3s;
                                    border: 1px solid #ff5555;">
                                    查看详情
                            </a>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

    with tab3:
        st.subheader("检测历史")
        if not st.session_state.history:
            st.info("暂无检测记录")
        else:
            for idx, record in enumerate(st.session_state.history):
                with st.expander(f"{record['timestamp']} - {record['mode']}"):
                    col1, col2 = st.columns([5, 2])
                    with col1:
                        st.markdown(f"""
                        **检测内容摘要**
                            `{record['content']}`
                        
                        **分析模式**
                            `{"大模型分析" if record['use_llm'] else "基础分析"}`
                        """)
                    with col2:
                        if detection_mode == "文字检测" or detection_mode == "图片检测":
                            if record['result'].get('error'):
                                st.error("检测失败")
                            else:
                                st.metric(
                                    "检测结果", 
                                    record['result'].get('verdict', '未知'),
                                    help=f"置信度 {record['result'].get('confidence', 0):.2%}"
                                )
                        elif detection_mode == "AI生成检测":
                            if record['result'].get('error'):
                                st.error("检测失败")
                            else:
                                st.metric(
                                    "检测结果",
                                    record['result'].get('verdict', '未知'),
                                    help=f"置信度 {record['result'].get('confidence', 0):.2%}"
                                )
