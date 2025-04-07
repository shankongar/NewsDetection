import streamlit as st
import pandas as pd
from pyvis.network import Network
import networkx as nx
from streamlit.components.v1 import html
import re
import json

@st.cache_data
def load_sample_data():


    nodes_data = {
        "id": ["源头新闻", "媒体A", "媒体B", "媒体C", "机构X", "人物Y", "地点Z"],
        "type": ["source", "media", "media", "media", "org", "person", "location"],
        "date": ["2024-01-01"] * 7
    }
    edges_data = {
        "source": ["源头新闻", "源头新闻", "媒体A", "媒体B", "机构X", "人物Y"],
        "target": ["媒体A", "机构X", "媒体B", "媒体C", "人物Y", "地点Z"],
        "relation": ["首发", "涉及", "转载", "转载", "隶属", "所在地"]
    }
    return pd.DataFrame(nodes_data), pd.DataFrame(edges_data)


def convert_to_network_data(news_df):
    """修复版数据转换函数"""
    # 常量定义
    DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
    # 预编译正则表达式（核心改进部分）
    MEDIA_PATTERN = re.compile(
        r'''
        (转自|来源|来自|据)                # 转载关键词
        \s*[:：]?\s*                     # 冒号及空格
        (?:                             # 非捕获分组
            [《【“]?                    # 左括号
            ([^”】》]{2,15}?)           # 媒体名称主体（2-20字）
            [”】》]?                    # 右括号
            |                           # 或
            ([^，。！？]{2,15})          # 无括号情况下的名称
        )
        (?=\s|，|。|！|？|$)             # 正向预查确保边界或标点符号
        ''',
        re.X
    )

    # 媒体特征词库（可扩展）
    MEDIA_KEYWORDS = {
        '报', '刊', '社', '台', '网', '频道', '之声', '在线',
        '新闻', '日报', '晚报', '时报', '网信', '发布', '政务','官网',
        '媒体', '机构', '部门', '政府', '学校', '公司', '银行', '医院'
    }

    # 黑名单过滤词（可扩展）
    BLACKLIST = {
        '小道消息', '网友', '目击者', '相关人士', '业内人士',
        '法律', '条例', '规定', '条款', '刑法', '民法典','网络','报道',
        '自称','说','同学','同事','朋友','期刊','平台','网上','上述'

    }

    def is_valid_media(name):
        """验证是否为有效媒体名称"""
        # 长度过滤
        if len(name) < 2 or len(name) > 20:
            return False

        # 黑名单过滤
        if any(bad_word in name for bad_word in BLACKLIST):
            return False

        # 特征词匹配
        if any(keyword in name for keyword in MEDIA_KEYWORDS):
            return True

        # 官方机构特征（包含部/局/委等）
        if re.search(r'[部局院委办处司]$', name):
            return True

        return False

    # 初始化
    nodes, edges = [], []
    existing_nodes = set()  # 仅通过id去重

    # 处理时间
    news_df['datetime'] = pd.to_datetime(
        news_df['ctime'],
        errors = 'coerce',
        format = "%Y-%m-%d %H:%M:%S"
    )
    news_df = news_df.dropna(subset = ['datetime'])
    if news_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    global_first_publish_time = news_df['datetime'].min()

    def add_node(node_id, node_type, date, url = ""):
        if node_id not in existing_nodes:
            nodes.append({
                "id": node_id,
                "type": node_type,
                "date": date,
                "title": node_id if node_type == "title" else "",
                "url": url
            })
            existing_nodes.add(node_id)

    # 处理每条新闻
    for _, news in news_df.iterrows():
        try:
            pub_date = news['datetime'].strftime(DATE_FORMAT)
            source = str(news['source']).strip() if pd.notna(news['source']) else None

            # 添加标题节点
            add_node(news['title'], "title", pub_date, news['url'])

            if source:
                # 添加来源节点
                add_node(source, "source", pub_date)

                # 判断是否全局首发
                is_global_first = (news['datetime'] == global_first_publish_time)

                # 添加关系
                edges.append({
                    "source": source,
                    "target": news['title'],
                    "relation": "首发" if is_global_first else "发布"
                })

                # 修改后的媒体提取逻辑
                repost_matches = MEDIA_PATTERN.findall(str(news['text']))
                candidates = [m[1] or m[2] for m in repost_matches]  # 提取两个捕获组
                repost_media = list(filter(is_valid_media,
                                           {name.strip() for name in candidates if name.strip()}))

                for media in set([m.strip() for m in repost_media if m.strip()]):
                    add_node(media, "source", pub_date)
                    edges.append({
                        "source": source,
                        "target": media,
                        "relation": "转载"
                    })

        except Exception as e:
            print(f"数据处理异常: {str(e)}")
            continue

    return (
        pd.DataFrame(nodes)[['id', 'type', 'date', 'title', 'url']],
        pd.DataFrame(edges)[['source', 'target', 'relation']]
    )


def create_news_network_graph(nodes_df, edges_df):
    """创建交互式新闻溯源网络图

    Args:
        nodes_df (pd.DataFrame): 节点数据，包含字段 id, type, date, title, url
        edges_df (pd.DataFrame): 边数据，包含字段 source, target, relation

    Returns:
        str: 生成的可视化HTML内容
    """
    # 初始化有向图
    G = nx.DiGraph()

    # 添加节点（带元数据）
    for _, row in nodes_df.iterrows():
        G.add_node(
            row['id'],
            node_type = row['type'],
            title = f"""
            <b>类型:</b> {row['type']}<br>
            <b>日期:</b> {row['date']}<br>
            {f"<b>标题:</b> {row['title']}<br>" if row['title'] else ""}
            {f'<a href="{row["url"]}" target="_blank">原文链接</a>' if row['url'] else ""}
            """
        )

    # 添加边（带关系标签）
    for _, row in edges_df.iterrows():
        G.add_edge(
            row['source'],
            row['target'],
            label = row['relation'],
            title = row['relation']
        )

    # 网络图配置
    net = Network(
        height = "100vh",
        width = "100%",
        bgcolor = "#f5f5f5",
        font_color = "#333",
        directed = True,
        notebook = False
    )

    # 节点样式配置
    NODE_STYLE = {
        "source": {"color": "#e74c3c", "size": 30, "shape": "dot"},
        "media": {"color": "#2ecc71", "size": 30, "shape": "square"},
        "org": {"color": "#3498db", "size": 25, "shape": "triangle"},
        "person": {"color": "#9b59b6", "size": 20, "shape": "ellipse"},
        "location": {"color": "#f1c40f", "size": 20, "shape": "database"},
        "title": {"color": "#2c3e50", "size": 25, "shape": "dot"}
    }

    # 转换网络并应用样式
    net.from_nx(G)
    for node in net.nodes:
        node.update(NODE_STYLE.get(node['node_type'], {}))

    # 物理引擎配置
    net.set_options("""
    {
      "physics": {
        "stabilization": {"iterations": 300},
        "barnesHut": {"gravitationalConstant": -2000}
      },
      "interaction": {"hover": true}
    }
    """)

    return net.generate_html()

def create_news_network(nodes_df, edges_df):
    nodes_df['datetime'] = pd.to_datetime(nodes_df['date'])

    # 节点样式配置字典（新增level属性配置）
    NODE_STYLE_CONFIG = {
        "source": {
            "color": "#FF6B6B",
            "size": 40,
            "shape": "star",
            "borderWidth": 3,
            "font": {"size": 16},
            "level": 0  # 默认层级
        },
        "media": {
            "color": "#4ECDC4",
            "size": 35,
            "shape": "triangle",
            "borderWidth": 2,
            "level": lambda x: x['time_level']  # 动态层级
        },
        "title": {
            "color": "#45B7D1",
            "size": 45,
            "shape": "dot",
            "borderWidth": 1,
            "level": lambda x: x['time_level']
        }
    }

    # 边样式配置字典
    EDGE_STYLE_CONFIG = {
        "首发": {
            "color": "#FF0000",  # 红色
            "width": 4,
            "dashes": False,
            "arrow": {"scaleFactor": 1.5}
        },
        "转载": {
            "color": "#0000FF",  # 蓝色
            "width": 3,
            "dashes": [5, 5],
            "smooth": {"type": "curvedCW"}
        },
        "涉及": {
            "color": "#808080",  # 灰色
            "width": 2,
            "physics": False
        }
    }

    # 全局可视化配置（增强树状布局）
    NETWORK_CONFIG = {
        "height": "100vh",
        "width": "100%",
        "bgcolor": "#F8F9FA",
        "font_color": "#2C3E50",
        "layout": {
            "hierarchical": {
                "enabled": True,
                "direction": "UD",
                "sortMethod": "directed",
                "levelSeparation": 80,  # 层级间距
                "nodeSpacing": 50,  # 同层节点间距
                "treeSpacing": 200  # 树间距
            }
        }
    }


    """修复版可视化函数"""
    if nodes_df.empty or edges_df.empty:
        return ""

    # 新增时间轴处理逻辑
    # 计算时间层级（最早日期为level 0）
    min_date = nodes_df['datetime'].min()
    nodes_df['time_level'] = (nodes_df['datetime'] - min_date).dt.days

    G = nx.DiGraph()

    # 添加节点（带时间层级）
    for _, row in nodes_df.iterrows():
        node_type = row['type']
        style = NODE_STYLE_CONFIG.get(node_type, {})

        # 动态计算层级
        level = style.get('level', row['time_level'])
        if callable(level):
            level = level(row)

        G.add_node(
            row['id'],
            level = level,  # 关键层级属性
            node_type = node_type,
            title = f"""
                    <b>{row['title']}</b><br>
                    <span style="color:#3498db;">{row['date']}</span>
                    {f'<br><a href="{row["url"]}" target="_blank" style="color:#27ae60;">↗原文链接</a>' if pd.notnull(row['url']) else ''}
                """,
            url = row['url'] if pd.notnull(row['url']) else None,
            color = style['color'],
            size = style['size'],
            shape = style['shape'],
            borderWidth = style['borderWidth']
        )

    # 添加边
    for _, row in edges_df.iterrows():
        edge_style = EDGE_STYLE_CONFIG.get(row['relation'], {})
        G.add_edge(
            row['source'],
            row['target'],
            label = row['relation'],
            **{k: v for k, v in edge_style.items() if k != 'level'}
        )

    # 生成网络图
    net = Network(**NETWORK_CONFIG)
    # net = Network(height = "800px", width = "100%", bgcolor = "#FFFFFF", directed = True)

    # 增强布局配置
    net.set_options(f"""
        {{
            "nodes": {{
                "scaling": {{
                    "min": 20,
                    "max": 50
                }},
                "fixed": {{
                    "x": false,
                    "y": false
                }}
            }},
            "physics": {{
                "hierarchicalRepulsion": {{
                    "centralGravity": 0,
                    "springLength": 200
                }},
                "solver": "hierarchicalRepulsion"
            }},
            "layout": {json.dumps(NETWORK_CONFIG['layout'])}
        }}
        """)

    net.from_nx(G)
    return net.generate_html()


def traceability(df):
    # 显示原始数据（修复版）
    st.subheader("📊 溯源原始新闻信息")

    # 加载数据并验证
    try:
        nodes_df, edges_df = convert_to_network_data(df)
        if nodes_df.empty or edges_df.empty:
            st.error("数据转换失败，请检查输入数据格式")
            return
    except Exception as e:
        st.error(f"数据加载异常: {str(e)}")
        return

    # 调试信息
    st.write(f"🔢 节点数量: {len(nodes_df)} | 关系数量: {len(edges_df)}")

    # 始终展开的数据展示
    with st.expander("🔍 查看原始数据", expanded = False):
        col1, col2 = st.columns(2)
        with col1:
            st.write("🗂️ 节点数据")
            st.dataframe(
                nodes_df,
                use_container_width = True,
                column_config = {
                    "id": "节点ID",
                    "type": st.column_config.SelectboxColumn(
                        "类型",
                        options = ["source", "media", "org", "person", "location"]
                    )
                }
            )

        with col2:
            st.write("🔗 关系数据")
            st.dataframe(
                edges_df,
                use_container_width = True,
                column_config = {
                    "relation": st.column_config.SelectboxColumn(
                        "关系类型",
                        options = ["首发", "转载", "发布"]
                    )
                }
            )

    # 分割线
    st.divider()

    # 双列布局
    col1, col2 = st.columns(2)
    with col1:
        st.header("🌐 传播网络拓扑图")
        html_graph = create_news_network_graph(nodes_df, edges_df)
        html(f"""
                <div id="graph-container" ondblclick="toggleFullscreen('graph-container')">
                  {html_graph}
                </div>
                <style>
                  #graph-container:-webkit-full-screen {{
                    width: 120%;
                    height: 120%;
                  }}
                  #graph-container:-moz-full-screen {{
                    width: 120%;
                    height: 120%;
                  }}
                  #graph-container:fullscreen {{
                    width: 120%;
                    height: 120%;
                  }}
                </style>
                <script>
                  function toggleFullscreen(id) {{
                    var element = document.getElementById(id);
                    if (element.requestFullscreen) {{
                      element.requestFullscreen();
                    }} else if (element.webkitRequestFullscreen) {{
                      element.webkitRequestFullscreen();
                    }} else if (element.msRequestFullscreen) {{
                      element.msRequestFullscreen();
                    }}
                  }}
                </script>
                """, height=400)
        with st.expander(label = '展开', expanded = False):
            st.markdown(
                '''
                图例说明：\n
                🔴 红色节点: 新闻源\n
                ⚫ 黑色节点: 传播媒体\n
                🔗 边: 新闻传播关系\n
                '双击可进入全屏模式
                '''
            )

    with col2:
        st.header("⏳ 时序树状图")
        html_tree = create_news_network(nodes_df, edges_df)
        html(f"""
                <div id="tree-container" ondblclick="toggleFullscreen('tree-container')">
                  {html_tree}
                </div>
                <style>
                  #tree-container:-webkit-full-screen {{
                    width: 120%;
                    height: 120%;
                  }}
                  #tree-container:-moz-full-screen {{
                    width: 200%;
                    height: 200%;
                  }}
                  #tree-container:fullscreen {{
                    width: 200%;
                    height: 200%;
                  }}
                </style>
                <script>
                  function toggleFullscreen(id) {{
                    var element = document.getElementById(id);
                    if (element.requestFullscreen) {{
                      element.requestFullscreen();
                    }} else if (element.webkitRequestFullscreen) {{
                      element.webkitRequestFullscreen();
                    }} else if (element.msRequestFullscreen) {{
                      element.msRequestFullscreen();
                    }}
                  }}
                </script>
                """, height = 400)
        with st.expander(label = '展开', expanded = False):
            st.markdown(
                '''
                图例说明:\n
                红色五角星：传播媒体\n
                蓝色圆形：新闻源\n
                🔗 边: 新闻传播关系\n
                '双击可进入全屏模式'
                '''
            )

    # 样式修复
    st.markdown("""
    <style>
        div[data-testid="stExpander"] details {
            background: #f8f9fa;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }
        div[data-testid="stExpander"] summary:hover {
            background: #e9ecef;
        }
    </style>
    """, unsafe_allow_html = True)



# def traceability(df):
#     # 加载数据
#     nodes_df, edges_df = convert_to_network_data(df)
#
#     # 显示原始数据
#     st.header("溯源原始新闻信息")
#     with st.expander("查看原始数据", expanded = True):
#         col_1, col_2 = st.columns(2)
#         with col_1:
#             st.write("节点数据")
#             st.dataframe(nodes_df)
#         with col_2:
#             st.write("关系数据")
#             st.dataframe(edges_df)
#
#     col1,col2 = st.columns(2)
#     with col1:
#
#             html_code = create_news_network_graph(nodes_df, edges_df)
#             st.header("新闻溯源网络")
#             html(html_code, height = 400, scrolling = True)
#
#     with col2:
#         # 生成网络图
#         html_code = create_news_network(nodes_df, edges_df)
#
#         # 嵌入HTML内容
#         st.header("新闻溯源时序树状图")
#         html(html_code, height = 400, scrolling = True)
#
#         # 图例说明
#         # st.markdown("""
#         # ​**图例说明：​**
#         # - 🔴 红色节点: 新闻源头
#         # - 🟢 绿色节点: 传播媒体
#         # - 🔵 蓝色节点: 相关机构
#         # - 🟡 黄色节点: 地理位置
#         # - ⚪ 灰色节点: 其他实体
#         # """)


# if __name__ == "__main__":
    # traceability()
    # import os
    # CSV_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data\search_results.csv')
    # print(CSV_FILE)