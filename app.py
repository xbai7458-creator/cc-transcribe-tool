# -*- coding: utf-8 -*-
"""
錄音轉文字工具（獨立使用）
上傳音頻 → Groq API 轉寫 → 一鍵複製文字稿

本地運行：python3 transcribe_tool.py
然後瀏覽器打開 http://localhost:8501

⚠️ 首次使用需要設定 GROQ_API_KEY：
  1. 免費申請：https://console.groq.com/keys
  2. 設定環境變數：export GROQ_API_KEY=你的密鑰
  或直接填入下方（僅本地使用）
"""
import os, sys, streamlit as st

st.set_page_config(page_title="🎙️ 錄音轉文字", page_icon="🎙️", layout="centered")

# API Key 設定
st.sidebar.title("⚙️ 設定")
api_key = st.sidebar.text_input(
    "🔑 Groq API Key",
    type="password",
    value=os.environ.get("GROQ_API_KEY", ""),
    help="免費申請：https://console.groq.com/keys（每月免費 30 美金用量）"
)
if not api_key:
    st.error("⚠️ 請先在左側填入 Groq API Key")
    st.markdown("""
    **如何取得 API Key：**
    1. 前往 [https://console.groq.com/keys](https://console.groq.com/keys)
    2. 免費註冊 / 登入
    3. 點擊「Create Key」複製
    4. 貼到左側設定框
    """)
    st.stop()

st.title("🎙️ 錄音轉文字工具")
st.markdown("上傳音頻 → 自動轉寫 → **複製** 貼到比賽系統")

uploaded = st.file_uploader(
    "📎 上傳音頻（MP3 / WAV / M4A / OGG，最大 25MB）",
    type=["mp3", "wav", "m4a", "ogg", "flac"]
)

if uploaded:
    size_mb = uploaded.size / 1024 / 1024
    if size_mb > 25:
        st.error("⚠️ 檔案超過 25MB，請先壓縮或分段上傳")
        st.stop()
    st.caption(f"📦 檔案大小：{size_mb:.1f} MB")

    if st.button("🎤 開始轉寫（約 30-60 秒）", type="primary"):
        import base64, json, requests

        # 轉 base64
        audio_bytes = uploaded.read()
        b64_audio = base64.b64encode(audio_bytes).decode()

        file_ext = os.path.splitext(uploaded.name)[-1].lower().lstrip(".")
        mime_type = {
            "mp3": "audio/mpeg",
            "wav": "audio/wav",
            "m4a": "audio/mp4",
            "ogg": "audio/ogg",
            "flac": "audio/flac",
        }.get(file_ext, "audio/mpeg")

        with st.spinner("⏳ 轉寫中（需等待 30-60 秒）..."):
            try:
                response = requests.post(
                    "https://api.groq.com/openai/v1/audio/transcriptions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "whisper-large-v3",
                        "file": (uploaded.name, audio_bytes, mime_type),
                        "language": "zh",
                        "response_format": "text",
                    },
                    timeout=120,
                )
                if response.status_code != 200:
                    err = response.json()
                    st.error(f"❌ 轉寫失敗：{err.get('error', {}).get('message', response.text)}")
                    st.stop()

                transcript = response.text.strip()

            except requests.exceptions.Timeout:
                st.error("⏱️ 轉寫超時，請稍後重試或使用較小的檔案")
                st.stop()
            except Exception as e:
                st.error(f"❌ 錯誤：{e}")
                st.stop()

        st.success(f"✅ 轉寫完成（{len(transcript)} 字）")

        # 文字稿
        st.text_area(
            "📝 文字稿（**全選 → 複製**）",
            transcript,
            height=250,
            key="transcript_result",
            label_visibility="collapsed"
        )

        st.info("💡 **複製上方文字，貼到 CC 比賽系統的「📝 文字稿」框即可評分**")

        # 下載
        txt_name = os.path.splitext(uploaded.name)[0] + "_文字稿.txt"
        st.download_button(
            "📥 下載文字稿 .txt",
            transcript.encode("utf-8"),
            txt_name,
            "text/plain"
        )

else:
    st.info("👆 上傳音頻檔案開始轉寫")

st.divider()
st.markdown("""
**💡 使用說明**
1. 上傳錄音檔（MP3 / WAV / M4A）
2. 點擊「開始轉寫」（需 30-60 秒）
3. **複製文字 → 貼到 CC 比賽系統**
4. 完成評分！

**✅ 優點：無需安裝任何東西，瀏覽器就能用**
""")
