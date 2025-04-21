import os.path
import pandas as pd
from ltp import LTP
from streamlit_agraph import agraph, Node, Edge, Config
from collections import defaultdict
import heapq
import streamlit as st

# 初始化LTP模型
ltp = LTP(pretrained_model_name_or_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'model/ltp_base'), local_files_only = True)
# ltp = LTP(pretrained_model_name_or_path = '',force_download = True)

def entity_type_to_chinese(entity_type):
    """将实体类型缩写转换为中文描述"""
    type_mapping = {
        'Nh': '人名',
        'Ns': '地名',
        'Ni': '机构名',
    }
    return type_mapping.get(entity_type, '未知类型')

def extract_top_entities(df, column_name):
    """
    提取并统计前6的实体
    返回格式：{
        "地名": [(实体1, 次数), (实体2, 次数)...],
        "机构名": [...],
        "人名": [...]
    }
    """
    entity_counts = {
        "地名": {},
        "机构名": {},
        "人名": {}
    }

    for text in df[column_name]:
        result = ltp.pipeline([text], tasks=["cws", "ner"])
        ner_result = result.ner[0]

        for entity_type, entity, start, end in ner_result:
            chinese_type = entity_type_to_chinese(entity_type)
            if chinese_type in entity_counts:
                entity_counts[chinese_type][entity] = entity_counts[chinese_type].get(entity, 0) + 1

    # 排序并取前6
    return {
        ent_type: sorted(entities.items(),
                       key=lambda x: x[1],
                       reverse=True)[:6]
        for ent_type, entities in entity_counts.items()
    }

def entity_type_to_chinese(entity_type):
    """
    将LTP返回的实体类型缩写转换为中文描述。
    """
    type_mapping = {
        'Nh': '人名',
        'Ns': '地名',
        'Ni': '机构名',
    }
    return type_mapping.get(entity_type, '未知类型')


def extract_entities(df, column_name):
    """
    从DataFrame的指定列中提取命名实体，并统计每个实体出现的次数以及共现矩阵。
    """
    entity_counts = defaultdict(int)
    cooccurrence_pairs = []

    for text in df[column_name]:
        result = ltp.pipeline([text], tasks = ["cws", "ner"])
        ner_result = result.ner[0]  # 获取第一个句子的NER结果

        entities_in_text = set()
        for entity_type, entity, start_offset, end_offset in ner_result:
            chinese_entity_type = entity_type_to_chinese(entity_type)
            entities_in_text.add((entity, chinese_entity_type))
            entity_counts[(entity, chinese_entity_type)] += 1

        # 更新共现对
        for entity1 in entities_in_text:
            for entity2 in entities_in_text:
                if entity1 != entity2:
                    cooccurrence_pairs.append((entity1, entity2))

    return entity_counts, cooccurrence_pairs


def node_color(entity_type):
    """
    根据实体类型返回对应的颜色
    """
    color_mapping = {
        '人名': 'blue',
        '地名': 'green',
        '机构名': 'red'
    }
    return color_mapping.get(entity_type, 'gray')

def create_nodes_edges(entity_counts, cooccurrence_pairs, top_n = 10):
    """
    根据实体计数和共现对生成节点和边，仅保留共现频率最高的前N条边。
    """
    nodes = []
    edges = []
    node_id_counter = 0
    entity_to_node_id = {}

    # 添加节点
    for (entity, entity_type), count in entity_counts.items():
        unique_id = f"{entity}_{node_id_counter}"
        # 调整节点样式
        nodes.append(Node(
            id=unique_id, 
            label=entity, 
            size=count * 2 + 20,  # 增大节点大小范围
            color=node_color(entity_type),
            shape="circle",  # 使用圆形节点
            borderWidth=2,  # 添加节点边框
            borderWidthSelected=3,  # 选中节点时的边框宽度
            font={"size": 14}  # 调整节点文字大小
        ))
        entity_to_node_id[(entity, entity_type)] = unique_id
        node_id_counter += 1

    # 统计共现频率
    cooccurrence_matrix = defaultdict(int)
    for entity1, entity2 in cooccurrence_pairs:
        cooccurrence_matrix[(entity1, entity2)] += 1

    # 使用堆找出共现频率最高的前N条边
    top_edges = heapq.nlargest(top_n, cooccurrence_matrix.items(), key=lambda x: x[1])

    # 添加边：基于共现频率最高的前N条边
    for (entity1, entity2), frequency in top_edges:
        source_id = entity_to_node_id[entity1]
        target_id = entity_to_node_id[entity2]
        # 调整边的样式
        edges.append(Edge(
            source=source_id, 
            target=target_id, 
            label=str(frequency), 
            value=frequency,
            width=frequency / 2,  # 根据频率调整边的宽度
            color={"color": "gray", "highlight": "red"},  # 边的颜色和高亮颜色
            font={"size": 12}  # 边的文字大小
        ))

    return nodes, edges

def entity_category_statistics(df, column_name):
    """
    统计不同实体类型的出现次数
    """
    category_counts = {
        "地名": 0,
        "机构名": 0,
        "人名": 0
    }

    for text in df[column_name]:
        result = ltp.pipeline([text], tasks=["cws", "ner"])
        ner_result = result.ner[0]

        for entity_type, _, _, _ in ner_result:
            chinese_type = entity_type_to_chinese(entity_type)
            if chinese_type in category_counts:
                category_counts[chinese_type] += 1

    return category_counts

def extract_entity_texts(df, column_name):
    """
    提取所有实体对应的文本
    """
    entity_texts = {
        "地名": [],
        "机构名": [],
        "人名": []
    }

    for text in df[column_name]:
        result = ltp.pipeline([text], tasks=["cws", "ner"])
        ner_result = result.ner[0]

        for entity_type, entity, _, _ in ner_result:
            chinese_type = entity_type_to_chinese(entity_type)
            if chinese_type in entity_texts:
                entity_texts[chinese_type].append(entity)

    return entity_texts


def show_ner(df, column_name='title'):
    """实体关系知识图谱 - 现代极简风格版"""
    # 提取实体数据
    entity_counts, cooccurrence_pairs = extract_entities(df, column_name)

    # 创建节点和边
    nodes, edges = create_nodes_edges(entity_counts, cooccurrence_pairs, top_n=15)

    # 高级流体布局配置
    FLUID_CONFIG = {
        "container": {
            "width": "100%",
            "height": "600",
            "background": {
                "color": "#FFFFFF",
                "highlight": "#F8F9FA"
            }
        },
        "physics": {
            "enabled": True,
            "stabilization": {
                "iterations": 200,
                "updateInterval": 5
            },
            "forceAtlas2Based": {
                "gravitationalConstant": -120,
                "springLength": 200,
                "springConstant": 0.02,
                "damping": 0.5,
                "avoidOverlap": 1.2
            },
            "minVelocity": 0.75,
            "solver": "forceAtlas2Based"
        },
        "interaction": {
            "hover": True,
            "tooltipDelay": 50,
            "keyboard": {
                "enabled": True,
                "speed": {"x": 10, "y": 10}
            }
        }
    }

    # 构建配置对象
    config = Config(
        width=FLUID_CONFIG["container"]["width"],
        height=FLUID_CONFIG["container"]["height"],
        directed=False,
        physics=FLUID_CONFIG["physics"],
        hierarchical=False,
        nodeHighlightBehavior=FLUID_CONFIG["interaction"]["hover"],
        highlightColor="#FF6B6B",
        collapsible=True,
        node={
            'labelProperty': 'label',
            'font': {'size': 16, 'face': 'Roboto'},
            'borderWidth': 2,
            'borderWidthSelected': 4,
            'shadow': True
        },
        link={
            'labelProperty': 'label',
            'renderLabel': True,
            'font': {'size': 12},
            'color': {'inherit': 'both'},
            'smooth': {'type': 'dynamic', 'roundness': 0.5}
        },
        maxZoom=3,
        minZoom=0.1,
        initialZoom=0.9,
        background=FLUID_CONFIG["container"]["background"],
        stabilization=FLUID_CONFIG["physics"]["stabilization"],
        interaction=FLUID_CONFIG["interaction"]
    )

    # 现代风格图例
    LEGEND_CSS = """
    <style>
    .legend-card {
        background: rgba(255,255,255,0.9);
        border-radius: 12px;
        padding: 1rem;
        box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);
        backdrop-filter: blur(8px);
        position: absolute;
        top: 20px;
        right: 20px;
        z-index: 1000;
    }
    .legend-item {
        display: flex;
        align-items: center;
        margin: 8px 0;
    }
    .legend-marker {
        width: 18px;
        height: 18px;
        border-radius: 50%;
        margin-right: 12px;
        border: 2px solid white;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    </style>
    """

    # 渲染组件
    if nodes and edges:
        with st.container():
            # 注入自定义样式
            st.markdown(LEGEND_CSS, unsafe_allow_html=True)
            
            # 现代极简图例
            st.markdown(f"""
            <div class="legend-card">
                <div class="legend-item">
                    <div class="legend-marker" style="background:#4ECDC4;"></div>
                    <span>地名</span>
                </div>
                <div class="legend-item">
                    <div class="legend-marker" style="background:#FF6B6B;"></div>
                    <span>机构名</span>
                </div>
                <div class="legend-item">
                    <div class="legend-marker" style="background:#45B7D1;"></div>
                    <span>人名</span>
                </div>
                <div class="legend-item">
                    <div style="width:18px;height:2px;background:#94A3B8;margin-right:12px;"></div>
                    <span>共现关系</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # 渲染图谱
            agraph(nodes=nodes, 
                  edges=edges, 
                  config=config)
    else:
        st.warning("🌌 未检测到实体网络，尝试输入更多文本内容", icon="⚠️")

# 新增辅助函数保持颜色一致性
def node_color(entity_type):
    """现代配色方案"""
    color_mapping = {
        '人名': '#45B7D1',    # 柔和蓝
        '地名': '#4ECDC4',    # 薄荷绿
        '机构名': '#FF6B6B'  # 珊瑚红
    }
    return color_mapping.get(entity_type, '#A9A9A9')

if __name__ == '__main__':
    # 读取CSV文件
    df = pd.read_csv('../data/jiangxi_news.csv')  # 注意路径斜杠

    show_ner(df, '标题')

    # 提取实体
    # result = extract_top_entities(df, '标题')

    # 获取三个列表
    # top_locations = result["地名"]
    # top_organizations = result["机构名"]
    # top_persons = result["人名"]

    # print("地名TOP6:", top_locations)
    # print("机构名TOP6:", top_organizations)
    # print("人名TOP6:", top_persons)