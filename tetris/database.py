"""Người chơi, điểm của từng ván và bảng xếp hạng.

Có MySQL thì người chơi nằm trong bảng `players`, mỗi ván là một dòng trong bảng `games`
(tạo bởi database/init.sql, hoặc bởi setup() nếu volume MySQL tạo từ trước khi có bảng).
Không có MySQL thì chỉ lưu điểm cao nhất vào file ~/.3h-tetris_best.json, để game không bao giờ dừng vì lỗi lưu.

Game tìm MySQL qua biến môi trường:
    TETRIS_DB_HOST (không đặt = không dùng database), TETRIS_DB_PORT, TETRIS_DB_USER,
    TETRIS_DB_PASSWORD, TETRIS_DB_NAME
"""

import hashlib
import json
import os

try:
    import pymysql
except ImportError:
    pymysql = None

PATH = os.path.join(os.path.expanduser('~'), '.3h-tetris_best.json')
db_ok = True


def using_database():
    return db_ok and pymysql is not None and bool(os.environ.get('TETRIS_DB_HOST'))


def run_sql(sql, args=()):
    """Chạy một câu SQL, trả về các dòng kết quả; None nếu không dùng được MySQL."""
    global db_ok
    if not using_database():
        return None
    try:
        conn = pymysql.connect(host=os.environ['TETRIS_DB_HOST'],
                               port=int(os.environ.get('TETRIS_DB_PORT', 3308)),
                               user=os.environ.get('TETRIS_DB_USER', 'tetris'),
                               password=os.environ.get('TETRIS_DB_PASSWORD', 'tetris'),
                               database=os.environ.get('TETRIS_DB_NAME', 'tetris'),
                               charset='utf8mb4', autocommit=True, connect_timeout=2)
        with conn, conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()
    except Exception as error:
        print('Không dùng được MySQL, chuyển sang lưu file:', error)
        db_ok = False
        return None


def setup():
    """Tạo bảng nếu chưa có. Gọi một lần khi mở game."""
    run_sql("""CREATE TABLE IF NOT EXISTS players (
                   id INT AUTO_INCREMENT PRIMARY KEY,
                   name VARCHAR(20) NOT NULL UNIQUE,
                   password_hash VARCHAR(100) NOT NULL,
                   created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
               ) DEFAULT CHARSET = utf8mb4""")


def hash_password(password, salt=None):
    """Không bao giờ lưu mật khẩu thật: lưu 'muối$mã băm' (PBKDF2-SHA256)."""
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100_000).hex()
    return f'{salt}${digest}'


def register(name, password):
    """Tạo người chơi mới. Trả về (thành công?, thông báo)."""
    name = name.strip()
    if not using_database():
        return False, 'No database connection'
    if not 1 <= len(name) <= 20:
        return False, 'Name must be 1 to 20 characters'
    if len(password) < 4:
        return False, 'Password must be at least 4 characters'
    if run_sql('SELECT id FROM players WHERE name = %s', (name,)):
        return False, 'This name is taken'
    if run_sql('INSERT INTO players (name, password_hash) VALUES (%s, %s)', (name, hash_password(password))) is None:
        return False, 'No database connection'
    return True, f'Welcome, {name}!'


def login(name, password):
    """Kiểm tra tên và mật khẩu. Trả về (thành công?, thông báo)."""
    name = name.strip()
    if not using_database():
        return False, 'No database connection'
    rows = run_sql('SELECT password_hash FROM players WHERE name = %s', (name,))
    if not rows:
        return False, 'Wrong name or password'
    salt = rows[0][0].split('$')[0]
    if hash_password(password, salt) != rows[0][0]:
        return False, 'Wrong name or password'
    return True, f'Welcome back, {name}!'


def load_best(player=None):
    """Điểm cao nhất của một người chơi (hoặc của mọi người nếu không ghi tên)."""
    if player:
        rows = run_sql('SELECT MAX(score) FROM games WHERE player = %s', (player,))
    else:
        rows = run_sql('SELECT MAX(score) FROM games')
    if rows is not None:
        return rows[0][0] or 0
    try:
        with open(PATH, encoding='utf-8') as f:
            return max(0, int(json.load(f).get('best', 0)))
    except (OSError, ValueError, AttributeError, TypeError, OverflowError):
        return 0


def save_game(score, lines, level, player='Player'):
    """Lưu một ván vào MySQL; nếu không được thì giữ điểm cao nhất trong file."""
    sql = 'INSERT INTO games (player, score, lines_cleared, level) VALUES (%s, %s, %s, %s)'
    if run_sql(sql, (player[:20], score, lines, level)) is None:
        save_best(score)


def ranking(limit=10):
    """Bảng xếp hạng: mỗi người một dòng (tên, điểm cao nhất, số ván đã chơi)."""
    return run_sql('SELECT player, MAX(score) AS best, COUNT(*) FROM games '
                   'GROUP BY player ORDER BY best DESC LIMIT %s', (limit,)) or []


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
