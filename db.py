import mysql.connector


def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",          # đổi thành user MySQL của bạn
        password="23102005",  # đổi thành password MySQL của bạn
        database="eco_history",
        port=3306
    )


def save_history(filename, label_short, label_long, confidence):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = """
            INSERT INTO history (image_filename, label_short, label_long, confidence)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(sql, (filename, label_short, label_long, confidence))
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def get_history():
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT image_filename, label_short, label_long, confidence, timestamp
            FROM history
            ORDER BY timestamp DESC
        """)
        result = cursor.fetchall()
        return result
    finally:
        cursor.close()
        conn.close()


def create_user(full_name, email, password_hash):
    """Tạo user mới và trả về id."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = """
            INSERT INTO users (full_name, email, password_hash)
            VALUES (%s, %s, %s)
        """
        cursor.execute(sql, (full_name, email, password_hash))
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        conn.close()


def get_user_by_email(email):
    """Lấy user theo email, trả về dict hoặc None."""
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, full_name, email, password_hash, created_at FROM users WHERE email = %s",
            (email,)
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def get_user_by_id(user_id):
    """Lấy user theo id, phục vụ session."""
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, full_name, email, password_hash, created_at FROM users WHERE id = %s",
            (user_id,)
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def get_quick_stats():
    """Lấy thống kê nhanh cho dashboard."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT
                SUM(CASE WHEN DATE(timestamp) = CURDATE() THEN 1 ELSE 0 END) AS today_total,
                SUM(
                    CASE
                        WHEN DATE_FORMAT(timestamp, '%%Y-%%m') = DATE_FORMAT(CURDATE(), '%%Y-%%m')
                        THEN 1 ELSE 0
                    END
                ) AS month_total
            FROM history
            """
        )
        totals = cursor.fetchone() or {}

        cursor.execute(
            """
            SELECT
                label_short,
                SUM(CASE WHEN DATE(timestamp) = CURDATE() THEN 1 ELSE 0 END) AS today_count,
                SUM(
                    CASE
                        WHEN DATE_FORMAT(timestamp, '%%Y-%%m') = DATE_FORMAT(CURDATE(), '%%Y-%%m')
                        THEN 1 ELSE 0
                    END
                ) AS month_count,
                COUNT(*) AS total_count
            FROM history
            GROUP BY label_short
            """
        )
        distribution = cursor.fetchall() or []

        return {
            "today_total": int(totals.get("today_total") or 0),
            "month_total": int(totals.get("month_total") or 0),
            "distribution": distribution,
        }
    finally:
        cursor.close()
        conn.close()
