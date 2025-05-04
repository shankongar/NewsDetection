# 语义依存标签中英文映射表 (基于LTP 4.x官方文档)
semantic_role_map = {
tag.lower(): relation for tag, relation in {
        "Agt": "施事关系",
        "Exp": "当事关系",
        "Aft": "感事关系",
        "Poss": "领事关系",
        "Pat": "受事关系",
        "Cont": "客事关系",
        "Prod": "成事关系",
        "Orig": "源事关系",
        "Datv": "涉事关系",
        "Comp": "比较角色",
        "Belg": "属事角色",
        "Clas": "类事角色",
        "Accd": "依据角色",
        "Reas": "缘故角色",
        "Int": "意图角色",
        "Cons": "结局角色",
        "Mann": "方式角色",
        "Tool": "工具角色",
        "Malt": "材料角色",
        "Time": "时间角色",
        "Loc": "空间角色",
        "Proc": "历程角色",
        "Dir": "趋向角色",
        "Sco": "范围角色",
        "Quan": "数量角色",
        "Qp": "数量数组",
        "Freq": "频率角色",
        "Seq": "顺序角色",
        "Desc": "描写角色",
        "Feat": "描写角色",
        "Host": "宿主角色",
        "Nmod": "名字修饰角色",
        "Tmod": "时间修饰角色",
        "r + main role": "反角色",
        "d + main role": "嵌套角色",
        "eCoo": "并列关系",
        "eSelt": "选择关系",
        "eEqu": "等同关系",
        "ePrec": "先行关系",
        "eSucc": "顺承关系",
        "eProg": "递进关系",
        "eAdvt": "转折关系",
        "eCau": "原因关系",
        "eResu": "结果关系",
        "eInf": "推论关系",
        "eCond": "条件关系",
        "eSupp": "假设关系",
        "eConc": "让步关系",
        "eMetd": "手段关系",
        "ePurp": "目的关系",
        "eAban": "割舍关系",
        "ePref": "选取关系",
        "eSum": "总括关系",
        "eRect": "分叙关系",
        "mConj": "连词标记",
        "mAux": "的字标记",
        "mPrep": "介词标记",
        "mTone": "语气标记",
        "mTime": "时间标记",
        "mRang": "范围标记",
        "mDegr": "程度标记",
        "mFreq": "频率标记",
        "mDir": "趋向标记",
        "mPars": "插入语标记",
        "mNeg": "否定标记",
        "mMod": "情态标记",
        "mPunc": "标点标记",
        "mPept": "重复标记",
        "mMaj": "多数标记",
        "mVain": "实词虚化标记",
        "mSepa": "离合标记",
        "Root": "根节点"
    }.items()
}

from pyvis.network import Network
import networkx as nx
import os
import json
from zhipuai import ZhipuAI
from ltp import LTP
import warnings
import streamlit as st

warnings.filterwarnings("ignore", category=FutureWarning)
ltp = LTP(pretrained_model_name_or_path=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'model/ltp_base'), local_files_only=True)

def visualize_sdpg(sentence, cws, sdpg):
    cws.insert(0, 'root')
    G = nx.DiGraph()

    # 添加节点（带索引校验）
    for idx in range(len(cws)):
        G.add_node(idx, label=cws[idx], color="#E8EAF6", level=idx)

    # 添加边（带关系过滤）
    valid_edges = []
    for edge in sdpg:
        target_idx, source_idx, rel = edge
        if source_idx < len(cws) and target_idx < len(cws) and rel.lower() in semantic_role_map.keys():
            valid_edges.append((source_idx, target_idx, rel))
        else:
            print(f"无效边: {edge} 被忽略")

    # 转换标签为中文
    for s, t, rel in valid_edges:
        rel_zh = semantic_role_map.get(rel.lower(), rel.lower())
        G.add_edge(s, t, label=rel_zh, arrows="to", color="#5C6BC0")

    # 创建网络对象
    net = Network(
        height="770px",
        width="100%",
        directed=True,
        notebook=True,
    )
    net.from_nx(G)
    return net.generate_html()

def generate_rule_based_analysis(sdpg_data, cws):
    """基于规则的语义分析生成"""
    analysis = []
    
    # 提取核心谓词
    root_edges = [e for e in sdpg_data if e[1] == 0]
    if root_edges:
        root_verb = cws[root_edges[0][0]]
        analysis.append(f"句子核心谓语为【{root_verb}】，主要语义关系包括：")

    # 关键关系分类统计
    relation_count = {}
    for edge in sdpg_data:
        rel = semantic_role_map.get(edge[2].lower(), edge[2])
        relation_count[rel] = relation_count.get(rel, 0) + 1

    # 生成统计说明
    if relation_count:
        analysis.append("语义角色分布：")
        for rel, count in relation_count.items():
            analysis.append(f"- {rel} 出现{count}次")

    # 重点关系解释
    for s, t, rel in sdpg_data:
        rel_zh = semantic_role_map.get(rel.lower(), rel)
        source_word = cws[s]
        target_word = cws[t]
        
        if rel_zh == "施事关系":
            analysis.append(f"【{source_word}】是动作【{target_word}】的发出者")
        elif rel_zh == "受事关系":
            analysis.append(f"【{source_word}】是动作【{target_word}】的承受者")
        elif rel_zh == "时间角色":
            analysis.append(f"时间信息【{source_word}】修饰事件【{target_word}】")

    return analysis

def generate_zhipu_analysis(sentence, sdpg_json):
    """调用智谱AI生成解释"""
    api_key = "your_api_key" 
    
    try:
        client = ZhipuAI(api_key=api_key)
        response = client.chat.completions.create(
            model="glm-4-plus",
            messages=[
                {
                    "role": "system",
                    "content": "你是一个资深中文语言学家，擅长分析语义依存关系"
                },
                {
                    "role": "user",
                    "content": f"""
                    请根据以下语义依存分析结果，用简洁的中文解释句子的结构及句子的关键信息：
                    原句：{sentence}
                    依存分析结果（JSON格式）：
                    {json.dumps(sdpg_json, indent=2, ensure_ascii=False)}

                    要求：
                    1. 指出句子核心谓词
                    2. 说明主要实体之间的关系及意义
                    3. 分析特殊语义角色（如否定、时间等）的作用
                    4. 提取出句子中的关键信息（如人名、地名、时间等），并且此部分尽量在50字以内
                    5. 输出不超过300字
                    """
                }
            ],
            temperature=0.3
        )
        
        if response.choices:
            return response.choices[0].message.content
        return "生成失败：无返回内容"
        
    except Exception as e:
        print(f"智谱API调用异常：{str(e)}")
        return f"分析生成失败：{str(e)}"

def SDA(sentence):
    st.header('实体分析网络')
    
    # 语义分析处理
    result = ltp.pipeline(sentence, tasks=["cws", "sdpg"])
    # print(result.cws)
    cws = ['root'] + result.cws
    
    # 生成可视化
    html_content = visualize_sdpg(sentence, cws, result.sdpg)
    st.components.v1.html(html_content, height=650)
    
    # 文字说明部分
    with st.expander("📝 语义分析说明", expanded=True):
        # 转换数据格式
        sdpg_json = [{
            "source": cws[edge[1]],
            "target": cws[edge[0]],
            "relation": semantic_role_map.get(edge[2].lower(), edge[2])
        } for edge in result.sdpg]
        
        # 生成两种说明
        tab1, tab2 = st.tabs(["大模型释义", "规则分析"])
        
        with tab1:
            with st.spinner("智谱AI分析中..."):
                zhipu_analysis = generate_zhipu_analysis(sentence, sdpg_json)
            st.write("#### 大模型解释")
            if "API调用失败" in zhipu_analysis:
                st.error(zhipu_analysis)
            else:
                st.markdown(f"> {zhipu_analysis}")
        
        with tab2:
            rule_based = generate_rule_based_analysis(result.sdpg, cws)
            st.write("#### 基于规则的语义分析")
            for line in rule_based:
                st.markdown(f"• {line}")
                

    # 样式优化
    st.markdown("""
    <style>
    .stExpander {
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        padding: 12px;
        margin-top: 1rem;
    }
    [data-testid="stMarkdownContainer"] ul {
        padding-left: 1.2rem;
    }
    </style>
    """, unsafe_allow_html=True)

# 使用示例
if __name__ == '__main__':
    text = '''
    “埃隆自己也说过，有时候你做事会犯错，然后你会纠正错误。我接受犯错。”万斯在接受采访时说，“我也认为，你必须迅速纠正这些错误。
    但我也非常清楚，政府中有很多优秀的人——很多人做得非常好。我们希望尽可能多地保留政府中行之有效的部分，同时剔除不起效的部分。”万斯继续说。
    CNN 称，这是白宫高层官员首次承认马斯克在政府效率部的团队工作时犯了一些错误。
    NBC补充称，马斯克今年2月曾将联邦工作人员概括为“欺诈者”，并表示他们不能被信任。万斯对此回应称，“明显有很多人是收钱不干活的”。
    '''
    SDA(text)