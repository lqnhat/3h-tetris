"""Kết nối MySQL và lưu điểm cao nhất.

Có MySQL thì dữ liệu nằm trong hai bảng `players` và `games` (tạo bởi database/init.sql).
Không có MySQL thì chỉ lưu điểm cao nhất vào file ~/.terris_best.json, để game không bao giờ dừng vì lỗi lưu.

Game tìm MySQL qua biến môi trường:
    TERRIS_DB_HOST (không đặt = không dùng database), TERRIS_DB_PORT, TERRIS_DB_USER,
    TERRIS_DB_PASSWORD, TERRIS_DB_NAME
"""

import json
import os

try:
    import pymysql
except ImportError:
    pymysql = None

PATH = os.path.join(os.path.expanduser('~'), '.terris_best.json')
db_ok = True


def using_database():
    return db_ok and pymysql is not None and bool(os.environ.get('TERRIS_DB_HOST'))


def run_sql(sql, args=()):
    """Chạy một câu SQL, trả về các dòng kết quả; None nếu không dùng được MySQL."""
    global db_ok
    if not using_database():
        return None
    try:
        conn = pymysql.connect(host=os.environ['TERRIS_DB_HOST'],
                               port=int(os.environ.get('TERRIS_DB_PORT', 3306)),
                               user=os.environ.get('TERRIS_DB_USER', 'terris'),
                               password=os.environ.get('TERRIS_DB_PASSWORD', 'terris'),
                               database=os.environ.get('TERRIS_DB_NAME', 'terris'),
                               charset='utf8mb4', autocommit=True, connect_timeout=2)
        with conn, conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()
    except Exception as error:
        print('Không dùng được MySQL, chuyển sang lưu file:', error)
        db_ok = False
        return None


def load_best():
    """Điểm cao nhất: hỏi MySQL trước, không có thì đọc file."""
    rows = run_sql('SELECT MAX(score) FROM games')
    if rows is not None:
        return rows[0][0] or 0
    try:
        with open(PATH, encoding='utf-8') as f:
            return max(0, int(json.load(f).get('best', 0)))
    except (OSError, ValueError, AttributeError, TypeError, OverflowError):
        return 0


def save_best(score):
    """Ghi điểm cao nhất vào file (khi không có MySQL)."""
    try:
        with open(PATH, encoding='utf-8') as f:
            if score <= int(json.load(f).get('best', 0)):
                return
    except (OSError, ValueError, AttributeError, TypeError, OverflowError):
        pass
    try:
        with open(PATH + '.tmp', 'w', encoding='utf-8') as f:
            json.dump({'best': score}, f)
        os.replace(PATH + '.tmp', PATH)
    except OSError:
        pass
