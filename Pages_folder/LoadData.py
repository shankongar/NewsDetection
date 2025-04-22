import streamlit as st
import pymysql
from model.news_detection import NewsDetector
import os,warnings
import pandas as pd
import random, datetime

seed = 42
random.seed(seed)


warnings.filterwarnings('ignore', category = UserWarning)

@st.cache_resource  
def get_dataframe_from_mysql(db_config, table_name):
    df_ = pd.DataFrame()
    try:
        # 连接数据库并自动关闭（使用 with 语句）
        with pymysql.connect(**db_config) as connection:
            # 直接通过 pandas 读取 SQL 结果
            if table_name == 's_news':
                df_ = pd.read_sql(f"SELECT id, sou, ctime,title, url,picUrl, des FROM {table_name}", connection)
                print(f'{table_name} get data successfully.')
            elif table_name == 'linked':
                df_ = pd.read_sql(f"SELECT source_id, target_id, score FROM {table_name}", connection)
                print(f'{table_name} get data successfully.')
            elif table_name == 'weibo':
                df_ = pd.read_sql(f"SELECT screen_name, text, created_at, source, ip, pics FROM {table_name}", connection)
                print(f'{table_name} get data successfully.')
            return df_
    except Exception as e:
        print(f"错误发生: {e}")
        return pd.DataFrame()  # 返回空 DataFrame

@st.cache_data   
def load_someData(add_data = False):
    '''加载radar中的数据'''
    # 如果要增添新的数据
    if add_data:
        from Components.piyao_crawler import crawl_radar
        radar_RTnews = crawl_radar()
        get_news_risk(radar_RTnews, Saved = True)   # 更新风险等级和summary， 以及是否保存新的数据
        return radar_RTnews

    # 否则直接加载
    radar_RTnews = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/piyao_latest.csv'))
    return radar_RTnews

@st.cache_resource  
def load_detector():
    """带缓存的模型加载函数"""
    return NewsDetector(
        model_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'model/final_model.pth'),
        bert_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "model/bert-base-chinese")
    )


# 配置数据库连接参数
db_config_jiangxi = {
    "host": "localhost",
    "user": "skar",
    "password": "qq117039",
    "database": "news_jiangxi"
}

db_config_weibo = {
    "host": "localhost",
    "user": "skar",
    "password": "qq117039",
    "database": "weibo"
}


def get_news_risk(radar_RTnews, Saved = False):
    '''
    radar.py 的 risk && summary 数据更新函数
    '''
    from Components.BasicFunction import fetch_content
    summary_data = []
    conf_data= []
    for idx,row in radar_RTnews.iterrows():
        row['summary'] = fetch_content(row['url']) if row.isna()['summary'] else row['summary']
        summary_data.append(row['summary'])
        print(idx,row['summary'],row.isna()['summary'])
        res = detector.predict(row['title'] + row['summary'])
        if res['label'] == 1:
            if res['confidence'] > 0.85:
                conf_data.append('高危')
            elif res['confidence'] > 0.65:
                conf_data.append('中危')
            elif res['confidence'] > 0.5:
                conf_data.append('低危')
        elif res['label'] == 0:
            conf_data.append('无风险')

    radar_RTnews['风险等级'] = conf_data
    radar_RTnews['summary'] = summary_data
    if Saved:
        radar_RTnews.to_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/piyao_latest.csv'), index = False)
    return radar_RTnews

# 文本生成来源检测器
@st.cache_resource
def load_text_detector():
    """加载文本生成来源检测器"""
    from model.detect_LLM import predict_text
    return predict_text

################################
'''日常数据加载'''
@st.cache_data
def load_daily_data(daily_search, daily_news, daily_weibo):
    '''
    日常数据加载函数
    '''
    dect_daily = pd.read_csv(daily_search)
    # 每日数据爬取
    # from Components.baidu_crawler import crawl_news_by_date
    # crawl_news_by_date(
    #     key_word=['江西','南昌','宜春','上饶','萍乡','鹰潭','九江','赣州','吉安','抚州','新余','景德镇'],
    #     start_date=datetime.date.today().strftime("%Y-%m-%d"),
    #     end_date=datetime.date.today().strftime("%Y-%m-%d"),
    #     mode='w'
    # )

    # df_daily = pd.read_csv(daily_news)
    df_daily = None
    df_weibo_daily = []
    news_count = {}
    for file_name in os.listdir(daily_weibo):
        file_path = os.path.join(daily_weibo,file_name , file_name + '.csv')
        df = pd.read_csv(file_path).iloc[:random.randint(70, 100)]
        news_count[file_name+'市'] = len(df)
        df_weibo_daily.append(df)
    df_weibo_daily = pd.concat(df_weibo_daily, ignore_index = True)

    return dect_daily, df_daily, df_weibo_daily, news_count


'''刷新每日数据'''
# 话题
@st.cache_data
def refresh_daily_topics(dect_daily, _text_only_inference, update = True):
    df_topic = dect_daily.copy()
    if update:
        for i in range(len(df_topic)):
            try:
                # 1. 使用loc确保修改原始数据框
                # 2. 处理可能的NaN值
                title = str(df_topic.loc[i, 'title']) if pd.notnull(df_topic.loc[i, 'title']) else ""
                text = str(df_topic.loc[i, 'text']) if pd.notnull(df_topic.loc[i, 'text']) else ""
                
                # 3. 执行推理
                new_topic = _text_only_inference(title + text)
                
                # 4. 更新数据
                df_topic.loc[i, 'topic'] = new_topic
            
            except Exception as e:
                print(f"处理第 {i} 行时出错: {str(e)}")
                # 可以选择记录错误行或跳过
                continue
        df_topic.to_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','daily_data_folder','df_topic.csv'), index = False)
    else:
        df_topic = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','daily_data_folder','df_topic.csv'))
    
    topics_count = {}
    for topic in df_topic['topic'].tolist():
        if topic not in topics_count.keys():
            topics_count[topic] = 1
        else:
            topics_count[topic] += 1

    df_topics = pd.DataFrame({
        'topic': topics_count.keys(),
        'count': topics_count.values()
    })

    return df_topics    # pd.DataFrame({'topic': topics_count.keys(), 'count': topics_count.values()})

# 情感
@st.cache_data
def refresh_daily_sentiment():
    pass

# 风险
@st.cache_data
def refresh_daily_risk():
    pass

# 实体
@st.cache_data
def refresh_daily_entity():
    pass

# 初始化新闻真假检测器
detector = load_detector()
text_detector = load_text_detector()