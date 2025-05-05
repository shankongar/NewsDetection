import pandas as pd
import torch
from torch.utils.data import Dataset, DataLoader
from transformers import BertTokenizerFast, BertModel, AdamW, get_linear_schedule_with_warmup
from torchvision import transforms
import torchvision.models as models
from PIL import Image
import requests
from io import BytesIO
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from sklearn.utils.class_weight import compute_class_weight
from tqdm import tqdm
import re
import os
import json  # 添加 json 模块用于安全解析

# 全局配置参数
BATCH_SIZE = 16
MAX_LENGTH = 256
EPOCHS = 10
LEARNING_RATE = 2e-5
WARMUP_RATIO = 0.1
MODEL_NAME = 'chinese_bert_wwm_ext'
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# 图像预处理
transform = transforms.Compose([
    transforms.Resize(256),
    transforms.CenterCrop(224),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

# 图像特征提取器
class ImageFeatureExtractor:
    def __init__(self):
        self.model = models.resnet50()  # 使用 weights 参数替代 pretrained
        self.model.fc = torch.nn.Identity()  # 移除最后的全连接层
        self.model.eval().to(DEVICE)
    
    def extract(self, image_url):
        try:
            response = requests.get(image_url, timeout=5)
            img = Image.open(BytesIO(response.content)).convert('RGB')
            img = transform(img).unsqueeze(0).to(DEVICE)
            with torch.no_grad():
                features = self.model(img).squeeze().cpu().numpy()
            return features
        except:
            return np.zeros(2048)

# 数据预处理
def preprocess_text(text):
    text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9，。！？、]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

# 自定义数据集
class TextImageDataset(Dataset):
    def __init__(self, texts, labels, images, tokenizer, max_length):
        self.texts = texts
        self.labels = labels
        self.images = images
        self.tokenizer = tokenizer
        self.max_length = max_length
    
    def __getitem__(self, idx):
        encoding = self.tokenizer(
            self.texts[idx],
            truncation=True,
            max_length=self.max_length,
            padding='max_length',
            return_tensors='pt'
        )
        return {
            'input_ids': encoding['input_ids'].flatten(),
            'attention_mask': encoding['attention_mask'].flatten(),
            'labels': torch.tensor(self.labels[idx], dtype=torch.long),
            'image_features': torch.tensor(self.images[idx], dtype=torch.float)
        }
    
    def __len__(self):
        return len(self.texts)

# 数据加载函数
def load_data(train_path, val_path, test_path):
    def process_df(df):
        df['content'] = df['content'].apply(preprocess_text)
        return df
    
    train_df = process_df(pd.read_csv(train_path))
    val_df = process_df(pd.read_csv(val_path))
    test_df = process_df(pd.read_csv(test_path))
    
    # 创建标签映射
    labels = train_df['category'].unique().tolist()
    label2id = {label: i for i, label in enumerate(labels)}
    id2label = {v: k for k, v in label2id.items()}
    
    # 计算类别权重（关键步骤）
    class_weights = compute_class_weight(
        'balanced',
        classes=np.unique(train_df['category']),
        y=train_df['category']
    )
    print('extracting image features...')
    # 提取图像特征
    extractor = ImageFeatureExtractor()
    
    def get_image_features(piclist):
        # 如果 piclist 是字符串形式的列表（如 "[url1, url2]"），则解析为列表
        if isinstance(piclist, str):
            try:
                piclist = json.loads(piclist)  # 尝试解析为 JSON 列表
            except json.JSONDecodeError:
                # 如果解析失败，假设它是单个 URL 字符串
                piclist = [piclist]

        # 如果 piclist 是空列表或无效内容，返回零向量
        if not isinstance(piclist, list) or len(piclist) == 0:
            return np.zeros(2048)

        # 提取第一个图片的特征
        return extractor.extract(piclist[0])
    

    # 添加进度条的训练集图像特征提取
    train_images = [get_image_features(p) for p in tqdm(train_df['piclists'], desc="Processing Train Images")]

    # 添加进度条的验证集图像特征提取
    val_images = [get_image_features(p) for p in tqdm(val_df['piclists'], desc="Processing Validation Images")]

    # 添加进度条的测试集图像特征提取
    test_images = [get_image_features(p) for p in tqdm(test_df['piclists'], desc="Processing Test Images")]
    
    return (
        (train_df['content'].tolist(), 
         train_df['category'].map(label2id).tolist(), 
         train_images),
        (val_df['content'].tolist(), 
         val_df['category'].map(label2id).tolist(), 
         val_images),
        (test_df['content'].tolist(), 
         test_df['category'].map(label2id).tolist(), 
         test_images),
        label2id, id2label, class_weights  # 返回 class_weights
    )

# 多模态分类模型
class MultimodalClassifier(torch.nn.Module):
    def __init__(self, bert_model, num_classes, class_weights):
        super().__init__()
        self.bert = bert_model
        self.image_layer = torch.nn.Linear(2048, 768)
        self.dropout = torch.nn.Dropout(0.3)
        self.classifier = torch.nn.Linear(768*2, num_classes)
        self.class_weights = torch.tensor(class_weights, dtype=torch.float).to(DEVICE)  # 传递 class_weights
        
    def forward(self, input_ids, attention_mask, image_features, labels=None):
        bert_out = self.bert(input_ids, attention_mask)
        bert_pooled = bert_out.pooler_output
        image_embed = self.image_layer(image_features)
        combined = torch.cat([bert_pooled, image_embed], dim=1)
        output = self.classifier(self.dropout(combined))
        
        if labels is not None:
            loss_fct = torch.nn.CrossEntropyLoss(weight=self.class_weights)  # 使用 class_weights
            loss = loss_fct(output, labels)
            return {'loss': loss, 'logits': output}
        return {'logits': output}

# 训练函数
def train():
    train_path = 'data/protrain_data_online/train.csv'
    val_path = 'data/protrain_data_online/validation.csv'
    test_path = 'data/protrain_data_online/test.csv'
    
    (train_texts, train_labels, train_images), \
    (val_texts, val_labels, val_images), \
    (test_texts, test_labels, test_images), \
    label2id, id2label, class_weights = load_data(train_path, val_path, test_path)  # 接收 class_weights
    
    # 初始化模型组件
    tokenizer = BertTokenizerFast.from_pretrained(MODEL_NAME)
    bert_model = BertModel.from_pretrained(MODEL_NAME)
    model = MultimodalClassifier(bert_model, len(label2id), class_weights).to(DEVICE)  # 传递 class_weights
    
    # 创建数据集和DataLoader
    train_dataset = TextImageDataset(train_texts, train_labels, train_images, tokenizer, MAX_LENGTH)
    val_dataset = TextImageDataset(val_texts, val_labels, val_images, tokenizer, MAX_LENGTH)
    test_dataset = TextImageDataset(test_texts, test_labels, test_images, tokenizer, MAX_LENGTH)
    
    train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE)
    test_loader = DataLoader(test_dataset, batch_size=BATCH_SIZE)
    
    # 优化器和学习率调度器
    optimizer = AdamW(model.parameters(), lr=LEARNING_RATE)
    total_steps = len(train_loader) * EPOCHS
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=int(total_steps * WARMUP_RATIO),
        num_training_steps=total_steps
    )
    
    # 早停机制
    best_acc = 0
    patience = 3
    counter = 0
    
    for epoch in range(EPOCHS):
        model.train()
        train_loss = 0
        for batch in tqdm(train_loader, desc=f"Epoch {epoch+1}"):
            optimizer.zero_grad()
            outputs = model(
                batch['input_ids'].to(DEVICE),
                batch['attention_mask'].to(DEVICE),
                batch['image_features'].to(DEVICE),
                batch['labels'].to(DEVICE)
            )
            loss = outputs['loss']
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            train_loss += loss.item()
        
        avg_loss = train_loss / len(train_loader)
        print(f"Train Loss: {avg_loss:.4f}")
        
        model.eval()
        val_preds, val_true = [], []
        with torch.no_grad():
            for batch in val_loader:
                outputs = model(
                    batch['input_ids'].to(DEVICE),
                    batch['attention_mask'].to(DEVICE),
                    batch['image_features'].to(DEVICE)
                )
                preds = torch.argmax(outputs['logits'], dim=1).cpu().numpy()
                val_preds.extend(preds)
                val_true.extend(batch['labels'].numpy())
        
        val_acc = accuracy_score(val_true, val_preds)
        print(f"Validation Accuracy: {val_acc:.4f}")
        
        if val_acc > best_acc:
            best_acc = val_acc
            torch.save(model.state_dict(), 'Code/model_save/analyze_text_theme_model.pt')
            counter = 0
        else:
            counter += 1
            if counter >= patience:
                print("Early stopping triggered")
                break
    
    # 测试阶段
    model.load_state_dict(torch.load('Code/model_save/analyze_text_theme_model.pt'))
    model.eval()
    test_preds, test_true = [], []
    with torch.no_grad():
        for batch in test_loader:
            outputs = model(
                batch['input_ids'].to(DEVICE),
                batch['attention_mask'].to(DEVICE),
                batch['image_features'].to(DEVICE)
            )
            preds = torch.argmax(outputs['logits'], dim=1).cpu().numpy()
            test_preds.extend(preds)
            test_true.extend(batch['labels'].numpy())
    
    print("\nFinal Test Results:")
    print(classification_report(test_true, test_preds, target_names=id2label.values()))
    print(f"Accuracy: {accuracy_score(test_true, test_preds):.4f}")

# if __name__ == "__main__":
#     train()


# 仅文本输入的推理函数
def text_only_inference(text, 
                        model_path = 'analyze_text_theme_model.pt', 
                        id2label = None, 
                        label2id = {
                                        "政治": 0,
                                        "财经": 1,
                                        "医药健康": 2,
                                        "社会生活": 3,
                                        "文体娱乐": 4,
                                        "教育考试": 5,
                                        "灾难事故": 6,
                                        "科技": 7,
                                        "军事": 8
                                    }, 
                        class_weights = [1.0 for i in range(9)]
                        ):
    # 加载模型
    # print("Loading model...")
    mpth = os.path.dirname(__file__)
    bert_path = os.path.join(mpth,'cn-macbert')
    model_path = os.path.join(mpth,model_path)
    tokenizer = BertTokenizerFast.from_pretrained(pretrained_model_name_or_path=bert_path, local_files_only=True)
    bert_model = BertModel.from_pretrained(pretrained_model_name_or_path=bert_path, local_files_only=True)
    model = MultimodalClassifier(bert_model, len(label2id), class_weights).to(DEVICE)
    model.load_state_dict(torch.load(model_path, map_location=torch.device('cpu' if not torch.cuda.is_available() else 'cuda')))
    # print("Model loaded successfully.")
    model.eval()

    id2label = {v: k for k, v in label2id.items()}

    # 预处理文本
    preprocessed_text = preprocess_text(text)

    # 对文本进行编码
    encoding = tokenizer(
        preprocessed_text,
        truncation=True,
        max_length=MAX_LENGTH,
        padding='max_length',
        return_tensors='pt'
    )

    input_ids = encoding['input_ids'].to(DEVICE)
    attention_mask = encoding['attention_mask'].to(DEVICE)
    # 用零向量替代图像特征
    image_features = torch.zeros(1, 2048).to(DEVICE)

    # 进行推理
    # print("Performing inference...")
    with torch.no_grad():
        outputs = model(input_ids, attention_mask, image_features)
        logits = outputs['logits']
        preds = torch.argmax(logits, dim=1).cpu().item()

    # 获取预测的类别标签
    predicted_label = id2label[preds]

    return predicted_label

if __name__ == "__main__":
    # 示例文本
    text = '''
        到底什么是女排精神?9月17日中国女排刚打完比赛，郎平问队员们:“明天是什么日子？”队员们异口同声回答:9.18国难日。”郎平说：好了，明天和日本队比赛，你们都知道应该怎么打了。”~这就是郎平的两句话战前动员。9月18日（大坂赛场）中日女排开赛，体育场观众一边倒的为日本女排助威，郎导一改给替补队员多锻炼的机会，三局一人未换、一次未叫停，全部主力连打三局，干净利落地3：0狂胜日本女魔。赛后队员们抱着郎导大哭一场爱国爱家，顽强拼搏，永不放弃，赢下一定要赢的国家对手，这应该就是女排精神！#抗日战争胜利74周年#
    '''
    # 模型路径
    model_path = r'D:\competition\jishe_NewDetection\model\analyze_text_theme_model.pt'
    # 标签映射
    label2id = {
        "政治": 0,
        "财经": 1,
        "医药健康": 2,
        "社会生活": 3,
        "文体娱乐": 4,
        "教育考试": 5,
        "灾难事故": 6,
        "科技": 7,
        "军事": 8
    }
    id2label = {v: k for k, v in label2id.items()}
    # 类别权重
    class_weights = [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
    # 进行推理
    print("Performing text-only inference...")
    predicted_label = text_only_inference(text, model_path, id2label, label2id, class_weights)
    print(f"Predicted Label: {predicted_label}")
    


