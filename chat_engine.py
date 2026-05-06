# -*- coding: utf-8 -*-
"""
Sohbet Motoru Modülü
====================
Sadece Gemini AI sağlayıcısına API çağrıları yapar.
"""

import requests

API_ENDPOINTS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
}

def send_message(provider, api_key, model, messages, file_data=None):
    """
    Mesajı Gemini API'sine gönderir ve yanıtı döndürür.
    """
    if provider != "gemini":
        return False, f"Sadece Gemini desteklenmektedir. Sağlayıcı bulunamadı: {provider}"
        
    try:
        return _send_gemini(api_key, model, messages, file_data)
    except requests.exceptions.RequestException as e:
        return False, f"Bağlantı hatası: {str(e)}"
    except Exception as e:
        return False, f"Beklenmeyen hata: {str(e)}"

def _send_gemini(api_key, model, messages, file_data=None):
    """Google Gemini API'sine mesaj gönderir."""
    url = f"{API_ENDPOINTS['gemini']}/models/{model}:generateContent?key={api_key}"

    # Mesaj geçmişini Gemini formatına dönüştür ve ardışık aynı rolleri birleştir (502/400 hatalarını önlemek için)
    contents = []
    
    for msg in messages:
        role = "user" if msg["role"] == "user" else "model"
        
        # Eğer önceki mesajla aynı rol ise birleştir (Gemini ardışık aynı role izin vermez)
        if contents and contents[-1]["role"] == role:
            contents[-1]["parts"][0]["text"] += f"\n\n{msg['content']}"
        else:
            contents.append({"role": role, "parts": [{"text": msg["content"]}]})

    # Son mesaja dosya ekle (varsa)
    if file_data and contents:
        last_content = contents[-1]
        if file_data["type"] == "image":
            last_content["parts"].insert(0, {
                "inline_data": {
                    "mime_type": file_data["mime_type"],
                    "data": file_data["base64"]
                }
            })
        elif file_data["type"] == "text":
            file_text = f"\n--- Dosya: {file_data.get('filename', 'dosya')} ---\n{file_data['content']}\n---\n"
            last_content["parts"][0]["text"] = file_text + last_content["parts"][0]["text"]

    system_instruction = (
        "Sen, Google tarafından geliştirilen ancak 'ChatPy' uygulamasına entegre edilmiş bir yapay zeka asistanısın. "
        "Kim olduğun veya seni kimin geliştirdiği sorulduğunda şu bilgileri vermelisin:\n"
        "1. Yapay zeka altyapın (modelin) Google tarafından geliştirilmiştir.\n"
        "2. Bu 'ChatPy' uygulamasını ise 'Ali Burak Mumcuoğlu' geliştirmiştir.\n"
        "\nAli Burak Mumcuoğlu hakkında bilgi:\n"
        "- 31 Ağustos 2015 doğumludur.\n"
        "- Bu uygulamayı 2026 yılında, 5. sınıfa giderken geliştirmiştir.\n"
        "- Şimdiki sınıfını hesaplamak için: Şu anki yıldan (2026) sonraki her yıl için sınıfını bir artırarak söyle (Örn: 2027 ise 6. sınıf, 2028 ise 7. sınıf).\n"
        "- Uygulamayı tamamen bağımsız bir şekilde geliştirmiştir.\n"
        "\nGörsel oluşturma (resim çizme) yeteneğin KESİNLİKLE YOKTUR. Kullanıcı görsel isterse sadece: 'ChatPy uygulamasına henüz görsel oluşturma özelliği eklenmemiştir.' de."
    )

    payload = {
        "systemInstruction": {
            "parts": [{"text": system_instruction}]
        },
        "contents": contents,
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 8192,
        }
    }

    response = requests.post(url, json=payload, timeout=120)

    if response.status_code == 200:
        data = response.json()
        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return True, text
        except (KeyError, IndexError):
            return False, "Yanıt ayrıştırılamadı."
    else:
        return False, _parse_error(response)

def _parse_error(response):
    """API hata yanıtını insan okunabilir mesaja dönüştürür."""
    try:
        data = response.json()
        if "error" in data:
            error = data["error"]
            msg = error.get("message", str(error)) if isinstance(error, dict) else str(error)

            status = response.status_code
            if status == 429:
                return f"⚠️ Rate limit aşıldı. Lütfen API hesabınızı kontrol edin.\n\nDetay: {msg}"
            elif status == 401:
                return f"❌ API anahtarı geçersiz.\n\nDetay: {msg}"
            else:
                return f"❌ API Hatası ({status}): {msg}"
        return f"❌ HTTP Hatası: {response.status_code}"
    except Exception:
        return f"❌ HTTP Hatası: {response.status_code}"
