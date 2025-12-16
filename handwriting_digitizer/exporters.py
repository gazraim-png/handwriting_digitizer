
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Exporter:
    def __init__(self):
        pass
    
    def export_to_txt(self, text, path, encoding='utf-8'):
        try:
            with open(path, 'w', encoding=encoding) as f:
                f.write(text)
            logger.info(f"Сохранено: {path}")
            return True
        except Exception as e:
            logger.error(f"Ошибка сохранения: {e}")
            return False
    
    def export(self, text, path, format, **kwargs):
        if format == 'txt':
            return self.export_to_txt(text, path)
        else:
            logger.warning(f"Формат {format} пока не поддерживается")
            return self.export_to_txt(text, path)
