from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    url_for,
    flash,
    session,
)
import tensorflow as tf
import os
from functools import wraps
from db import get_user_by_id
from openai import OpenAI
from dotenv import load_dotenv
from services.history_service import HistoryService
from services.stats_service import StatsService
from services.prediction_service import PredictionService
from services.chat_service import ChatService
from services.recycle_guide_service import RecycleGuideService
from services.auth_service import AuthService

# Load biến môi trường từ file .env
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "eco-secret-key")

# Thư mục lưu ảnh upload / capture
UPLOAD_FOLDER = os.path.join("static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# 🔹 Khởi tạo OpenRouter client
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-3.5-turbo")  # Mặc định dùng gpt-3.5-turbo qua OpenRouter
openrouter_client = None
if OPENROUTER_API_KEY:
    try:
        openrouter_client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY,
        )
        print(f"OpenRouter client đã được khởi tạo thành công! Model: {OPENROUTER_MODEL}")
    except Exception as e:
        print(f"Lỗi khởi tạo OpenRouter client: {e}")
else:
    print("⚠️ Cảnh báo: OPENROUTER_API_KEY chưa được cấu hình trong file .env")

# 🔹 Tải mô hình đã huấn luyện
try:
    tf.get_logger().setLevel('ERROR')
    model = tf.keras.models.load_model("model_OR.h5")
    print("Mô hình đã được tải thành công!")
except Exception as e:
    print(f"LỖI: Không thể tải mô hình 'model_OR.h5'. Lỗi: {e}")
    model = None

# 🔹 Danh sách nhãn
labels_long = ["O (Hữu cơ)", "R (Tái chế)"]
labels_short = ["O", "R"]
label_map = dict(zip(labels_short, labels_long))

history_service = HistoryService()
stats_service = StatsService(labels_short)
auth_service = AuthService()
prediction_service = PredictionService(
    model=model,
    upload_folder=UPLOAD_FOLDER,
    labels_long=labels_long,
    labels_short=labels_short,
    history_service=history_service,
)
chat_service = ChatService(openrouter_client, OPENROUTER_MODEL)
recycle_guide_service = RecycleGuideService(openrouter_client, OPENROUTER_MODEL, label_map)


def get_logged_in_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    try:
        return get_user_by_id(user_id)
    except Exception as exc:
        print(f"Không thể lấy thông tin user: {exc}")
        return None


def login_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Vui lòng đăng nhập để tiếp tục trải nghiệm EcoMind.", "warning")
            return redirect(url_for("login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapper


@app.context_processor
def inject_user():
    return {"current_user": get_logged_in_user()}


def extract_json_block(text):
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    raise ValueError("Không tìm thấy JSON hợp lệ trong phản hồi.")

# 🔹 Hàm dự đoán
def predict_image(img):
    if model is None:
        raise Exception("Mô hình chưa được tải!")

    IMG_SIZE = (150, 150)
    img = img.resize(IMG_SIZE)
    img_array = image.img_to_array(img.convert("RGB")) / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    prediction = model.predict(img_array, verbose=0)

    raw_confidence = float(prediction[0][0])
    if raw_confidence > 0.5:
        label_index = 1  # R
        confidence_percent = raw_confidence * 100
    else:
        label_index = 0  # O
        confidence_percent = (1 - raw_confidence) * 100

    return labels_long[label_index], labels_short[label_index], confidence_percent

# 🔹 Trang chủ
@app.route("/")
@login_required
def home():
    stats_context, chart_spec = None, None
    try:
        stats_context, chart_spec = stats_service.prepare_dashboard_stats()
    except Exception as exc:
        print(f"Lỗi lấy thống kê: {exc}")
    return render_template("index.html", stats=stats_context, chart_spec=chart_spec)


# 🔹 Xem lịch sử
@app.route("/history")
@login_required
def history():
    try:
        records = history_service.fetch_history()
        return render_template("history.html", records=records)
    except Exception as e:
        print(f"Lỗi khi tải lịch sử: {e}")
        return render_template("history.html", records=[])

# 🔹 API dự đoán
@app.route("/predict", methods=["POST"])
def predict():
    if model is None:
        return jsonify({"error": "Mô hình không khả dụng"}), 500

    if not session.get("user_id"):
        return jsonify({"error": "Vui lòng đăng nhập để sử dụng tính năng này."}), 401

    file = request.files.get("file")
    if not file:
        return jsonify({"error": "Không có file ảnh"}), 400

    try:
        result = prediction_service.classify_file(file)
        return jsonify(
            {
                "label_long": result["label_long"],
                "label_short": result["label_short"],
                "confidence": f"{result['confidence']:.2f}",
            }
        )

    except Exception as e:
        print(f"Lỗi dự đoán: {e}")
        return jsonify({"error": "Lỗi xử lý ảnh"}), 500

# 🔹 API Chatbot
@app.route("/chat", methods=["POST"])
def chat():
    if not session.get("user_id"):
        return jsonify({"error": "Vui lòng đăng nhập để trò chuyện với chatbot."}), 401

    if not openrouter_client:
        return jsonify({"error": "Chatbot chưa được cấu hình. Vui lòng thêm OPENROUTER_API_KEY vào file .env"}), 503
    
    data = request.get_json()
    user_message = data.get("message", "").strip()
    
    if not user_message:
        return jsonify({"error": "Tin nhắn không được để trống"}), 400
    
    try:
        system_prompt = """Bạn là một trợ lý AI thân thiện và chuyên về môi trường, phân loại rác thải và bảo vệ môi trường. 
Bạn giúp người dùng hiểu về:
- Cách phân loại rác thải (rác hữu cơ O và rác tái chế R)
- Cách xử lý và tái chế rác đúng cách
- Tác động của rác thải đến môi trường
- Các mẹo giảm thiểu rác thải
- Cách ủ phân từ rác hữu cơ

Hãy trả lời bằng tiếng Việt một cách dễ hiểu, thân thiện và khuyến khích người dùng bảo vệ môi trường."""
        
        bot_message = chat_service.send_message(system_prompt, user_message)
        
        return jsonify({"message": bot_message, "success": True})
        
    except Exception as e:
        error_msg = str(e)
        print(f"Lỗi khi gọi OpenRouter API: {e}")
        
        # Xử lý các lỗi phổ biến
        if "429" in error_msg or "quota" in error_msg.lower() or "insufficient_quota" in error_msg.lower():
            return jsonify({"error": "Đã vượt quá hạn mức API. Vui lòng kiểm tra tài khoản OpenRouter hoặc thử lại sau."}), 429
        elif "401" in error_msg or "unauthorized" in error_msg.lower():
            return jsonify({"error": "API key không hợp lệ. Vui lòng kiểm tra OPENROUTER_API_KEY trong file .env"}), 401
        else:
            return jsonify({"error": f"Lỗi khi xử lý tin nhắn: {error_msg}"}), 500


@app.route("/recycle-guide", methods=["POST"])
def recycle_guide():
    if not session.get("user_id"):
        return jsonify({"error": "Vui lòng đăng nhập để nhận gợi ý tái chế."}), 401

    if not openrouter_client:
        return jsonify({"error": "AI hướng dẫn chưa được cấu hình. Vui lòng thêm OPENROUTER_API_KEY."}), 503

    data = request.get_json() or {}
    label_short = data.get("label_short")
    object_hint = (data.get("object_hint") or "").strip()

    if label_short not in label_map:
        return jsonify({"error": "Thông tin phân loại không hợp lệ."}), 400

    try:
        guide = recycle_guide_service.generate_guide(
            label_short=label_short,
            label_long=data.get("label_long"),
            object_hint=object_hint,
        )
        return jsonify({"guide": guide})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        print(f"Lỗi tạo hướng dẫn tái chế: {exc}")
        return jsonify({"error": "AI chưa thể tạo hướng dẫn. Vui lòng thử lại sau."}), 500

@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("home"))

    form_data = {}
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        form_data = {"full_name": full_name, "email": email}

        success, message, user_id = auth_service.register(full_name, email, password, confirm_password)
        flash(message, "success" if success else "error")

        if success:
            session["user_id"] = user_id
            return redirect(url_for("home"))

    return render_template("register.html", form_data=form_data)


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("home"))

    form_data = {}
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        form_data = {"email": email}

        success, message, user = auth_service.login(email, password)
        flash(message, "success" if success else "error")

        if success:
            session["user_id"] = user["id"]
            next_url = request.args.get("next")
            return redirect(next_url or url_for("home"))

    return render_template("login.html", form_data=form_data)


@app.route("/logout")
def logout():
    session.clear()
    flash("Bạn đã đăng xuất khỏi EcoMind.", "info")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
