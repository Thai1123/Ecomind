from db import save_history, get_history


class HistoryService:
    """Quản lý lưu và truy xuất lịch sử phân loại."""

    def save_record(self, filename, label_short, label_long, confidence):
        save_history(filename, label_short, label_long, confidence)

    def fetch_history(self):
        return get_history()

