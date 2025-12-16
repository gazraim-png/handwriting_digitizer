"""
Конфигурация приложения Handwriting Digitizer
"""
import os

class Config:
    """Основная конфигурация приложения"""
    
    # === OCR настройки ===
    OCR_LANGUAGES = ['ru', 'en']  # Поддерживаемые языки
    OCR_MODE = 'handwritten'  # 'printed', 'handwritten', 'mixed'
    
    # === Предобработка ===
    PREPROCESSING_LEVEL = 'medium'  # 'low', 'medium', 'high'
    
    # === Текстовая обработка ===
    SPELL_CHECK = True
    AUTO_CORRECT = False
    CONFIDENCE_THRESHOLD = 0.6
    
    # === Экспорт ===
    OUTPUT_FORMAT = 'docx'
    SAVE_ORIGINAL = True
    
    # === Пути к директориям ===
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    TEMP_DIR = os.path.join(BASE_DIR, 'temp')
    OUTPUT_DIR = os.path.join(BASE_DIR, 'output')
    MODELS_DIR = os.path.join(BASE_DIR, 'models')
    
    # Создание директорий при инициализации
    @classmethod
    def initialize_directories(cls):
        """Создание необходимых директорий"""
        for directory in [cls.TEMP_DIR, cls.OUTPUT_DIR, cls.MODELS_DIR]:
            os.makedirs(directory, exist_ok=True)
    
    # === Поддерживаемые форматы ===
    SUPPORTED_IMAGE_FORMATS = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
    SUPPORTED_EXPORT_FORMATS = ['txt', 'docx', 'pdf']
    
    # === Производительность ===
    MAX_IMAGE_SIZE = (4000, 4000)  # Максимальный размер для обработки
    DPI_THRESHOLD = 100  # Минимальное DPI для качественного распознавания
    
    # === Настройки GUI ===
    WINDOW_TITLE = "Handwriting Digitizer - Дигитализация рукописных заметок"
    WINDOW_SIZE = "1200x800"
    
    # === Логирование ===
    LOG_LEVEL = 'INFO'
    LOG_FILE = os.path.join(BASE_DIR, 'app.log')

# Инициализация директорий при импорте
Config.initialize_directories()
