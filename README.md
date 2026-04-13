# NewsDetection

新闻可信度检测与分析系统（内部代号：赣舆智鉴 / NewsGuard）

## 项目简介

本项目是一个基于 Streamlit 框架开发的新闻内容检测可视化系统，核心功能为对新闻文本进行真实性判别（二分类：真实/虚假）。系统整合了多源数据采集、BERT 预训练模型推理及地理可视化能力，提供交互式检测界面与舆情监测看板。

## 技术栈

| 类别 | 技术/工具 |
|------|----------|
| 开发语言 | Python 3.8+ |
| Web 框架 | Streamlit |
| 深度学习 | PyTorch, Transformers (BERT) |
| 数据可视化 | streamlit-folium, Plotly |
| 外部接口 | 聚合数据（Juhe）API、微博平台 |
| 文本处理 | jieba（分词）、自定义停用词表 |

## 目录结构

```
NewsDetection/
├── Components/              # 前端交互组件
│   ├── scroll_news.py       # 新闻滚动展示组件
│   └── BasicFunction.py     # 地图绘制等基础函数
├── Juheapi/                 # 聚合数据 API 调用模块
│   ├── entertainment_api.py # 娱乐新闻接口
│   ├── finance_api.py       # 财经新闻接口
│   └── region_api.py        # 地域新闻接口
├── Pages_folder/            # 页面路由模块
│   ├── home.py              # 首页（检测看板）
│   ├── NewsDetecion.py      # 新闻检测页
│   ├── POM.py               # 舆情监测页
│   └── dailyData.py         # 数据加载与预处理
├── model/                   # 核心算法模块
│   ├── news_detection.py    # NewsDetector 类（模型加载与推理）
│   ├── mode_bert.py         # BERT 模型封装
│   ├── detect_LLM.py        # LLM 辅助检测接口
│   ├── emotion_reg.py       # 情感分析模块
│   ├── ThemesAnalysis.py    # 主题分析
│   ├── TopicAnalysis.py     # 话题聚类
│   ├── stopwords/           # 停用词表
│   └── some_pretrained_model.txt # 预训练模型来源说明
├── weibo-search/            # 微博内容检索模块
├── data/                    # 数据文件目录
├── demo.py                  # 系统主入口（Streamlit 应用）
└── ThemeConfig.json         # 界面主题配置
```

## 核心功能

### 1. 新闻可信度检测
- 基于 `bert-base-chinese` 预训练模型，冻结编码器参数，仅训练顶层分类器；
- 支持输入任意中文文本，输出二分类结果（真实/虚假）及对应置信度；
- 推理接口封装于 `model/news_detection.py` 的 `NewsDetector` 类，提供标准化预测方法。

### 2. 交互式检测界面
- 首页提供文本输入框，支持即时检测与结果展示；
- 结果面板显示判定标签、置信度数值、真实/虚假概率分布；
- 检测记录自动存入会话历史，支持回溯查看。

### 3. 多源数据采集
- 通过 `Juheapi` 模块调用聚合数据平台接口，获取娱乐、财经、地域等分类新闻；
- `weibo-search` 模块支持按关键词检索微博公开内容，用于舆情数据补充。

### 4. 可视化分析
- 实时风险新闻滚动展示（按时间过滤）；
- 基于 `streamlit-folium` 实现江西省域风险分布地图；
- 检测量、平均置信度、高风险条目数等指标看板。

### 5. 辅助分析能力
- 情感倾向分析（`emotion_reg.py`）；
- 新闻主题提取与聚类（`ThemesAnalysis.py`, `TopicAnalysis.py`）；
- 预留大语言模型（LLM）辅助分析接口（`detect_LLM.py`）。

## 环境配置

### 依赖安装
```bash
# 克隆仓库
git clone https://github.com/zhaoxia1/NewsDetection.git
cd NewsDetection

# 安装 Python 依赖（需确保已安装 PyTorch）
pip install streamlit transformers torch requests pandas streamlit-folium
```

### 模型资源准备
1. 下载 `bert-base-chinese` 预训练权重（可通过 Hugging Face 或本地路径加载）；
2. 将训练好的分类模型权重文件 `final_model.pth` 放置于 `model/` 目录；
3. 如需使用 LLM 辅助功能，请在 `detect_LLM.py` 中配置对应 API 密钥。

### API 配置
在 `Juheapi/` 各接口文件中填写有效的聚合数据 API Key：
```python
apiKey = 'your_juhe_api_key_here'
```

## 运行方式

```bash
# 启动 Streamlit 应用
streamlit run demo.py
```

系统默认在 `http://localhost:8501` 启动，界面包含三个功能页签：
- **首页**：综合看板，含快速检测、风险新闻、风险地图；
- **新闻检测**：专注单条新闻的深度分析；
- **舆情监测**：多维度舆情数据展示与趋势分析。

## 模型说明

`NewsDetector` 类关键参数：
```python
class NewsDetector:
    def __init__(self,
                 model_path='final_model.pth',  # 分类器权重路径
                 bert_path='bert-base-chinese'): # BERT 预训练模型路径
        ...
    
    def predict(self, text: str) -> dict:
        """
        返回格式：
        {
            "label": 0/1,
            "label_text": "real"/"fake",
            "confidence": float,  # 预测类别概率
            "prob_real": float,
            "prob_fake": float,
            "error": str or None
        }
        """
```

模型结构：
- 编码器：`bert-base-chinese`（768 维隐藏层，参数冻结）；
- 分类头：`Linear(768→256) → ReLU → Dropout(0.3) → Linear(256→2)`；
- 输入处理：最大长度 512，截断+填充，使用 `[CLS]` 向量作为句子表示。

## 注意事项

1. 本系统为研究原型，检测结果仅供参考，不建议直接用于生产环境的关键决策；
2. 调用第三方 API 时请遵守其服务条款与频率限制；
3. 涉及用户生成内容（如微博数据）的处理，需符合《网络安全法》《个人信息保护法》等相关法规；
4. 模型性能依赖于训练数据分布，跨领域使用时建议重新评估或微调。

## 项目状态

- 当前版本：原型系统（截至 2025 年 5 月）
- 主要语言：Python (98%), JavaScript (2%)
- 许可证：未明确指定，建议联系作者确认使用权限

## 联系方式

- 作者：zhaoxia1
- 仓库地址：https://github.com/zhaoxia1/NewsDetection
- 问题反馈：请通过 [GitHub Issues](https://github.com/zhaoxia1/NewsDetection/issues) 提交

---

> 注：本文档内容严格依据仓库实际代码编写，未实现的功能（如模型训练脚本、完整评估流程、用户认证等）未予描述。如需扩展功能，建议参考现有模块结构进行开发。
