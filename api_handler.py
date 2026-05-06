# -*- coding: utf-8 -*-
"""
API Yönetim Modülü
==================
Sadece Google Gemini desteği.
"""

import requests

PROVIDER_MODELS = {
    "gemini": [
        ("gemini-3-flash-preview", "⚡ Gemini 3 Flash - En yeni, hızlı düşünen"),
        ("gemini-3.1-pro-preview", "🧠 Gemini 3.1 Pro - En gelişmiş muhakeme"),
        ("gemini-2.5-flash", "🚀 Gemini 2.5 Flash - Hızlı ve dengeli"),
        ("gemini-2.5-pro", "💎 Gemini 2.5 Pro - Güçlü ve kapsamlı"),
    ],
}

API_ENDPOINTS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
}

def detect_provider(api_key):
    api_key = api_key.strip()
    if not api_key:
        return None, "API anahtarı boş olamaz."

    success, msg = _test_gemini(api_key)
    if success:
        return "gemini", "✅ Google Gemini API başarıyla bağlandı!"

    return None, f"❌ Geçersiz Gemini API anahtarı. Detay: {msg}"

def get_models(provider):
    return PROVIDER_MODELS.get(provider, [])

def _test_gemini(api_key):
    try:
        url = f"{API_ENDPOINTS['gemini']}/models?key={api_key}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return True, "OK"
        elif response.status_code == 400:
            return False, "Geçersiz istek"
        elif response.status_code == 403:
            return False, "Erişim reddedildi"
        else:
            return False, f"HTTP {response.status_code}"
    except requests.exceptions.RequestException as e:
        return False, str(e)
