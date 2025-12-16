import easyocr
import logging
import numpy as np


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OCREngine:
    def __init__(self, languages=['ru', 'en'], mode='handwritten', gpu=False):
        self.languages = languages
        self.mode = mode
        self.reader = None
        self._init_engines()
    
    def _init_engines(self):
        try:
            logger.info(f"Инициализация EasyOCR: {self.languages}")
            self.reader = easyocr.Reader(self.languages, gpu=False, verbose=False)
            logger.info("EasyOCR готов")
        except Exception as e:
            logger.error(f"Ошибка EasyOCR: {e}")
    
    def recognize_text(self, image, detail_level=1, detect_table=True):
        if self.reader is None:
            return "Ошибка: OCR не инициализирован", 0.0, {}
        
        try:
            results = self.reader.readtext(
                image, 
                detail=1, 
                paragraph=False,
                batch_size=1,
                width_ths=0.5,
                height_ths=0.5,
                contrast_ths=0.1,
                adjust_contrast=0.5
            )
            
            if not results:
                return "", 0.0, {'method': 'easyocr', 'blocks': 0}
            
            # Если включено распознавание таблиц
            if detect_table:
                table_text = self._format_as_table(results)
                if table_text:
                    return table_text, self._avg_confidence(results), {'method': 'easyocr', 'blocks': len(results), 'table': True}
            
            # Обычное распознавание
            texts = []
            confidences = []
            
            for (bbox, text, conf) in results:
                if conf >= 0.1:
                    texts.append(text)
                    confidences.append(conf)
            
            full_text = ' '.join(texts)
            avg_conf = sum(confidences) / len(confidences) if confidences else 0.0
            
            metadata = {'method': 'easyocr', 'blocks': len(results), 'avg_confidence': avg_conf}
            
            logger.info(f"Распознано: {len(texts)} блоков, уверенность: {avg_conf:.2%}")
            return full_text, avg_conf, metadata
            
        except Exception as e:
            logger.error(f"Ошибка распознавания: {e}")
            return f"Ошибка: {e}", 0.0, {'error': str(e)}
    
    def _format_as_table(self, results):
        """Форматирование распознанного текста как таблица"""
        if len(results) < 4:
            return None
        
        sorted_by_y = sorted(results, key=lambda x: x[0][0][1])
        
        rows = []
        current_row = []
        prev_y = sorted_by_y[0][0][0][1] if sorted_by_y else 0
        
        for bbox, text, conf in sorted_by_y:
            y_coord = bbox[0][1]
            
            if abs(y_coord - prev_y) > 20:
                if current_row:
                    current_row.sort(key=lambda x: x[0])
                    rows.append(current_row)
                current_row = []
            
            current_row.append((bbox[0][0], text, conf))
            prev_y = y_coord
        
        if current_row:
            current_row.sort(key=lambda x: x[0])
            rows.append(current_row)
        
        cols_per_row = [len(row) for row in rows]
        if max(cols_per_row) < 2:
            return None
        
        table_lines = []
        max_cols = max(cols_per_row)
        
        col_widths = [0] * max_cols
        for row in rows:
            for i, (x, text, conf) in enumerate(row):
                if i < max_cols:
                    col_widths[i] = max(col_widths[i], len(text))
        
        separator = "+" + "+".join(["-" * (w + 2) for w in col_widths]) + "+"
        table_lines.append(separator)
        
        for row_idx, row in enumerate(rows):
            cells = []
            for i in range(max_cols):
                if i < len(row):
                    text = row[i][1]
                    cells.append(f" {text.ljust(col_widths[i])} ")
                else:
                    cells.append(" " * (col_widths[i] + 2))
            
            table_lines.append("|" + "|".join(cells) + "|")
            
            if row_idx == 0:
                table_lines.append(separator)
        
        table_lines.append(separator)
        
        logger.info(f"Создана таблица: {len(rows)} строк x {max_cols} столбцов")
        return "\n".join(table_lines)
    
    def _avg_confidence(self, results):
        if not results:
            return 0.0
        confidences = [conf for bbox, text, conf in results if conf >= 0.1]
        return sum(confidences) / len(confidences) if confidences else 0.0
