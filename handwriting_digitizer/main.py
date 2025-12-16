"""
Главный файл приложения Handwriting Digitizer
Поддержка GUI и CLI режимов
"""
import tkinter as tk
import sys
import argparse
import logging
from pathlib import Path
from typing import Optional

from config import Config
from image_processor import ImageProcessor
from ocr_engine import OCREngine
from text_corrector import TextCorrector
from exporters import Exporter
from gui import HandwritingDigitizerGUI

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class CLI:
    """Класс для работы в режиме командной строки"""
    
    def __init__(self):
        self.processor = ImageProcessor()
        self.ocr_engine: Optional[OCREngine] = None
        self.text_corrector = TextCorrector()
        self.exporter = Exporter()
    
    def process_single_file(self, args):
        """Обработка одного файла"""
        print("=" * 70)
        print("HANDWRITING DIGITIZER - CLI MODE")
        print("=" * 70)
        
        # Проверка существования файла
        if not Path(args.input).exists():
            logger.error(f"Файл не найден: {args.input}")
            print(f"\n❌ ОШИБКА: Файл '{args.input}' не найден!")
            return 1
        
        try:
            # 1. Загрузка изображения
            print(f"\n📁 Загрузка изображения: {args.input}")
            image = self.processor.load_image(args.input)
            print(f"   ✓ Размер: {image.shape[1]}x{image.shape[0]} пикселей")
            
            # 2. Предобработка
            print(f"\n🔧 Предобработка (уровень: {args.preprocess})...")
            self.processor.preprocessing_level = args.preprocess
            processed = self.processor.preprocess_image(image)
            print("   ✓ Предобработка завершена")
            
            # 3. Инициализация OCR
            print(f"\n🔍 Инициализация OCR движка...")
            languages = args.lang.split(',')
            print(f"   Языки: {', '.join(languages)}")
            print(f"   Режим: {args.mode}")
            
            self.ocr_engine = OCREngine(
                languages=languages,
                mode=args.mode,
                gpu=args.gpu
            )
            
            # 4. Распознавание
            print(f"\n⏳ Распознавание текста...")
            text, confidence, metadata = self.ocr_engine.recognize_text(
                processed,
                detail_level=2 if args.detailed else 1
            )
            
            print(f"   ✓ Распознавание завершено")
            print(f"   Уверенность: {confidence*100:.1f}%")
            print(f"   Метод: {metadata.get('method', 'unknown')}")
            print(f"   Символов: {len(text)}")
            print(f"   Слов: {len(text.split())}")
            
            # 5. Коррекция орфографии
            if args.spell_check:
                print(f"\n✏️  Проверка орфографии...")
                errors = self.text_corrector.find_errors(text)
                print(f"   Найдено ошибок: {len(errors)}")
                
                if args.auto_correct:
                    print("   Выполняется автокоррекция...")
                    text = self.text_corrector.correct_text(text, auto_correct=True)
                    stats = self.text_corrector.get_statistics()
                    print(f"   ✓ Исправлено слов: {stats['total_corrections']}")
            
            # 6. Вывод результата
            print("\n" + "=" * 70)
            print("РЕЗУЛЬТАТ РАСПОЗНАВАНИЯ:")
            print("=" * 70)
            print(text)
            print("=" * 70)
            
            # 7. Сохранение результата
            if args.output:
                print(f"\n💾 Сохранение результата...")
                
                # Определяем формат
                output_path = Path(args.output)
                format_ext = args.format or output_path.suffix.lstrip('.')
                
                if not format_ext:
                    format_ext = 'txt'
                    output_path = output_path.with_suffix('.txt')
                
                # Метаданные для экспорта
                export_metadata = {
                    'title': f'OCR Result - {Path(args.input).name}',
                    'author': 'Handwriting Digitizer CLI',
                    'subject': 'OCR Processing Result',
                    'confidence': confidence
                }
                
                # Экспорт
                success = self.exporter.export(
                    text,
                    str(output_path),
                    format_ext,
                    metadata=export_metadata,
                    include_stats=True,
                    confidence=confidence,
                    ocr_details=metadata
                )
                
                if success:
                    file_size = output_path.stat().st_size / 1024
                    print(f"   ✓ Файл сохранен: {output_path}")
                    print(f"   Формат: {format_ext.upper()}")
                    print(f"   Размер: {file_size:.1f} KB")
                else:
                    print(f"   ❌ Ошибка сохранения файла")
                    return 1
            
            print("\n✅ ОБРАБОТКА ЗАВЕРШЕНА УСПЕШНО!\n")
            return 0
            
        except Exception as e:
            logger.error(f"Ошибка обработки: {e}", exc_info=True)
            print(f"\n❌ ОШИБКА: {e}\n")
            return 1
    
    def process_batch(self, args):
        """Пакетная обработка файлов"""
        print("=" * 70)
        print("HANDWRITING DIGITIZER - BATCH MODE")
        print("=" * 70)
        
        # Получаем список файлов
        input_path = Path(args.input)
        
        if input_path.is_file():
            files = [input_path]
        elif input_path.is_dir():
            # Ищем все изображения в директории
            files = []
            for ext in Config.SUPPORTED_IMAGE_FORMATS:
                files.extend(input_path.glob(f"*{ext}"))
            
            if not files:
                print(f"\n❌ В директории '{input_path}' не найдено изображений!")
                return 1
        else:
            print(f"\n❌ Путь '{input_path}' не существует!")
            return 1
        
        print(f"\n📦 Найдено файлов: {len(files)}")
        print(f"🔧 Режим: {args.mode}")
        print(f"💾 Формат вывода: {args.format or 'txt'}")
        print()
        
        # Инициализируем OCR один раз
        languages = args.lang.split(',')
        self.ocr_engine = OCREngine(languages=languages, mode=args.mode, gpu=args.gpu)
        
        # Обработка каждого файла
        results = []
        failed = 0
        
        for i, file_path in enumerate(files, 1):
            print(f"[{i}/{len(files)}] Обработка: {file_path.name}")
            
            try:
                # Загрузка и обработка
                image = self.processor.load_image(str(file_path))
                processed = self.processor.preprocess_image(image)
                
                # Распознавание
                text, confidence, metadata = self.ocr_engine.recognize_text(processed)
                
                # Коррекция
                if args.auto_correct:
                    text = self.text_corrector.correct_text(text, auto_correct=True)
                
                # Сохранение
                output_format = args.format or 'txt'
                output_path = file_path.with_name(f"{file_path.stem}_recognized.{output_format}")
                
                self.exporter.export(
                    text,
                    str(output_path),
                    output_format,
                    confidence=confidence
                )
                
                results.append({
                    'file': file_path.name,
                    'success': True,
                    'confidence': confidence,
                    'output': output_path.name
                })
                
                print(f"   ✓ Готово (уверенность: {confidence*100:.1f}%) → {output_path.name}")
                
            except Exception as e:
                failed += 1
                results.append({
                    'file': file_path.name,
                    'success': False,
                    'error': str(e)
                })
                print(f"   ❌ Ошибка: {e}")
            
            print()
        
        # Итоговая статистика
        print("=" * 70)
        print("СТАТИСТИКА ПАКЕТНОЙ ОБРАБОТКИ:")
        print("=" * 70)
        print(f"Всего файлов: {len(files)}")
        print(f"Успешно: {len(files) - failed}")
        print(f"Ошибок: {failed}")
        
        if failed == 0:
            print("\n✅ ВСЕ ФАЙЛЫ ОБРАБОТАНЫ УСПЕШНО!")
        else:
            print(f"\n⚠️  Обработка завершена с {failed} ошибками")
        
        print()
        return 0 if failed == 0 else 1
    
    def show_info(self):
        """Показать информацию о системе"""
        print("=" * 70)
        print("HANDWRITING DIGITIZER - SYSTEM INFO")
        print("=" * 70)
        print()
        print(f"Версия: 1.0")
        print(f"Python: {sys.version.split()[0]}")
        print()
        print("Поддерживаемые форматы:")
        print(f"  Входные: {', '.join(Config.SUPPORTED_IMAGE_FORMATS)}")
        print(f"  Выходные: {', '.join(Config.SUPPORTED_EXPORT_FORMATS)}")
        print()
        print("Доступные движки OCR:")
        
        # Проверка EasyOCR
        try:
            import easyocr
            print("  ✓ EasyOCR")
        except ImportError:
            print("  ✗ EasyOCR (не установлен)")
        
        # Проверка Tesseract
        try:
            import pytesseract
            pytesseract.get_tesseract_version()
            print("  ✓ Tesseract OCR")
        except:
            print("  ✗ Tesseract OCR (не установлен)")
        
        print()
        print("Конфигурация:")
        print(f"  Языки по умолчанию: {', '.join(Config.OCR_LANGUAGES)}")
        print(f"  Режим OCR: {Config.OCR_MODE}")
        print(f"  Уровень предобработки: {Config.PREPROCESSING_LEVEL}")
        print(f"  Проверка орфографии: {'включена' if Config.SPELL_CHECK else 'выключена'}")
        print()


def create_parser():
    """Создание парсера аргументов командной строки"""
    parser = argparse.ArgumentParser(
        description='Handwriting Digitizer - преобразование рукописных заметок в цифровой текст',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:

  # GUI режим (по умолчанию)
  python main.py

  # Обработка одного файла
  python main.py -i image.jpg -o result.txt

  # Экспорт в DOCX
  python main.py -i note.png -o note.docx -f docx

  # С автокоррекцией
  python main.py -i scan.jpg -o scan.txt --auto-correct

  # Пакетная обработка директории
  python main.py -i ./scans/ --batch -f pdf

  # Рукописный текст на русском
  python main.py -i handwriting.jpg -o output.txt -l ru -m handwritten

  # Информация о системе
  python main.py --info
        """
    )
    
    # Основные аргументы
    parser.add_argument('-i', '--input', 
                       help='Путь к входному изображению или директории')
    
    parser.add_argument('-o', '--output', 
                       help='Путь к выходному файлу')
    
    parser.add_argument('-f', '--format', 
                       choices=['txt', 'docx', 'pdf', 'html', 'md', 'json'],
                       help='Формат выходного файла')
    
    # Параметры OCR
    parser.add_argument('-l', '--lang', 
                       default='ru,en',
                       help='Языки распознавания (через запятую). По умолчанию: ru,en')
    
    parser.add_argument('-m', '--mode',
                       choices=['printed', 'handwritten', 'mixed', 'auto'],
                       default='handwritten',
                       help='Режим OCR. По умолчанию: handwritten')
    
    parser.add_argument('--gpu',
                       action='store_true',
                       help='Использовать GPU для ускорения (если доступно)')
    
    # Предобработка
    parser.add_argument('-p', '--preprocess',
                       choices=['low', 'medium', 'high'],
                       default='medium',
                       help='Уровень предобработки. По умолчанию: medium')
    
    # Текстовая обработка
    parser.add_argument('--spell-check',
                       action='store_true',
                       help='Проверить орфографию')
    
    parser.add_argument('--auto-correct',
                       action='store_true',
                       help='Автоматически исправить ошибки')
    
    # Дополнительные опции
    parser.add_argument('--detailed',
                       action='store_true',
                       help='Детальный режим распознавания (медленнее, но точнее)')
    
    parser.add_argument('--batch',
                       action='store_true',
                       help='Режим пакетной обработки')
    
    parser.add_argument('--info',
                       action='store_true',
                       help='Показать информацию о системе')
    
    parser.add_argument('--verbose', '-v',
                       action='store_true',
                       help='Подробный вывод')
    
    parser.add_argument('--version',
                       action='version',
                       version='Handwriting Digitizer v1.0')
    
    return parser


def main():
    """Главная функция приложения"""
    parser = create_parser()
    args = parser.parse_args()
    
    # Настройка уровня логирования
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Показать информацию о системе
    if args.info:
        cli = CLI()
        cli.show_info()
        return 0
    
    # Если указан input - запускаем CLI режим
    if args.input:
        cli = CLI()
        
        if args.batch:
            return cli.process_batch(args)
        else:
            return cli.process_single_file(args)
    
    # Иначе запускаем GUI
    else:
        try:
            logger.info("Запуск GUI режима")
            root = tk.Tk()
            app = HandwritingDigitizerGUI(root)
            root.mainloop()
            return 0
        except Exception as e:
            logger.error(f"Ошибка запуска GUI: {e}", exc_info=True)
            print(f"\n❌ Ошибка запуска GUI: {e}")
            print("Попробуйте запустить в CLI режиме: python main.py --help")
            return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Прервано пользователем")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        print(f"\n❌ Критическая ошибка: {e}")
        sys.exit(1)
