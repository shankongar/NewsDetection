import pandas as pd
import sqlite3
from newspaper import Article
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer, util
import jieba
import pymysql


# 1. 数据库连接与数据加载
def load_data(db_path):
    """连接到SQLite数据库并返回新闻数据框"""
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query("SELECT id, title, content FROM news_table", conn)
    conn.close()
    return df

def load_db():
    # 数据库连接配置
    db_config = {
        "host": "localhost",
        "user": "your_username",
        "password": "your_password",
        "database": "your_database_name"
    }
    connection = pymysql.connect(**db_config)

    return connection


# 2. 中文分词与TF-IDF向量化
def chinese_tfidf_vectorizer(texts):
    """使用结巴分词和TF-IDF向量化中文文本"""

    class JiebaTokenizer:
        def __init__(self):
            self.tokenizer = jieba.lcut

        def __call__(self, doc):
            return self.tokenizer(doc)

    vectorizer = TfidfVectorizer(tokenizer = JiebaTokenizer(), stop_words = 'english')
    return vectorizer.fit_transform(texts)


# 3. 基于Sentence-BERT的相似性计算
def sentence_bert_embedding(texts):
    """使用Sentence-BERT生成中文文本的向量表示"""
    model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')  # 支持中文的预训练模型
    return model.encode(texts)

# 获取链接中的新闻内容
def fetch_content(url, timeout=3):
    try:
        if url[:2] == '//':
            url = 'https://' + url
        article = Article(url, language='zh')  # 指定中文
        article.download()
        article.parse()
        ls =  article.text.split('\n')
        content = ''
        for i in ls:
            content += i
        return content
    except Exception as e:
        # print(f"Error fetching {url}: {str(e)}")
        return ""

def read_url(df):
    contents = []
    for i in range(len(df)):
        content = df.iloc[i]['description']
        if content == "":
            content = df.iloc[i]['description']
        contents.append(content)
    # print(content)
    df_content = pd.DataFrame({'content':contents})
    # print(df_content.info())
    return df_content

# 4. 计算相似性并生成推荐关系
def compute_recommendations(df, method = 'sentence_bert', top_n = 5,athl = 0.6):
    """
    根据指定方法计算新闻相似性并生成推荐关系表
    :param df: 包含'id', 'title', 'content'的数据框
    :param method: 方法选择 ('tfidf' 或 'sentence_bert')
    :return: 推荐关系表 (source_id, target_id, score)
    """
    if method == 'tfidf':       # 这个方法目前是错误的
        # 方法1: TF-IDF + 余弦相似度
        tfidf_matrix = chinese_tfidf_vectorizer(read_url(df)).toarray()  # 使用正文内容
        similarity_matrix = cosine_similarity(tfidf_matrix, tfidf_matrix)
        print(similarity_matrix.shape)
    elif method == 'sentence_bert':
        # 方法2: Sentence-BERT
        embeddings = sentence_bert_embedding(df['title'])  # 使用标题
        # print(df['title'])
        # embeddings = sentence_bert_embedding(read_url(df)['content'])  # 使用新闻内容
        similarity_matrix = util.pytorch_cos_sim(embeddings, embeddings).numpy()
    else:
        raise ValueError("Invalid method. Choose 'tfidf' or 'sentence_bert'.\n")

    # 生成推荐关系（排除自身，保留Top N）
    n = len(df)
    relations = []
    for i in range(n):
        for j in range(n):
            if i != j and similarity_matrix[i][j] > athl:  # 阈值需根据数据调整
                relations.append((df.iloc[i]['id'], df.iloc[j]['id'], similarity_matrix[i][j]))
    # 按相似度降序排序并去重
    relations = pd.DataFrame(relations, columns = ['source_id', 'target_id', 'score'])
    relations = relations.sort_values(by = 'score', ascending = False).drop_duplicates()
    return relations.head(top_n * n)  # 保留足够候选


# 5. 主函数：生成推荐关系表并查询示例
if __name__ == "__main__":
    # 加载数据
    # df = pd.read_csv('data/fin_data.csv',encoding = 'utf-8').iloc[0:70,:]
    print('正在加载数据...')
    # df = pd.read_csv(r'..\database_\get_api_data\csv_data\region.csv',encoding = 'utf-8')
    try:
        df = pd.read_csv('data/region_data.csv',encoding = 'gbk')
    except:
        df = pd.read_csv('data/region_data.csv',encoding = 'utf-8')

    # 计算推荐关系
    print("正在计算相似性...")
    recommendations = compute_recommendations(df, method = 'sentence_bert', top_n = 5)
    print('sentence_bert data:\n',recommendations)
    save_path = 'data/linked_table.csv'
    recommendations.to_csv(save_path,index = False,encoding = 'gbk')
    print(f'相关性表已保存到文件:{save_path}')
    # recommendations = compute_recommendations(df, method = 'tfidf', top_n = 5)
    # print('tfidf:\n',recommendations.shape)

    # 查询某个新闻的相关推荐（示例）
    target_id = 23  # 替换为你需要查询的新闻ID
    related = recommendations[recommendations['source_id'] == target_id]
    print(f"\n源ID:{target_id}\n相关推荐：")
    for _, row in related.iterrows():
        print(f"推荐ID: {row['target_id']}, 分数: {row['score']:.2f}")