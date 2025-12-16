import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TextCorrector:
    def __init__(self, languages=['ru', 'en']):
        self.languages = languages
        logger.info("TextCorrector инициализирован")
    
    def correct_text(self, text, auto_correct=False):
        return text
    
    def find_errors(self, text):
        return []
