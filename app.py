# -*- coding: utf-8 -*-
"""
🎙️ 錄音轉文字工具（FastAPI 版本）
部署到 Render 後，CC 老師直接訪問連結即可使用

本地測試：uvicorn app:app --reload --port 8501
"""
import os, base64
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import requests

app = FastAPI(title="CC錄音轉文字工具")

# 允許所有來源
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Groq API Key（Render 環境變數）
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
MODEL = "whisper-large-v3"

# ────────────────────────────────────────
# 前端 HTML 頁面
# ────────────────────────────────────────
HTML = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>🎙️ 錄音轉文字</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, "PingFang TC", sans-serif; background: #f0f4ff; min-height: 100vh; display: flex; justify-content: center; padding: 20px; }
  .card { background: white; border-radius: 16px; padding: 32px; max-width: 560px; width: 100%; box-shadow: 0 4px 20px rgba(0,0,0,0.08); }
  h1 { font-size: 1.6rem; color: #1a1a2e; margin-bottom: 8px; }
  .subtitle { color: #666; margin-bottom: 24px; font-size: 0.95rem; }
  .section { margin-bottom: 24px; }
  label { display: block; font-weight: 600; margin-bottom: 8px; color: #333; }
  .note { background: #e8f0fe; border-left: 4px solid #4285f4; padding: 12px 16px; border-radius: 8px; margin-bottom: 16px; font-size: 0.9rem; }
  input[type="file"] { width: 100%; padding: 10px; border: 2px dashed #ccc; border-radius: 10px; margin-bottom: 12px; }
  button { width: 100%; padding: 14px; border: none; border-radius: 10px; font-size: 1rem; font-weight: 600; cursor: pointer; margin-bottom: 10px; }
  .btn-primary { background: #4285f4; color: white; }
  .btn-primary:hover { background: #3367d6; }
  .btn-primary:disabled { background: #aaa; cursor: not-allowed; }
  .btn-record { background: #34a853; color: white; }
  .btn-record:hover { background: #2d8f47; }
  .btn-record.listening { background: #ea4335; animation: pulse 1s infinite; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.7} }
  .result { background: #f8f8f8; border-radius: 10px; padding: 16px; margin-top: 16px; }
  textarea { width: 100%; height: 200px; border: 1px solid #ddd; border-radius: 10px; padding: 12px; font-size: 0.95rem; resize: vertical; }
  .success { background: #e6f4ea; border: 1px solid #34a853; color: #1e7e34; padding: 12px; border-radius: 10px; margin-bottom: 12px; }
  .error { background: #fce8e6; border: 1px solid #ea4335; color: #c5221f; padding: 12px; border-radius: 10px; margin-bottom: 12px; }
  .spinner { text-align: center; color: #666; margin: 20px 0; }
  .steps { background: #fff8e1; border-radius: 10px; padding: 16px; font-size: 0.9rem; }
  .steps li { margin-bottom: 6px; }
  hr { border: none; border-top: 1px solid #eee; margin: 20px 0; }
</style>
</head>
<body>
<div class="card">
  <h1>🎙️ 錄音轉文字工具</h1>
  <p class="subtitle">上傳音頻 → 自動轉寫 → 複製貼到比賽系統</p>

  <div class="note">
    ✨ <strong>完全免費</strong> · 無需登入 · 30-60 秒完成
  </div>

  <!-- 上傳模式 -->
  <div class="section">
    <label>📎 模式一：上傳錄音檔</label>
    <input type="file" id="audioFile" accept="audio/*,.mp3,.wav,.m4a,.ogg,.flac">
    <button class="btn-primary" id="transcribeBtn" onclick="transcribe()">🎤 開始轉寫</button>
    <div id="uploadStatus"></div>
    <div id="uploadResult" style="display:none">
      <div class="result">
        <textarea id="transcriptText" readonly></textarea>
      </div>
      <button class="btn-primary" onclick="copyText()">📋 複製文字稿</button>
      <button class="btn-primary" onclick="downloadTxt()">📥 下載 .txt</button>
    </div>
  </div>

  <hr>

  <!-- 即時錄音模式 -->
  <div class="section">
    <label>🎙️ 模式二：對著電腦說話（即時轉寫）</label>
    <button class="btn-record" id="recordBtn" onclick="toggleRecord()">🔴 開始錄音</button>
    <div id="recordStatus"></div>
    <div id="liveTranscript" style="display:none">
      <div class="result">
        <textarea id="liveText" readonly></textarea>
      </div>
    </div>
  </div>

  <hr>

  <div class="steps">
    <strong>📋 使用步驟：</strong>
    <ol>
      <li>上傳錄音或直接對著電腦說話</li>
      <li>等待 30-60 秒轉寫完成</li>
      <li>複製文字 → 貼到 CC 比賽系統 → 完成評分！</li>
    </ol>
  </div>
</div>

<script>
const statusEl = document.getElementById('uploadStatus');
const resultEl = document.getElementById('uploadResult');
const transcriptEl = document.getElementById('transcriptText');
const uploadBtn = document.getElementById('transcribeBtn');

// ── 轉寫音頻 ────────────────────────────────────────────
async function transcribe() {
  const fileInput = document.getElementById('audioFile');
  const file = fileInput.files[0];
  if (!file) { alert('請先選擇音頻檔案'); return; }

  const sizeMB = file.size / 1024 / 1024;
  if (sizeMB > 25) { alert('檔案超過 25MB，請先壓縮'); return; }

  uploadBtn.disabled = true;
  uploadBtn.textContent = '⏳ 轉寫中，請稍候...';
  statusEl.innerHTML = '<div class="spinner">⏳ 轉寫中（需等待 30-60 秒），請勿關閉頁面...</div>';
  resultEl.style.display = 'none';

  try {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('model', 'whisper-large-v3');
    formData.append('language', 'zh');

    const res = await fetch('/transcribe', { method: 'POST', body: formData });
    const data = await res.json();

    if (!res.ok) throw new Error(data.detail || '轉寫失敗');

    transcriptEl.value = data.text;
    statusEl.innerHTML = `<div class="success">✅ 轉寫完成（${data.text.length} 字）</div>`;
    resultEl.style.display = 'block';
  } catch (e) {
    statusEl.innerHTML = `<div class="error">❌ 錯誤：${e.message}</div>`;
  } finally {
    uploadBtn.disabled = false;
    uploadBtn.textContent = '🎤 開始轉寫';
  }
}

// ── 複製 & 下載 ─────────────────────────────────────────
function copyText() {
  navigator.clipboard.writeText(transcriptEl.value).then(() => {
    alert('✅ 已複製到剪貼簿！');
  });
}
function downloadTxt() {
  const blob = new Blob([transcriptEl.value], { type: 'text/plain' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = '文字稿.txt';
  a.click();
}

// ── 即時錄音（Web Speech API）────────────────────────────
let recognition = null;
let isRecording = false;
let finalTranscript = '';

function toggleRecord() {
  if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
    alert('⚠️ 您的瀏覽器不支援語音辨識，請使用 Chrome 或 Edge');
    return;
  }

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

  if (!isRecording) {
    recognition = new SpeechRecognition();
    recognition.lang = 'zh-TW';
    recognition.continuous = true;
    recognition.interimResults = true;

    finalTranscript = '';
    document.getElementById('liveText').value = '';
    document.getElementById('liveTranscript').style.display = 'block';
    const btn = document.getElementById('recordBtn');
    btn.textContent = '⏹ 停止錄音';
    btn.classList.add('listening');
    document.getElementById('recordStatus').innerHTML = '🔴 錄音中，請說話...';

    recognition.onresult = event => {
      let interim = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        if (event.results[i].isFinal) finalTranscript += event.results[i][0].transcript;
        else interim += event.results[i][0].transcript;
      }
      document.getElementById('liveText').value = finalTranscript + (interim ? `[${interim}]` : '');
    };
    recognition.onerror = e => {
      if (e.error !== 'no-speech') alert('錯誤：' + e.error);
    };
    recognition.onend = () => {
      if (isRecording) recognition.start();
    };
    recognition.start();
    isRecording = true;
  } else {
    recognition.stop();
    isRecording = false;
    const btn = document.getElementById('recordBtn');
    btn.textContent = '🔴 開始錄音';
    btn.classList.remove('listening');
    document.getElementById('recordStatus').innerHTML = `✅ 錄音完成（${finalTranscript.length} 字）`;

    // 自動複製
    if (finalTranscript) {
      transcriptEl.value = finalTranscript;
      document.getElementById('uploadStatus').innerHTML = `<div class="success">✅ 即時轉寫完成（${finalTranscript.length} 字）</div>`;
      resultEl.style.display = 'block';
    }
  }
}
</script>
</body>
</html>
"""

# ────────────────────────────────────────
# API 端點
# ────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML

@app.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    """接收音頻檔，呼叫 Groq Whisper API，回傳文字稿"""
    if not GROQ_API_KEY:
        return {"detail": "API Key 未設定，請聯繫管理員"}

    audio_bytes = await file.read()
    size_mb = len(audio_bytes) / 1024 / 1024
    if size_mb > 25:
        return {"detail": "檔案超過 25MB"}

    mime_type = file.content_type or "audio/mpeg"

    resp = requests.post(
        "https://api.groq.com/openai/v1/audio/transcriptions",
        headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
        files={"file": (file.filename, audio_bytes, mime_type)},
        data={"model": MODEL, "language": "zh"},
        timeout=120,
    )

    if resp.status_code != 200:
        try:
            err = resp.json()
            return {"detail": err.get("error", {}).get("message", resp.text)}
        except Exception:
            return {"detail": resp.text}

    return {"text": resp.text.strip(), "filename": file.filename}

# ────────────────────────────────────────
# 啟動
# ────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8501))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
