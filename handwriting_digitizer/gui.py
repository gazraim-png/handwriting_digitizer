"""Графический интерфейс"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from PIL import Image, ImageTk
import cv2
import os
import threading
import logging
from config import Config
from image_processor import ImageProcessor
from ocr_engine import OCREngine
from text_corrector import TextCorrector
from exporters import Exporter


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HandwritingDigitizerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Handwriting Digitizer")
        self.root.geometry("1200x800")
        self.current_image = None
        self.processed_image = None
        self.processing = False
        self.config = Config()
        self.image_processor = ImageProcessor()
        self.ocr_engine = None
        self.text_corrector = TextCorrector()
        self.exporter = Exporter()
        self._create_ui()
    
    def _create_ui(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Файл", menu=file_menu)
        file_menu.add_command(label="Открыть", command=self.open_image)
        file_menu.add_command(label="Сохранить", command=self.save_text)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.root.quit)
        
        toolbar = ttk.Frame(self.root)
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        ttk.Button(toolbar, text="Открыть", command=self.open_image).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Распознать", command=self.recognize_text).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Сохранить", command=self.save_text).pack(side=tk.LEFT, padx=2)
        
        ttk.Label(toolbar, text="Режим:").pack(side=tk.LEFT, padx=5)
        self.mode_var = tk.StringVar(value="handwritten")
        ttk.Combobox(toolbar, textvariable=self.mode_var, values=["printed", "handwritten"], width=12).pack(side=tk.LEFT)
        
        self.table_mode = tk.BooleanVar(value=True)
        ttk.Checkbutton(toolbar, text="Режим таблицы", variable=self.table_mode).pack(side=tk.LEFT, padx=10)
        
        paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        left = ttk.Frame(paned)
        paned.add(left, weight=1)
        ttk.Label(left, text="Изображение", font=('Arial', 12, 'bold')).pack(pady=5)
        self.canvas = tk.Canvas(left, bg='white', relief=tk.SUNKEN, borderwidth=2)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        right = ttk.Frame(paned)
        paned.add(right, weight=1)
        ttk.Label(right, text="Текст", font=('Arial', 12, 'bold')).pack(pady=5)
        self.text = scrolledtext.ScrolledText(right, wrap=tk.WORD, font=('Courier', 10))
        self.text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        stats = ttk.Frame(right)
        stats.pack(fill=tk.X, padx=5, pady=5)
        self.stats_label = ttk.Label(stats, text="Готов")
        self.stats_label.pack()
        
        statusbar = ttk.Frame(self.root)
        statusbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.status = ttk.Label(statusbar, text="Готов", relief=tk.SUNKEN)
        self.status.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.progress = ttk.Progressbar(statusbar, mode='indeterminate', length=200)
        self.progress.pack(side=tk.RIGHT, padx=5, pady=2)
    
    def open_image(self):
        path = filedialog.askopenfilename(filetypes=[("Изображения", "*.jpg *.png *.bmp")])
        if path:
            try:
                self.current_image = self.image_processor.load_image(path)
                self.display_image(self.current_image)
                self.status.config(text=f"Загружено: {os.path.basename(path)}")
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))
    
    def display_image(self, img):
        try:
            if len(img.shape) == 2:
                rgb = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
            else:
                rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            pil = Image.fromarray(rgb)
            self.canvas.update()
            w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
            if w > 1 and h > 1:
                pil.thumbnail((w-20, h-20), Image.Resampling.LANCZOS)
            self.photo = ImageTk.PhotoImage(pil)
            self.canvas.delete("all")
            self.canvas.create_image(w//2, h//2, image=self.photo, anchor=tk.CENTER)
        except: pass
    
    def recognize_text(self):
        if self.current_image is None:
            messagebox.showwarning("Предупреждение", "Загрузите изображение!")
            return
        threading.Thread(target=self._recognize, daemon=True).start()
    
    def _recognize(self):
        self.processing = True
        self.root.after(0, self.progress.start)
        self.root.after(0, lambda: self.status.config(text="Обработка..."))
        
        try:
            if self.ocr_engine is None:
                self.root.after(0, lambda: self.status.config(text="Инициализация OCR..."))
                logger.info("Создание OCR Engine...")
                self.ocr_engine = OCREngine(languages=['ru','en'], mode=self.mode_var.get())
                
                if self.ocr_engine.reader is None:
                    raise Exception("Не удалось инициализировать OCR движок!")
            
            self.root.after(0, lambda: self.status.config(text="Распознавание..."))
            logger.info(f"Запуск распознавания. Размер: {self.current_image.shape}")
            
            text, conf, meta = self.ocr_engine.recognize_text(
                self.current_image, 
                detect_table=self.table_mode.get()
            )
            
            proc = self.image_processor.preprocess_image(self.current_image)
            self.root.after(0, lambda: self.display_image(proc))
            
            logger.info(f"Результат: текст длиной {len(text)}, уверенность {conf:.2%}")
            
            self.root.after(0, lambda: self.text.delete(1.0, tk.END))
            self.root.after(0, lambda: self.text.insert(1.0, text if text else "Текст не распознан"))
            
            table_status = " | Таблица" if meta.get('table') else ""
            self.root.after(0, lambda: self.stats_label.config(
                text=f"Уверенность: {conf*100:.1f}% | Блоков: {meta.get('blocks', 0)}{table_status}"
            ))
            self.root.after(0, lambda: self.status.config(text="Готово"))
            
            if not text:
                self.root.after(0, lambda: messagebox.showinfo(
                    "Информация", 
                    "Текст не распознан. Попробуйте:\n- Лучшее качество фото\n- Больше контраст\n- Печатный текст"
                ))
                
        except Exception as e:
            logger.error(f"Ошибка распознавания: {e}", exc_info=True)
            self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Ошибка распознавания:\n{str(e)}"))
        finally:
            self.processing = False
            self.root.after(0, self.progress.stop)
    
    def save_text(self):
        txt = self.text.get(1.0, tk.END).strip()
        if not txt:
            messagebox.showwarning("Предупреждение", "Нет текста!")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Текст", "*.txt")])
        if path:
            self.exporter.export_to_txt(txt, path)
            messagebox.showinfo("Успех", "Сохранено!")
