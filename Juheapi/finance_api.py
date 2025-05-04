import requests
import json

# 基本参数配置
apiUrl = ''  # 接口请求URL
apiKey = ''  # 在个人中心->我的数据,接口名称上方查看

# 接口请求入参配置
requestParams = {
    'key': apiKey,
    'num': '50',   # 获取1条数据
    'page': 'True',
    'rand': 'True',
    'word': '',
}

# 发起接口网络请求
response = requests.get(apiUrl, params=requestParams)

# 解析响应结果
if response.status_code == 200:
    responseResult = response.json()
    print(responseResult)
    # 网络请求成功。将获取到的数据写入文件
    with open('finance_data.json', 'w', encoding= 'utf-8') as f:
        json.dump(responseResult, f, ensure_ascii=False, indent=4)
    print("数据已成功保存到 finance_data.json 文件中")
else:
    # 网络异常等因素，解析结果异常。可依据业务逻辑自行处理。
    print('请求异常')
