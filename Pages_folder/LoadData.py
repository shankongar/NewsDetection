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
def load_radarData(piyao_csv_path):
    '''加载radar中的数据'''
    radar_RTnews = pd.read_csv(piyao_csv_path)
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


def get_news_risk(df, save_path, data_source, Saved = True):
    '''
    radar.py 的 risk && summary 数据更新函数
    '''
    from Components.BasicFunction import fetch_content
    summary_data = []
    conf_data= []
    for idx,row in df.iterrows():
        if data_source == 'piyao':
            row['summary'] = fetch_content(row['url']) if row.isna()['summary'] else row['summary']
            summary_data.append(row['summary'])
            res = detector.predict(row['title'] + row['summary'])

        elif data_source == 'baidu':
            row['text'] = fetch_content(row['url']) if row.isna()['text'] else row['text']
            summary_data.append(row['text'])
            res = detector.predict(row['title'] + row['text'])

        elif data_source == 'weibo':
            row['微博正文'] = row['微博正文']
            summary_data.append(row['微博正文'])
            res = detector.predict(row['微博正文'])

        if res['label'] == 1:
            if res['confidence'] > 0.85:
                conf_data.append('高危')
            elif res['confidence'] > 0.65:
                conf_data.append('中危')
            elif res['confidence'] > 0.5:
                conf_data.append('低危')
        elif res['label'] == 0:
            conf_data.append('无风险')

    df['risk_level'] = conf_data
    df['summary'] = summary_data

    if Saved:
        df.to_csv(save_path, index = False)
    return df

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
    '''日常数据加载函数'''
    dect_daily = pd.read_csv(daily_search)
    df_daily = pd.read_csv(daily_news)
    df_weibo_daily = []
    news_count = {}
    for file_name in os.listdir(daily_weibo):
        file_path = os.path.join(daily_weibo,file_name , file_name + '.csv')
        df = pd.read_csv(file_path)
        news_count[file_name+'市'] = len(df)
        df_weibo_daily.append(df)
    df_weibo_daily = pd.concat(df_weibo_daily, ignore_index = True)
    df_weibo_daily['发布时间'] = pd.to_datetime(df_weibo_daily['发布时间'])
    df_weibo_daily = df_weibo_daily[df_weibo_daily['发布时间'].apply(lambda x:x.strftime("%Y-%m-%d")) == datetime.date.today().strftime("%Y-%m-%d")]

    return dect_daily, df_daily, df_weibo_daily, news_count


'''刷新每日数据'''
# 获取最新数据
def crawl_latest_data():
    '''爬取最新数据'''
    from Components.baidu_crawler import crawl_news_by_date
    print('开始爬取百度新闻...')
    crawl_news_by_date(
        key_word=['江西','南昌','宜春','上饶','萍乡','鹰潭','九江','赣州','吉安','抚州','新余','景德镇'],
        start_date=datetime.date.today().strftime("%Y-%m-%d"),
        end_date=datetime.date.today().strftime("%Y-%m-%d"),
        CSV_FILE=os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','daily_crawl','daily_news.csv'),
        mode='w'  
    )
    from Components import piyao_crawler
    print('开始爬取中国互联网辟谣平台...')
    piyao_crawler.crawl_radar(
                            json_path=os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','daily_crawl','piyao_latest.json'),
                            csv_path=os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','daily_crawl','piyao_latest.csv')
                            )
    print("最新数据获取完毕！")
    return True

# 话题
@st.cache_data
def refresh_daily_topics(csv_path, _text_only_inference, data_source='baidu', update = True):
    df_topic = pd.read_csv(csv_path)
    if update:
        for i in range(len(df_topic)):
            try:
                if data_source == 'baidu':
                    title = str(df_topic.loc[i, 'title']) if pd.notnull(df_topic.loc[i, 'title']) else ""
                    text = str(df_topic.loc[i, 'text']) if pd.notnull(df_topic.loc[i, 'text']) else ""
                elif data_source == 'weibo':
                    title = ""
                    text = str(df_topic.loc[i, '微博正文']) if pd.notnull(df_topic.loc[i, '微博正文']) else ""
                elif data_source == 'piyao':
                    title = str(df_topic.loc[i, 'title']) if pd.notnull(df_topic.loc[i, 'title']) else ""
                    text = str(df_topic.loc[i, 'summary']) if pd.notnull(df_topic.loc[i, 'summary']) else ""

                if title and text:
                    new_topic = _text_only_inference(title + text)
                else:
                    continue

                df_topic.loc[i, 'topic'] = new_topic
            
            except Exception as e:
                print(f"处理第 {i} 行时出错: {str(e)}")
                # 可以选择记录错误行或跳过
                continue
        df_topic.to_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','daily_inference',f'df_topic_{data_source}.csv'), index = False)
    else:
        df_topic = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','daily_inference',f'df_topic_{data_source}.csv'))
    
    # topics_count = {}
    # for topic in df_topic['topic'].tolist():
    #     if topic not in topics_count.keys():
    #         topics_count[topic] = 1
    #     else:
    #         topics_count[topic] += 1

    # df_topics = pd.DataFrame({
    #     'topic': topics_count.keys(),
    #     'count': topics_count.values()
    # })

    # 使用 value_counts() 直接统计频次，避免手动循环和字典操作
    df_topics = df_topic['topic'].value_counts().reset_index()
    df_topics.columns = ['topic', 'count']

    return df_topics    # pd.DataFrame({'topic': topics_count.keys(), 'count': topics_count.values()})

# 情感
@st.cache_data
def refresh_daily_sentiment(df_weibo, update = True):
    from model.emotion_reg import predict_sentiment_five
    if update:
        df_weibo['sentiment'] = df_weibo['微博正文'].apply(lambda x: predict_sentiment_five(x)['emotion'])
        df_weibo['score'] = df_weibo['微博正文'].apply(lambda x: predict_sentiment_five(x)['score'])
        # df_weibo['sentiment'] = df_weibo['text'].apply(lambda x: predict_sentiment_five(x)['emotion'])
        # df_weibo['score'] = df_weibo['text'].apply(lambda x: predict_sentiment_five(x)['score'])
        df_weibo.to_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','daily_data_folder','df_weibo_sentiment.csv'), index = False)

    else:
        try:
            df_weibo = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)),'data','daily_data_folder','df_weibo_sentiment.csv'))
        except FileNotFoundError:
            refresh_daily_sentiment(df_weibo, update = True)

# 风险(辟谣)
@st.cache_data
def refresh_daily_risk(csv_path, save_path, data_source,update = True):
    if update:
        df_risk = pd.read_csv(csv_path)
        print(f'开始检测风险...(0/{len(df_risk)})')
        get_news_risk(df_risk, save_path=save_path,data_source=data_source, Saved = True)
        return df_risk
    else:
        df_risk = pd.read_csv(csv_path)
        return df_risk

def refresh_risk():
    # 辟谣平台
    refresh_daily_risk(
    csv_path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_crawl/piyao_latest.csv'), 
    save_path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_inference/df_risk_piyao.csv'),
    data_source='piyao', 
    update=True)
    # 百度新闻
    refresh_daily_risk(
        csv_path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_crawl/daily_news.csv'), 
        save_path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_inference/df_risk_baidu.csv'),
        data_source='baidu', 
        update=True)
    # 微博数据
    for key_word in ['江西','南昌','宜春','上饶','萍乡','鹰潭','九江','赣州','吉安','抚州','新余','景德镇']:
        refresh_daily_risk(
            csv_path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'weibo-search/结果文件/'+key_word+f'/{key_word}.csv'),
            save_path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), f'data/daily_inference/df_risk_weibo_{key_word}.csv'),
            data_source='weibo', 
        )

# 实体
@st.cache_data
def refresh_daily_entity():
    pass

# 初始化新闻真假检测器
detector = load_detector()
text_detector = load_text_detector()