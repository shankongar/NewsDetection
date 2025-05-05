import torch
from torch import nn
# from mode_bert import SLMModel_onlycontent  # 确保模型定义可用
from transformers import BertTokenizer, BertModel
import os

class SLMModel_onlycontent(nn.Module):
    # 保持原有模型结构不变
    def __init__(self, bert_model, hidden_size = 256, num_labels = 2):
        super(SLMModel_onlycontent, self).__init__()
        self.bert = bert_model
        for param in self.bert.parameters():
            param.requires_grad = False
        self.dropout = nn.Dropout(0.3)
        self.classifier = nn.Sequential(
            nn.Linear(768, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_size, num_labels)
        )

    def forward(self, content_input_ids, content_attention_mask):
        content_outputs = self.bert(input_ids = content_input_ids,
                                    attention_mask = content_attention_mask)
        content_pooled_output = content_outputs.pooler_output
        logits = self.classifier(content_pooled_output)
        return logits


class NewsDetector:
    def __init__(self,
                 model_path = 'final_model.pth',
                 bert_path = 'bert-base-chinese'):
        """
        初始化检测器
        :param model_path: 训练好的模型权重路径
        :param bert_path: BERT模型路径（本地或huggingface名称）
        """
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.max_length = 512  # 与训练时保持一致

        # 加载资源
        self.tokenizer = BertTokenizer.from_pretrained(bert_path)
        self.bert_model = BertModel.from_pretrained(bert_path)
        self.model = self._load_model(model_path)

    def _load_model(self, model_path):
        """加载训练好的模型"""
        model = SLMModel_onlycontent(self.bert_model)
        model.load_state_dict(
            torch.load(model_path, map_location = torch.device(self.device),weights_only = True)
        )
        model.to(self.device)
        model.eval()
        return model

    def predict(self, text):
        """
        执行预测
        :param text: 要检测的文本内容
        :return: 字典格式的预测结果
        """
        try:
            with torch.no_grad():
                # 文本编码
                encoding = self.tokenizer.encode_plus(
                    text,
                    add_special_tokens = True,
                    max_length = self.max_length,
                    padding = "max_length",
                    truncation = True,
                    return_tensors = "pt"
                )

                # 转换为张量
                input_ids = encoding["input_ids"].to(self.device)
                attention_mask = encoding["attention_mask"].to(self.device)

                # 模型预测
                logits = self.model(input_ids, attention_mask)
                probs = torch.softmax(logits, dim = 1)[0]

                # 解析结果
                label = torch.argmax(probs).item()
                confidence = probs[label].item()

                return {
                    "label": label,
                    "label_text": "fake" if label == 1 else "real",
                    "confidence": confidence,
                    "prob_real": probs[0].item(),
                    "prob_fake": probs[1].item(),
                    "error": None
                }
        except Exception as e:
            return {
                "error": str(e),
                "label": None,
                "label_text": None,
                "confidence": None,
                "prob_real": None,
                "prob_fake": None
            }


# 使用示例 --------------------------
if __name__ == "__main__":
    # 初始化检测器（自动加载模型）
    detector = NewsDetector(
        model_path = os.path.join(os.path.dirname(__file__), 'final_model.pth'),
        bert_path = os.path.join(os.path.dirname(__file__), "bert-base-chinese")
    )

    # 示例文本
    test_text = "近日某明星被曝出轨，据知情人士透露..."

    # 执行预测
    result = detector.predict(test_text)

    # 输出结果
    if result["error"]:
        print(f"预测失败: {result['error']}")
    else:
        print(f"预测结果: [{result['label_text']}]")
        print(f"置信度: {result['confidence']:.2%}")
        print(f"真实概率: {result['prob_real']:.2%}")
        print(f"虚假概率: {result['prob_fake']:.2%}")