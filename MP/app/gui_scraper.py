import sys
import os
import threading
import asyncio
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import subprocess

# Add the app directory to the path so we can import our modules smoothly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import scraper_compra_agil_final

class TextRedirector(object):
    def __init__(self, widget, tag="stdout"):
        self.widget = widget
        self.tag = tag

    def write(self, str):
        self.widget.configure(state='normal')
        self.widget.insert(tk.END, str, (self.tag,))
        self.widget.see(tk.END)
        self.widget.configure(state='disabled')
        self.widget.update_idletasks()
        
    def flush(self):
        pass

class ScraperGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Scraper Compra Ágil - Valparaíso")
        self.root.geometry("700x500")
        self.root.minsize(600, 400)
        
        # Apply a simple modern theme if available
        style = ttk.Style()
        if 'clam' in style.theme_names():
            style.theme_use('clam')
            
        self.create_widgets()
        
        # Redirect stdout and stderr
        sys.stdout = TextRedirector(self.console_text, "stdout")
        sys.stderr = TextRedirector(self.console_text, "stderr")
        
        print("✅ Sistema Listo. Haz clic en 'Iniciar Extracción' para comenzar.")
        print("----------------------------------------------------------------------")

    def create_widgets(self):
        # Header
        header_frame = ttk.Frame(self.root, padding="15 15 15 5")
        header_frame.pack(fill=tk.X)
        
        ttk.Label(header_frame, text="Extraer Cotizaciones de Compra Ágil", font=("Helvetica", 16, "bold")).pack(anchor=tk.W)
        ttk.Label(header_frame, text="Este proceso descargará el Excel actualizado y extraerá las cotizaciones de forma automática.", font=("Helvetica", 10)).pack(anchor=tk.W, pady=(5, 0))

        # Footer Actions (Empaquetar al fondo PRIMERO para que el visor de logs no lo empuje fuera de la pantalla)
        action_frame = ttk.Frame(self.root, padding="15")
        action_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.progress_bar = ttk.Progressbar(action_frame, mode='indeterminate')
        self.progress_bar.pack(fill=tk.X, pady=(0, 10))
        
        buttons_frame = ttk.Frame(action_frame)
        buttons_frame.pack(fill=tk.X)
        
        # Console Output (Empacar al final ocupando todo el espacio restante)
        console_frame = ttk.LabelFrame(self.root, text="Progreso (Logs)", padding="10")
        console_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=15, pady=5)
        
        self.console_text = scrolledtext.ScrolledText(console_frame, wrap=tk.WORD, font=("Consolas", 9), state='disabled', bg="#f4f4f4")
        self.console_text.pack(fill=tk.BOTH, expand=True)
        self.console_text.tag_config("stderr", foreground="red")
        
        self.btn_start = ttk.Button(buttons_frame, text="▶ INICIAR EXTRACCIÓN", command=self.start_scraping)
        self.btn_start.pack(side=tk.LEFT, ipadx=20, ipady=5)
        
        self.btn_open = ttk.Button(buttons_frame, text="📂 ABRIR CARPETA DE RESULTADOS", command=self.open_results_folder)
        self.btn_open.pack(side=tk.RIGHT, ipadx=10, ipady=5)

    def start_scraping(self):
        self.btn_start.config(state=tk.DISABLED)
        self.progress_bar.start(10)
        self.console_text.configure(state='normal')
        self.console_text.delete(1.0, tk.END)
        self.console_text.configure(state='disabled')
        print("🔄 Inicializando proceso en segundo plano...\n")
        
        # Iniciar el proceso asíncrono en un hilo separado para no congelar la GUI
        thread = threading.Thread(target=self.run_async_scraper)
        thread.daemon = True
        thread.start()

    def run_async_scraper(self):
        try:
            # Creamos un nuevo loop de eventos para el hilo
            asyncio.run(scraper_compra_agil_final.run())
            
            # Notificar éxito al hilo principal (GUI)
            self.root.after(0, self.on_scraping_finished, True)
        except Exception as e:
            print(f"\n❌ Error fatal en el proceso: {str(e)}")
            self.root.after(0, self.on_scraping_finished, False)

    def on_scraping_finished(self, success):
        self.progress_bar.stop()
        self.btn_start.config(state=tk.NORMAL)
        
        if success:
            print("\n======================================================================")
            print("🎉 ¡EXTRACCIÓN FINALIZADA CON ÉXITO!")
            print("======================================================================")
            messagebox.showinfo("Proceso Terminado", "La base de datos y las cotizaciones se han actualizado correctamente.\nPuedes abrir la carpeta de resultados para ver los Excel generados.")
        else:
            messagebox.showerror("Error", "Ocurrió un problema durante la extracción. Revisa los logs en la pantalla para más detalles.")

    def open_results_folder(self):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        root_dir = os.path.dirname(current_dir)
        results_dir = os.path.join(root_dir, "resultado_excel")
        
        if not os.path.exists(results_dir):
            os.makedirs(results_dir)
            
        # Solo para Windows
        if sys.platform == "win32":
            os.startfile(results_dir)
        else:
            # Fallback para macOS/Linux si se usa en el futuro
            subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', results_dir])

if __name__ == "__main__":
    root = tk.Tk()
    app = ScraperGUI(root)
    root.mainloop()
