from Pages_folder.LoadData import *
import random

# 设置种子
random.seed(42)

# 模拟今日检测情况
# print(df.info())
# total_tasks = len(df)  # 目标检测数量
# completed_tasks = random.randint(40, len(df))  # 随机模拟当前已检测数
# progress_percentage = completed_tasks / total_tasks

# 加载每日数据
dect_daily, df_daily, df_weibo_daily, news_count = load_daily_data(
    daily_search = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_search.csv'),
    daily_news = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/daily_news.csv'),
    daily_weibo = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'weibo-search/结果文件') 
)

total_tasks = len(dect_daily) + len(df)  # 目标检测数量
completed_tasks = len(dect_daily)  # 当前已检测数
progress_percentage = completed_tasks / total_tasks  # 进度百分比