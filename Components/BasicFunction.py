# -*- coding: utf-8 -*-
import streamlit as st
import json
import os
from newspaper import Article
from streamlit_agraph import agraph, Node, Edge, Config
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak,
    ListFlowable, ListItem, Table, TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from io import BytesIO
import re
import pandas as pd
import folium
import folium.plugins

# PDF:注册中文字体（需提前准备字体文件）
pdfmetrics.registerFont(TTFont('STKAITI', 'C:\Windows\Fonts\STKAITI.TTF'))
pdfmetrics.registerFont(TTFont('STKAITI', 'C:\Windows\Fonts\STKAITI.TTF'))

'''功能函数'''


def generate_graph_html(nodes, edges, url_map):
    # 序列化节点和边数据
    nodes_data = [
        {
            "id": node.id,
            "label": node.label,
            "size": node.size,
            "shape": node.shape,
            "image": node.image
        } for node in nodes
    ]
    edges_data = [
        {
            "from": edge.source,
            "to": edge.to,
            "label": edge.label
        } for edge in edges
    ]

    # 查看数据样式
    # print(nodes_data[:10])
    # print(edges_data[:10])

    html = f"""
        <style>
    #network-container {{
        background: #f5f5f5;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        border-radius: 12px;
        margin: 20px auto;
        padding: 15px;
        width: 90%;
        height: 85vh;  /* 使用视口高度单位 */
    }}
    </style>

    <div id="network-container"></div>
    <script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
    <script>
    // 定义节点和边数据
    const nodes = new vis.DataSet({json.dumps(nodes_data)});
    const edges = new vis.DataSet({json.dumps(edges_data)});

    // 配置选项
    const options = {{
        width: '100%',
        height: '100%',
        edges: {{
            arrows: {{ to: {{ enabled: true }} }},
            color: "#FF0000",
            font: {{ align: 'middle' }},
            smooth: {{ type: 'cubicBezier' }}
        }},
        nodes: {{
            borderWidth: 2,
            borderWidthSelected: 4,
            shadow: true
        }},
        layout: {{
            randomSeed: 42,   // 固定布局随机种子
            improvedLayout: true
        }},
        interaction: {{
            dragNodes: true,
            dragView: true,
            zoomSpeed: 0.3
        }},
        physics: {{
            stabilization: true,
            barnesHut: {{
                gravitationalConstant: -2000,
                springLength: 220
            }}
        }}
    }};

    // 初始化网络图
    const container = document.getElementById('network-container');
    const network = new vis.Network(container, {{ nodes, edges }}, options);

    // 绑定点击事件
    network.on("click", function(params) {{
        if (params.nodes.length > 0) {{
            const nodeId = params.nodes[0];
            const urlMap = {json.dumps(url_map)};
            const targetUrl = urlMap[nodeId];
            if (targetUrl) {{
                window.open(targetUrl, '_blank');
            }}
        }}
    }});
    </script>
    """
    return html


@st.cache_resource
def graph_rel(df_s = None,df_r = None):
    if df_r is None or df_s is None:
        script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        s_path = os.path.join(script_dir, 'data', 'region_data.csv')
        r_path = os.path.join(script_dir, 'data', 'linked_table.csv')

        df_source = pd.read_csv(s_path, encoding = 'gbk')
        df_relations = pd.read_csv(r_path, encoding = 'gbk')
    else:
        df_source = df_s
        df_relations = df_r

    # 处理节点和边数据
    nodes = []
    edges = []
    url_map = {}

    # 添加新闻节点
    for idx in range(len(df_source)):
        row = df_source.iloc[idx]
        # pic_url = row['picUrl'] if pd.notna(row[
        #                                         'picUrl']) else 'https://bpic.588ku.com/element_origin_min_pic/19/04/09/f934e2ee7054bb2cfc53b881edb5d84c.jpg'

        pic_url = 'https://bpic.588ku.com/element_origin_min_pic/19/04/09/f934e2ee7054bb2cfc53b881edb5d84c.jpg'
        nodes.append(Node(
            id = str(row['id']),
            label = row['title'],
            size = 25,
            shape = "circularImage",
            image = pic_url
        ))
        url_map[str(row['id'])] = row['url']

    # 添加新闻关系边
    for idx in range(len(df_relations)):
        row = df_relations.iloc[idx]

        edges.append(Edge(
            # source = str(int(row['source_id'])),
            # target = str(int(row['target_id'])),
            source = int(row['source_id']),
            target = int(row['target_id']),
            label = str(row['score'])
        ))


    # 生成并渲染 HTML
    html = generate_graph_html(nodes, edges, url_map)
    st.components.v1.html(html, height = 1000)


# 自定义样式表
def create_custom_styles():
    styles = getSampleStyleSheet()

    # 标题样式
    styles.add(ParagraphStyle(
        name = 'MainTitle',
        fontName = 'STKAITI',
        fontSize = 18,
        leading = 22,
        alignment = TA_CENTER,
        spaceAfter = 20
    ))

    # 章节标题
    styles.add(ParagraphStyle(
        name = 'SectionTitle',
        fontName = 'STKAITI',
        fontSize = 14,
        textColor = colors.darkblue,
        spaceBefore = 15,
        spaceAfter = 10
    ))

    # 正文样式
    styles.add(ParagraphStyle(
        name = 'Bodytext',
        fontName = 'STKAITI',
        fontSize = 10,
        leading = 14,
        alignment = TA_JUSTIFY,
        spaceAfter = 6,
        wordWrap = 'CJK'
    ))

    # 高亮样式
    styles.add(ParagraphStyle(
        name = 'Highlight',
        backColor = colors.red,
        borderPadding = 5,
        borderRadius = 3,
        borderWidth = 1,
        borderColor = colors.blue
    ))

    return styles


# 转换Markdown内容为PDF元素
def convert_markdown_to_elements(content, styles):
    elements = []
    list_stack = []  # 存储(列表项集合，列表类型，当前序号)

    def close_lists(level = 0):
        while len(list_stack) > level:
            items, ltype, num = list_stack.pop(0)
            elements.append(
                ListFlowable(
                    items,
                    bulletType = '1' if ltype == 'ordered' else 'bullet',
                    start = num if ltype == 'ordered' else None
                )
            )

    def process_formatting(text):
        return re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)

    for line in content.split('\n'):
        line = line.strip()
        if not line:
            continue

        # 处理主列表项（示例：2. ​**数据对比**）
        if ordered_match := re.match(r'^(\d+)\.\s*(.*)', line):
            close_lists()  # 关闭所有现有列表
            item_num = int(ordered_match.group(1))
            text = process_formatting(ordered_match.group(2))

            # 创建新有序列表容器
            list_stack.append(
                ([ListItem(Paragraph(text, styles['Bodytext']))],
                 'ordered',
                 item_num)
            )
            continue

        # 处理子列表项（示例：- 需要验证）
        if unordered_match := re.match(r'^-\s*(.*)', line):
            text = process_formatting(unordered_match.group(1))
            if not list_stack or list_stack[-1][1] != 'unordered':
                list_stack.append(([], 'unordered', None))
            list_stack[-1][0].append(
                ListItem(Paragraph(text, styles['Bodytext']))
            )
            continue

        # 处理普通文本
        close_lists()
        elements.append(Paragraph(process_formatting(line), styles['Bodytext']))

    # 处理未关闭的列表
    close_lists()
    # print(elements)
    return elements


# 生成完整PDF内容
def generate_pdf(data):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize = A4)
    styles = create_custom_styles()
    story = []

    # 主标题
    story.append(Paragraph("新闻分析报告", styles['MainTitle']))

    # 各章节处理
    for section_type, (content, _) in data.items():
        # 章节标题
        story.append(Paragraph({
                                   '汇总': '新闻概要',
                                   '分析': '详细分析',
                                   '高亮': '关键内容'
                               }[section_type], styles['SectionTitle']))

        # 内容转换
        story += convert_markdown_to_elements(content, styles)
        story.append(Spacer(1, 20))

    # 生成PDF
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


# 数据模拟函数
def generate_data():
    return {
        "metrics": {"total": 356, "avg_score": 0.72, "high_risk": 23},
        "geo_data": pd.DataFrame({
            'city': ['南昌', '赣州', '九江', '上饶'],
            'risk': [0.8, 0.65, 0.45, 0.7],
            'lat': [28.68, 25.83, 29.70, 28.47],
            'lon': [115.85, 114.93, 116.00, 117.97]
        })
    }


# 通过链接获取新闻内容
def fetch_content(url, timeout=3):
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

def create_jiangxi_map():
    """创建江西省地图"""
    # 地图基础设置
    nanchang_coords = [28.6845, 115.8878]
    m = folium.Map(
        location = nanchang_coords,
        zoom_start = 7,
        tiles = 'https://webrd02.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}',
        attr = '高德地图',
        control_scale = True
    )

    # 添加江西省边界
    jiangxi_geo = 'https://geo.datav.aliyun.com/areas_v3/bound/360000_full.json'
    folium.GeoJson(
        jiangxi_geo,
        name = '江西省边界',
        style_function = lambda x: {
            'fillColor': '#ffff00',
            'color': '#ff0000',
            'weight': 2,
            'fillOpacity': 0.2
        },
        control = False
    ).add_to(m)

    # 添加南昌标记
    folium.Marker(
        nanchang_coords,
        popup = folium.Popup('南昌市<br>江西省省会', max_width = 250),
        icon = folium.Icon(color = 'red', prefix = 'fa', icon = 'bullseye')
    ).add_to(m)

    # 添加工具
    folium.plugins.MousePosition().add_to(m)
    folium.plugins.Fullscreen().add_to(m)

    return m


if __name__ == '__main__':
    # graph_rel(df_s=None,df_r=None)
    print(fetch_content('https://www.sohu.com/a/871316406_313745?edtsign=F8BA5C2DC67D352AA34F3AD58546A3D8E0571564&edtcode=2PBU%2BTiMwCHq%2FwmFSXvzFA%3D%3D&scm=10001.663_14-200000.0.0.&_f=index_cpc_1_0&spm=smpc.channel_258.block4_314_Y6ubu8_1_fd.12.17420238060727z7LAvv_1090 '))