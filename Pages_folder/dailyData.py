from Pages_folder.LoadData import *
import random
from model.ThemesAnalysis import text_only_inference


# 设置种子
random.seed(42)

'''对每日数据进行刷新'''
# 获取最新数据
if datetime.datetime.now().time().replace(microsecond=0) == datetime.time(23, 59, 59):
# if True:
    crawl_latest_data()
    # 主题数据更新
    df_daily_topics = refresh_daily_topics(
            csv_path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_crawl/daily_news.csv'),
            _text_only_inference=text_only_inference, 
            data_source='baidu', 
            update = True
        )
    # 风险数据更新
    refresh_risk()
    
df_daily_topics = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_inference/df_topic_baidu.csv'))
# # 情感数据更新
# df_daily_sentiment = refresh_daily_sentiment(df_weibo=df_weibo_daily, update=False)
# # 实体数据更新
# df_daily_entity = refresh_daily_entity(dect_daily, text_only_inference, update = False)



# 从数据库中获取数据
df = get_dataframe_from_mysql(db_config_jiangxi, table_name = 's_news')
linked_id = get_dataframe_from_mysql(db_config_jiangxi, table_name = 'linked')

# 微博数据
df_weibo = get_dataframe_from_mysql(db_config_weibo, table_name ='weibo')

# 风险新闻
df_daily_risk = []
for file in os.listdir(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_inference')):
    if file.endswith('.csv') and file.startswith('df_risk'):
        if 'weibo' in file:
            tem_df = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_inference', file))
            tem_df = tem_df[['微博正文', '头条文章url', '发布时间', 'risk_level']].rename(columns = {'微博正文': 'title', '头条文章url': 'url', '发布时间': 'ctime', 'risk_level': 'risk_level'})
        else:
            tem_df = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_inference', file))
        df_daily_risk.append(tem_df)

df_daily_risk = pd.concat(df_daily_risk, ignore_index = True)
df_daily_risk.to_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_inference', 'df_daily_risk_all.csv'), index = False)
df_high_risk = df_daily_risk[df_daily_risk['risk_level'] == '高危']

# 加载每日数据
dect_daily, df_daily, df_weibo_daily, news_count = load_daily_data(
    daily_search = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_crawl/daily_news.csv'),
    daily_news = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_crawl/daily_news.csv'),
    daily_weibo = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'weibo-search/结果文件') 
)

