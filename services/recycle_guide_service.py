import json


class RecycleGuideService:
    def __init__(self, client, model, label_map):
        self.client = client
        self.model = model
        self.label_map = label_map
        self.schema_fields = [
            "loai_vat_lieu",
            "chi_dan_boc_nhan",
            "kha_nang_tai_che",
            "goi_y_thung",
            "huong_dan_lam_sach",
            "goi_y_tai_su_dung",
        ]
        self.schema_example = {
            "loai_vat_lieu": "Nhựa PET (Polyethylene terephthalate) - thường dùng cho chai nước suối.",
            "chi_dan_boc_nhan": "Cần bóc nhãn và tháo nắp trước khi tái chế để tránh lẫn tạp chất.",
            "kha_nang_tai_che": "Có thể tái chế hoàn toàn nếu sạch và khô.",
            "goi_y_thung": "Bỏ vào thùng rác tái chế (màu xanh dương) hoặc mang đến điểm thu gom nhựa.",
            "huong_dan_lam_sach": "Tráng sơ bằng nước, để khô tự nhiên, không cần dùng xà phòng.",
            "goi_y_tai_su_dung": "Có thể tái sử dụng làm bình tưới cây nhỏ, chậu trồng rau mầm hoặc hộp đựng hạt giống.",
        }

    @staticmethod
    def _extract_json_block(text):
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return text[start : end + 1]
        raise ValueError("Không tìm thấy JSON hợp lệ trong phản hồi.")

    def build_prompt(self, label_short, label_long, object_hint):
        requirements = ", ".join(self.schema_fields)
        prompt = f"""
Kết quả phân loại: {label_long} - ký hiệu {label_short}.
Vật dụng được mô tả: {object_hint or "Không rõ mô tả cụ thể, hãy đưa ra ví dụ phổ biến thuộc nhóm này."}

Yêu cầu:
- Phân tích kỹ vật liệu, khả năng tái chế, hướng dẫn sơ chế.
- Trả lời DUY NHẤT bằng JSON hợp lệ với các khóa sau: {requirements}.
- Không thêm bất kỳ văn bản nào ngoài JSON. Nếu thiếu thông tin thì ghi rõ "Chưa có dữ liệu".
Ví dụ JSON:
{json.dumps(self.schema_example, ensure_ascii=False)}
"""
        return prompt

    def generate_guide(self, label_short, label_long=None, object_hint=""):
        if not self.client:
            raise ValueError("AI hướng dẫn chưa được cấu hình.")
        if label_short not in self.label_map:
            raise ValueError("Thông tin phân loại không hợp lệ.")

        label_long = label_long or self.label_map[label_short]
        prompt = self.build_prompt(label_short, label_long, object_hint.strip())

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "Bạn là chuyên gia tái chế thông minh, luôn trả lời bằng tiếng Việt chuẩn xác và thân thiện.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.4,
            max_tokens=600,
        )

        ai_content = response.choices[0].message.content.strip()

        try:
            guide = json.loads(ai_content)
        except json.JSONDecodeError:
            guide = json.loads(self._extract_json_block(ai_content))

        return guide

