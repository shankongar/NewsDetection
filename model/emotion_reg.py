import os.path
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
import streamlit as st

@st.cache_resource
def load_emotion_model():
    model_name = os.path.join(os.path.dirname(__file__),"Sentiment_analysis")
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(model_name)
    return model, tokenizer


def predict_sentiment_two(texts):
    '''
    预测文本的情感
    :param texts: 文本列表（单元素）
    :param pos: 位置，radar or Insight
    :return: 情感标签 或 含概率的字典（Insight模式）
    '''
    model, tokenizer = load_emotion_model()
    inputs = tokenizer(texts, return_tensors = "pt", truncation = True, padding = True, max_length = 512)

    with torch.no_grad():
        outputs = model(**inputs)

    probabilities = torch.nn.functional.softmax(outputs.logits, dim = -1)

    sentiment_map = {0: "负面", 1: "负面", 2: "中立", 3: "正面", 4: "正面"}
    res = [sentiment_map[p] for p in torch.argmax(probabilities, dim = -1).tolist()]
    
    return res[0] if texts else None

def predict_sentiment_five(texts):
    '''
    预测文本的情感
    :param texts: 文本列表（单元素）
    :param pos: 位置，radar or Insight
    :return: 情感标签 或 含概率的字典（Insight模式）
    '''
    model, tokenizer = load_emotion_model()
    inputs = tokenizer(texts, return_tensors = "pt", truncation = True, padding = True, max_length = 512)

    with torch.no_grad():
        outputs = model(**inputs)

    probabilities = torch.nn.functional.softmax(outputs.logits, dim = -1)

    # 五分类标签映射
    sentiment_map = {
        0: "Very Negative",
        1: "Negative",
        2: "Neutral",
        3: "Positive",
        4: "Very Positive"
    }

    # 五分类权重设置
    sentiment_weights = torch.tensor([0.0, 0.25, 0.5, 0.75, 1.0])
    
    # 计算情感得分（批量计算）
    scores = torch.sum(probabilities * sentiment_weights, dim=1)
    
    # 获取单个文本结果（假设单文本输入）
    emotion = sentiment_map[torch.argmax(probabilities).item()]
    probs = probabilities[0].tolist()


    # 构造类似emotion_analysis的返回结构
    return {
        'emotion': emotion,
        'score': round(scores[0].item(), 4),
        'very_negative_prob': probs[0],  # 第0类概率
        'negative_prob': probs[1],  # 第1类概率
        'neutral_prob': probs[2],  # 第2类概率
        'positive_prob': probs[3],  # 第3类概率
        'very_positive_prob': probs[4]  # 第4类概率
    }