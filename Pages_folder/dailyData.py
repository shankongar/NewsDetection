from Pages_folder.LoadData import *
import random
from model.ThemesAnalysis import text_only_inference


# 设置种子
random.seed(42)


'''
df: 江西地区新闻    linked_id: 新闻链接/关系
df_weibo: 江西地区微博(all)
radar_RTnews: 已检测新闻(以及新增检测)

dect_daily: 每日检测情况
df_daily: 每日新闻
df_weibo_daily: 每日微博(daily)
news_count: {市名: 每日微博数}
'''

# 从数据库中获取数据
df = get_dataframe_from_mysql(db_config_jiangxi, table_name = 's_news')
linked_id = get_dataframe_from_mysql(db_config_jiangxi, table_name = 'linked')

# 微博数据
df_weibo = get_dataframe_from_mysql(db_config_weibo, table_name ='weibo')

# 江西雷达数据
radar_RTnews = load_someData(add_data = False)

# 加载每日数据
dect_daily, df_daily, df_weibo_daily, news_count = load_daily_data(
    daily_search = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_search.csv'),
    daily_news = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_news.csv'),
    daily_weibo = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'weibo-search/结果文件') 
)

'''对每日数据进行刷新'''
df_daily_topics = refresh_daily_topics(dect_daily, text_only_inference, update = False)

total_tasks = len(dect_daily) + len(df)  # 目标检测数量
completed_tasks = len(dect_daily)  # 当前已检测数
progress_percentage = completed_tasks / total_tasks  # 进度百分比