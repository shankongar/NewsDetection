import requests
from bs4 import BeautifulSoup
import csv
import time
import hashlib
import os
import random
import pandas as pd
from newspaper import Article
import re
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
import warnings

warnings.filterwarnings('ignore', category = FutureWarning)

# 全局配置
# CSV_FILE = 'jiangxi_news.csv'
CSV_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data\search_results.csv')
# print(CSV_FILE)
BASE_URL = 'https://www.baidu.com/s'
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
    'Accept-Language': 'zh-CN,zh;q=0.9'
}


def parse_relative_time(time_str):
    """将中文相对时间转换为绝对时间"""
    now = datetime.now()
    time_str = time_str.strip()

    patterns = [
        (r'(\d+)分钟前', lambda m: now - timedelta(minutes = int(m.group(1)))),
        (r'半分钟前', lambda m: now - timedelta(seconds = 30)),
        (r'(\d+)小时前', lambda m: now - timedelta(hours = int(m.group(1)))),
        (r'半小时前', lambda m: now - timedelta(minutes = 30)),
        (r'(\d+)天前', lambda m: now - timedelta(days = int(m.group(1)))),
        (r'昨天', lambda m: now - timedelta(days = 1)),
        (r'前天', lambda m: now - timedelta(days = 2)),
        (r'(\d+)周前', lambda m: now - timedelta(weeks = int(m.group(1)))),
        (r'上周', lambda m: now - timedelta(weeks = 1)),
        (r'(\d+)个月前', lambda m: now - relativedelta(months = int(m.group(1)))),
        (r'半月前', lambda m: now - timedelta(days = 15)),
        (r'(\d+)年前', lambda m: now - relativedelta(years = int(m.group(1)))),
        (r'今[天日]', lambda m: now.replace(hour = 0, minute = 0, second = 0)),
        (r'刚刚', lambda m: now),
        (r'(\d+)月(\d+)日', lambda m: datetime(now.year, int(m.group(1)), int(m.group(2)))),
    ]

    for pattern, func in patterns:
        if re.match(pattern, time_str):
            matched = re.match(pattern, time_str)
            try:
                dt = func(matched)
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                continue

    return None


def parse_time(time_str):
    """统一时间解析入口"""
    # 尝试解析相对时间
    abs_time = parse_relative_time(time_str)
    if abs_time:
        return abs_time

    # 尝试解析绝对时间
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y年%m月%d日 %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%d/%m/%Y %H:%M"
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(time_str, fmt)
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue

    # 保底返回当前时间
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class JiangxiNewsCrawler:
    def __init__(self, CSV_FILE, start_date=None, end_date=None):
        self.CSV_FILE = CSV_FILE
        self.existing_hashes = set()
        self._load_hashes()
        self.All_Num = 0
        self.start_date = start_date
        self.end_date = end_date

    def _load_hashes(self):
        """加载已有数据的哈希值"""
        if os.path.exists(self.CSV_FILE):
            with open(self.CSV_FILE, 'r', encoding = 'utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get('id'):
                        self.existing_hashes.add(row['id'])

    def _fetch_article_text(self, url):
        """获取新闻正文内容"""
        try:
            article = Article(url, language = 'zh', fetch_images = False)
            article.download()
            article.parse()
            return ' '.join(article.text.split()).strip()
        except Exception as e:
            print(f"正文获取失败 {url}: {str(e)}")
            return ""

    def _get_page(self, page = 0, params = None):
        """获取分页数据"""
        params = params.copy() if params else {}
        params['pn'] = page * 10

        try:
            time.sleep(random.uniform(1.5, 3.5))
            response = requests.get(
                BASE_URL,
                params = params,
                headers = HEADERS,
                timeout = 15,
                allow_redirects = False
            )
            response.raise_for_status()
            return response.text
        except Exception as e:
            print(f"请求失败：{str(e)}")
            return None

    def _parse_news(self, html, parse_num = 15):
        """解析新闻条目"""
        soup = BeautifulSoup(html, 'html.parser')
        results = []

        for item in soup.find_all('div', class_ = 'result-op'):
            # try:
                # 解析标题
                title_elem = item.find('h3', class_ = lambda x: x and 'title' in x)
                title = title_elem.text.strip() if title_elem else None
                if not title:
                    continue

                # 解析链接
                link_elem = item.find('a', class_ = lambda x: x and 'font' in x)
                link = link_elem['href'] if link_elem else None
                if not link:
                    continue

                # 解析来源和时间
                # meta = item.find('div', class_ = lambda x: x and 'meta' in x)
                meta = item.find('div').find('div')

                source = "未知来源"
                raw_time = "时间未知"

                # print(meta)
                if meta:
                    source_elem = meta.find('span', class_ = 'c-color-gray')
                    # print(source_elem)
                    source = source_elem.text.strip() if source_elem else source
                    # print(source)

                    time_elem = meta.find('span', class_ = 'c-color-gray2')
                    raw_time = time_elem.text.strip() if time_elem else raw_time

                # 生成唯一ID
                unique_str = f"{title}{source}{raw_time}"
                news_id = hashlib.md5(unique_str.encode('utf-8')).hexdigest()
                if news_id in self.existing_hashes:
                    continue

                # 获取正文
                text = self._fetch_article_text(link)

                # 处理时间
                tem_time = None
                if raw_time == "时间未知":
                    tem_time = re.findall(r'(.)年(.)月(.)日报',text) or re.findall(r'(.)月(.)日报', text)
                if not tem_time:
                    tem_time = re.findall(r'(.)年(.)月(.)日电',text) or re.findall(r'(.)月(.)日电', text)
                if not tem_time:
                    tem_time = re.findall(r'(\d{4}-\d{2}-\d{2})',text)
                    # print('tem_time',tem_time)

                if len(tem_time) == 2:
                    raw_time = tem_time[0] + '月' + tem_time[1] + '日'
                elif len(tem_time) == 3:
                    raw_time = tem_time[0] + '年' + tem_time[1] + '月' + tem_time[2] + '日'

                # print("raw_time",raw_time)
                ctime = parse_time(raw_time)
                # print('ctime',ctime)

                # try:
                #     ctime_dt = datetime.strptime(ctime, "%Y-%m-%d %H:%M:%S")
                #     if self.start_date and ctime_dt < self.start_date:
                #         continue
                #     if self.end_date and ctime_dt > self.end_date:
                #         continue
                # except:
                #     continue

                # 构建数据对象
                news_item = {
                    'id': news_id,
                    'title': title,
                    'url': link,
                    'text': text,
                    'source': source,
                    'ctime': ctime
                }
                results.append(news_item)
                self.All_Num += 1
                if self.All_Num >= parse_num:
                    break
            # except Exception as e:
            #     print(f"解析异常：{str(e)}")
            #     continue

        return results

    def _save_data(self, data, mode = 'w'):
        """
        保存数据到CSV
        参数:
        - data: 数据列表
        - mode: 保存模式，'a' 表示追加，'w' 表示覆盖
        """
        file_exists = os.path.exists(self.CSV_FILE)

        if mode == 'a':
            with open(self.CSV_FILE, 'a', newline = '', encoding = 'utf-8') as f:
                writer = csv.DictWriter(f, fieldnames = ['id', 'title', 'url', 'text', 'source', 'ctime'])
                if not file_exists:
                    writer.writeheader()
                for item in data:
                    writer.writerow(item)
                    self.existing_hashes.add(item['id'])

        elif mode == 'w':
            """保存数据到CSV（覆盖模式）"""
            with open(self.CSV_FILE, 'w', newline = '', encoding = 'utf-8') as f:
                writer = csv.DictWriter(f, fieldnames = ['id', 'title', 'url', 'text', 'source', 'ctime'])
                writer.writeheader()  # 始终写入表头
                self.existing_hashes.clear()  # 清空现有哈希集合
                for item in data:
                    writer.writerow(item)
                    self.existing_hashes.add(item['id'])

    def crawl(self, max_pages = 5, params = None, mode = 'w', parse_num = 15):
        """执行爬取任务"""
        all_news = []
        for page in range(max_pages):
            html = self._get_page(page, params)
            if not html:
                continue

            news_items = self._parse_news(html, parse_num=parse_num)
            if news_items:
                all_news.extend(news_items)

            time.sleep(random.randint(3, 7))

        if all_news:
            self._save_data(all_news, mode = mode)
            print(f"新增 {len(all_news)} 条数据")
        else:
            print("本次未发现新数据")


def crawl_news(CSV_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data\search_results.csv'), key_word = None, mode = 'w'):
    """爬虫执行入口"""
    params = {
        'tn': 'news',
        'rtt': '4',
        'bsst': '1',
        'cl': '2',
        'wd': key_word,
        'medium': '0'
    }

    crawler = JiangxiNewsCrawler(CSV_FILE)
    crawler.crawl(max_pages = 2, params = params, mode = mode)

def crawl_news_by_date(key_word, start_date, end_date, crawl_num = 10000, CSV_FILE=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data/daily_search.csv'), mode='w'):
    """爬取指定日期范围内的新闻"""
    # 转换日期格式
    if isinstance(start_date, str):
        start_date = datetime.strptime(start_date, "%Y-%m-%d")
    if isinstance(end_date, str):
        end_date = datetime.strptime(end_date, "%Y-%m-%d")
    
    # 设置时间戳参数
    if isinstance(key_word, str):
        params = {
            'tn': 'news',
            'rtt': '4',
            'bsst': '1',
            'cl': '2',
            'wd': key_word,
            'medium': '0',
        }
    
        # 添加百度时间筛选参数（gpc）
        start_ts = int(start_date.timestamp())
        end_ts = int(end_date.timestamp()) + 86399  # 包含当天23:59:59
        params['gpc'] = f'stf%3D{start_ts}%2C{end_ts}%7Cstftype%3D2'

        # 创建带日期过滤的爬虫实例
        crawler = JiangxiNewsCrawler(CSV_FILE, start_date=start_date, end_date=end_date)
        crawler.crawl(max_pages=2, params=params, mode=mode, parse_num=crawl_num)

    if isinstance(key_word, list):
        for i, key in enumerate(key_word):
            params = {
                'tn': 'news',
                'rtt': '4',
                'bsst': '1',
                'cl': '2',
                'wd': key,
               'medium': '0',
            }
            # 添加百度时间筛选参数（gpc）
            start_ts = int(start_date.timestamp())
            end_ts = int(end_date.timestamp()) + 86399  # 包含当天23:59:59
            params['gpc'] = f'stf%3D{start_ts}%2C{end_ts}%7Cstftype%3D2'

            # 创建带日期过滤的爬虫实例
            crawler = JiangxiNewsCrawler(CSV_FILE, start_date=start_date, end_date=end_date)
            if i == 0 and mode == 'w':
                crawler.crawl(max_pages=2, params=params, mode=mode)
            else:
                crawler.crawl(max_pages=2, params=params, mode='a')



# if __name__ == '__main__':
#     search_keywords = [
#         # "江西最新新闻", "江西省经济发展", "江西省政府政策", "南昌新闻报道",
#         # "赣江新区动态", "江西文化旅游", "庐山新闻", "景德镇陶瓷产业",
#         # "鄱阳湖生态保护",
#         # "江西乡村振兴"
#         # '特朗普：极端组织“伊斯兰国”首领被击毙'
#         '浪莎董事长回应315晚会点名'
#     ]
#
#     print("开始爬取新闻...")
#     for keyword in search_keywords:
#         print(f"\n当前关键词：{keyword}")
#         crawl_news(keyword)
#         time.sleep(random.randint(5, 10))
#
#     print("\n爬取任务已完成！")