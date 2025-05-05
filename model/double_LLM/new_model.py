import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from transformers import BertTokenizer, BertModel, AdamW
from sklearn.metrics import accuracy_score, classification_report, roc_auc_score, f1_score
import json
import pandas as pd
from tqdm import tqdm
import torch.nn.functional as F

# 固定随机种子
torch.manual_seed(42)

class NewsDataset(Dataset):
    def __init__(self, json_path, tokenizer, max_len=512):
        self.tokenizer = tokenizer
        self.max_len = max_len

        # 加载 JSON 数据
        with open(json_path, 'r') as f:
            self.data = json.load(f)

        # 提取文本字段和标签，并过滤掉任何可能导致问题的数据点
        self.content = []
        self.analyze = []
        self.comments = []
        self.labels = []

        for item in self.data:
            text = item.get('text', '').strip()
            analyze = item.get('analyze', '').strip()
            comments = item.get('comments', [])
            label = item.get('label')

            # 确保内容、分析和评论都不是空的，并且标签是一个有效的整数
            if text and analyze and comments and isinstance(label, int):
                self.content.append(text)
                self.analyze.append(analyze)
                self.comments.append(comments)
                self.labels.append(label)

    def __len__(self):
        return len(self.content)

    def __getitem__(self, idx):
        content = self.content[idx]
        analyze = self.analyze[idx]
        comments = self.comments[idx]
        label = self.labels[idx]

        # 对于 comments，如果它是字符串列表，我们需要合并成单个字符串或者分别编码每个评论
        if isinstance(comments, list):  # 如果 comments 是列表类型
            # 合并非空评论
            comments = ' '.join([str(c) for c in comments if str(c).strip()])
        
        # 检查是否为空字符串或 None 并替换为默认值
        content = content.strip() or ''
        analyze = analyze.strip() or ''
        comments = comments.strip() or ''

        content_encoding = self.tokenizer.encode_plus(
            content,
            add_special_tokens=True,
            max_length=self.max_len,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )

        analyze_encoding = self.tokenizer.encode_plus(
            analyze,
            add_special_tokens=True,
            max_length=self.max_len,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )

        comments_encoding = self.tokenizer.encode_plus(
            comments,
            add_special_tokens=True,
            max_length=self.max_len,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )

        return {
            'content_input_ids': content_encoding['input_ids'].flatten(),
            'content_attention_mask': content_encoding['attention_mask'].flatten(),
            'analyze_input_ids': analyze_encoding['input_ids'].flatten(),
            'analyze_attention_mask': analyze_encoding['attention_mask'].flatten(),
            'comments_input_ids': comments_encoding['input_ids'].flatten(),
            'comments_attention_mask': comments_encoding['attention_mask'].flatten(),
            'labels': torch.tensor(label, dtype=torch.long)
        }

class SimilarityAttentionFusionLayer(nn.Module):
    def __init__(self):
        super(SimilarityAttentionFusionLayer, self).__init__()
        self.fusion = nn.Linear(768 * 3, 768)

    def forward(self, content_cls_token, analyze_cls_token, comments_cls_token):
        # 计算每对特征之间的余弦相似度
        content_analyze_similarity = F.cosine_similarity(content_cls_token, analyze_cls_token, dim=1).unsqueeze(1)
        content_comments_similarity = F.cosine_similarity(content_cls_token, comments_cls_token, dim=1).unsqueeze(1)
        analyze_comments_similarity = F.cosine_similarity(analyze_cls_token, comments_cls_token, dim=1).unsqueeze(1)

        # 计算相似度的权重（基于相似度的注意力机制）
        similarity_weights = torch.cat((content_analyze_similarity, content_comments_similarity, analyze_comments_similarity), dim=1)
        similarity_weights = F.softmax(similarity_weights, dim=1)  # Softmax确保权重和为1

        # 使用相似度权重对特征进行加权求和
        weighted_content = similarity_weights[:, 0].unsqueeze(1) * content_cls_token
        weighted_analyze = similarity_weights[:, 1].unsqueeze(1) * analyze_cls_token
        weighted_comments = similarity_weights[:, 2].unsqueeze(1) * comments_cls_token

        # 合并加权后的特征
        fused_features = torch.cat((weighted_content, weighted_analyze, weighted_comments), dim=1)  # [batch_size, 768 * 3]
        fused_features = self.fusion(fused_features)  # [batch_size, 768]
        return fused_features

class AttentionFusionLayer(nn.Module):
    def __init__(self):
        super(AttentionFusionLayer, self).__init__()
        self.fusion = nn.Linear(768 * 3, 768)

        # 注意力权重生成器
        self.attention_weights = nn.Linear(768*3, 3)  # 生成三个权重

    def forward(self, content_cls_token, analyze_cls_token, comments_cls_token):
        # 合并输入特征
        combined_features = torch.cat((content_cls_token, analyze_cls_token, comments_cls_token), dim=1)  # [batch_size, 768 * 3]

        # 计算注意力权重
        attention_scores = self.attention_weights(combined_features)  # [batch_size, 3]
        attention_weights = F.softmax(attention_scores, dim=1)  # Softmax归一化，确保权重和为1

        # 使用注意力权重加权特征
        weighted_content = attention_weights[:, 0].unsqueeze(1) * content_cls_token
        weighted_analyze = attention_weights[:, 1].unsqueeze(1) * analyze_cls_token
        weighted_comments = attention_weights[:, 2].unsqueeze(1) * comments_cls_token

        # 合并加权后的特征
        fused_features = self.fusion(torch.cat((weighted_content, weighted_analyze, weighted_comments), dim=1))  # [batch_size, 768]
        return fused_features

class GatedFusionLayer(nn.Module):
    def __init__(self):
        super(GatedFusionLayer, self).__init__()
        # 门控生成器
        self.gate_content = nn.Linear(768, 1)
        self.gate_analyze = nn.Linear(768, 1)
        self.gate_comments = nn.Linear(768, 1)

        # 融合层
        self.fusion = nn.Linear(768 * 3, 768)

    def forward(self, content_cls_token, analyze_cls_token, comments_cls_token):
        # 计算每个输入的门控值
        gate_content = torch.sigmoid(self.gate_content(content_cls_token))  # [batch_size, 1]
        gate_analyze = torch.sigmoid(self.gate_analyze(analyze_cls_token))  # [batch_size, 1]
        gate_comments = torch.sigmoid(self.gate_comments(comments_cls_token))  # [batch_size, 1]

        # 门控加权特征
        gated_content = gate_content * content_cls_token
        gated_analyze = gate_analyze * analyze_cls_token
        gated_comments = gate_comments * comments_cls_token

        # 合并加权后的特征
        fused_features = self.fusion(torch.cat((gated_content, gated_analyze, gated_comments), dim=1))  # [batch_size, 768]
        return fused_features


class SLMModel(nn.Module):
    def __init__(self, bert_model, hidden_size=256, num_labels=2):
        super(SLMModel, self).__init__()
        self.bert = bert_model
        # 冻结BERT参数, 微调最后一层
        for param in self.bert.parameters():
            param.requires_grad = False
        for param in self.bert.encoder.layer[-1].parameters():
            param.requires_grad = True

        # 定义融合层
        self.similarity_fusion_layer = SimilarityAttentionFusionLayer()
        self.attention_fusion_layer = AttentionFusionLayer()
        self.gated_fusion_layer = GatedFusionLayer()
        
        # 分类器
        self.classifier = nn.Sequential(
            nn.Linear(768*3, hidden_size),  # 768 输入维度
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_size, num_labels)
        )

    def forward(self, content_input_ids, content_attention_mask, 
                analyze_input_ids, analyze_attention_mask, 
                comments_input_ids, comments_attention_mask):
        # 提取BERT特征
        content_outputs = self.bert(input_ids=content_input_ids, attention_mask=content_attention_mask)
        analyze_outputs = self.bert(input_ids=analyze_input_ids, attention_mask=analyze_attention_mask)
        comments_outputs = self.bert(input_ids=comments_input_ids, attention_mask=comments_attention_mask)

        # 获取 last_hidden_state
        content_last_hidden_state = content_outputs.last_hidden_state
        analyze_last_hidden_state = analyze_outputs.last_hidden_state
        comments_last_hidden_state = comments_outputs.last_hidden_state
        
        # 调整维度: 只取 [CLS] 标记的输出
        content_last_hidden_state = content_last_hidden_state[:, 0, :]  # Shape: [batch_size, hidden_dim]
        analyze_last_hidden_state = analyze_last_hidden_state[:, 0, :]
        comments_last_hidden_state = comments_last_hidden_state[:, 0, :]

        # 使用融合层
        fused_features_sim = self.similarity_fusion_layer(content_last_hidden_state, analyze_last_hidden_state, comments_last_hidden_state)
        fused_features_att = self.attention_fusion_layer(content_last_hidden_state, analyze_last_hidden_state, comments_last_hidden_state)
        fused_features_gated = self.gated_fusion_layer(content_last_hidden_state, analyze_last_hidden_state, comments_last_hidden_state)
        # 合并三种融合方式的特征
        fused_features = torch.cat((fused_features_sim, fused_features_att,fused_features_gated), dim=1)
        # 分类层
        logits = self.classifier(fused_features)

        return logits







# 定义训练函数
from tqdm import tqdm

def train(model, data_loader, optimizer, criterion, device):
    model.train()
    total_loss = 0

    # 使用 tqdm 包装数据加载器，显示训练进度
    for batch in tqdm(data_loader, desc="Training", leave=False):
        content_input_ids = batch['content_input_ids'].to(device)
        content_attention_mask = batch['content_attention_mask'].to(device)
        analyze_input_ids = batch['analyze_input_ids'].to(device)
        analyze_attention_mask = batch['analyze_attention_mask'].to(device)
        comments_input_ids = batch['comments_input_ids'].to(device)
        comments_attention_mask = batch['comments_attention_mask'].to(device)
        labels = batch['labels'].to(device)

        optimizer.zero_grad()

        # 前向传播
        logits = model(content_input_ids, content_attention_mask, analyze_input_ids, analyze_attention_mask, comments_input_ids, comments_attention_mask)

        # 计算损失
        loss = criterion(logits, labels)
        total_loss += loss.item()

        # 反向传播
        loss.backward()
        optimizer.step()

    return total_loss / len(data_loader)


# 定义评估函数
def evaluate(model, data_loader, device):
    model.eval()
    all_preds = []
    all_labels = []
    all_probs = []

    with torch.no_grad():
        for batch in data_loader:
            content_input_ids = batch['content_input_ids'].to(device)
            content_attention_mask = batch['content_attention_mask'].to(device)
            analyze_input_ids = batch['analyze_input_ids'].to(device)
            analyze_attention_mask = batch['analyze_attention_mask'].to(device)
            comments_input_ids = batch['comments_input_ids'].to(device)
            comments_attention_mask = batch['comments_attention_mask'].to(device)

            labels = batch['labels'].to(device)

            # 前向传播
            logits = model(content_input_ids, content_attention_mask, analyze_input_ids, analyze_attention_mask, comments_input_ids, comments_attention_mask)
            
            # 预测类别
            preds = torch.argmax(logits, dim=1)
            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())
            
            # 预测概率
            probs = torch.softmax(logits, dim=1)[:, 1].cpu().numpy()  # 获取属于正类的概率
            all_probs.extend(probs)

    # 计算准确率
    accuracy = accuracy_score(all_labels, all_preds)

    # 计算 F1 分数（宏平均 F1 和针对真实类/虚假类的 F1）
    f1_real = f1_score(all_labels, all_preds, pos_label=0)  # 真实新闻 (pos_label=0)
    f1_fak = f1_score(all_labels, all_preds, pos_label=1)  # 虚假新闻 (pos_label=1)
    macF1 = f1_score(all_labels, all_preds, average='macro')  # 宏平均 F1

    # 计算 AUC（对正类概率计算 AUC）
    auc = roc_auc_score(all_labels, all_probs)

    return accuracy, macF1, auc, f1_real, f1_fak


if __name__ == '__main__':
    # set random seed
    torch.manual_seed(42)
    
    # 数据集路径
    train_json_path = r"G:\fakenews\LLM_SLM\dataset\gossipcop\train_gossipcop.json"  # 替换为实际路径
    dev_json_path = r"G:\fakenews\LLM_SLM\dataset\gossipcop\val_gossipcop.json"      # 替换为实际路径
    test_json_path = r"G:\fakenews\LLM_SLM\dataset\gossipcop\test_gossipcop.json"    # 替换为实际路径

    # 预训练BERT模型路径
    bert_path = r"G:\fakenews\LLM_SLM\pre-train_model"       # 替换为实际路径

    # 设置设备
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # 加载BERT Tokenizer
    tokenizer = BertTokenizer.from_pretrained(bert_path)

    # 创建数据集和数据加载器
    train_dataset = NewsDataset(train_json_path, tokenizer)
    print(len(train_dataset))
    dev_dataset = NewsDataset(dev_json_path, tokenizer)
    test_dataset = NewsDataset(test_json_path, tokenizer)


    train_loader = DataLoader(train_dataset, batch_size=8, shuffle=True)
    dev_loader = DataLoader(dev_dataset, batch_size=8, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=8, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=8, shuffle=False)
    # 加载BERT特征提取器
    test_loader = DataLoader(test_dataset, batch_size=8, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=8, shuffle=False)
    # 加载BERT特征提取器
    bert_model = BertModel.from_pretrained(bert_path)  # 不使用分类头
    model = SLMModel(bert_model).to(device)

    # 定义优化器和损失函数
    # optimizer = AdamW(model.parameters(), lr=2e-5)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-5)
    # 使用加权交叉熵损失函数
    # weights = torch.tensor([1.0, 4.0]).to(device)  # 可以根据需要调整权重
    # criterion = nn.CrossEntropyLoss(weight=weights)
    criterion = nn.CrossEntropyLoss()



    for epoch in range(6):  # 设置训练的epoch次数
        print(f"Epoch {epoch + 1}")
        train_loss = train(model, train_loader, optimizer, criterion, device)
        print(f"Training Loss: {train_loss}")
        # 每个epoch保存模型
        torch.save(model.state_dict(), f"/home/dell/fack_new_llm_slm/model_main/bertmodel_epoch_{epoch + 1}.pt")


    # 加载每个模型在测试集上进行最终评估
    for epoch in range(6):  # 假设你训练了15个epoch
        model.load_state_dict(torch.load(f"/home/dell/fack_new_llm_slm/model_main/bertmodel_epoch_{epoch+1}.pt"))
        test_accuracy, test_macF1, test_auc, test_f1_real, test_f1_fak = evaluate(model, test_loader, device)
        # test_accuracy, test_macF1, test_auc, test_f1_real, test_f1_fak = evaluate(model, test_loader, device)

        # 打印一个表格展示所有评估结果
        result_df = pd.DataFrame({
            'Metric': ['Accuracy', 'macF1', 'AUC', 'F1-real', 'F1-fak'],
            'Test Set': [test_accuracy, test_macF1, test_auc, test_f1_real, test_f1_fak]
        })

        print("\nEvaluation Results:")
        print(result_df)
