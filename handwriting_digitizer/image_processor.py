import cv2
import numpy as np
import logging
from PIL import Image

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ImageProcessor:
    def __init__(self, preprocessing_level='medium'):
        self.preprocessing_level = preprocessing_level

    def load_image(self, path: str) -> np.ndarray:
        """Загрузка изображения с поддержкой кириллицы"""
        try:
            img = Image.open(path).convert("RGB")
            return np.array(img)
        except Exception as e:
            logger.error(f"Ошибка загрузки изображения: {e}")
            raise

    def preprocess(self, img: np.ndarray) -> np.ndarray:
        """Выбор уровня предобработки"""
        if self.preprocessing_level == 'low':
            return self._basic(img)
        elif self.preprocessing_level == 'high':
            return self._advanced(img)
        return self._medium(img)

    def _basic(self, img: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        return gray

    def _medium(self, img: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        enhanced = cv2.equalizeHist(gray)
        denoised = cv2.fastNlMeansDenoising(enhanced, None, 10, 7, 21)

        _, binary = cv2.threshold(
            denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )
        return binary

    def _advanced(self, img: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)

        binary = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11,
            2
        )
        return binary
