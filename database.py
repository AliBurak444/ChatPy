# -*- coding: utf-8 -*-
"""
Veritabanı Yönetim Modülü
========================
SQLite veritabanı ile sohbet geçmişi ve ayarların kalıcı olarak saklanması.
Tüm sohbetler, mesajlar ve kullanıcı ayarları bu modül üzerinden yönetilir.
"""

import sqlite3
import json
import os
from datetime import datetime


import platform

def get_data_dir():
    if platform.system() == "Darwin":
        # macOS: ~/Library/Application Support/ChatPy
        base = os.path.expanduser("~/Library/Application Support/ChatPy")
    elif platform.system() == "Windows":
        # Windows: %APPDATA%/ChatPy
        base = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "ChatPy")
    else:
        # Linux etc: ~/.chatpy
        base = os.path.expanduser("~/.chatpy")
    
    if not os.path.exists(base):
        os.makedirs(base, exist_ok=True)
    return base

# Veritabanı dosyasının bulunacağı dizin
DATA_DIR = get_data_dir()
DB_PATH = os.path.join(DATA_DIR, "chat_app.db")


def get_connection():
    """Veritabanı bağlantısı oluşturur ve döndürür."""
    # Data dizinini oluştur (yoksa)
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Sütun ismiyle erişim için
    conn.execute("PRAGMA journal_mode=WAL")  # Performans için WAL modu
    return conn


def init_db():
    """
    Veritabanı tablolarını oluşturur.
    Uygulama her başlatıldığında çağrılır (IF NOT EXISTS ile güvenli).
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Sohbetler tablosu - her sohbet oturumu için bir kayıt
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL DEFAULT 'Yeni Sohbet',
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # Mesajlar tablosu - her mesaj için bir kayıt
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            file_info TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE CASCADE
        )
    """)

    # Ayarlar tablosu - kullanıcı tercihleri
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# =====================
# SOHBET İŞLEMLERİ
# =====================

def create_chat(title, provider, model):
    """
    Yeni bir sohbet oluşturur.
    
    Args:
        title: Sohbet başlığı
        provider: API sağlayıcı (gemini, openai, anthropic, openrouter)
        model: Kullanılan model adı
    
    Returns:
        Oluşturulan sohbetin ID'si
    """
    conn = get_connection()
    now = datetime.now().isoformat()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO chats (title, provider, model, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
        (title, provider, model, now, now)
    )
    chat_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return chat_id


def get_all_chats():
    """Tüm sohbetleri en son güncellenen önce olacak şekilde döndürür."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM chats ORDER BY updated_at DESC")
    chats = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return chats


def get_chat(chat_id):
    """Belirli bir sohbeti ID ile getirir."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM chats WHERE id = ?", (chat_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def update_chat_title(chat_id, title):
    """Sohbet başlığını günceller."""
    conn = get_connection()
    now = datetime.now().isoformat()
    conn.execute(
        "UPDATE chats SET title = ?, updated_at = ? WHERE id = ?",
        (title, now, chat_id)
    )
    conn.commit()
    conn.close()


def delete_chat(chat_id):
    """Sohbeti ve tüm mesajlarını siler."""
    conn = get_connection()
    conn.execute("DELETE FROM messages WHERE chat_id = ?", (chat_id,))
    conn.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
    conn.commit()
    conn.close()


# =====================
# MESAJ İŞLEMLERİ
# =====================

def add_message(chat_id, role, content, file_info=None):
    """
    Sohbete yeni bir mesaj ekler.
    
    Args:
        chat_id: Sohbet ID'si
        role: Mesaj rolü ('user' veya 'assistant')
        content: Mesaj içeriği
        file_info: Ekli dosya bilgisi (JSON string olarak saklanır)
    
    Returns:
        Oluşturulan mesajın ID'si
    """
    conn = get_connection()
    now = datetime.now().isoformat()
    cursor = conn.cursor()

    # Dosya bilgisini JSON'a çevir
    file_info_str = json.dumps(file_info, ensure_ascii=False) if file_info else None

    cursor.execute(
        "INSERT INTO messages (chat_id, role, content, file_info, created_at) VALUES (?, ?, ?, ?, ?)",
        (chat_id, role, content, file_info_str, now)
    )
    msg_id = cursor.lastrowid

    # Sohbetin güncelleme zamanını güncelle
    conn.execute(
        "UPDATE chats SET updated_at = ? WHERE id = ?",
        (now, chat_id)
    )

    conn.commit()
    conn.close()
    return msg_id


def get_messages(chat_id):
    """Bir sohbetteki tüm mesajları kronolojik sırayla döndürür."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM messages WHERE chat_id = ? ORDER BY created_at ASC",
        (chat_id,)
    )
    messages = []
    for row in cursor.fetchall():
        msg = dict(row)
        # Dosya bilgisini JSON'dan çöz
        if msg.get("file_info"):
            msg["file_info"] = json.loads(msg["file_info"])
        messages.append(msg)
    conn.close()
    return messages


# =====================
# AYAR İŞLEMLERİ
# =====================

def get_setting(key, default=None):
    """Belirli bir ayarı getirir."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key, value):
    """Bir ayarı kaydeder veya günceller (upsert)."""
    conn = get_connection()
    conn.execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        (key, value)
    )
    conn.commit()
    conn.close()


def delete_setting(key):
    """Bir ayarı siler."""
    conn = get_connection()
    conn.execute("DELETE FROM settings WHERE key = ?", (key,))
    conn.commit()
    conn.close()

def clear_all_data():
    """Tüm sohbetleri, mesajları ve ayarları kalıcı olarak siler."""
    conn = get_connection()
    conn.execute("DELETE FROM messages")
    conn.execute("DELETE FROM chats")
    conn.execute("DELETE FROM settings")
    conn.commit()
    conn.close()


# Modül yüklendiğinde veritabanını başlat
init_db()
