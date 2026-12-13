import os
import json
import re
import io
import shutil
import sqlite3
import requests
import time
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
from pathlib import Path
import pandas as pd
import base64
from backup_manager import create_daily_backup, create_sqlite_backup, sqlite_backup_bytes
from legacy_migrations import migrate_legacy_json
import streamlit as st
import streamlit.components.v1 as components

# =====================================================================
# [SECTION 1] 시스템 환경 및 UI 기본 설정
# =====================================================================
st.set_page_config(page_title="GSE 현장 기록노트 (로컬PC)", layout="wide", page_icon="🛠️", initial_sidebar_state="expanded")

# CNC_DATA_DIR/CNC_BACKUP_DIR로 설치별 영구 저장 경로를 지정할 수 있습니다.
# 미설정 시 기존 경로를 유지해 기존 데이터 위치를 바꾸지 않습니다.
if Path("/mount/src/cnc-app").exists():
    LEGACY_BASE_DIR = Path("/tmp/cnc-app")
else:
    LEGACY_BASE_DIR = Path(__file__).resolve().parent

BASE_DIR = Path(os.environ["CNC_DATA_DIR"]).expanduser() if os.getenv("CNC_DATA_DIR") else LEGACY_BASE_DIR
ALL_DATA_DIR = BASE_DIR / "all_data"
INBOX_DIR = BASE_DIR / "inbox"
DATA_DIR = BASE_DIR / "data"
BACKUP_DIR = Path(os.environ.get("CNC_BACKUP_DIR", str(BASE_DIR / "backup"))).expanduser()

try:
    KNOWLEDGE_DIR = Path(r"\\GBS\web_knowledge")
except Exception:
    KNOWLEDGE_DIR = DATA_DIR / "web_knowledge"

@st.cache_resource(show_spinner=False)
def _init_system_env():
    for d in [ALL_DATA_DIR, INBOX_DIR, DATA_DIR, BACKUP_DIR]:
        d.mkdir(parents=True, exist_ok=True)
    try:
        KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

_init_system_env()

OLLAMA_MODELS_DIR = r"D:\ollama_models"
OLLAMA_HOST = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
CHAT_MODEL_DEFAULT = os.getenv("CNC_CHAT_MODEL", "hf.co/bartowski/Qwen2.5-7B-Instruct-GGUF:Q4_K_M")

if 'chat_model' not in st.session_state:
    st.session_state.chat_model = CHAT_MODEL_DEFAULT
CHAT_MODEL_NAME = st.session_state.chat_model

if 'chat_history' not in st.session_state: 
    st.session_state.chat_history = []

@st.cache_data(ttl=60, show_spinner=False)
def check_ollama_status(timeout_sec=1):
    try:
        r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=timeout_sec)
        if r.status_code != 200:
            return False, [], f"HTTP {r.status_code}"