# -*- coding: utf-8 -*-
"""
Yerel AI Sohbet Uygulaması - Ana Giriş Noktası
================================================
Modern, ChatGPT benzeri masaüstü AI sohbet uygulaması.
Desteklenen sağlayıcılar: Gemini, OpenAI, Claude, OpenRouter.
"""

import customtkinter as ctk
import os
import sys

# Modülleri import et
from database import init_db, get_setting, set_setting
from ui_login import LoginScreen
from ui_chat import ChatScreen


class AIChat(ctk.CTk):
    """Ana uygulama penceresi."""

    def __init__(self):
        super().__init__()

        # Pencere ayarları
        self.title("🤖 ChatPy")
        self.geometry("1200x750")
        self.minsize(900, 600)

        # Tema ayarı (kayıtlı tercih veya varsayılan koyu tema)
        saved_theme = get_setting("theme", "dark")
        ctk.set_appearance_mode(saved_theme)
        ctk.set_default_color_theme("blue")

        # Durum değişkenleri
        self.api_key = None
        self.provider = None
        self.model = None
        self.current_screen = None

        # Veritabanını başlat
        init_db()

        # Kayıtlı API varsa direkt sohbete git, yoksa giriş ekranı
        saved_key = get_setting("api_key")
        saved_provider = get_setting("provider")
        saved_model = get_setting("model")

        if saved_key and saved_provider and saved_model:
            self.api_key = saved_key
            self.provider = saved_provider
            self.model = saved_model
            self.show_chat_screen()
        else:
            self.show_login_screen()

    def show_login_screen(self):
        """API giriş ekranını gösterir."""
        if self.current_screen:
            self.current_screen.destroy()
        self.current_screen = LoginScreen(self, self.on_login_success)
        self.current_screen.pack(fill="both", expand=True)

    def show_chat_screen(self):
        """Ana sohbet ekranını gösterir."""
        if self.current_screen:
            self.current_screen.destroy()
        self.current_screen = ChatScreen(
            self, self.api_key, self.provider, self.model, self.on_logout
        )
        self.current_screen.pack(fill="both", expand=True)

    def on_login_success(self, api_key, provider, model):
        """API girişi başarılı olduğunda çağrılır."""
        self.api_key = api_key
        self.provider = provider
        self.model = model
        # Kaydet
        set_setting("api_key", api_key)
        set_setting("provider", provider)
        set_setting("model", model)
        self.show_chat_screen()

    def on_logout(self):
        """Çıkış yapıldığında çağrılır."""
        self.api_key = None
        self.provider = None
        self.model = None
        # API bilgilerini temizle
        from database import delete_setting
        delete_setting("api_key")
        delete_setting("provider")
        delete_setting("model")
        self.show_login_screen()


if __name__ == "__main__":
    app = AIChat()
    app.mainloop()
