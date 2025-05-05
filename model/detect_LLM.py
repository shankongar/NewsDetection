import torch, os
from transformers import BertTokenizer
import numpy as np
import torch.nn as nn
from transformers import BertModel, BertTokenizer
import torch.nn.functional as F

class EnhancedMMOE(nn.Module):
    def __init__(self, bert_path, num_experts=3, expert_dim=768,
                 num_labels_2=4, num_labels_3=3, stat_feature_dim=3):
        super().__init__()
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.bert = BertModel.from_pretrained(bert_path).to(self.device)

        # 冻结和解冻层
        for param in self.bert.parameters():
            param.requires_grad = False
        total_layers = self.bert.config.num_hidden_layers
        for layer_idx in [total_layers -2 ,total_layers - 1]:
            for param in self.bert.encoder.layer[layer_idx].parameters():
                param.requires_grad = True
        

        self.gate_networks = nn.ModuleDict({
            task: nn.Sequential(
                nn.Linear(self.bert.config.hidden_size, 256),
                nn.GELU(),
                nn.LayerNorm(256),
                nn.Linear(256, num_experts)
            ).to(self.device) for task in ["label", "model", "source"]
        })
        class ExpertBlock(nn.Module):
            def __init__(self, dim):
                super().__init__()
                self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
                self.net = nn.Sequential(
                    nn.Linear(dim, dim*2),
                    nn.GELU(),
                    nn.LayerNorm(dim*2),
                    nn.Linear(dim*2, dim),
                    nn.Dropout(0.1)
                ).to(self.device)
                self.ln = nn.LayerNorm(dim).to(self.device)
            def forward(self, x):
                return self.ln(x + self.net(x))
            
        # 共享专家层（增加Dropout）
        self.shared_experts = nn.ModuleList([
            nn.Sequential(
                ExpertBlock(self.bert.config.hidden_size),
                nn.Dropout(0.1),
                ExpertBlock(self.bert.config.hidden_size)
            ).to(self.device)
            for _ in range(num_experts)
        ]).to(self.device)


        # 任务专家层
        self.task_experts = nn.ModuleDict({
            "label": nn.ModuleList([nn.Linear(expert_dim, expert_dim).to(self.device)
                                    for _ in range(num_experts)]),
            "model": nn.ModuleList([nn.Linear(expert_dim, expert_dim).to(self.device)
                                    for _ in range(num_experts)]),
            "source": nn.ModuleList([nn.Linear(expert_dim, expert_dim).to(self.device)
                                     for _ in range(num_experts)])
        })

        # 任务特征加权（使用可学习参数和softmax）
        self.task_weighting = nn.Linear(expert_dim * 3, 3).to(self.device)

        # 统计特征转换层
        self.stat_feature_transform = nn.Linear(stat_feature_dim, expert_dim).to(self.device)

        # 预测头
        self.label_head = nn.Sequential(
            nn.Linear(expert_dim*2, 256),
            nn.GELU(),
            nn.LayerNorm(256),
            nn.Linear(256, 2)
        ).to(self.device)
        self.model_head = nn.Linear(expert_dim, num_labels_2).to(self.device)
        self.source_head = nn.Linear(expert_dim, num_labels_3).to(self.device)

    def forward(self, input_ids, attention_mask, stat_features=None):
        input_ids = input_ids.to(self.device)
        attention_mask = attention_mask.to(self.device)

        outputs = self.bert(input_ids, attention_mask)
        x = outputs.last_hidden_state[:, 0, :]

        # 共享专家层处理
        shared_outputs = torch.stack([expert(x) for expert in self.shared_experts], dim=1)
        x = shared_outputs.sum(dim=1)

        # 任务门控
        gate_weights = {task: F.softmax(gate(x), dim=1).unsqueeze(-1)
                        for task, gate in self.gate_networks.items()}

        # 任务专家处理
        task_features = {}
        for task in ["label", "model", "source"]:
            expert_outputs = torch.stack([expert(x) for expert in self.task_experts[task]], dim=1)
            task_features[task] = (gate_weights[task] * expert_outputs).sum(dim=1)

        # 任务特征加权
        combined_features = torch.cat([task_features["label"], task_features["model"], task_features["source"]], dim=-1)
        weights = F.softmax(self.task_weighting(combined_features), dim=-1)
        label_feature = (
                weights[:, 0].unsqueeze(-1) * task_features["label"] +
                weights[:, 1].unsqueeze(-1) * task_features["model"] +
                weights[:, 2].unsqueeze(-1) * task_features["source"]
        )

        # 如果传入了统计特征，则进行转换并拼接到 label_feature 上
        if stat_features is not None:
            stat_features = stat_features.to(self.device)
            stat_transformed = F.relu(self.stat_feature_transform(stat_features))
            label_feature = torch.cat([label_feature, stat_transformed], dim=-1)

        # 预测输出
        label_out = self.label_head(label_feature)
        model_out = self.model_head(task_features["model"])
        source_out = self.source_head(task_features["source"])

        return label_out, model_out, source_out


class EnhancedMMOEPredictor:
    def __init__(self, model, bert_path, label_vocab, model_vocab=None, source_vocab=None, max_length=128):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = model
        self.model.eval()  # 切换到评估模式
        self.tokenizer = BertTokenizer.from_pretrained(bert_path)
        self.max_length = max_length
        
        # 标签映射字典
        self.label_vocab = label_vocab
        self.model_vocab = model_vocab
        self.source_vocab = source_vocab

    def compute_stat_features(self, input_ids, attention_mask):
        """
        整合后的统计特征计算函数
        输入参数保持与模型训练时一致的归一化方式
        """
        seq_length = input_ids.size(1)
        norm_len = attention_mask.sum(dim=1, keepdim=True).float() / seq_length
        mean_token = input_ids.float().mean(dim=1, keepdim=True) / 50000.
        std_token = input_ids.float().std(dim=1, keepdim=True) / 50000.
        return torch.cat([norm_len, mean_token, std_token], dim=1)  # shape: (batch_size, 3)

    def preprocess(self, texts):
        """升级版预处理函数，支持自动特征计算"""
        # 统一转换为列表格式
        if isinstance(texts, str):
            texts = [texts]
            is_single = True
        else:
            is_single = False

        # Tokenization
        encodings = self.tokenizer(
            texts,
            max_length=self.max_length,
            padding='longest',
            truncation=True,
            return_tensors='pt'
        )
        
        # 自动计算统计特征（如果未提供）
        stat_tensor = self.compute_stat_features(
            encodings['input_ids'].to(self.device),
            encodings['attention_mask'].to(self.device)
        ).to(self.device)


        return {
            'input_ids': encodings['input_ids'].to(self.device),
            'attention_mask': encodings['attention_mask'].to(self.device),
            'stat_features': stat_tensor
        }

    def postprocess(self, outputs):
        """后处理函数保持不变"""
        label_logits, model_logits, source_logits = outputs
        
        # 转换为概率分布
        label_probs = torch.softmax(label_logits, dim=-1)
        model_probs = torch.softmax(model_logits, dim=-1)
        source_probs = torch.softmax(source_logits, dim=-1)
        
        # 获取预测结果
        label_preds = torch.argmax(label_probs, dim=-1).cpu().numpy()
        model_preds = torch.argmax(model_probs, dim=-1).cpu().numpy()
        source_preds = torch.argmax(source_probs, dim=-1).cpu().numpy()
        
        # 转换为可读标签
        results = []
        for l, m, s in zip(label_preds, model_preds, source_preds):
            results.append({
                'label': self.label_vocab.get(l.item(), 'unknown'),
                'model': self.model_vocab.get(m.item(), 'unknown') if self.model_vocab else 'unknown',
                'source': self.source_vocab.get(s.item(), 'unknown') if self.source_vocab else 'unknown',
                'label_prob': label_probs.cpu().detach().numpy()[0],
                'model_prob': model_probs.cpu().detach().numpy()[0],
                'source_prob': source_probs.cpu().detach().numpy()[0]
            })
        return results[0] if len(results) == 1 else results

    def predict(self, texts):
        """升级版预测流程，支持自动特征生成"""
        # 预处理（现在会自动处理特征计算）
        inputs = self.preprocess(texts)
        
        # 模型推理
        with torch.no_grad():
            outputs = self.model(
                input_ids=inputs['input_ids'],
                attention_mask=inputs['attention_mask'],
                stat_features=inputs['stat_features']
            )
        
        return self.postprocess(outputs)


def predict_text(text):
    model_path = os.path.join(os.path.dirname(__file__), 'detect_LLM.pth')
    bert_path = os.path.join(os.path.dirname(__file__), 'cn-macbert')
    label_vocab = {0: "人工编写", 1: "AI生成"}
    model = EnhancedMMOE(bert_path=bert_path, num_experts=3, expert_dim=768)
    predictor = EnhancedMMOEPredictor(model, bert_path, label_vocab, label_vocab, label_vocab)
    result = predictor.predict(text)
    if isinstance(text, str):
        return (result['label'], max(result['label_prob']))
    else:
        return [(r['label'], max(r['label_prob'])) for r in result]

# 使用示例 ---------------------------------------------------
if __name__ == "__main__":
    LABEL_VOCAB = {0: "人工编写", 1: "大模型生成"}

    folder_path = os.path.dirname(__file__)

    model = EnhancedMMOE(
        bert_path=os.path.join(folder_path, "cn-macbert"),
        num_experts=3,
        expert_dim=768, 
    )

    # 初始化预测器
    predictor = EnhancedMMOEPredictor(
        model=model,
        bert_path=os.path.join(folder_path, "cn-macbert"),
        label_vocab=LABEL_VOCAB
    )

    # 单个样本预测
    sample_text = "这个产品的用户体验非常出色"
    result = predictor.predict(sample_text)
    print(result)
    print("单样本预测结果：", result['label'], max(result['label_prob']))

    # 批量预测
    batch_texts = [
        "质量很差，不推荐购买",
        "服务态度非常好，五星好评",
        "中规中矩，没有特别突出的地方"
    ]
    batch_results = predictor.predict(batch_texts)
    print("\n批量预测结果：")
    for res in batch_results:
        print(res)

    # 测试文本生成来源检测器
    print("\n测试文本生成来源检测器：")
    print(predict_text(sample_text))
    print(predict_text(batch_texts))