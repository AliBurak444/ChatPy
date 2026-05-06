# -*- coding: utf-8 -*-
"""
Ana Sohbet Arayüzü — Premium AI Interface Design System
"""

import customtkinter as ctk
import tkinter as tk
import threading
import os
import shutil
from tkinter import filedialog, messagebox
from database import (
    create_chat, get_all_chats, update_chat_title,
    delete_chat, add_message, get_messages, get_setting, set_setting,
    DB_PATH, DATA_DIR
)
from chat_engine import send_message
from file_processor import process_file, get_filetypes_for_dialog
from api_handler import get_models

# Design System
S = {
    "bg": "#10131a",
    "surface": "#1d2027",
    "surface_low": "#191b23",
    "surface_high": "#272a31",
    "surface_highest": "#32353c",
    "primary": "#adc6ff",
    "primary_ctr": "#4d8eff",
    "on_primary": "#002e6a",
    "secondary": "#b7c8e1",
    "sec_ctr": "#3a4a5f",
    "tertiary": "#ffb786",
    "tert_ctr": "#df7412",
    "error": "#ffb4ab",
    "text": "#e1e2ec",
    "text_dim": "#c2c6d6",
    "outline": "#8c909f",
    "outline_var": "#424754",
    "success": "#10B981",
    # Kullanıcı balonu
    "user_bg": "#004395",
    "ai_bg": "#1d2027",
}


class ChatScreen(ctk.CTkFrame):
    def __init__(self, parent, api_key, provider, model, on_logout):
        super().__init__(parent, fg_color=S["bg"])
        self.parent = parent
        self.api_key = api_key
        self.provider = provider
        self.model = model
        self.on_logout = on_logout
        self.current_chat_id = None
        self.attached_file = None
        self.is_sending = False
        self.settings_open = False
        self._build_ui()
        self._load_chats()

        # Otomatik aşağı kaydırma (5 saniyede bir)
        self._auto_scroll()

    def _auto_scroll(self):
        """
        Akıllı Kaydırma: Eğer kullanıcı yukarı çıkmışsa ve 15 saniye boyunca 
        en aşağıya dönmemişse, otomatik olarak en son mesaja odaklanır.
        """
        try:
            if hasattr(self, 'msg_area') and self.msg_area._parent_canvas:
                pos = self.msg_area._parent_canvas.yview()[1] # Scrollbar'ın bitiş noktası (0-1 arası)
                import time
                now = time.time()
                
                # Eğer kullanıcı en aşağıda değilse (yukarıda bir yerleri okuyorsa)
                if pos < 0.98:
                    if not hasattr(self, 'away_start_time'):
                        self.away_start_time = now
                    
                    # 15 saniye geçtiyse aşağı çek
                    if now - self.away_start_time > 15:
                        self.msg_area._parent_canvas.yview_moveto(1.0)
                        self.away_start_time = now
                else:
                    # Kullanıcı zaten aşağıdaysa zamanlayıcıyı sıfırla
                    self.away_start_time = now
        except Exception:
            pass
        self.after(2000, self._auto_scroll)

    def _build_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_chat_area()

    # ════════════ SOL PANEL ════════════

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=260, corner_radius=0,
                                     fg_color=S["surface_low"])
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        # Başlık bandı
        hdr = ctk.CTkFrame(self.sidebar, fg_color=S["on_primary"], corner_radius=0, height=60)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        ctk.CTkLabel(hdr, text="✦ Gemini", font=ctk.CTkFont(size=20, weight="bold"),
                      text_color=S["primary"]).pack(side="left", padx=16, pady=12)

        ctk.CTkButton(hdr, text="⚙", width=36, height=36, corner_radius=10,
            fg_color=S["sec_ctr"], hover_color=S["outline"],
            text_color=S["text"], font=ctk.CTkFont(size=16),
            command=self._open_settings).pack(side="right", padx=10)

        # Yeni sohbet butonu
        ctk.CTkButton(self.sidebar, text="＋  Yeni Sohbet", height=40, corner_radius=12,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=S["primary_ctr"], hover_color=S["primary"],
            text_color=S["on_primary"], command=self._new_chat
        ).pack(fill="x", padx=12, pady=(12, 6))

        # Ayırıcı çizgi
        ctk.CTkFrame(self.sidebar, height=1, fg_color=S["outline_var"]).pack(fill="x", padx=12, pady=4)

        # Sohbet listesi
        self.chat_list = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent",
            scrollbar_button_color=S["outline_var"])
        self.chat_list.pack(fill="both", expand=True, padx=6, pady=4)

        # Alt bilgi
        bot = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bot.pack(fill="x", padx=12, pady=(4, 10))

        prov_map = {"gemini": "Gemini", "openai": "OpenAI", "anthropic": "Claude", "openrouter": "OpenRouter"}
        m_short = self.model.split("/")[-1] if "/" in self.model else self.model
        ctk.CTkLabel(bot, text=f"{prov_map.get(self.provider, '')}  ·  {m_short}",
            font=ctk.CTkFont(size=10), text_color=S["outline"]).pack(anchor="w")

    # ════════════ AYARLAR ════════════

    def _open_settings(self):
        if self.settings_open:
            return
        self.settings_open = True

        p = ctk.CTkToplevel(self)
        p.title("Ayarlar")
        p.geometry("380x500")
        p.transient(self.winfo_toplevel())
        p.grab_set()
        p.configure(fg_color=S["bg"])

        def close():
            self.settings_open = False
            p.grab_release()
            p.destroy()
            try:
                self.winfo_toplevel().focus_force()
                self.after(50, lambda: self.input_field.focus_set() if self.input_field.winfo_exists() else None)
            except Exception:
                pass
        p.protocol("WM_DELETE_WINDOW", close)

        ctk.CTkLabel(p, text="⚙  Ayarlar", font=ctk.CTkFont(size=22, weight="bold"),
                      text_color=S["primary"]).pack(pady=(20, 10))

        # Kaydırılabilir ana içerik alanı
        scroll_frame = ctk.CTkScrollableFrame(p, fg_color="transparent", width=420, height=520)
        scroll_frame.pack(fill="both", expand=True, padx=10, pady=5)
        self.settings_window = p

        # Tema kartı
        tc = ctk.CTkFrame(scroll_frame, corner_radius=14, fg_color=S["surface"],
                           border_width=1, border_color=S["outline_var"])
        tc.pack(fill="x", padx=10, pady=6)
        ctk.CTkLabel(tc, text="Tema", font=ctk.CTkFont(size=14, weight="bold"),
                      text_color=S["text"]).pack(padx=18, pady=(14, 4), anchor="w")
        tv = ctk.StringVar(value=get_setting("theme", "dark"))
        ctk.CTkSwitch(tc, text="Koyu Tema", variable=tv, onvalue="dark", offvalue="light",
            progress_color=S["primary_ctr"], button_color=S["primary"],
            font=ctk.CTkFont(size=12), text_color=S["text_dim"],
            command=lambda: self._set_theme(tv.get())
        ).pack(padx=18, pady=(4, 14), anchor="w")

        # Model kartı
        mc = ctk.CTkFrame(scroll_frame, corner_radius=14, fg_color=S["surface"],
                           border_width=1, border_color=S["outline_var"])
        mc.pack(fill="x", padx=10, pady=6)
        ctk.CTkLabel(mc, text="Model", font=ctk.CTkFont(size=14, weight="bold"),
                      text_color=S["text"]).pack(padx=18, pady=(14, 4), anchor="w")
        models = get_models(self.provider)
        if models:
            cb = ctk.CTkComboBox(mc, values=[m[0] for m in models], width=310, height=34,
                command=self._set_model, font=ctk.CTkFont(size=11),
                fg_color=S["surface_low"], border_color=S["outline_var"],
                button_color=S["primary_ctr"], dropdown_fg_color=S["surface"],
                text_color=S["text"])
            cb.set(self.model)
            cb.pack(padx=18, pady=(4, 14))

        # API Anahtarı kartı
        akc = ctk.CTkFrame(scroll_frame, corner_radius=14, fg_color=S["surface"],
                           border_width=1, border_color=S["outline_var"])
        akc.pack(fill="x", padx=10, pady=6)
        ctk.CTkLabel(akc, text="API Anahtarı Değiştir", font=ctk.CTkFont(size=14, weight="bold"),
                      text_color=S["text"]).pack(padx=18, pady=(10, 4), anchor="w")
        
        ake = ctk.CTkEntry(akc, placeholder_text="Yeni Gemini API Anahtarı...",
            font=ctk.CTkFont(size=12), fg_color=S["surface_low"], border_color=S["outline_var"],
            text_color=S["text"], show="*")
        ake.pack(fill="x", padx=18, pady=(4, 4))
        
        ctk.CTkButton(akc, text="Güncelle", height=28, corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=S["primary_ctr"], hover_color=S["primary"],
            command=lambda: self._update_api_key(ake.get())
        ).pack(padx=18, pady=(4, 14), anchor="e")

        def ask_logout():
            warn = ctk.CTkToplevel(p)
            warn.title("Uyarı")
            warn.geometry("320x150")
            warn.transient(p)
            warn.grab_set()
            warn.configure(fg_color=S["bg"])
            
            ctk.CTkLabel(warn, text="Bütün sohbetleriniz ve verileriniz kalıcı olarak silinecektir!\nOnaylıyor musunuz?", 
                         font=ctk.CTkFont(size=13), text_color=S["error"], wraplength=280).pack(pady=20)
                         
            bf = ctk.CTkFrame(warn, fg_color="transparent")
            bf.pack(fill="x", padx=20)
            
            ctk.CTkButton(bf, text="İptal", width=100, fg_color=S["surface_low"], hover_color=S["surface"],
                          command=warn.destroy).pack(side="left", padx=10)
            ctk.CTkButton(bf, text="Evet, Sil", width=100, fg_color=S["error"], hover_color="#FF6B6B",
                          text_color="#1a0000", command=lambda: [warn.destroy(), close(), self._execute_logout()]).pack(side="right", padx=10)

        # Hafıza Yönetimi kartı
        hmc = ctk.CTkFrame(scroll_frame, corner_radius=14, fg_color=S["surface"],
                           border_width=1, border_color=S["outline_var"])
        hmc.pack(fill="x", padx=10, pady=6)
        ctk.CTkLabel(hmc, text="Hafıza Yönetimi", font=ctk.CTkFont(size=14, weight="bold"),
                      text_color=S["text"]).pack(padx=18, pady=(10, 4), anchor="w")
        
        hbf = ctk.CTkFrame(hmc, fg_color="transparent")
        hbf.pack(fill="x", padx=18, pady=(4, 14))
        
        ctk.CTkButton(hbf, text="💾 Dışa Aktar", height=32, corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=S["surface_low"], hover_color=S["surface_high"],
            command=self._export_memory
        ).pack(side="left", expand=True, padx=4)
        
        ctk.CTkButton(hbf, text="📂 İçe Aktar", height=32, corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=S["surface_low"], hover_color=S["surface_high"],
            command=self._import_memory
        ).pack(side="right", expand=True, padx=4)

        # Çıkış
        ctk.CTkButton(scroll_frame, text="Çıkış Yap", height=42, corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=S["error"], hover_color="#FF6B6B", text_color="#1a0000",
            command=ask_logout
        ).pack(fill="x", padx=10, pady=(22, 8))

        ctk.CTkLabel(p, text="ChatPy v1.0", font=ctk.CTkFont(size=10),
                      text_color=S["outline"]).pack(pady=(4, 12))

    def _update_api_key(self, key):
        if key.strip():
            set_setting("api_key", key.strip())
            self.api_key = key.strip()

    def _execute_logout(self):
        from database import clear_all_data
        clear_all_data()
        self.on_logout()

    def _export_memory(self):
        db_path = DB_PATH
        if not os.path.exists(db_path):
            messagebox.showerror("Hata", "Dışa aktarılacak bir hafıza bulunamadı.")
            return
            
        # Modalite çakışmasını önlemek için grab_release yapıyoruz
        if hasattr(self, 'settings_window'):
            self.settings_window.grab_release()

        f = filedialog.asksaveasfilename(defaultextension=".db", 
                                         initialfile="chatpy_hafiza.db",
                                         title="Hafızayı Kaydet")
        
        # Geri alıyoruz
        if hasattr(self, 'settings_window'):
            self.settings_window.grab_set()

        if f:
            try:
                shutil.copy2(db_path, f)
                messagebox.showinfo("Başarılı", "Hafıza başarıyla dışa aktarıldı.")
            except Exception as e:
                messagebox.showerror("Hata", f"Dışa aktarma sırasında hata oluştu: {str(e)}")

    def _import_memory(self):
        # Modalite çakışmasını önlemek için grab_release yapıyoruz
        if hasattr(self, 'settings_window'):
            self.settings_window.grab_release()

        f = filedialog.askopenfilename(filetypes=[("Database Files", "*.db")],
                                       title="Hafıza Dosyasını Seç")
        
        # Geri alıyoruz
        if hasattr(self, 'settings_window'):
            self.settings_window.grab_set()

        if f:
            if messagebox.askyesno("Uyarı", "Hafızayı içe aktarmak mevcut sohbetlerinizi silebilir. Devam etmek istiyor musunuz?"):
                try:
                    db_path = DB_PATH
                    os.makedirs(DATA_DIR, exist_ok=True)
                    shutil.copy2(f, db_path)
                    messagebox.showinfo("Başarılı", "Hafıza başarıyla içe aktarıldı. Değişikliklerin uygulanması için uygulama kapatılacak.")
                    self.quit()
                except Exception as e:
                    messagebox.showerror("Hata", f"İçe aktarma sırasında hata oluştu: {str(e)}")

    def _set_theme(self, t):
        ctk.set_appearance_mode(t)
        set_setting("theme", t)

    def _set_model(self, m):
        self.model = m
        set_setting("model", m)

    # ════════════ SAĞ PANEL ════════════

    def _build_chat_area(self):
        area = ctk.CTkFrame(self, fg_color=S["bg"])
        area.grid(row=0, column=1, sticky="nsew")
        area.grid_rowconfigure(0, weight=1)
        area.grid_columnconfigure(0, weight=1)

        # Mesaj scrollable
        self.msg_area = ctk.CTkScrollableFrame(area, fg_color="transparent",
            scrollbar_button_color=S["outline_var"])
        self.msg_area.grid(row=0, column=0, sticky="nsew", padx=12, pady=(8, 0))

        # Hoşgeldin
        ctk.CTkLabel(self.msg_area,
            text="✦  Yeni bir sohbet başlatın\nveya sol panelden bir sohbet seçin",
            font=ctk.CTkFont(size=17), text_color=S["outline"], justify="center"
        ).pack(expand=True, pady=130)

        # Dosya göstergesi
        self.file_bar = ctk.CTkFrame(area, fg_color="transparent", height=28)
        self.file_bar.grid(row=1, column=0, sticky="ew", padx=16, pady=(4, 0))
        self.file_lbl = ctk.CTkLabel(self.file_bar, text="", font=ctk.CTkFont(size=11),
                                      text_color=S["tertiary"])
        self.file_rm = ctk.CTkButton(self.file_bar, text="✕", width=24, height=24,
            fg_color=S["error"], corner_radius=6, font=ctk.CTkFont(size=10),
            text_color="white", command=self._rm_file)

        # Giriş alanı
        inp = ctk.CTkFrame(area, fg_color="transparent")
        inp.grid(row=2, column=0, sticky="ew", padx=12, pady=(6, 12))
        inp.grid_columnconfigure(1, weight=1)

        # Dosya butonu
        ctk.CTkButton(inp, text="📎", width=44, height=44, corner_radius=12,
            font=ctk.CTkFont(size=18), fg_color=S["sec_ctr"],
            hover_color=S["secondary"], text_color=S["text"],
            command=self._attach).grid(row=0, column=0, padx=(0, 6))

        # Metin girişi
        self.entry = ctk.CTkTextbox(inp, height=44, font=ctk.CTkFont(size=14),
            corner_radius=12, fg_color=S["surface_low"],
            border_color=S["outline_var"], border_width=1,
            text_color=S["text"])
        self.entry.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self.entry.bind("<Return>", self._on_enter)
        self.entry.bind("<Shift-Return>", lambda e: None)

        # Gönder butonu
        self.send_btn = ctk.CTkButton(inp, text="➤", width=44, height=44,
            corner_radius=12, font=ctk.CTkFont(size=20),
            fg_color=S["primary_ctr"], hover_color=S["primary"],
            text_color=S["on_primary"], command=self._send)
        self.send_btn.grid(row=0, column=2)

    # ════════════ SOHBET LİSTESİ ════════════

    def _load_chats(self):
        for w in self.chat_list.winfo_children():
            w.destroy()
        for c in get_all_chats():
            self._chat_item(c)

    def _chat_item(self, chat):
        active = chat["id"] == self.current_chat_id
        item = ctk.CTkFrame(self.chat_list, corner_radius=10, height=42,
            fg_color=S["primary_ctr"] if active else S["surface"],
            border_width=1, border_color=S["primary"] if active else S["outline_var"],
            cursor="hand2")
        item.pack(fill="x", pady=2)
        item.pack_propagate(False)

        t = chat["title"][:22] + "…" if len(chat["title"]) > 22 else chat["title"]
        tc = S["on_primary"] if active else S["text_dim"]

        lbl = ctk.CTkLabel(item, text=f"  {t}", font=ctk.CTkFont(size=12),
                            text_color=tc, anchor="w", cursor="hand2")
        lbl.pack(side="left", padx=8, fill="x", expand=True)

        ctk.CTkButton(item, text="×", width=26, height=26, corner_radius=6,
            fg_color="transparent", hover_color=S["error"],
            text_color=S["outline"], font=ctk.CTkFont(size=14),
            command=lambda cid=chat["id"]: self._del(cid)).pack(side="right", padx=4)

        for w in (item, lbl):
            w.bind("<Button-1>", lambda e, cid=chat["id"]: self._sel(cid))

    def _new_chat(self):
        cid = create_chat("Yeni Sohbet", self.provider, self.model)
        self.current_chat_id = cid
        self._load_chats()
        self._load_msgs()

    def _sel(self, cid):
        self.current_chat_id = cid
        self._load_chats()
        self._load_msgs()

    def _del(self, cid):
        delete_chat(cid)
        if self.current_chat_id == cid:
            self.current_chat_id = None
        self._load_chats()
        self._load_msgs()

    # ════════════ MESAJLAR ════════════

    def _load_msgs(self):
        for w in self.msg_area.winfo_children():
            w.destroy()
        if not self.current_chat_id:
            ctk.CTkLabel(self.msg_area,
                text="✦  Sohbet seçin veya yeni başlatın",
                font=ctk.CTkFont(size=16), text_color=S["outline"]
            ).pack(expand=True, pady=130)
            return
        msgs = get_messages(self.current_chat_id)
        if not msgs:
            ctk.CTkLabel(self.msg_area, text="İlk mesajınızı yazın...",
                font=ctk.CTkFont(size=14), text_color=S["outline"]
            ).pack(expand=True, pady=130)
            return
        for m in msgs:
            self._bubble(m["role"], m["content"], m.get("file_info"))

    def _bubble(self, role, text, file_info=None):
        is_user = role == "user"
        outer = ctk.CTkFrame(self.msg_area, fg_color="transparent")
        outer.pack(fill="x", pady=4, padx=6)

        bg = S["user_bg"] if is_user else S["ai_bg"]
        tc = "#FFFFFF" if is_user else S["text"]
        bc = S["primary_ctr"] if is_user else S["outline_var"]
        anchor = "e" if is_user else "w"
        icon = "👤" if is_user else "✦"

        bubble = ctk.CTkFrame(outer, corner_radius=18, fg_color=bg,
                               border_width=1, border_color=bc)
        bubble.pack(anchor=anchor, padx=4)

        if file_info:
            fn = file_info.get("display_name", file_info.get("filename", ""))
            ctk.CTkLabel(bubble, text=f"📎 {fn}", font=ctk.CTkFont(size=10),
                          text_color=S["tertiary"]).pack(padx=16, pady=(10, 0), anchor="w")

        # Kod bloklarını ayrıştır
        if "```" in text:
            parts = text.split("```")
            for i, part in enumerate(parts):
                if i % 2 == 0: # Normal metin
                    if part.strip():
                        ctk.CTkLabel(bubble, text=part.strip(), font=ctk.CTkFont(size=13),
                            text_color=tc, wraplength=520, justify="left", anchor="w"
                        ).pack(padx=16, pady=8, anchor="w")
                else: # Kod bloğu
                    lines = part.split("\n", 1)
                    lang = lines[0].strip() if len(lines) > 1 else "txt"
                    code = lines[1] if len(lines) > 1 else part
                    
                    code_frame = ctk.CTkFrame(bubble, fg_color="#10131a", corner_radius=10, border_width=1, border_color=S["outline_var"])
                    code_frame.pack(fill="x", padx=12, pady=6)
                    
                    # Kod başlığı (Dil ve İndir butonu)
                    hdr_code = ctk.CTkFrame(code_frame, height=32, fg_color=S["surface_low"], corner_radius=10)
                    hdr_code.pack(fill="x")
                    hdr_code.pack_propagate(False)
                    
                    ctk.CTkLabel(hdr_code, text=f" {lang.upper()}", font=ctk.CTkFont(size=10, weight="bold"), 
                                  text_color=S["text_dim"]).pack(side="left", padx=10)
                    
                    def copy_code(c=code):
                        self.clipboard_clear()
                        self.clipboard_append(c.strip())
                        self.update()

                    ctk.CTkButton(hdr_code, text="📋 Kopyala", width=75, height=22, corner_radius=6,
                                  font=ctk.CTkFont(size=10, weight="bold"), fg_color=S["surface_high"],
                                  command=copy_code).pack(side="right", padx=8)

                    # Kod içeriği
                    ctk.CTkLabel(code_frame, text=code.strip(), font=ctk.CTkFont(family="Courier", size=12),
                                 text_color="#adc6ff", justify="left", anchor="w", wraplength=480).pack(padx=12, pady=10)
        else:
            # Normal tek parça mesaj
            ctk.CTkLabel(bubble, text=f"{icon}  {text}", font=ctk.CTkFont(size=13),
                text_color=tc, wraplength=520, justify="left", anchor="w"
            ).pack(padx=16, pady=12, anchor="w")

        if not is_user:
            def copy_to_clipboard(t=text):
                self.clipboard_clear()
                self.clipboard_append(t)
                self.update()
                
            cb = ctk.CTkButton(bubble, text="📋 Kopyala", width=60, height=24, 
                               corner_radius=6, font=ctk.CTkFont(size=11),
                               fg_color=S["surface"], hover_color=S["surface_high"], 
                               text_color=S["text_dim"], command=copy_to_clipboard)
            cb.pack(padx=16, pady=(0, 10), anchor="w")

        try:
            self.msg_area._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass

    # ════════════ GÖNDERME ════════════

    def _on_enter(self, e):
        if not (e.state & 0x1):
            self._send()
            return "break"

    def _send(self):
        if self.is_sending:
            return
        msg = self.entry.get("1.0", "end-1c").strip()
        if not msg and not self.attached_file:
            return
        if not self.current_chat_id:
            self._new_chat()

        fd = self.attached_file
        fi = None
        if fd:
            fi = {k: fd.get(k, "") for k in ("filename", "display_name", "file_type")}
        if not msg and fd:
            msg = "Bu dosyayı analiz et."

        # Kullanıcı mesajını kaydet ve göster
        add_message(self.current_chat_id, "user", msg, fi)
        self._bubble("user", msg, fi)

        # İlk mesajsa başlığı güncelle
        msgs = get_messages(self.current_chat_id)
        if len(msgs) == 1:
            update_chat_title(self.current_chat_id, msg[:40])
            self._load_chats()

        self.entry.delete("1.0", "end")
        self._rm_file()
        self.is_sending = True
        self.send_btn.configure(state="disabled")

        # Yükleniyor
        ld = ctk.CTkFrame(self.msg_area, fg_color="transparent")
        ld.pack(fill="x", pady=4, padx=6)
        ctk.CTkLabel(ld, text="✦  Düşünüyor...",
            font=ctk.CTkFont(size=13, slant="italic"),
            text_color=S["primary"]).pack(anchor="w", padx=14)

        # Mesaj geçmişini hazırla
        history = []
        
        # --- GLOBAL HAFIZA (Tüm Sohbetleri Hatırlama) ---
        from database import get_all_chats
        all_chats = get_all_chats()
        memory_texts = []
        
        for c in all_chats:
            if c["id"] != self.current_chat_id:
                c_msgs = get_messages(c["id"])
                # Her eski sohbetin son 3 mesajını al
                for cm in c_msgs[-3:]:
                    role_tr = "Kullanıcı" if cm["role"] == "user" else "Sen (Asistan)"
                    # Dosya içeriklerini ve çok uzun mesajları kısalt ki token sınırını aşmasın
                    content = cm["content"][:200] + "..." if len(cm["content"]) > 200 else cm["content"]
                    memory_texts.append(f"{role_tr}: {content}")
                    
        if memory_texts:
            memory_texts = memory_texts[-10:] # Sadece en son 10 mesajı akılda tut
            memory_prompt = "[SİSTEM GİZLİ NOTU - ÖNCEKİ SOHBETLERİN HAFIZASI]\nKullanıcının diğer sohbetlerinden alınan son bilgiler şunlardır:\n" + "\n".join(memory_texts) + "\nLütfen bunları hatırladığını belli et."
            history.append({"role": "user", "content": memory_prompt})
            history.append({"role": "assistant", "content": "Tamamdır, önceki sohbetlerimizdeki bu bilgileri hafızama kaydettim. Şimdi yeni konumuza odaklanabiliriz."})
        # ------------------------------------------------
        
        for m in msgs:
            history.append({"role": m["role"], "content": m["content"]})

        def do():
            ok, resp = send_message(self.provider, self.api_key, self.model, history, fd)
            self.after(0, lambda: self._resp(ok, resp, ld))
        threading.Thread(target=do, daemon=True).start()

    def _resp(self, ok, resp, ld):
        ld.destroy()
        self.is_sending = False
        self.send_btn.configure(state="normal")
        if ok:
            add_message(self.current_chat_id, "assistant", resp)
            self._bubble("assistant", resp)
            
            # Bildirim gönder (macOS)
            import os
            try:
                os.system('osascript -e "display notification \"ChatPy Uygulamasının yanıtı bitmiştir\" with title \"ChatPy Yanıt Hazır!\""')
            except:
                pass
        else:
            self._bubble("assistant", f"⚠ Hata: {resp}")

    # ════════════ DOSYA ════════════

    def _attach(self):
        fp = filedialog.askopenfilename(filetypes=get_filetypes_for_dialog())
        if fp:
            r = process_file(fp)
            if "error" in r:
                d = ctk.CTkToplevel(self)
                d.title("Hata")
                d.geometry("360x120")
                d.configure(fg_color=S["bg"])
                d.transient(self.winfo_toplevel())
                ctk.CTkLabel(d, text=r["error"], wraplength=320,
                    text_color=S["error"]).pack(expand=True, padx=16, pady=12)
                ctk.CTkButton(d, text="Tamam", command=d.destroy,
                    fg_color=S["sec_ctr"]).pack(pady=(0, 10))
            else:
                self.attached_file = r
                dn = r.get("display_name", r.get("filename", "Dosya"))
                self.file_lbl.configure(text=f"📎 {dn}")
                self.file_lbl.pack(side="left", padx=5)
                self.file_rm.pack(side="right", padx=5)

    def _rm_file(self):
        self.attached_file = None
        self.file_lbl.pack_forget()
        self.file_rm.pack_forget()
