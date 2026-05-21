import tkinter as tk
from tkinter import ttk, simpledialog, messagebox, filedialog
import threading
import time
import ctypes
import os
import math
import webbrowser
import json
from pathlib import Path
from inputs import devices, get_gamepad, UnpluggedError
from pynput.keyboard import Controller as KbdController, Key
from pynput.mouse import Button, Controller as MouseController

# Win32 API Setup untuk akselerasi kursor & scroll mouse halus
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_WHEEL = 0x0800      
MOUSEEVENTF_HWHEEL = 0x01000    

def move_mouse_smooth(dx, dy):
    ctypes.windll.user32.mouse_event(MOUSEEVENTF_MOVE, int(dx), int(dy), 0, 0)

def scroll_mouse(amount, vertical=True):
    if vertical:
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, int(amount), 0)
    else:
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_HWHEEL, 0, 0, int(amount), 0)

keyboard = KbdController()
mouse = MouseController()

# Xbox Button Mapping
XBOX_BUTTONS = {
    'DPAD_UP': "Up", 'DPAD_DOWN': "Down", 'DPAD_LEFT': "Left", 'DPAD_RIGHT': "Right",
    'BTN_TL': "LB", 'TL2': "LT", 'BTN_THUMBL': "L3",
    'BTN_TR': "RB", 'TR2': "RT", 'BTN_THUMBR': "R3",
    'BTN_SELECT': "Menu", 'BTN_START': "Windows",
    'BTN_NORTH': "Y", 'BTN_WEST': "X", 'BTN_EAST': "B", 'BTN_SOUTH': "A"
}

# Tkinter keysym -> pynput Key mapping for modifier and special keys
KEYSYM_TO_PYNPUT = {
    "control_l": Key.ctrl_l, "control_r": Key.ctrl_r,
    "shift_l": Key.shift_l, "shift_r": Key.shift_r,
    "alt_l": Key.alt_l, "alt_r": Key.alt_r,
    "caps_lock": Key.caps_lock,
    "tab": Key.tab,
    "return": Key.enter,
    "backspace": Key.backspace,
    "delete": Key.delete,
    "space": Key.space,
    "up": Key.up, "down": Key.down, "left": Key.left, "right": Key.right,
    "home": Key.home, "end": Key.end,
    "page_up": Key.page_up, "page_down": Key.page_down,
    "insert": Key.insert,
    "f1": Key.f1, "f2": Key.f2, "f3": Key.f3, "f4": Key.f4,
    "f5": Key.f5, "f6": Key.f6, "f7": Key.f7, "f8": Key.f8,
    "f9": Key.f9, "f10": Key.f10, "f11": Key.f11, "f12": Key.f12,
}

# Display-friendly names for pynput Key objects
KEY_DISPLAY = {
    "ctrl_l": "Ctrl", "ctrl_r": "Ctrl", "ctrl": "Ctrl",
    "shift_l": "Shift", "shift_r": "Shift", "shift": "Shift",
    "alt_l": "Alt", "alt_r": "Alt", "alt": "Alt",
    "enter": "Enter", "backspace": "Bksp", "delete": "Del",
    "space": "Space", "tab": "Tab", "caps_lock": "CapsLk",
    "esc": "Esc", "insert": "Ins",
    "up": "Up", "down": "Down", "left": "Left", "right": "Right",
    "home": "Home", "end": "End", "page_up": "PgUp", "page_down": "PgDn",
    "f1": "F1", "f2": "F2", "f3": "F3", "f4": "F4",
    "f5": "F5", "f6": "F6", "f7": "F7", "f8": "F8",
    "f9": "F9", "f10": "F10", "f11": "F11", "f12": "F12",
}

class JoyMousePNGApp:
    def __init__(self, root):
        try:
            self.root = root
            self.root.title("StickMouse by Adhi Wibowo")
            self.root.geometry("700x680")
            
            # --- MODERN LIGHT THEME STYLING ---
            self.bg_color = "#F9FAFB"         # Softest light gray
            self.panel_bg = "#FFFFFF"         # Crisp white for panels
            self.text_main = "#1F2937"         # Dark slate/charcoal
            self.text_muted = "#4B5563"        # Balanced medium gray
            self.text_placeholder = "#9CA3AF"  # Inactive gray
            self.accent_indigo = "#4F46E5"     # Premium Indigo accent
            self.accent_green = "#10B981"      # Elegant success emerald
            self.border_color = "#E5E7EB"      # Clean hairline gray border
            
            self.root.configure(bg=self.bg_color)
            self.root.resizable(True, True)
            self.root.minsize(620, 540)
            
            self.is_running = False
            self.app_alive = True
            self.deadzone = 6000
            self.speed_modifier = 0.00035
            self.scroll_speed_modifier = 0.003
            self.dpad_speed_modifier = 0.4
            
            self.lx, self.ly = 0, 0
            self.rx, self.ry = 0, 0
            self.dpad_x, self.dpad_y = 0, 0
            
            # Two-slot mapping: each button has [slot0, slot1]
            self.mappings = {k: ["None", "None"] for k in XBOX_BUTTONS.keys()}
            self.action_types = {k: ["none", "none"] for k in XBOX_BUTTONS.keys()}
            
            # Default Mappings
            self.mappings['BTN_SOUTH'] = ["Left Click", "None"]
            self.action_types['BTN_SOUTH'] = ["mouse_click", "none"]
            self.mappings['BTN_EAST'] = ["Right Click", "None"]
            self.action_types['BTN_EAST'] = ["mouse_click", "none"]
            
            # UI buttons keyed by (btn_code, slot) tuples
            self.ui_buttons = {}
            self.waiting_btn = None  # (btn_code, slot) or None
            
            self.setup_ui()
            print("[DEBUG] UI setup complete")
            
            self.root.bind_all("<Button-1>", self.on_root_click)
            
            self.detect_joysticks()
            print("[DEBUG] Joystick detection started")
            
            self.root.bind("<Key>", self.capture_keyboard)
            self.tester_thread = threading.Thread(target=self.always_on_tester_loop, daemon=True)
            self.tester_thread.start()
            print("[DEBUG] Tester thread started")
            
            self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
            print("[DEBUG] Application initialized successfully")
        except Exception as e:
            print(f"[ERROR] Initialization failed: {e}")
            import traceback
            traceback.print_exc()
            raise

    def setup_ui(self):
        try:
            # --- TOP STATUS BAR / HEADER ---
            top_bar = tk.Frame(self.root, bg=self.bg_color)
            top_bar.pack(fill="x", padx=24, pady=(20, 12))
            
            # Left container for status info
            status_container = tk.Frame(top_bar, bg=self.bg_color)
            status_container.pack(side="left", fill="y")
            
            tk.Label(status_container, text="Status:", bg=self.bg_color, fg=self.text_muted, font=("Segoe UI", 10, "bold")).pack(side="left")
            self.lbl_joystick = tk.Label(status_container, text="Scanning...", bg=self.bg_color, fg="#EF4444", font=("Segoe UI", 10, "bold"))
            self.lbl_joystick.pack(side="left", padx=6)
            
            # Right container for controls
            controls_container = tk.Frame(top_bar, bg=self.bg_color)
            controls_container.pack(side="right", fill="y")
            
            # Default mappings button
            self.btn_reset = tk.Button(controls_container, text="Default", bg="#F3F4F6", fg=self.text_main, activebackground="#E5E7EB", relief="flat", padx=14, pady=6, font=("Segoe UI", 9, "bold"), bd=0, cursor="hand2")
            self.btn_reset.pack(side="left", padx=(0, 10))
            self.btn_reset.config(command=self.reset_to_default_mappings)
            self.btn_reset.bind("<Enter>", lambda e: self.btn_reset.config(bg="#E5E7EB"))
            self.btn_reset.bind("<Leave>", lambda e: self.btn_reset.config(bg="#F3F4F6"))
            
            # Start/Stop Engine toggle button
            self.btn_toggle = tk.Button(controls_container, text="▶ START ENGINE", bg="#10B981", fg="#ffffff", activebackground="#059669", relief="flat", padx=18, pady=6, font=("Segoe UI", 9, "bold"), bd=0, cursor="hand2", state="disabled")
            self.btn_toggle.pack(side="left")
            self.btn_toggle.config(command=self.toggle_service)
            
            # --- CUSTOM TAB NAVIGATION BAR ---
            self.tab_bar = tk.Frame(self.root, bg=self.bg_color)
            self.tab_bar.pack(fill="x", padx=24, pady=(4, 12))
            
            self.tabs = {}
            self.tab_indicators = {}
            
            tab_titles = [
                ("Sensitivity", "sensitivity"),
                ("Button Mapping", "mapping"),
                ("About", "about")
            ]
            
            for i, (title, tab_id) in enumerate(tab_titles):
                tab_frame = tk.Frame(self.tab_bar, bg=self.bg_color)
                tab_frame.pack(side="left", padx=(0, 24))
                
                # Tab Label Text
                lbl = tk.Label(tab_frame, text=title, bg=self.bg_color, fg=self.text_placeholder, font=("Segoe UI", 10, "bold"), cursor="hand2")
                lbl.pack(pady=(4, 4))
                
                # Tab active line indicator (thin horizontal bar under the text)
                indicator = tk.Frame(tab_frame, height=2, bg=self.bg_color)
                indicator.pack(fill="x")
                
                self.tabs[tab_id] = lbl
                self.tab_indicators[tab_id] = indicator
                
                # Bindings for Tab click and hover events
                lbl.bind("<Button-1>", lambda e, tid=tab_id: self.select_tab(tid))
                lbl.bind("<Enter>", lambda e, tid=tab_id: self.on_tab_hover(tid, True))
                lbl.bind("<Leave>", lambda e, tid=tab_id: self.on_tab_hover(tid, False))
            
            # --- BOTTOM ALERT BAR (soft emerald, matching Start Engine palette) ---
            alert_bar = tk.Frame(self.root, bg="#F0FDF4", highlightbackground="#DCFCE7", highlightthickness=1, bd=0)
            alert_bar.pack(fill="x", padx=24, pady=(0, 20), side="bottom")
            
            lbl_alert = tk.Label(
                alert_bar, 
                text="Make sure the controller driver is installed before using this software.", 
                bg="#F0FDF4", 
                fg="#15803D", 
                font=("Segoe UI", 9),
                anchor="center"
            )
            lbl_alert.pack(fill="both", expand=True, pady=8, padx=12)

            # --- MAIN CONTENT AREA ---
            self.content_area = tk.Frame(self.root, bg=self.bg_color)
            self.content_area.pack(expand=True, fill="both", padx=24, pady=(0, 12))
            
            # Configure grid weights so tab content frame scales perfectly
            self.content_area.grid_rowconfigure(0, weight=1)
            self.content_area.grid_columnconfigure(0, weight=1)
            
            # 3 Tab Frames styled with a beautiful, clean border card
            self.tab_sens_frame = tk.Frame(self.content_area, bg=self.panel_bg, highlightbackground=self.border_color, highlightthickness=1, bd=0)
            self.tab_map_frame = tk.Frame(self.content_area, bg=self.panel_bg, highlightbackground=self.border_color, highlightthickness=1, bd=0)
            self.tab_about_frame = tk.Frame(self.content_area, bg=self.panel_bg, highlightbackground=self.border_color, highlightthickness=1, bd=0)
            
            self.tab_sens_frame.grid(row=0, column=0, sticky="nsew")
            self.tab_map_frame.grid(row=0, column=0, sticky="nsew")
            self.tab_about_frame.grid(row=0, column=0, sticky="nsew")
            
            # --- TAB 1: SENSITIVITY CONTENT ---
            self.setup_sensitivity_tab()
            
            # --- TAB 2: BUTTON MAPPING CONTENT ---
            self.setup_mapping_tab()
            
            # --- TAB 3: ABOUT CONTENT ---
            self.setup_about_tab()
            
            # Set default active tab
            self.active_tab = None
            self.select_tab("sensitivity")
            
        except Exception as e:
            print(f"[ERROR] UI setup failed: {e}")
            import traceback
            traceback.print_exc()
            raise

    def select_tab(self, tab_id):
        if self.active_tab == tab_id:
            return
        
        # Reset previous active tab styling
        if self.active_tab:
            prev_lbl = self.tabs[self.active_tab]
            prev_ind = self.tab_indicators[self.active_tab]
            prev_lbl.config(fg=self.text_placeholder)
            prev_ind.config(bg=self.bg_color)
            
        self.active_tab = tab_id
        
        # Set new active tab styling
        active_lbl = self.tabs[tab_id]
        active_ind = self.tab_indicators[tab_id]
        active_lbl.config(fg=self.accent_indigo)
        active_ind.config(bg=self.accent_indigo)
        
        # Raise the selected frame
        if tab_id == "sensitivity":
            self.tab_sens_frame.tkraise()
        elif tab_id == "mapping":
            self.tab_map_frame.tkraise()
        elif tab_id == "about":
            self.tab_about_frame.tkraise()

    def on_tab_hover(self, tab_id, is_enter):
        # Do not change styling if it's the active tab
        if tab_id == self.active_tab:
            return
        
        lbl = self.tabs[tab_id]
        ind = self.tab_indicators[tab_id]
        
        if is_enter:
            lbl.config(fg=self.text_main)
            ind.config(bg="#C7D2FE")  # Soft light indigo indicator preview
        else:
            lbl.config(fg=self.text_placeholder)
            ind.config(bg=self.bg_color)

    def setup_sensitivity_tab(self):
        # Center card container
        sens_card = tk.Frame(self.tab_sens_frame, bg=self.panel_bg)
        sens_card.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.85, relheight=0.85)
        
        tk.Label(sens_card, text="Cursor Movement Settings", bg=self.panel_bg, fg=self.text_main, font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 6))
        tk.Label(sens_card, text="Fine-tune your joystick translation speeds and input ratios.", bg=self.panel_bg, fg=self.text_muted, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 24))
        
        # --- Analog Left Sensitivity row ---
        l_analog_frame = tk.Frame(sens_card, bg=self.panel_bg)
        l_analog_frame.pack(fill="x", pady=(0, 20))
        
        headers_frame_1 = tk.Frame(l_analog_frame, bg=self.panel_bg)
        headers_frame_1.pack(fill="x")
        tk.Label(headers_frame_1, text="Analog Left Sensitivity", bg=self.panel_bg, fg=self.text_main, font=("Segoe UI", 10, "bold")).pack(side="left")
        
        # Manual entry for speed value (replaces static label)
        self.speed_entry_var = tk.StringVar(value="5.0")
        self.entry_speed = tk.Entry(
            headers_frame_1, textvariable=self.speed_entry_var,
            bg="#F3F4F6", fg=self.accent_indigo, font=("Segoe UI", 10, "bold"),
            width=6, justify="center", relief="flat", bd=0,
            highlightthickness=1, highlightbackground=self.border_color,
            highlightcolor=self.accent_indigo, insertbackground=self.accent_indigo
        )
        self.entry_speed.pack(side="right")
        self.entry_speed.bind("<Return>", self.on_speed_entry_submit)
        self.entry_speed.bind("<FocusOut>", self.on_speed_entry_submit)
        
        tk.Label(l_analog_frame, text="Controls the master speed of the mouse cursor. Range: 1.0 \u2013 10.0", bg=self.panel_bg, fg=self.text_muted, font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 6))
        
        self._updating_speed_slider = False
        self.slider_speed = tk.Scale(
            l_analog_frame, from_=1.0, to=10.0, resolution=0.1, orient="horizontal", showvalue=0,
            bg=self.panel_bg, fg=self.text_main, highlightthickness=0,
            troughcolor="#4B5563", activebackground=self.accent_indigo, bd=0,
            sliderrelief="flat", sliderlength=16, width=12,
            command=self.on_speed_slider_change
        )
        self.slider_speed.set(5.0)
        self.slider_speed.pack(fill="x")
        
        # --- D-Pad Speed Ratio row ---
        dpad_frame = tk.Frame(sens_card, bg=self.panel_bg)
        dpad_frame.pack(fill="x", pady=10)
        
        headers_frame_2 = tk.Frame(dpad_frame, bg=self.panel_bg)
        headers_frame_2.pack(fill="x")
        tk.Label(headers_frame_2, text="D-Pad Speed Ratio", bg=self.panel_bg, fg=self.text_main, font=("Segoe UI", 10, "bold")).pack(side="left")
        
        # Manual entry for D-Pad ratio
        self.dpad_entry_var = tk.StringVar(value="0.4")
        self.entry_dpad = tk.Entry(
            headers_frame_2, textvariable=self.dpad_entry_var,
            bg="#F3F4F6", fg=self.accent_indigo, font=("Segoe UI", 10, "bold"),
            width=6, justify="center", relief="flat", bd=0,
            highlightthickness=1, highlightbackground=self.border_color,
            highlightcolor=self.accent_indigo, insertbackground=self.accent_indigo
        )
        self.entry_dpad.pack(side="right")
        self.entry_dpad.bind("<Return>", self.on_dpad_entry_submit)
        self.entry_dpad.bind("<FocusOut>", self.on_dpad_entry_submit)
        
        tk.Label(dpad_frame, text="Ratio of D-Pad speed relative to max analog speed (0.1 \u2013 1.0).", bg=self.panel_bg, fg=self.text_muted, font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 6))
        
        self._updating_dpad_slider = False
        self.slider_dpad = tk.Scale(
            dpad_frame, from_=0.1, to=1.0, resolution=0.1, orient="horizontal", showvalue=0,
            bg=self.panel_bg, fg=self.text_main, highlightthickness=0,
            troughcolor="#4B5563", activebackground=self.accent_indigo, bd=0,
            sliderrelief="flat", sliderlength=16, width=12,
            command=self.on_dpad_slider_change
        )
        self.slider_dpad.set(0.4)
        self.slider_dpad.pack(fill="x")

    def on_speed_slider_change(self, val):
        if not self._updating_speed_slider:
            self.speed_entry_var.set(f"{float(val):.1f}")
        self.update_calibration()

    def on_speed_entry_submit(self, event=None):
        try:
            val = float(self.speed_entry_var.get())
            val = max(1.0, min(10.0, val))
            val = round(val, 1)
            self.speed_entry_var.set(f"{val:.1f}")
            self._updating_speed_slider = True
            self.slider_speed.set(val)
            self._updating_speed_slider = False
            self.update_calibration()
        except ValueError:
            current = self.slider_speed.get()
            self.speed_entry_var.set(f"{current:.1f}")

    def on_dpad_slider_change(self, val):
        if not self._updating_dpad_slider:
            self.dpad_entry_var.set(f"{float(val):.1f}")
        self.update_calibration()

    def on_dpad_entry_submit(self, event=None):
        try:
            val = float(self.dpad_entry_var.get())
            val = max(0.1, min(1.0, val))
            val = round(val, 1)
            self.dpad_entry_var.set(f"{val:.1f}")
            self._updating_dpad_slider = True
            self.slider_dpad.set(val)
            self._updating_dpad_slider = False
            self.update_calibration()
        except ValueError:
            current = self.slider_dpad.get()
            self.dpad_entry_var.set(f"{current:.1f}")

    # (Removed get_presets_dir as it is no longer needed since we use file dialogs)

    def _mapping_to_serializable(self):
        """Convert self.mappings to a JSON-serializable dict."""
        result = {}
        for k, slots in self.mappings.items():
            serialized_slots = []
            for v in slots:
                if v == "None" or v is None:
                    serialized_slots.append({"type": "none", "value": "None"})
                elif isinstance(v, str):
                    # mouse click strings like "Left Click"
                    serialized_slots.append({"type": "string", "value": v})
                elif hasattr(v, 'name'):
                    # pynput Key enum
                    serialized_slots.append({"type": "key_enum", "value": v.name})
                else:
                    serialized_slots.append({"type": "string", "value": str(v)})
            result[k] = serialized_slots
        return result

    def _mapping_from_serializable(self, data):
        """Restore mappings and action_types from serialized dict."""
        mappings = {}
        action_types = {}
        for k in XBOX_BUTTONS.keys():
            if k not in data:
                mappings[k] = ["None", "None"]
                action_types[k] = ["none", "none"]
                continue
            slots = data[k]
            m_slots = []
            a_slots = []
            for slot_data in slots:
                t = slot_data.get("type", "none")
                v = slot_data.get("value", "None")
                if t == "none" or v == "None":
                    m_slots.append("None")
                    a_slots.append("none")
                elif t == "key_enum":
                    key_obj = getattr(Key, v, None)
                    if key_obj:
                        m_slots.append(key_obj)
                        a_slots.append("key")
                    else:
                        m_slots.append("None")
                        a_slots.append("none")
                elif t == "string":
                    m_slots.append(v)
                    if v in ("Left Click", "Right Click", "Middle Click"):
                        a_slots.append("mouse_click")
                    else:
                        a_slots.append("key")
                else:
                    m_slots.append("None")
                    a_slots.append("none")
            # Ensure always 2 slots
            while len(m_slots) < 2:
                m_slots.append("None")
                a_slots.append("none")
            mappings[k] = m_slots[:2]
            action_types[k] = a_slots[:2]
        return mappings, action_types

    def save_preset(self):
        """Prompt user to select a location and save current mappings to JSON."""
        preset_path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Save Preset As",
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        if not preset_path:
            return
            
        payload = {
            "name": Path(preset_path).stem,
            "mappings": self._mapping_to_serializable(),
            "action_types": self.action_types.copy()
        }
        try:
            with open(preset_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
            messagebox.showinfo("Preset Saved", "Preset saved successfully.", parent=self.root)
        except Exception as e:
            messagebox.showerror("Save Error", f"Could not save preset:\n{e}", parent=self.root)

    def load_preset(self):
        """Prompt user to select a JSON preset file and apply it to mappings."""
        preset_path = filedialog.askopenfilename(
            parent=self.root,
            title="Load Preset",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        if not preset_path:
            return
            
        try:
            with open(preset_path, "r", encoding="utf-8") as f:
                payload = json.load(f)
            mappings, action_types = self._mapping_from_serializable(payload.get("mappings", {}))
            self.mappings = mappings
            self.action_types = action_types
            self.waiting_btn = None
            # Update all UI buttons
            for (k, slot), btn in self.ui_buttons.items():
                disp_txt = self.get_slot_display_text(k, slot)
                is_mapped = self.mappings[k][slot] != "None"
                btn_fg = self.accent_indigo if is_mapped else self.text_main
                btn_font = ("Consolas", 9, "bold" if is_mapped else "normal")
                btn.config(bg="#F3F4F6", fg=btn_fg, font=btn_font, text=disp_txt)
            preset_name = payload.get("name", Path(preset_path).stem)
            messagebox.showinfo("Preset Loaded", f"Preset '{preset_name}' loaded.", parent=self.root)
        except Exception as e:
            messagebox.showerror("Load Error", f"Could not load preset:\n{e}", parent=self.root)

    def setup_mapping_tab(self):
        # --- PRESET BAR (above canvas) ---
        preset_bar = tk.Frame(self.tab_map_frame, bg=self.panel_bg)
        preset_bar.pack(fill="x", padx=16, pady=(12, 0))

        # Save Preset button
        btn_save_preset = tk.Button(
            preset_bar, text="💾  Save Preset",
            bg="#EEF2FF", fg=self.accent_indigo,
            activebackground="#C7D2FE", activeforeground=self.accent_indigo,
            relief="flat", font=("Segoe UI", 9, "bold"),
            padx=12, pady=5, bd=0, cursor="hand2",
            command=self.save_preset
        )
        btn_save_preset.pack(side="left")
        btn_save_preset.bind("<Enter>", lambda e: btn_save_preset.config(bg="#C7D2FE"))
        btn_save_preset.bind("<Leave>", lambda e: btn_save_preset.config(bg="#EEF2FF"))

        # Load Preset button
        btn_load_preset = tk.Button(
            preset_bar, text="📂  Load Preset",
            bg="#F3F4F6", fg=self.text_main,
            activebackground="#E5E7EB", activeforeground=self.text_main,
            relief="flat", font=("Segoe UI", 9, "bold"),
            padx=12, pady=5, bd=0, cursor="hand2",
            command=self.load_preset
        )
        btn_load_preset.pack(side="left", padx=(8, 0))
        btn_load_preset.bind("<Enter>", lambda e: btn_load_preset.config(bg="#E5E7EB"))
        btn_load_preset.bind("<Leave>", lambda e: btn_load_preset.config(bg="#F3F4F6"))

        # Thin separator between preset bar and content
        tk.Frame(self.tab_map_frame, height=1, bg=self.border_color).pack(fill="x", padx=16, pady=(8, 0))

        # We need a scrollable Canvas
        map_canvas = tk.Canvas(self.tab_map_frame, bg=self.panel_bg, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.tab_map_frame, orient="vertical", command=map_canvas.yview)
        
        # Configure scrollbar style to blend beautifully with light mode
        style = ttk.Style()
        style.configure("Vertical.TScrollbar", troughcolor=self.panel_bg, bordercolor=self.border_color, arrowcolor=self.text_muted)
        
        scrollable_frame = tk.Frame(map_canvas, bg=self.panel_bg)
        
        # Track Configure to resize canvas scrollregion
        scrollable_frame.bind(
            "<Configure>", 
            lambda e: map_canvas.configure(scrollregion=map_canvas.bbox("all"))
        )
        
        # Place frame in canvas
        self.canvas_window = map_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        
        # Make canvas width match the main outer frame dynamically when resizing!
        map_canvas.bind('<Configure>', lambda event: map_canvas.itemconfig(self.canvas_window, width=event.width))
        
        map_canvas.configure(yscrollcommand=scrollbar.set)
        
        map_canvas.pack(side="left", fill="both", expand=True, padx=(16, 4), pady=8)
        scrollbar.pack(side="right", fill="y", padx=(0, 16), pady=8)
        
        # Introduction header
        intro_frame = tk.Frame(scrollable_frame, bg=self.panel_bg)
        intro_frame.pack(fill="x", padx=12, pady=(8, 12))
        tk.Label(intro_frame, text="Button Mappings", bg=self.panel_bg, fg=self.text_main, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(intro_frame, text="Click a slot to bind a key. Right-click/middle-click for mouse clicks. Press × or Esc to clear.", bg=self.panel_bg, fg=self.text_muted, font=("Segoe UI", 9), justify="left").pack(anchor="w", pady=(4, 0))

        # Helper to create styled sections
        def create_group(title, parent):
            group_frame = tk.Frame(parent, bg=self.panel_bg)
            group_frame.pack(fill="x", padx=12, pady=8)
            
            # Header with small separator line
            header_frame = tk.Frame(group_frame, bg=self.panel_bg)
            header_frame.pack(fill="x", pady=(4, 8))
            tk.Label(header_frame, text=title, bg=self.panel_bg, fg=self.accent_indigo, font=("Segoe UI", 9, "bold")).pack(side="left")
            tk.Frame(header_frame, height=1, bg=self.border_color).pack(side="left", fill="x", expand=True, padx=(10, 0))
            
            items_container = tk.Frame(group_frame, bg=self.panel_bg)
            items_container.pack(fill="x")
            return items_container

        f_face = create_group("FACE BUTTONS", scrollable_frame)
        self.create_map_row(f_face, "Triangle (Y)", "BTN_NORTH")
        self.create_map_row(f_face, "Square (X)", "BTN_WEST")
        self.create_map_row(f_face, "Circle (B)", "BTN_EAST")
        self.create_map_row(f_face, "Cross (A)", "BTN_SOUTH")
        
        f_bump = create_group("BUMPERS & TRIGGERS", scrollable_frame)
        self.create_map_row(f_bump, "L1 Bumper", "BTN_TL")
        self.create_map_row(f_bump, "L2 Trigger", "TL2")
        self.create_map_row(f_bump, "R1 Bumper", "BTN_TR")
        self.create_map_row(f_bump, "R2 Trigger", "TR2")
        
        f_center = create_group("CENTER & STICKS", scrollable_frame)
        self.create_map_row(f_center, "Share / Back", "BTN_SELECT")
        self.create_map_row(f_center, "Options / Start", "BTN_START")
        self.create_map_row(f_center, "L3 Stick Click", "BTN_THUMBL")
        self.create_map_row(f_center, "R3 Stick Click", "BTN_THUMBR")
        
        # Mousewheel scrolling binding for canvas
        def _on_mousewheel(event):
            map_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        map_canvas.bind_all("<MouseWheel>", _on_mousewheel)

    def setup_about_tab(self):
        # Center about card container
        about_card = tk.Frame(self.tab_about_frame, bg=self.panel_bg)
        about_card.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.85, relheight=0.85)
        
        # Header Badge
        badge_frame = tk.Frame(about_card, bg="#EEF2F6", padx=10, pady=4)
        badge_frame.pack(pady=(10, 12))
        tk.Label(badge_frame, text="StickMouse Utility", bg="#EEF2F6", fg=self.accent_indigo, font=("Segoe UI", 9, "bold")).pack()
        
        # Title & Subtitle
        tk.Label(about_card, text="StickMouse App", bg=self.panel_bg, fg=self.text_main, font=("Segoe UI", 20, "bold")).pack(pady=(0, 4))
        
        # Styled version pill
        version_frame = tk.Frame(about_card, bg="#F3F4F6", padx=8, pady=2)
        version_frame.pack(pady=(0, 20))
        tk.Label(version_frame, text="v1.0", bg="#F3F4F6", fg=self.text_muted, font=("Consolas", 8, "bold")).pack()
        
        # Divider Line
        tk.Frame(about_card, height=1, bg=self.border_color).pack(fill="x", padx=40, pady=(0, 24))
        
        # Developer Details Card inside the about card
        details_frame = tk.Frame(about_card, bg=self.panel_bg)
        details_frame.pack(fill="x", padx=40)
        
        # Center grid for details
        details_frame.grid_columnconfigure(0, weight=1)
        details_frame.grid_columnconfigure(1, weight=1)
        
        # Developer row
        tk.Label(details_frame, text="Developer", bg=self.panel_bg, fg=self.text_muted, font=("Segoe UI", 10)).grid(row=0, column=0, sticky="w", pady=6)
        tk.Label(details_frame, text="Adhi Wibowo", bg=self.panel_bg, fg=self.text_main, font=("Segoe UI", 10, "bold")).grid(row=0, column=1, sticky="w", pady=6)
        
        # LinkedIn row
        tk.Label(details_frame, text="LinkedIn", bg=self.panel_bg, fg=self.text_muted, font=("Segoe UI", 10)).grid(row=1, column=0, sticky="w", pady=6)
        
        lbl_linkedin = tk.Label(details_frame, text="linkedin.com/in/kawibowo", bg=self.panel_bg, fg="#2563EB", font=("Segoe UI", 10, "underline"), cursor="hand2")
        lbl_linkedin.grid(row=1, column=1, sticky="w", pady=6)
        lbl_linkedin.bind("<Button-1>", lambda e: webbrowser.open_new("https://www.linkedin.com/in/kawibowo/?locale=en"))
        lbl_linkedin.bind("<Enter>", lambda e: lbl_linkedin.config(fg="#1D4ED8"))
        lbl_linkedin.bind("<Leave>", lambda e: lbl_linkedin.config(fg="#2563EB"))
        
        # Website row
        tk.Label(details_frame, text="Website", bg=self.panel_bg, fg=self.text_muted, font=("Segoe UI", 10)).grid(row=2, column=0, sticky="w", pady=6)
        
        lbl_web = tk.Label(details_frame, text="adhiwibowo.space", bg=self.panel_bg, fg="#2563EB", font=("Segoe UI", 10, "underline"), cursor="hand2")
        lbl_web.grid(row=2, column=1, sticky="w", pady=6)
        lbl_web.bind("<Button-1>", lambda e: webbrowser.open_new("https://www.adhiwibowo.space/"))
        lbl_web.bind("<Enter>", lambda e: lbl_web.config(fg="#1D4ED8"))
        lbl_web.bind("<Leave>", lambda e: lbl_web.config(fg="#2563EB"))
        
        # GitHub row
        tk.Label(details_frame, text="GitHub", bg=self.panel_bg, fg=self.text_muted, font=("Segoe UI", 10)).grid(row=3, column=0, sticky="w", pady=6)
        
        lbl_github = tk.Label(details_frame, text="github.com/bwmatx", bg=self.panel_bg, fg="#2563EB", font=("Segoe UI", 10, "underline"), cursor="hand2")
        lbl_github.grid(row=3, column=1, sticky="w", pady=6)
        lbl_github.bind("<Button-1>", lambda e: webbrowser.open_new("https://github.com/bwmatx"))
        lbl_github.bind("<Enter>", lambda e: lbl_github.config(fg="#1D4ED8"))
        lbl_github.bind("<Leave>", lambda e: lbl_github.config(fg="#2563EB"))
        
        # Version row
        tk.Label(details_frame, text="Version", bg=self.panel_bg, fg=self.text_muted, font=("Segoe UI", 10)).grid(row=4, column=0, sticky="w", pady=6)
        tk.Label(details_frame, text="1.0", bg=self.panel_bg, fg=self.text_main, font=("Segoe UI", 10, "bold")).grid(row=4, column=1, sticky="w", pady=6)

    def create_map_row(self, parent, label_text, btn_code):
        row_frame = tk.Frame(parent, bg=self.panel_bg)
        row_frame.pack(fill="x", padx=12, pady=4)
        
        # Left side label with clean styling
        lbl = tk.Label(row_frame, text=label_text, bg=self.panel_bg, fg=self.text_main, anchor="w", font=("Segoe UI", 9))
        lbl.pack(side="left")
        
        # Right side: two mapping buttons with "+" between them
        right_container = tk.Frame(row_frame, bg=self.panel_bg)
        right_container.pack(side="right")
        
        # Slot 0 button
        disp0 = self.get_slot_display_text(btn_code, 0)
        is_mapped0 = self.mappings[btn_code][0] != "None"
        btn0 = tk.Button(
            right_container, text=disp0, bg="#F3F4F6",
            fg=self.accent_indigo if is_mapped0 else self.text_main,
            activebackground="#E5E7EB",
            relief="flat", font=("Consolas", 9, "bold" if is_mapped0 else "normal"),
            padx=8, pady=4, bd=0, cursor="hand2", width=11
        )
        btn0.pack(side="left")
        
        # Slot 0 Delete button
        del_btn0 = tk.Button(
            right_container, text="×", bg="#F3F4F6", fg=self.text_placeholder,
            activebackground="#FEE2E2", activeforeground="#EF4444",
            relief="flat", font=("Segoe UI", 9, "bold"),
            padx=4, pady=2, bd=0, cursor="hand2", width=2
        )
        del_btn0.pack(side="left", padx=(4, 0))
        del_btn0.config(command=lambda c=btn_code: self.clear_slot_mapping(c, 0))
        del_btn0.bind("<Enter>", lambda e, b=del_btn0: b.config(bg="#FEE2E2", fg="#EF4444"))
        del_btn0.bind("<Leave>", lambda e, b=del_btn0: b.config(bg="#F3F4F6", fg=self.text_placeholder))
        
        # "+" separator label
        tk.Label(right_container, text="+", bg=self.panel_bg, fg=self.text_muted, font=("Segoe UI", 9, "bold")).pack(side="left", padx=6)
        
        # Slot 1 button
        disp1 = self.get_slot_display_text(btn_code, 1)
        is_mapped1 = self.mappings[btn_code][1] != "None"
        btn1 = tk.Button(
            right_container, text=disp1, bg="#F3F4F6",
            fg=self.accent_indigo if is_mapped1 else self.text_main,
            activebackground="#E5E7EB",
            relief="flat", font=("Consolas", 9, "bold" if is_mapped1 else "normal"),
            padx=8, pady=4, bd=0, cursor="hand2", width=11
        )
        btn1.pack(side="left")
        
        # Slot 1 Delete button
        del_btn1 = tk.Button(
            right_container, text="×", bg="#F3F4F6", fg=self.text_placeholder,
            activebackground="#FEE2E2", activeforeground="#EF4444",
            relief="flat", font=("Segoe UI", 9, "bold"),
            padx=4, pady=2, bd=0, cursor="hand2", width=2
        )
        del_btn1.pack(side="left", padx=(4, 0))
        del_btn1.config(command=lambda c=btn_code: self.clear_slot_mapping(c, 1))
        del_btn1.bind("<Enter>", lambda e, b=del_btn1: b.config(bg="#FEE2E2", fg="#EF4444"))
        del_btn1.bind("<Leave>", lambda e, b=del_btn1: b.config(bg="#F3F4F6", fg=self.text_placeholder))
        
        # Event bindings for slot 0
        btn0.config(command=lambda c=btn_code: self.start_listening_mapping(c, 0))
        btn0.bind("<Button-3>", lambda e, c=btn_code: self.capture_mouse_direct(c, 0, "right"))
        btn0.bind("<Button-2>", lambda e, c=btn_code: self.capture_mouse_direct(c, 0, "middle"))
        btn0.bind("<Enter>", lambda e, b=btn0, c=btn_code: self.on_button_hover(b, True, c, 0))
        btn0.bind("<Leave>", lambda e, b=btn0, c=btn_code: self.on_button_hover(b, False, c, 0))
        
        # Event bindings for slot 1
        btn1.config(command=lambda c=btn_code: self.start_listening_mapping(c, 1))
        btn1.bind("<Button-3>", lambda e, c=btn_code: self.capture_mouse_direct(c, 1, "right"))
        btn1.bind("<Button-2>", lambda e, c=btn_code: self.capture_mouse_direct(c, 1, "middle"))
        btn1.bind("<Enter>", lambda e, b=btn1, c=btn_code: self.on_button_hover(b, True, c, 1))
        btn1.bind("<Leave>", lambda e, b=btn1, c=btn_code: self.on_button_hover(b, False, c, 1))
        
        self.ui_buttons[(btn_code, 0)] = btn0
        self.ui_buttons[(btn_code, 1)] = btn1

    def on_button_hover(self, btn, is_enter, btn_code, slot):
        # If waiting for map on this slot, keep the amber background
        if self.waiting_btn == (btn_code, slot):
            return
        
        if is_enter:
            btn.config(bg="#E5E7EB")
        else:
            btn.config(bg="#F3F4F6")

    def get_slot_display_text(self, btn_code, slot):
        t = self.mappings[btn_code][slot]
        if t == "None":
            return "None"
        if isinstance(t, str):
            return f"[{t}]"
        # pynput Key object - use display-friendly name
        name = t.name if hasattr(t, 'name') else str(t).replace("Key.", "")
        display = KEY_DISPLAY.get(name, name)
        return f"[{display}]"

    def cancel_waiting_state(self):
        if self.waiting_btn:
            old_code, old_slot = self.waiting_btn
            old_mapped = self.mappings[old_code][old_slot] != "None"
            old_fg = self.accent_indigo if old_mapped else self.text_main
            old_font = ("Consolas", 9, "bold" if old_mapped else "normal")
            self.ui_buttons[(old_code, old_slot)].config(
                bg="#F3F4F6", fg=old_fg, font=old_font,
                text=self.get_slot_display_text(old_code, old_slot)
            )
            self.waiting_btn = None

    def on_root_click(self, event):
        # 1. Deactivate waiting mapping buttons if clicked outside
        if self.waiting_btn:
            clicked_widget = event.widget
            waiting_widget = self.ui_buttons.get(self.waiting_btn)
            if clicked_widget != waiting_widget:
                self.cancel_waiting_state()
                
        # 2. Unfocus manual entries if clicked outside them
        clicked_widget = event.widget
        if clicked_widget not in (self.entry_speed, self.entry_dpad):
            self.root.focus()

    def clear_slot_mapping(self, btn_code, slot):
        if self.waiting_btn == (btn_code, slot):
            self.waiting_btn = None
            
        self.mappings[btn_code][slot] = "None"
        self.action_types[btn_code][slot] = "none"
        
        disp_txt = self.get_slot_display_text(btn_code, slot)
        btn_fg = self.text_main
        btn_font = ("Consolas", 9, "normal")
        self.ui_buttons[(btn_code, slot)].config(bg="#F3F4F6", fg=btn_fg, font=btn_font, text=disp_txt)

    def start_listening_mapping(self, btn_code, slot):
        # If clicking the same waiting slot, treat as left-click assignment
        if self.waiting_btn == (btn_code, slot):
            self.capture_mouse_direct(btn_code, slot, "left")
            return
        
        # Cancel previous waiting state
        if self.waiting_btn:
            old_code, old_slot = self.waiting_btn
            old_mapped = self.mappings[old_code][old_slot] != "None"
            old_fg = self.accent_indigo if old_mapped else self.text_main
            old_font = ("Consolas", 9, "bold" if old_mapped else "normal")
            self.ui_buttons[(old_code, old_slot)].config(
                bg="#F3F4F6", fg=old_fg, font=old_font,
                text=self.get_slot_display_text(old_code, old_slot)
            )
            
        self.waiting_btn = (btn_code, slot)
        self.ui_buttons[(btn_code, slot)].config(bg="#FEF3C7", fg="#D97706", font=("Consolas", 9, "bold"), text="[ Press Key ]")

    def capture_keyboard(self, event):
        if not self.waiting_btn: return
        btn_code, slot = self.waiting_btn
        
        target_key = "None"
        if event.keysym == 'Escape':
            target_key = "None"
        elif event.char and event.keysym.isprintable() and len(event.keysym) == 1:
            target_key = event.char.lower()
        else:
            keysym_lower = event.keysym.lower()
            if keysym_lower in KEYSYM_TO_PYNPUT:
                target_key = KEYSYM_TO_PYNPUT[keysym_lower]
            elif hasattr(Key, keysym_lower):
                target_key = getattr(Key, keysym_lower)
            else:
                target_key = event.keysym

        self.mappings[btn_code][slot] = target_key
        self.action_types[btn_code][slot] = "key" if target_key != "None" else "none"
        
        is_mapped = target_key != "None"
        btn_fg = self.accent_indigo if is_mapped else self.text_main
        btn_font = ("Consolas", 9, "bold" if is_mapped else "normal")
        
        self.ui_buttons[(btn_code, slot)].config(
            bg="#F3F4F6", fg=btn_fg, font=btn_font,
            text=self.get_slot_display_text(btn_code, slot)
        )
        self.waiting_btn = None

    def capture_mouse_direct(self, btn_code, slot, mouse_type):
        # For left click, only process if we're in waiting mode for this slot
        if mouse_type == "left" and self.waiting_btn != (btn_code, slot):
            return
        
        # For right/middle click, cancel any existing waiting state
        if mouse_type != "left" and self.waiting_btn:
            old_code, old_slot = self.waiting_btn
            old_mapped = self.mappings[old_code][old_slot] != "None"
            old_fg = self.accent_indigo if old_mapped else self.text_main
            old_font = ("Consolas", 9, "bold" if old_mapped else "normal")
            self.ui_buttons[(old_code, old_slot)].config(
                bg="#F3F4F6", fg=old_fg, font=old_font,
                text=self.get_slot_display_text(old_code, old_slot)
            )
        
        if mouse_type == "left":
            self.mappings[btn_code][slot] = "Left Click"
            self.action_types[btn_code][slot] = "mouse_click"
        elif mouse_type == "right":
            self.mappings[btn_code][slot] = "Right Click"
            self.action_types[btn_code][slot] = "mouse_click"
        elif mouse_type == "middle":
            self.mappings[btn_code][slot] = "Middle Click"
            self.action_types[btn_code][slot] = "mouse_click"
            
        self.ui_buttons[(btn_code, slot)].config(
            bg="#F3F4F6", fg=self.accent_indigo, font=("Consolas", 9, "bold"),
            text=self.get_slot_display_text(btn_code, slot)
        )
        self.waiting_btn = None

    def update_calibration(self, _=None):
        self.speed_modifier = self.slider_speed.get() * 0.00007
        self.dpad_speed_modifier = self.slider_dpad.get()

    def reset_to_default_mappings(self):
        for k in XBOX_BUTTONS.keys():
            if k == 'BTN_SOUTH':      # Cross (A)
                self.mappings[k] = ["Left Click", "None"]
                self.action_types[k] = ["mouse_click", "none"]
            elif k == 'BTN_EAST':     # Circle (B)
                self.mappings[k] = ["Right Click", "None"]
                self.action_types[k] = ["mouse_click", "none"]
            else:
                self.mappings[k] = ["None", "None"]
                self.action_types[k] = ["none", "none"]
            
            # Update UI buttons for both slots (D-Pad buttons don't have UI)
            for slot in [0, 1]:
                if (k, slot) in self.ui_buttons:
                    disp_txt = self.get_slot_display_text(k, slot)
                    is_mapped = self.mappings[k][slot] != "None"
                    btn_fg = self.accent_indigo if is_mapped else self.text_main
                    btn_font = ("Consolas", 9, "bold" if is_mapped else "normal")
                    self.ui_buttons[(k, slot)].config(bg="#F3F4F6", fg=btn_fg, font=btn_font, text=disp_txt)
                
        self.waiting_btn = None
        
        # Also reset sensitivity sliders & manual entries to default values
        self.slider_speed.set(5.0)
        self.slider_dpad.set(0.4)

    def always_on_tester_loop(self):
        while self.app_alive:
            try:
                events = get_gamepad()
                for event in events:
                    if event.code == 'ABS_X':
                        self.lx = event.state
                    elif event.code == 'ABS_Y':
                        self.ly = event.state
                    elif event.code == 'ABS_RX':
                        self.rx = event.state
                    elif event.code == 'ABS_RY':
                        self.ry = event.state

                    elif event.code == 'ABS_HAT0Y':
                        self.trigger_dpad_emulator('DPAD_UP', event.state == -1)
                        self.trigger_dpad_emulator('DPAD_DOWN', event.state == 1)
                        self.dpad_y = event.state
                    elif event.code == 'ABS_HAT0X':
                        self.trigger_dpad_emulator('DPAD_LEFT', event.state == -1)
                        self.trigger_dpad_emulator('DPAD_RIGHT', event.state == 1)
                        self.dpad_x = event.state

                    elif event.code == 'ABS_Z':
                        # Left trigger LT/L2 analog
                        self.trigger_dpad_emulator('TL2', event.state > 50)
                    elif event.code == 'ABS_RZ':
                        # Right trigger RT/R2 analog
                        self.trigger_dpad_emulator('TR2', event.state > 50)

                    elif event.code in self.mappings:
                        is_pressed = event.state == 1
                        if self.is_running: self.execute_mapped_action(event.code, is_pressed)
                            
            except (UnpluggedError, IndexError):
                self.root.after(0, self.detect_joysticks)
                time.sleep(1)
            except Exception:
                pass
            time.sleep(0.001)

    def trigger_dpad_emulator(self, code, is_active):
        if self.is_running: self.execute_mapped_action(code, is_active)

    def detect_joysticks(self):
        gamepads = devices.gamepads
        if gamepads:
            self.lbl_joystick.config(text=f"CONNECTED ({gamepads[0].name})", fg=self.accent_green)
            self.btn_toggle.config(state="normal")
        else:
            self.lbl_joystick.config(text="DISCONNECTED", fg="#EF4444")
            self.btn_toggle.config(state="disabled")
            if self.is_running: self.toggle_service()

    def execute_mapped_action(self, btn_code, is_pressed):
        if is_pressed:
            # Press slot 0 first, then slot 1
            for slot in [0, 1]:
                self._execute_single_action(btn_code, slot, True)
        else:
            # Release slot 1 first, then slot 0 (reverse order for combos)
            for slot in [1, 0]:
                self._execute_single_action(btn_code, slot, False)

    def _execute_single_action(self, btn_code, slot, is_pressed):
        target = self.mappings[btn_code][slot]
        atype = self.action_types[btn_code][slot]
        if atype == "none" or target == "None":
            return
        
        if atype == "mouse_click":
            if is_pressed:
                if target == "Left Click": mouse.press(Button.left)
                elif target == "Right Click": mouse.press(Button.right)
                elif target == "Middle Click": mouse.press(Button.middle)
            else:
                if target == "Left Click": mouse.release(Button.left)
                elif target == "Right Click": mouse.release(Button.right)
                elif target == "Middle Click": mouse.release(Button.middle)
        elif atype == "key":
            if is_pressed: keyboard.press(target)
            else: keyboard.release(target)

    def toggle_service(self):
        if not self.is_running:
            self.is_running = True
            self.btn_toggle.config(text="\U0001f6d1 STOP ENGINE", bg="#EF4444")
            self.thread_mouse = threading.Thread(target=self.mouse_move_and_scroll_loop, daemon=True)
            self.thread_mouse.start()
        else:
            self.is_running = False
            self.btn_toggle.config(text="\u25b6 START ENGINE", bg="#10B981")

    def mouse_move_and_scroll_loop(self):
        while self.is_running:
            alx, aly = self.lx, self.ly
            
            dx = 0.0
            dy = 0.0
            
            # Analog Stick Movement
            if abs(alx) > self.deadzone or abs(aly) > self.deadzone:
                dx += alx * self.speed_modifier
                dy += -aly * self.speed_modifier
                
            # D-Pad Movement
            if self.dpad_x != 0 or self.dpad_y != 0:
                max_analog = 32768.0
                dpad_base_speed = max_analog * self.speed_modifier * self.dpad_speed_modifier
                
                dx += self.dpad_x * dpad_base_speed
                dy += self.dpad_y * dpad_base_speed
                
            # Clamp Total Speed to not exceed the maximum allowed analog speed
            max_speed = 32768.0 * self.speed_modifier
            current_speed = math.hypot(dx, dy)
            if current_speed > max_speed:
                scale = max_speed / current_speed
                dx *= scale
                dy *= scale
                
            if dx != 0.0 or dy != 0.0:
                move_mouse_smooth(dx, dy)
                
            arx, ary = self.rx, self.ry
            if abs(ary) > self.deadzone:
                scroll_y = (ary / 32768.0) * 40 * self.scroll_speed_modifier * 120
                scroll_mouse(scroll_y, vertical=True)
            if abs(arx) > self.deadzone:
                scroll_x = (arx / 32768.0) * 40 * self.scroll_speed_modifier * 120
                scroll_mouse(scroll_x, vertical=False)
            time.sleep(0.01)

    def on_closing(self):
        self.app_alive = False
        self.is_running = False
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = JoyMousePNGApp(root)
    root.mainloop()