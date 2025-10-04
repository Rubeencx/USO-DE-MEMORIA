import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import psutil
import threading
from collections import deque
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ============================
# Ventana Monitor de Memoria y CPU
# ============================
class MemoryMonitor(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Monitor de Memoria y CPU - Tiempo Real")
        self.geometry("950x650")
        self.minsize(900,600)
        self.configure(bg="#121212")

        self.ram_history = deque([0]*60, maxlen=60)
        self.cpu_history = deque([0]*60, maxlen=60)

        # Panel superior: RAM y CPU
        stats_frame = tk.Frame(self, bg="#1f1f1f")
        stats_frame.pack(side="top", fill="x", padx=10, pady=10)

        # RAM
        self.ram_var = tk.StringVar(value="RAM usado: 0%")
        ram_label = tk.Label(stats_frame, textvariable=self.ram_var, font=("Segoe UI", 12, "bold"), fg="#00ffff", bg="#1f1f1f")
        ram_label.pack(side="left", padx=10)
        self.ram_progress = ttk.Progressbar(stats_frame, length=220, maximum=100, style="blue.Horizontal.TProgressbar")
        self.ram_progress.pack(side="left", padx=10)

        # CPU
        self.cpu_var = tk.StringVar(value="CPU usado: 0%")
        cpu_label = tk.Label(stats_frame, textvariable=self.cpu_var, font=("Segoe UI", 12, "bold"), fg="#ff00ff", bg="#1f1f1f")
        cpu_label.pack(side="left", padx=10)
        self.cpu_progress = ttk.Progressbar(stats_frame, length=220, maximum=100, style="magenta.Horizontal.TProgressbar")
        self.cpu_progress.pack(side="left", padx=10)

        # Gráficos
        plot_frame = tk.Frame(self, bg="#121212")
        plot_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.fig = Figure(figsize=(8,4), dpi=100, facecolor="#121212")
        self.ax_ram = self.fig.add_subplot(211)
        self.ax_ram.set_facecolor("#1f1f1f")
        self.ax_ram.set_ylim(0,100)
        self.ax_ram.set_ylabel("RAM (%)", color="#00ffff")
        self.ax_ram.tick_params(axis="x", colors="white")
        self.ax_ram.tick_params(axis="y", colors="white")
        self.ax_ram.grid(True, linestyle="--", linewidth=0.5, color="gray")
        self.ram_line, = self.ax_ram.plot([], [], lw=2.5, color="#00ffff")

        self.ax_cpu = self.fig.add_subplot(212)
        self.ax_cpu.set_facecolor("#1f1f1f")
        self.ax_cpu.set_ylim(0,100)
        self.ax_cpu.set_ylabel("CPU (%)", color="#ff00ff")
        self.ax_cpu.set_xlabel("Segundos", color="white")
        self.ax_cpu.tick_params(axis="x", colors="white")
        self.ax_cpu.tick_params(axis="y", colors="white")
        self.ax_cpu.grid(True, linestyle="--", linewidth=0.5, color="gray")
        self.cpu_line, = self.ax_cpu.plot([], [], lw=2.5, color="#ff00ff")

        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        # Lista de procesos
        frame_proc = ttk.LabelFrame(self, text="Top procesos por uso de memoria", padding=6)
        frame_proc.pack(fill="both", padx=10, pady=10, expand=True)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
                        background="#121212",
                        fieldbackground="#121212",
                        foreground="white",
                        font=("Segoe UI", 10),
                        rowheight=25)
        style.configure("Treeview.Heading",
                        background="#222222",
                        foreground="white",
                        font=("Segoe UI", 11, "bold"))

        style.configure("blue.Horizontal.TProgressbar", troughcolor="#2e2e2e", background="#00ffff", thickness=20)
        style.configure("magenta.Horizontal.TProgressbar", troughcolor="#2e2e2e", background="#ff00ff", thickness=20)

        cols = ("pid","name","mem_mb","cpu_percent")
        self.tree = ttk.Treeview(frame_proc, columns=cols, show="headings", height=8)
        self.tree.heading("pid", text="PID")
        self.tree.heading("name", text="Nombre")
        self.tree.heading("mem_mb", text="Memoria (MB)")
        self.tree.heading("cpu_percent", text="CPU (%)")
        self.tree.column("pid", width=70, anchor="center")
        self.tree.column("name", width=250, anchor="w")
        self.tree.column("mem_mb", width=120, anchor="e")
        self.tree.column("cpu_percent", width=80, anchor="e")
        self.tree.pack(fill="both", expand=True)

        scrollbar = ttk.Scrollbar(frame_proc, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        self.update_monitor()

    def update_monitor(self):
        ram = psutil.virtual_memory()
        self.ram_var.set(f"RAM usado: {ram.percent:.1f}%")
        self.ram_progress["value"] = ram.percent
        self.ram_history.append(ram.percent)

        cpu = psutil.cpu_percent(interval=None)
        self.cpu_var.set(f"CPU usado: {cpu:.1f}%")
        self.cpu_progress["value"] = cpu
        self.cpu_history.append(cpu)

        x = list(range(-len(self.ram_history)+1,1))
        self.ram_line.set_data(x, list(self.ram_history))
        self.ax_ram.set_xlim(min(x),0)
        self.ax_ram.set_ylim(0,100)

        self.cpu_line.set_data(x, list(self.cpu_history))
        self.ax_cpu.set_xlim(min(x),0)
        self.ax_cpu.set_ylim(0,100)

        self.canvas.draw_idle()

        threading.Thread(target=self.update_process_list, daemon=True).start()
        self.after(1000, self.update_monitor)

    def update_process_list(self):
        procs = []
        for p in psutil.process_iter(['pid','name','memory_info','cpu_percent']):
            try:
                rss = p.info['memory_info'].rss
                procs.append((p.info['pid'], p.info['name'][:30], rss, p.info['cpu_percent']))
            except:
                continue
        procs.sort(key=lambda x: x[2], reverse=True)
        top10 = procs[:10]

        def gui_update():
            for item in self.tree.get_children():
                self.tree.delete(item)
            for pid,name,rss,cpu in top10:
                self.tree.insert("", "end", values=(pid,name,f"{rss/(1024*1024):.1f} MB", f"{cpu:.1f}"))

        self.after(0, gui_update)

# ============================
# Ventana Principal
# ============================
class MainApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Aplicación de Monitor de Recursos")
        self.geometry("600x500")
        self.resizable(False, False)

        # --- Canvas de fondo ---
        self.canvas = tk.Canvas(self, width=600, height=500, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # Cargar imagen de fondo
        try:
            bg_image = Image.open("fondo.png").resize((600,500))
            self.bg_photo = ImageTk.PhotoImage(bg_image)
            self.canvas.create_image(0, 0, image=self.bg_photo, anchor="nw")
        except:
            self.configure(bg="#001F5B")  # respaldo azul oscuro

        # --- Texto sobre el canvas sin fondo ---
        self.canvas.create_text(300, 40, text="MANEJO DE RECURSOS", font=("Segoe UI",17,"bold"), fill="black")
        self.canvas.create_text(300, 80, text="JOSÉ RUBÉN MORALES MARTÍNEZ", font=("Segoe UI",14,"bold"), fill="black")
        self.canvas.create_text(300, 110, text="SISTEMAS OPERATIVOS I", font=("Segoe UI",14,"bold"), fill="black")

        # Imagen central con transparencia
        try:
            img = Image.open("logo.png").convert("RGBA")
            img = img.resize((150,150))
            datas = img.getdata()
            newData = []
            for item in datas:
                if item[0] < 10 and item[1] < 10 and item[2] < 10:
                    newData.append((0, 0, 0, 0))
                else:
                    newData.append(item)
            img.putdata(newData)
            self.photo_logo = ImageTk.PhotoImage(img)
            self.canvas.create_image(300, 250, image=self.photo_logo)
        except:
            self.canvas.create_text(300, 250, text="[No se pudo cargar la imagen]", fill="red", font=("Segoe UI",12,"bold"))

        # Botones con letras más grandes, negrita y blancas
        style_btn = ttk.Style()
        style_btn.configure("TButton",
                            font=("Segoe UI", 14 , "bold"),
                            foreground="black")

        btn_memoria = ttk.Button(self, text="Abrir Monitor de Memoria", command=self.open_memory_monitor)
        self.canvas.create_window(300, 380, window=btn_memoria, width=250, height=50)

        btn_salir = ttk.Button(self, text="Salir", command=self.quit)
        self.canvas.create_window(300, 440, window=btn_salir, width=250, height=50)

    def open_memory_monitor(self):
        MemoryMonitor(self)

# ============================
# Programa principal
# ============================
if __name__=="__main__":
    app = MainApp()
    app.mainloop()
