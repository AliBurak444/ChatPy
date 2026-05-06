# -*- coding: utf-8 -*-
"""
API Giriş Ekranı — Premium AI Interface Design System
"""

import customtkinter as ctk
import threading
from api_handler import detect_provider, get_models

# Design System renkleri
S = {
    "bg": "#10131a",
    "surface": "#1d2027",
    "surface_low": "#191b23",
    "surface_high": "#272a31",
    "surface_highest": "#32353c",
    "primary": "#adc6ff",
    "primary_container": "#4d8eff",
    "on_primary": "#002e6a",
    "secondary": "#b7c8e1",
    "sec_container": "#3a4a5f",
    "tertiary": "#ffb786",
    "tert_container": "#df7412",
    "error": "#ffb4ab",
    "error_container": "#93000a",
    "text": "#e1e2ec",
    "text_dim": "#c2c6d6",
    "outline": "#8c909f",
    "outline_var": "#424754",
    "success": "#10B981",
}


class LoginScreen(ctk.CTkFrame):
    def __init__(self, parent, on_success):
        super().__init__(parent, fg_color=S["bg"])
        self.on_success = on_success
        self._build()

    def _build(self):
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.place(relx=0.5, rely=0.5, anchor="center")

        # Başlık
        ctk.CTkLabel(box, text="✦ ChatPy", font=ctk.CTkFont(size=38, weight="bold"),
                      text_color=S["primary"]).pack(pady=(0, 4))
        ctk.CTkLabel(box, text="Premium Yapay Zeka Asistanı", font=ctk.CTkFont(size=14),
                      text_color=S["text_dim"]).pack(pady=(0, 30))

        # ── API Kartı ──
        c1 = ctk.CTkFrame(box, corner_radius=16, width=480, fg_color=S["surface"],
                            border_width=1, border_color=S["outline_var"])
        c1.pack(padx=15, pady=6, fill="x")
        c1.pack_propagate(False)
        c1.configure(height=190)

        ctk.CTkLabel(c1, text="🔑  Gemini API Anahtarı", font=ctk.CTkFont(size=15, weight="bold"),
                      text_color=S["primary"]).pack(padx=24, pady=(20, 2), anchor="w")
        ctk.CTkLabel(c1, text="Google AI Studio'dan aldığınız anahtarı girin",
                      font=ctk.CTkFont(size=11), text_color=S["text_dim"]
                      ).pack(padx=24, pady=(0, 10), anchor="w")

        self.api_entry = ctk.CTkEntry(c1, placeholder_text="API anahtarını yapıştır...",
            width=432, height=40, font=ctk.CTkFont(size=13), corner_radius=12,
            fg_color=S["surface_low"], border_color=S["outline_var"], border_width=1,
            text_color=S["text"], placeholder_text_color=S["outline"], show="*")
        self.api_entry.pack(padx=24, pady=(0, 10))

        self.btn1 = ctk.CTkButton(c1, text="Sisteme Bağlan", width=432, height=40,
            corner_radius=12, font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=S["primary_container"], hover_color=S["primary"],
            text_color=S["on_primary"], command=self._connect)
        self.btn1.pack(padx=24, pady=(0, 18))

        # Durum
        self.status = ctk.CTkLabel(box, text="", font=ctk.CTkFont(size=12),
                                    wraplength=450, text_color=S["text_dim"])
        self.status.pack(padx=20, pady=(10, 0))

        # API Yardım Butonu
        self.help_btn = ctk.CTkButton(box, text="❓ Google API Nasıl Alınır?", 
            fg_color="transparent", text_color=S["text_dim"], 
            font=ctk.CTkFont(size=12, underline=True), hover=False,
            command=self._show_help)
        self.help_btn.pack(pady=(15, 0))

        # Model seçimi (gizli)
        self.model_frame = ctk.CTkFrame(box, corner_radius=16, width=480,
            fg_color=S["surface"], border_width=1, border_color=S["outline_var"])
        self.model_var = ctk.StringVar()

    def _connect(self):
        key = self.api_entry.get().strip()
        if not key:
            self.status.configure(text="⚠  API anahtarı girin", text_color=S["error"])
            return
        self.btn1.configure(state="disabled", text="Doğrulanıyor...")
        self.status.configure(text="Bağlantı kontrol ediliyor...", text_color=S["text_dim"])
        def go():
            p, msg = detect_provider(key)
            self.after(0, lambda: self._result(key, p, msg))
        threading.Thread(target=go, daemon=True).start()

    def _result(self, key, prov, msg):
        self.btn1.configure(state="normal", text="Sisteme Bağlan")
        if prov:
            self.status.configure(text=msg, text_color=S["success"])
            self._show_models(key, prov)
        else:
            self.status.configure(text=msg, text_color=S["error"])

    def _show_models(self, key, prov):
        for w in self.model_frame.winfo_children():
            w.destroy()
        self.model_frame.pack(padx=15, pady=8, fill="x")
        self.model_frame.pack_propagate(False)
        models = get_models(prov)
        self.model_frame.configure(height=55 + len(models) * 36 + 55)

        ctk.CTkLabel(self.model_frame, text="Gemini Modeli Seçin",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=S["primary"]).pack(padx=22, pady=(15, 8), anchor="w")

        if models:
            self.model_var.set(models[0][0])
            for mid, desc in models:
                ctk.CTkRadioButton(self.model_frame, text=desc,
                    variable=self.model_var, value=mid,
                    font=ctk.CTkFont(size=12), text_color=S["text"],
                    fg_color=S["primary_container"], hover_color=S["primary"],
                    border_color=S["outline"]
                ).pack(padx=28, pady=3, anchor="w")

        ctk.CTkButton(self.model_frame, text="Sohbete Başla", width=432, height=42,
            corner_radius=12, font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=S["success"], hover_color="#059669", text_color="white",
            command=lambda: self.on_success(key, prov, self.model_var.get())
        ).pack(padx=24, pady=(10, 15))

    def _show_help(self):
        h = ctk.CTkToplevel(self)
        h.title("Google API Anahtarı Alma Rehberi")
        h.geometry("550x650")
        h.configure(fg_color=S["bg"])
        h.transient(self.winfo_toplevel())
        h.grab_set()

        ctk.CTkLabel(h, text="📖 Google API Anahtarı Nasıl Alınır?", 
                     font=ctk.CTkFont(size=18, weight="bold"), 
                     text_color=S["primary"]).pack(pady=(20, 10))
        
        txt = (
            "Adım 1: Google AI Studio'ya Giriş Yap\n"
            "Tarayıcını aç ve resmi platform olan aistudio.google.com adresine git. "
            "Aktif olarak kullandığın Google Hesabın (Gmail) ile oturum aç.\n\n"
            "Adım 2: API Anahtarı Menüsüne Geçiş Yap\n"
            "Karşına çıkan panelin sol tarafındaki menüde ya da üst kısımda yer alan 'Get API key' (API anahtarı al) butonuna tıkla.\n\n"
            "Adım 3: Yeni Bir API Anahtarı Oluştur\n"
            "Açılan sayfada mavi renkli 'Create API key' butonuna tıkla.\n\n"
            "Önünde iki seçenek belirecektir:\n"
            "• Create API key in new project: Eğer daha önce Google Cloud üzerinde bir projen yoksa bunu seç. Google senin için arka planda temiz bir proje açar ve anahtarını üretir (En pratik yoldur).\n"
            "• Create API key in existing project: Halihazırda var olan bir Google Cloud projen varsa, listeden o projeyi seçerek anahtarı ona bağlayabilirsin.\n\n"
            "Adım 4: Anahtarı Kopyala ve Yapıştır\n"
            "Birkaç saniye içinde ekranda AIzaSy... şeklinde başlayan uzun bir karakter dizisi göreceksin. "
            "'Copy' butonuna tıklayarak bu anahtarı kopyala ve bunu uygulamadaki giriş kısmına yapıştır.\n\n"
            "💡 Kısayollar:\n"
            "MAC: command + V\n"
            "WINDOWS: Ctrl + V"
        )
        
        tb = ctk.CTkTextbox(h, width=500, height=450, fg_color=S["surface"], 
                            text_color=S["text"], font=ctk.CTkFont(size=13), corner_radius=12)
        tb.pack(padx=20, pady=10)
        tb.insert("0.0", txt)
        tb.configure(state="disabled")
        
        ctk.CTkButton(h, text="Anladım", command=h.destroy, width=200, height=40, corner_radius=10,
                      font=ctk.CTkFont(size=14, weight="bold"),
                      fg_color=S["primary_container"], text_color=S["on_primary"]).pack(pady=15)
