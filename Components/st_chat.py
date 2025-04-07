import streamlit as st
from streamlit_chat import message


# 回调函数和资源路径保持不变
def on_input_change():
    user_input = st.session_state.user_input
    st.session_state.past.append(user_input)

    if "图片" in user_input or "image" in user_input.lower():
        response = {'type': 'normal', 'data': f'<img width="100%" height="200" src="{img_path}"/>'}
    elif "视频" in user_input or "video" in user_input.lower():
        response = {'type': 'normal', 'data': f'{youtube_embed}'}
    elif "音频" in user_input or "audio" in user_input.lower():
        response = {'type': 'normal', 'data': f'<audio controls src="{audio_path}"></audio>'}
    elif "表格" in user_input or "table" in user_input.lower():
        response = {'type': 'table', 'data': f'{table_markdown}'}
    else:
        response = {'type': 'normal', 'data': f"已收到您的消息：{user_input}\n《这是一个自动回复》"}

    st.session_state.generated.append(response)
    st.session_state.user_input = ""


def on_btn_click():
    st.session_state.past.clear()
    st.session_state.generated.clear()


# 资源路径
audio_path = "https://docs.google.com/uc?export=open&id=16QSvoLWNxeqco_Wb2JvzaReSAw5ow6Cl"
img_path = "https://img.shetu66.com/2023/04/25/1682405980883837.png"
youtube_embed = '''
<iframe width="100%" height="215" src="https://www.youtube.com/embed/LMQ5Gauy17k" 
    title="YouTube video player" frameborder="0" 
    allow="accelerometer; encrypted-media;" 
    style="margin: 10px 0;">
</iframe>
'''
table_markdown = '''
| Feature     | Support              |
| ----------: | :------------------- |
| CommonMark  | 100%                 |
| GFM         | 100% w/ `remark-gfm` |
'''

# 初始化会话状态
if 'past' not in st.session_state:
    st.session_state.past = [
        'plan text with line break',
        'play the song "Dancing Vegetables"',
        'show me image of cat',
        'and video of it',
        'show me some markdown sample',
        'table in markdown'
    ]

if 'generated' not in st.session_state:
    st.session_state.generated = [
        {'type': 'normal', 'data': 'Line 1 \n Line 2 \n Line 3'},
        {'type': 'normal', 'data': f'<audio controls src="{audio_path}"></audio>'},
        {'type': 'normal', 'data': f'<img width="100%" height="200" src="{img_path}"/>'},
        {'type': 'normal', 'data': f'{youtube_embed}'},
        {'type': 'normal', 'data': f"{'### HTML in markdown is ~quite~ ​**unsafe**' * 3}"},
        {'type': 'table', 'data': f'{table_markdown}'}
    ]

# 核心 CSS 解决方案
st.markdown("""
<style>
/* 禁用全局滚动 */
html, body {
    overflow: hidden !important;
    height: 100vh !important;
    margin: 0 !important;
    padding: 0 !important;
}

/* 锁定Streamlit主布局容器 */
section[data-testid="stVerticalBlock"] {
    position: relative !important;
    height: 100%!important;
}

/* 创建滚动容器 */
div[data-testid="stVerticalBlock"] > div:first-child {
    max-height: calc(100vh - 150px) !important;
    overflow-y: auto !important;
    padding-bottom: 80px !important;
}

/* 固定底部容器 */
div[data-testid="stVerticalBlock"] > div:last-child {
#     position: fixed !important;
#     bottom: 20;
#     left: 40;
#     right: 40;
    background: white;
#     padding: 1rem;
#     z-index: 9999;
#     box-shadow: 0 -5px 15px rgba(0,0,0,0.05);
#     border-top: 1px solid #eee;
}

/* 输入框容器宽度调整 */
div[data-testid="stVerticalBlock"] > div:last-child > div {
    max-width: 100% !important;
    margin: 0 auto !important;
}

/* 隐藏Streamlit默认的底部空白 */
footer { visibility: hidden; }
</style>
</style>
""", unsafe_allow_html=True)


# 页面布局
st.title("💬 智能聊天助手")

# 聊天消息容器（必须放在第一个垂直块）
with st.container():
    chat_placeholder = st.empty()
    with chat_placeholder.container():
        if st.session_state['generated']:
            for i in range(len(st.session_state['generated'])):
                message(st.session_state['past'][i], is_user=True, key=f"{i}_user")
                message(
                    st.session_state['generated'][i]['data'],
                    key=str(i),
                    allow_html=True,
                    is_table=(st.session_state['generated'][i]['type'] == 'table')
                )

# 固定底部输入区域（必须放在最后一个垂直块）
with st.container():
    cols = st.columns([5, 1])
    with cols[0]:
        st.text_input("✉️ 输入消息...",
                     key="user_input",
                     on_change=on_input_change,
                     label_visibility="collapsed")
    with cols[1]:
        st.button("🔄 清空", on_click=on_btn_click)