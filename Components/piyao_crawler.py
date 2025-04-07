import os
import requests
import urllib.parse
import json,time,random,csv
import pandas as pd
from collections.abc import MutableMapping

def spider(url):
    heeader = {
      "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/87.0.4280.88 Safari/537.36"
    }
    response = requests.get(url, headers=heeader)
    result = response.content.decode('utf-8')

    return result

def parse_json_string(json_str):
    try:
        # 自动修复常见格式问题
        json_str = json_str.replace("'", "\"")  # 替换单引号为双引号
        json_str = json_str.replace("\\\"", "'")  # 处理转义引号

        # 正式解析
        data = json.loads(json_str)
        return data
    except json.JSONDecodeError as e:
        print(f"JSON解析失败: {str(e)}")
        # 高级修复：移除非法控制字符
        json_str = ''.join(ch for ch in json_str if 31 < ord(ch) < 127 or ord(ch) in (9, 10, 13))
        return json.loads(json_str)


def transfer_json(response_content,option = None):
    save_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data/piyao_latest.json')

    # 执行转换
    parsed_data = parse_json_string(response_content)

    # Step 2: 验证结果
    # print("解析状态:", parsed_data.get("code"))  # 应输出 200
    print("数据量:", len(parsed_data["content"]["resultList"]))  # 应输出实际条目数

    # 提取目标字段
    from Components.BasicFunction import fetch_content
    filtered_data = [
          {
              "id": item.get("id"),
              "title": item.get("title"),
              "summary": item.get("summary") if item.get("summary") == 'null' else fetch_content(item.get("url")),
              "url": item.get("url"),
              "ctime": item.get("publishTime"),
              "source": item.get("ext3"),
              # "type": item.get("typeDesc"),
          }
          for item in parsed_data['content']['resultList']
    ]

    # print(filtered_data)
    # Step 3: 格式化保存（可选）
    if option == "w":
        with open(save_path, "a+", encoding = "utf-8") as f:
              json.dump(filtered_data, f, indent = ' ', ensure_ascii = False)

    return filtered_data


def append_to_json(new_data, file_path,Save = False):
    """安全追加数据到JSON文件"""
    existing_data = []

    # 1. 检查文件是否存在
    if os.path.exists(file_path):
        try:
            # 2. 读取现有数据
            with open(file_path, 'r', encoding = 'utf-8') as f:
                existing_data = json.load(f)

            # 验证是否为列表格式
            if not isinstance(existing_data, list):
                raise ValueError("现有JSON数据不是列表格式，无法追加")

        except (json.JSONDecodeError, FileNotFoundError) as e:
            print(f"文件读取失败，将创建新文件。错误详情: {str(e)}")
            existing_data = []

    # 3. 合并数据（去重逻辑）
    seen_ids = {item['id'] for item in existing_data if 'id' in item}
    for item in new_data:
        if item.get('id') not in seen_ids:
            existing_data.append(item)
            seen_ids.add(item.get('id'))

    # 4. 写入更新后的数据
    if Save:
        with open(file_path, 'w', encoding = 'utf-8') as f:
            json.dump(existing_data, f, ensure_ascii = False, indent = 2)

        print(f"成功更新文件，当前总数据量: {len(existing_data)}")

    return existing_data


def flatten_json(nested_json, parent_key = '', sep = '_'):
    """
    递归展开嵌套字典结构
    :param nested_json: 原始嵌套数据
    :param parent_key: 父级键名前缀
    :param sep: 嵌套键名分隔符
    :return: 展平后的字典
    """
    items = {}
    for key, value in nested_json.items():
        new_key = f"{parent_key}{sep}{key}" if parent_key else key
        if isinstance(value, MutableMapping):
            items.update(flatten_json(value, new_key, sep = sep))
        elif isinstance(value, list):
            for i, elem in enumerate(value):
                if isinstance(elem, (dict, list)):
                    items.update(flatten_json({f"{key}{sep}{i}": elem}, new_key, sep = sep))
                else:
                    items[f"{new_key}{sep}{i}"] = elem
        else:
            items[new_key] = value
    return items


def json_to_csv(json_data, output_path = None, encoding = 'utf-8-sig', max_depth = 64):
    """
    核心转换函数
    :param json_data: JSON数据
    :param output_path: 输出CSV路径(默认同目录)
    :param encoding: 输出编码(推荐utf-8-sig兼容Excel)
    :param max_depth: 最大嵌套展开深度
    """


    # 3. 数据预处理
    if not isinstance(json_data, list):
        json_data = [json_data]

    # 4. 获取所有字段(保持顺序)
    all_fields = set()
    ordered_fields = []
    for item in json_data:
        flat = flatten_json(item, sep = '_')
        for key in flat.keys():
            if key not in all_fields:
                ordered_fields.append(key)
                all_fields.add(key)

    # 5. 写入CSV
    with open(output_path, 'w', newline = '', encoding = encoding) as f:
        writer = csv.DictWriter(f, fieldnames = ordered_fields,
                                delimiter = ',', quoting = csv.QUOTE_MINIMAL)
        writer.writeheader()

        for item in json_data:
            try:
                flat_item = flatten_json(item, sep = '_')
                # 深度验证
                if max_depth and (len(key.split('_')) > max_depth for key in flat_item.keys()):
                    print("警告: 存在超过最大嵌套深度的字段")
                writer.writerow(flat_item)
            except Exception as e:
                print(f"数据行处理失败: {str(e)}")
                continue

    print(f"转换完成: {len(json_data)} 条记录 -> {output_path}")


def crawl_by_keyword(keyword, all_pages, sort = -2):
    append_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data/piyao_all.json')   # 待修改
    keyword = urllib.parse.quote(keyword)  # url编码
    for page in range(1,all_pages):
        try:
            url = f'https://so.news.cn/xhtvapp/rumourSearch?title={keyword}&pageNum={page}&timeInterval=&startTime=&endTime=&typeName=&pageSize=10&sort={sort}&callback=?'
            content = spider(url)
            result = transfer_json(content)
            append_to_json(result, append_path)
            print(f"成功爬取第{page}页数据并保存至文件{append_path}")
            time.sleep(random.randint(2, 5))
        except Exception as e:
            print(f"爬取第{page}页时发生错误: {str(e)}")
            time.sleep(5)  # 错误时等待5秒后重试

def crawl_radar():
    keywords = ['江西','南昌','宜春','上饶','九江','赣州','吉安','抚州','新余','鹰潭','萍乡','庐山','明月山','武功山','丰城','进贤','安国县','赣']
    all_pages = 5
    sort = -2
    for keyword in keywords:
        print('当前关键字为：',keyword)
        keyword = urllib.parse.quote(keyword)  # url编码
        for page in range(1, all_pages + 1):
            try:
                url = f'https://so.news.cn/xhtvapp/rumourSearch?title={keyword}&pageNum={page}&timeInterval=&startTime=&endTime=&typeName=&pageSize=10&sort={sort}&callback=?'
                content = spider(url)   # 爬取数据
                result = transfer_json(content)   # 数据处理
                append_to_json(result, file_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data/piyao_latest.json'), Save = True)   # 数据保存
                time.sleep(random.randint(1.5, 3))  # 随机等待
            except Exception as e:
                time.sleep(4)  # 错误时等待4秒后重试

    with open(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data/piyao_latest.json'), 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
            json_to_csv(
                data,
                output_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data/piyao_latest.csv'),
                encoding = 'utf-8-sig',
                max_depth = 3
            )  # 数据转换
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON解析失败: {str(e)}")



    return pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data/piyao_latest.csv'))




# if __name__ == '__main__':
    # crawl_radar()
    # json_data = json.load(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data/piyao_latest.json'))
    # json_to_csv(
    #     json_data,
    #     output_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data/piyao_latest.csv'),
    #     encoding = 'utf-8-sig',
    #     max_depth = 3
    # )
#     append_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data/piyao_all.json')
#
#     keyword = urllib.parse.quote('南昌')  # url编码
#     all_pages = 10
#     sort = -2
#     for page in range(1,all_pages):
#         try:
#             url = f'https://so.news.cn/xhtvapp/rumourSearch?title={keyword}&pageNum={page}&timeInterval=&startTime=&endTime=&typeName=&pageSize=10&sort={sort}&callback=?'
#             content = spider(url)
#             result = transfer_json(content)
#             append_to_json(result, append_path)
#             print(f"成功爬取第{page}页数据并保存至文件{append_path}")
#             time.sleep(random.randint(2, 5))
#         except Exception as e:
#             print(f"爬取第{page}页时发生错误: {str(e)}")
#             time.sleep(5)  # 错误时等待5秒后重试