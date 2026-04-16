import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import json
import os
import sys

try:
    import pyautogui
    import keyboard
except ImportError:
    print("Instalando dependências...")

pyautogui.FAILSAFE = True  # Mover mouse pro canto superior esquerdo = parar

# ─── Configurações ───────────────────────────────────────────────────────────
BG        = "#0d0d0f"
BG2       = "#16161a"
BG3       = "#1e1e24"
ACCENT    = "#00e5ff"
ACCENT2   = "#ff3d71"
TEXT      = "#e8e8f0"
TEXT_DIM  = "#6b6b80"
GREEN     = "#00e676"
FONT_MONO = ("Consolas", 10)
FONT_UI   = ("Segoe UI", 10)

CONFIG_FILE = "autoclicker_config.json"

# ─── App ──────────────────────────────────────────────────────────────────────
class AutoClickerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AutoClicker Pro")
        self.root.geometry("560x680")
        self.root.resizable(False, False)
        self.root.configure(bg=BG)
        self.root.attributes("-topmost", True)

        # Estado
        self.click_points   = []   # lista de dicts: {x, y, button, delay}
        self.running        = False
        self.capturing      = False
        self.capture_thread = None
        self.click_thread   = None
        self.loop_var       = tk.BooleanVar(value=True)
        self.hotkey_start   = "F6"
        self.hotkey_stop    = "F7"
        self._hotkeys_registered = False

        self._build_ui()
        self._register_hotkeys()
        self._load_config()

    # ── UI ────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # Título
        hdr = tk.Frame(self.root, bg=BG, pady=14)
        hdr.pack(fill="x")
        tk.Label(hdr, text="⚡ AUTO", font=("Consolas", 22, "bold"),
                 bg=BG, fg=ACCENT).pack(side="left", padx=(24,0))
        tk.Label(hdr, text="CLICKER", font=("Consolas", 22, "bold"),
                 bg=BG, fg=ACCENT2).pack(side="left")
        tk.Label(hdr, text="PRO", font=("Consolas", 11),
                 bg=BG, fg=TEXT_DIM).pack(side="left", padx=(6,0), pady=(6,0))

        # Status bar
        self.status_frame = tk.Frame(self.root, bg=BG2, height=36)
        self.status_frame.pack(fill="x")
        self.status_frame.pack_propagate(False)
        self.status_dot = tk.Label(self.status_frame, text="●", font=("Consolas",14),
                                   bg=BG2, fg=TEXT_DIM)
        self.status_dot.pack(side="left", padx=(18,6), pady=6)
        self.status_lbl = tk.Label(self.status_frame, text="PARADO",
                                   font=("Consolas", 10, "bold"), bg=BG2, fg=TEXT_DIM)
        self.status_lbl.pack(side="left")
        self.hotkey_lbl = tk.Label(self.status_frame,
                                   text=f"Iniciar: {self.hotkey_start}   Parar: {self.hotkey_stop}",
                                   font=FONT_MONO, bg=BG2, fg=TEXT_DIM)
        self.hotkey_lbl.pack(side="right", padx=18)

        # Painel principal
        main = tk.Frame(self.root, bg=BG, padx=18, pady=10)
        main.pack(fill="both", expand=True)

        # ── Adicionar ponto ──────────────────────────────────────────────────
        add_frame = tk.LabelFrame(main, text=" ✦ Adicionar Ponto de Clique ",
                                  font=FONT_UI, bg=BG, fg=ACCENT,
                                  bd=1, relief="flat",
                                  highlightbackground=BG3, highlightthickness=1)
        add_frame.pack(fill="x", pady=(0,10))

        row1 = tk.Frame(add_frame, bg=BG)
        row1.pack(fill="x", padx=10, pady=(8,4))

        tk.Label(row1, text="X:", font=FONT_MONO, bg=BG, fg=TEXT_DIM, width=3).pack(side="left")
        self.x_var = tk.StringVar(value="0")
        tk.Entry(row1, textvariable=self.x_var, width=7, bg=BG3, fg=ACCENT,
                 insertbackground=ACCENT, relief="flat", font=FONT_MONO,
                 bd=4).pack(side="left", padx=(0,10))

        tk.Label(row1, text="Y:", font=FONT_MONO, bg=BG, fg=TEXT_DIM, width=3).pack(side="left")
        self.y_var = tk.StringVar(value="0")
        tk.Entry(row1, textvariable=self.y_var, width=7, bg=BG3, fg=ACCENT,
                 insertbackground=ACCENT, relief="flat", font=FONT_MONO,
                 bd=4).pack(side="left", padx=(0,14))

        tk.Label(row1, text="Delay (ms):", font=FONT_MONO, bg=BG, fg=TEXT_DIM).pack(side="left")
        self.delay_var = tk.StringVar(value="100")
        tk.Entry(row1, textvariable=self.delay_var, width=6, bg=BG3, fg=ACCENT,
                 insertbackground=ACCENT, relief="flat", font=FONT_MONO,
                 bd=4).pack(side="left", padx=(4,0))

        row2 = tk.Frame(add_frame, bg=BG)
        row2.pack(fill="x", padx=10, pady=(0,8))

        tk.Label(row2, text="Botão:", font=FONT_MONO, bg=BG, fg=TEXT_DIM).pack(side="left")
        self.btn_var = tk.StringVar(value="left")
        btn_combo = ttk.Combobox(row2, textvariable=self.btn_var, width=8,
                                 values=["left","right","middle"],
                                 font=FONT_MONO, state="readonly")
        btn_combo.pack(side="left", padx=(4,14))
        self._style_combo(btn_combo)

        self._btn(row2, "＋ Adicionar",  ACCENT,  self._add_point, 14).pack(side="left", padx=4)
        self._btn(row2, "⊕ Capturar",   GREEN,   self._start_capture, 14).pack(side="left", padx=4)

        # Posição atual do mouse
        self.mouse_pos = tk.Label(add_frame, text="Mouse: x=0, y=0",
                                  font=FONT_MONO, bg=BG, fg=TEXT_DIM)
        self.mouse_pos.pack(anchor="w", padx=10, pady=(0,6))
        self._track_mouse()

        # ── Lista de pontos ──────────────────────────────────────────────────
        list_frame = tk.LabelFrame(main, text=" ☰ Pontos Configurados ",
                                   font=FONT_UI, bg=BG, fg=ACCENT,
                                   bd=1, relief="flat",
                                   highlightbackground=BG3, highlightthickness=1)
        list_frame.pack(fill="both", expand=True, pady=(0,10))

        cols = ("#", "X", "Y", "Botão", "Delay (ms)")
        self.tree = ttk.Treeview(list_frame, columns=cols, show="headings", height=8)
        widths = [40, 70, 70, 80, 90]
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="center")
        self._style_tree()
        self.tree.pack(fill="both", expand=True, padx=8, pady=8)

        tree_btns = tk.Frame(list_frame, bg=BG)
        tree_btns.pack(fill="x", padx=8, pady=(0,8))
        self._btn(tree_btns, "🗑 Remover Selecionado", ACCENT2, self._remove_point).pack(side="left", padx=4)
        self._btn(tree_btns, "🗑 Limpar Tudo",        TEXT_DIM, self._clear_points).pack(side="left", padx=4)

        # ── Configurações de execução ─────────────────────────────────────────
        cfg_frame = tk.LabelFrame(main, text=" ⚙ Execução ",
                                  font=FONT_UI, bg=BG, fg=ACCENT,
                                  bd=1, relief="flat",
                                  highlightbackground=BG3, highlightthickness=1)
        cfg_frame.pack(fill="x", pady=(0,10))

        row3 = tk.Frame(cfg_frame, bg=BG)
        row3.pack(fill="x", padx=10, pady=8)

        tk.Checkbutton(row3, text="Loop infinito", variable=self.loop_var,
                       bg=BG, fg=TEXT, selectcolor=BG3,
                       activebackground=BG, activeforeground=ACCENT,
                       font=FONT_UI).pack(side="left", padx=(0,20))

        tk.Label(row3, text="Repetições:", font=FONT_MONO, bg=BG, fg=TEXT_DIM).pack(side="left")
        self.repeat_var = tk.StringVar(value="1")
        tk.Entry(row3, textvariable=self.repeat_var, width=6, bg=BG3, fg=ACCENT,
                 insertbackground=ACCENT, relief="flat", font=FONT_MONO,
                 bd=4).pack(side="left", padx=(4,0))

        # ── Botões de controle ────────────────────────────────────────────────
        ctrl = tk.Frame(main, bg=BG)
        ctrl.pack(fill="x", pady=4)

        self.start_btn = self._btn(ctrl, f"▶  INICIAR  [{self.hotkey_start}]", GREEN,  self.start, 16, bold=True)
        self.start_btn.pack(side="left", expand=True, fill="x", padx=(0,6))

        self.stop_btn = self._btn(ctrl, f"■  PARAR  [{self.hotkey_stop}]", ACCENT2, self.stop, 16, bold=True)
        self.stop_btn.pack(side="left", expand=True, fill="x")

        # ── Salvar / Carregar ─────────────────────────────────────────────────
        io_frame = tk.Frame(main, bg=BG)
        io_frame.pack(fill="x", pady=(6,0))
        self._btn(io_frame, "💾 Salvar Config", TEXT_DIM, self._save_config).pack(side="left", padx=(0,6))
        self._btn(io_frame, "📂 Carregar Config", TEXT_DIM, self._load_config).pack(side="left")

    # ── Helpers de estilo ─────────────────────────────────────────────────────
    def _btn(self, parent, text, color, cmd, pad=10, bold=False):
        font = ("Consolas", 10, "bold") if bold else FONT_MONO
        b = tk.Button(parent, text=text, command=cmd,
                      bg=BG3, fg=color, activebackground=BG2,
                      activeforeground=color, relief="flat",
                      font=font, padx=pad, pady=6,
                      cursor="hand2", bd=0)
        b.bind("<Enter>", lambda e: b.config(bg=BG2))
        b.bind("<Leave>", lambda e: b.config(bg=BG3))
        return b

    def _style_combo(self, combo):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox",
                        fieldbackground=BG3, background=BG3,
                        foreground=ACCENT, selectbackground=BG3,
                        selectforeground=ACCENT, bordercolor=BG3,
                        arrowcolor=ACCENT, relief="flat")

    def _style_tree(self):
        style = ttk.Style()
        style.configure("Treeview",
                        background=BG3, foreground=TEXT,
                        fieldbackground=BG3, rowheight=26,
                        font=FONT_MONO)
        style.configure("Treeview.Heading",
                        background=BG2, foreground=ACCENT,
                        relief="flat", font=("Consolas",10,"bold"))
        style.map("Treeview", background=[("selected", "#2a2a35")],
                  foreground=[("selected", ACCENT)])

    # ── Rastreamento do mouse ─────────────────────────────────────────────────
    def _track_mouse(self):
        try:
            x, y = pyautogui.position()
            self.mouse_pos.config(text=f"Mouse: x={x}, y={y}")
            if self.capturing:
                self.x_var.set(str(x))
                self.y_var.set(str(y))
        except Exception:
            pass
        self.root.after(50, self._track_mouse)

    # ── Captura de clique na tela ─────────────────────────────────────────────
    def _start_capture(self):
        if self.capturing:
            return
        self.capturing = True
        self.root.attributes("-topmost", False)
        self.status_lbl.config(text="CAPTURANDO... clique na tela", fg=GREEN)
        self.status_dot.config(fg=GREEN)

        def wait_click():
            import pynput.mouse as pmouse
            captured = threading.Event()
            cx, cy = [0], [0]

            def on_click(x, y, button, pressed):
                if pressed:
                    cx[0], cy[0] = x, y
                    captured.set()
                    return False

            listener = pmouse.Listener(on_click=on_click)
            listener.start()
            captured.wait(timeout=30)
            listener.stop()

            self.root.after(0, lambda: self._finish_capture(cx[0], cy[0]))

        t = threading.Thread(target=wait_click, daemon=True)
        t.start()

    def _finish_capture(self, x, y):
        self.capturing = False
        self.x_var.set(str(x))
        self.y_var.set(str(y))
        self.root.attributes("-topmost", True)
        self._set_idle()
        messagebox.showinfo("Captura", f"Ponto capturado: ({x}, {y})\nClique em '＋ Adicionar' para confirmar.")

    # ── Gerenciar pontos ──────────────────────────────────────────────────────
    def _add_point(self):
        try:
            x = int(self.x_var.get())
            y = int(self.y_var.get())
            delay = int(self.delay_var.get())
            button = self.btn_var.get()
        except ValueError:
            messagebox.showerror("Erro", "X, Y e Delay devem ser números inteiros.")
            return

        idx = len(self.click_points) + 1
        self.click_points.append({"x": x, "y": y, "button": button, "delay": delay})
        self.tree.insert("", "end", values=(idx, x, y, button, delay))

    def _remove_point(self):
        sel = self.tree.selection()
        if not sel:
            return
        for item in sel:
            idx = self.tree.index(item)
            self.tree.delete(item)
            self.click_points.pop(idx)
        self._renumber()

    def _clear_points(self):
        self.click_points.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)

    def _renumber(self):
        for i, item in enumerate(self.tree.get_children(), start=1):
            vals = list(self.tree.item(item, "values"))
            vals[0] = i
            self.tree.item(item, values=vals)

    # ── Controles ─────────────────────────────────────────────────────────────
    def start(self):
        if self.running:
            return
        if not self.click_points:
            messagebox.showwarning("Aviso", "Adicione pelo menos um ponto de clique.")
            return
        self.running = True
        self.status_dot.config(fg=GREEN)
        self.status_lbl.config(text="EXECUTANDO", fg=GREEN)
        self.click_thread = threading.Thread(target=self._run_clicks, daemon=True)
        self.click_thread.start()

    def stop(self):
        self.running = False
        self._set_idle()

    def _set_idle(self):
        self.status_dot.config(fg=TEXT_DIM)
        self.status_lbl.config(text="PARADO", fg=TEXT_DIM)

    def _run_clicks(self):
        loop = self.loop_var.get()
        try:
            repeats = int(self.repeat_var.get())
        except ValueError:
            repeats = 1

        count = 0
        while self.running:
            for pt in self.click_points:
                if not self.running:
                    break
                try:
                    pyautogui.click(pt["x"], pt["y"], button=pt["button"])
                except Exception:
                    pass
                time.sleep(pt["delay"] / 1000.0)

            count += 1
            if not loop and count >= repeats:
                break

        self.running = False
        self.root.after(0, self._set_idle)

    # ── Hotkeys ───────────────────────────────────────────────────────────────
    def _register_hotkeys(self):
        try:
            keyboard.add_hotkey(self.hotkey_start, self.start)
            keyboard.add_hotkey(self.hotkey_stop,  self.stop)
            self._hotkeys_registered = True
        except Exception as e:
            print(f"Hotkeys não registradas: {e}")

    # ── Persistência ──────────────────────────────────────────────────────────
    def _save_config(self):
        data = {
            "points": self.click_points,
            "loop": self.loop_var.get(),
            "repeats": self.repeat_var.get()
        }
        with open(CONFIG_FILE, "w") as f:
            json.dump(data, f, indent=2)
        messagebox.showinfo("Salvo", f"Configuração salva em {CONFIG_FILE}")

    def _load_config(self):
        if not os.path.exists(CONFIG_FILE):
            return
        try:
            with open(CONFIG_FILE) as f:
                data = json.load(f)
            self._clear_points()
            for pt in data.get("points", []):
                self.click_points.append(pt)
                idx = len(self.click_points)
                self.tree.insert("", "end",
                                 values=(idx, pt["x"], pt["y"], pt["button"], pt["delay"]))
            self.loop_var.set(data.get("loop", True))
            self.repeat_var.set(data.get("repeats", "1"))
        except Exception as e:
            print(f"Erro ao carregar config: {e}")


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = AutoClickerApp(root)
    root.mainloop()
