import cv2
import os
from paddleocr import PaddleOCR

script_dir = os.path.dirname(os.path.abspath(__file__))

# 使用默认模型路径
# paddleocr = PaddleOCR(lang='ch', show_log=False,
#                     det_model_dir=os.path.join(script_dir,r'det_rec/det/ch/ch_PP-OCRv4_det_infer'),
#                     rec_model_dir=os.path.join(script_dir,r'det_rec/rec/ch/ch_PP-OCRv4_rec_infer')
#                       )

paddleocr = PaddleOCR(lang='ch', show_log=False)
img_addr = "10.png"
# img = cv2.imread(img_addr)  # 打开需要识别的图片
# result = paddleocr.ocr(img)
# print(f'\nresult:{result}')
# for i in range(len(result[0])):
#     print(result[0][i][1][0])   # 输出识别结果

def extractText(img):
    result = paddleocr.ocr(img)
    content = ''
    try:
        for i in range(len(result[0])):
            content += str(result[0][i][1][0])
    except:
        content = '识别失败，未提取到有效文本！'

    return content

if __name__ == '__main__':
    content = extractText(img_addr)
    print(content)