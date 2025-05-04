import requests
import json

# 基本参数配置
apiUrl = ''  # 接口请求URL
apiKey = ''

# 接口请求入参配置
requestParams = {
    'key': apiKey,
    'areaname': '江西',
    'page': '9',
    'word': '',
}

# 存储获取的新闻数据的列表
new_news_data = []

# 多次获取数据
request_epochs = 50

for page in range(0,request_epochs):
    print('当前新闻页面:', page + 1)
    requestParams['page'] = page
    response = requests.get(apiUrl, params=requestParams)

    if response.status_code == 200:
        responseResult = response.json()

        # 获取 'list' 部分的数据
        result = responseResult.get('result', {})
        if result:
            news_list = result.get('list', [])
            new_news_data.extend(news_list)
        else:
            print('result is None:', result)
    else:
        print(f"请求第{page}页失败，状态码：{response.status_code}")

if new_news_data:
    try:
        # 尝试读取已有文件数据
        with open('region_data.json', 'r', encoding='utf-8') as f:
            existing_data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        # 如果文件不存在或文件为空，初始化结构
        existing_data = {"reason": "success", "result": {"list": []}, "error_code": 0}

    # 将新的新闻数据追加到已有的 'list' 中
    existing_data['result']['list'].extend(new_news_data)
    # existing_data['result']['allnum'] = len(existing_data['result']['list'])

    # 将更新后的数据写回文件
    with open('region_data.json', 'w', encoding='utf-8') as f:
        json.dump(existing_data, f, ensure_ascii=False, indent=4)

    print("数据已成功追加到 region_data.json 文件中")
else:
    print('未获取到有效数据，保存失败！')
