# Hướng dẫn cấu hình Chatbot OpenRouter

## Bước 1: Tạo file .env

Tạo file `.env` trong thư mục gốc của dự án với nội dung:

```
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=openai/gpt-3.5-turbo
```

## Bước 2: Lấy OpenRouter API Key

1. Truy cập: https://openrouter.ai/keys
2. Đăng nhập hoặc tạo tài khoản OpenRouter
3. Tạo API key mới
4. Copy và paste vào file `.env` thay thế `your_openrouter_api_key_here`

## Bước 3: Chọn Model (Tùy chọn)

Bạn có thể chọn model khác trong file `.env` bằng cách thay đổi `OPENROUTER_MODEL`. Một số model phổ biến:

- `openai/gpt-3.5-turbo` - GPT-3.5 Turbo (mặc định, có phí)
- `google/gemini-pro` - Google Gemini Pro (có phí)
- `meta-llama/llama-3.2-3b-instruct:free` - Llama 3.2 3B (miễn phí)
- `mistralai/mistral-7b-instruct:free` - Mistral 7B (miễn phí)
- `google/gemini-flash-1.5:free` - Gemini Flash 1.5 (miễn phí)

Xem danh sách đầy đủ tại: https://openrouter.ai/models

## Bước 4: Chạy ứng dụng

Sau khi cấu hình xong, khởi động lại ứng dụng:

```bash
python app.py
```

## Sử dụng Chatbot

- Click vào nút 💬 ở góc dưới bên phải màn hình để mở chatbot
- Nhập câu hỏi và nhấn Enter hoặc click nút "Gửi"
- Chatbot sẽ trả lời các câu hỏi về:
  - Phân loại rác thải (O - Hữu cơ, R - Tái chế)
  - Cách xử lý và tái chế rác
  - Bảo vệ môi trường
  - Các mẹo giảm thiểu rác thải

## Lưu ý

- File `.env` không nên được commit lên Git (đã có trong .gitignore)
- Giữ bí mật API key của bạn
- OpenRouter có nhiều model miễn phí, bạn có thể sử dụng mà không cần thanh toán
- Một số model có phí, vui lòng kiểm tra giá tại https://openrouter.ai/models
- Nếu gặp lỗi quota, hãy thử đổi sang model miễn phí

