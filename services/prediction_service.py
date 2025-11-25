import io
import os
from datetime import datetime

import numpy as np
from PIL import Image
from tensorflow.keras.preprocessing import image as keras_image


class PredictionService:
    def __init__(self, model, upload_folder, labels_long, labels_short, history_service):
        self.model = model
        self.upload_folder = upload_folder
        self.labels_long = labels_long
        self.labels_short = labels_short
        self.history_service = history_service

    def _predict_image(self, img):
        if self.model is None:
            raise ValueError("Mô hình chưa được tải!")

        img_size = (150, 150)
        img = img.resize(img_size)
        img_array = keras_image.img_to_array(img.convert("RGB")) / 255.0
        img_array = np.expand_dims(img_array, axis=0)
        prediction = self.model.predict(img_array, verbose=0)

        raw_confidence = float(prediction[0][0])
        if raw_confidence > 0.5:
            label_index = 1  # R
            confidence_percent = raw_confidence * 100
        else:
            label_index = 0  # O
            confidence_percent = (1 - raw_confidence) * 100

        return (
            self.labels_long[label_index],
            self.labels_short[label_index],
            confidence_percent,
        )

    def classify_file(self, file_storage):
        if self.model is None:
            raise ValueError("Mô hình không khả dụng")

        file_bytes = file_storage.read()
        img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
        label_long, label_short, confidence = self._predict_image(img)

        filename = (
            file_storage.filename
            if file_storage.filename
            else f"capture_{datetime.now().strftime('%Y%m%d%H%M%S')}.jpg"
        )
        save_path = os.path.join(self.upload_folder, filename)
        img.save(save_path)

        try:
            self.history_service.save_record(filename, label_short, label_long, confidence)
        except Exception as exc:
            print(f"Lỗi lưu lịch sử: {exc}")

        return {
            "label_long": label_long,
            "label_short": label_short,
            "confidence": confidence,
            "filename": filename,
        }

