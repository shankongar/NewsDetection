import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from transformers import BertTokenizer, BertModel, AdamW
from sklearn.metrics import accuracy_score, classification_report, roc_auc_score, f1_score
import json
import pandas as pd
import os
from tqdm import tqdm


class NewsDataset(Dataset):
    # 保持原有NewsDataset类不变
    def __init__(self, json_path, tokenizer, max_len = 512):
        self.tokenizer = tokenizer
        self.max_len = max_len
        with open(json_path, 'r') as f:
            self.data = json.load(f)
        self.content = [item['content'] for item in self.data]
        self.labels = [item['label'] for item in self.data]

    def __len__(self):
        return len(self.content)

    def __getitem__(self, idx):
        content = self.content[idx]
        label = self.labels[idx]
        content_encoding = self.tokenizer.encode_plus(
            content,
            add_special_tokens = True,
            max_length = self.max_len,
            padding = 'max_length',
            truncation = True,
            return_tensors = 'pt'
        )
        return {
            'content_input_ids': content_encoding['input_ids'].flatten(),
            'content_attention_mask': content_encoding['attention_mask'].flatten(),
            'labels': torch.tensor(label, dtype = torch.long)
        }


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


def train(model, data_loader, optimizer, criterion, device, epoch, log_file):
    # 保持原有训练函数不变
    model.train()
    total_loss = 0
    for batch in tqdm(data_loader, desc = f"Training Epoch {epoch + 1}", leave = False):
        content_input_ids = batch['content_input_ids'].to(device)
        content_attention_mask = batch['content_attention_mask'].to(device)
        labels = batch['labels'].to(device)

        optimizer.zero_grad()
        logits = model(content_input_ids, content_attention_mask)
        loss = criterion(logits, labels)
        total_loss += loss.item()

        loss.backward()
        optimizer.step()

    avg_loss = total_loss / len(data_loader)
    log_file.write(f"Epoch {epoch + 1}, Training Loss: {avg_loss}\n")
    print(f"Epoch {epoch + 1}, Training Loss: {avg_loss}")
    return avg_loss


def evaluate(model, data_loader, device, dataset_type, log_file):
    # 保持原有评估函数不变
    model.eval()
    all_preds = []
    all_labels = []
    all_probs = []

    with torch.no_grad():
        for batch in data_loader:
            content_input_ids = batch['content_input_ids'].to(device)
            content_attention_mask = batch['content_attention_mask'].to(device)
            labels = batch['labels'].to(device)

            logits = model(content_input_ids, content_attention_mask)
            preds = torch.argmax(logits, dim = 1)
            probs = torch.softmax(logits, dim = 1)[:, 1].cpu().numpy()

            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())
            all_probs.extend(probs)

    accuracy = accuracy_score(all_labels, all_preds)
    f1_real = f1_score(all_labels, all_preds, pos_label = 0)
    f1_fak = f1_score(all_labels, all_preds, pos_label = 1)
    macF1 = f1_score(all_labels, all_preds, average = 'macro')
    auc = roc_auc_score(all_labels, all_probs)

    log_file.write(f"{dataset_type} Metrics:\n")
    log_file.write(f"Accuracy: {accuracy:.4f}, macF1: {macF1:.4f}, AUC: {auc:.4f}\n")
    log_file.write(f"F1-real: {f1_real:.4f}, F1-fak: {f1_fak:.4f}\n\n")

    print(f"{dataset_type} Accuracy: {accuracy:.4f}")
    print(f"macF1: {macF1:.4f} | AUC: {auc:.4f}")
    print(f"F1-real: {f1_real:.4f} | F1-fak: {f1_fak:.4f}")
    return accuracy, macF1, auc, f1_real, f1_fak


if __name__ == '__main__':
    # 参数设置
    train_json_path = "/home/dell/fakenews_jiangxiplatform/data/protrain_data_online/train.json"
    dev_json_path = "/home/dell/fakenews_jiangxiplatform/data/protrain_data_online/validation.json"
    test_json_path = "/home/dell/fakenews_jiangxiplatform/data/protrain_data_online/test.json"
    bert_path = "/home/dell/fack_new_llm_slm/pre_train_model/chinese_roberta_wwm_ext"
    save_dir = "/home/dell/fakenews_jiangxiplatform/Code/model_save"
    os.makedirs(save_dir, exist_ok = True)

    # 训练参数
    num_epochs = 10
    best_auc = 0.0

    # 初始化
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tokenizer = BertTokenizer.from_pretrained(bert_path)

    # 创建数据集
    train_dataset = NewsDataset(train_json_path, tokenizer)
    dev_dataset = NewsDataset(dev_json_path, tokenizer)
    test_dataset = NewsDataset(test_json_path, tokenizer)

    train_loader = DataLoader(train_dataset, batch_size = 16, shuffle = True)
    dev_loader = DataLoader(dev_dataset, batch_size = 16, shuffle = False)
    test_loader = DataLoader(test_dataset, batch_size = 16, shuffle = False)

    # 初始化模型
    bert_model = BertModel.from_pretrained(bert_path)
    model = SLMModel_onlycontent(bert_model).to(device)
    optimizer = AdamW(model.parameters(), lr = 2e-5)
    criterion = nn.CrossEntropyLoss()

    # 训练循环
    with open(os.path.join(save_dir, "training_log.txt"), "w") as log_file:
        for epoch in range(num_epochs):
            # 训练阶段
            train_loss = train(model, train_loader, optimizer, criterion, device, epoch, log_file)

            # 验证阶段
            val_accuracy, val_macF1, val_auc, val_f1_real, val_f1_fak = evaluate(
                model, dev_loader, device, f"Validation Epoch {epoch + 1}", log_file
            )

            # 保存最佳模型
            if val_auc > best_auc:
                best_auc = val_auc
                torch.save(model.state_dict(), os.path.join(save_dir, "best_model.pth"))
                log_file.write(f"Saved best model with AUC: {best_auc:.4f}\n\n")

            # 保存每个epoch的模型
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'loss': train_loss,
            }, os.path.join(save_dir, f"epoch_{epoch + 1}.pth"))

        # 最终测试
        model.load_state_dict(torch.load(os.path.join(save_dir, "best_model.pth")))
        test_accuracy, test_macF1, test_auc, test_f1_real, test_f1_fak = evaluate(
            model, test_loader, device, "Final Test", log_file
        )

        # 保存最终模型
        torch.save(model.state_dict(), os.path.join(save_dir, "final_model.pth"))
        log_file.write("Training completed and models saved.\n")

    print("Training completed. Models and logs saved in:", save_dir)