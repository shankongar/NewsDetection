from Pages_folder.LoadData import *
import random

# 设置种子
random.seed(42)

# 模拟今日检测情况
# print(df.info())
total_tasks = len(df)  # 目标检测数量
completed_tasks = random.randint(40, len(df))  # 随机模拟当前已检测数
progress_percentage = completed_tasks / total_tasks
