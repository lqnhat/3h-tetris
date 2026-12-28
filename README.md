# 3H-TETRIS

Game xếp khối viết bằng Python, chơi trong cửa sổ trên máy tính. Người chơi đăng ký, đăng nhập, và điểm từng ván được lưu trong MySQL để xếp hạng.

Đồ án cuối kỳ môn Kỹ thuật lập trình Python, lớp IE221.G11.CN1.CNTT, nhóm 3H.

## Tính năng

- Bàn chơi 10×20 với 7 loại khối, có giữ khối (hold), khối bóng báo chỗ rơi và khung xem trước 3 khối.
- Nhạc nền và hiệu ứng âm thanh.
- Đăng ký, đăng nhập, lưu từng ván và bảng xếp hạng 10 người điểm cao nhất.

## Cài đặt và chạy

Cần Python 3.10 trở lên.

```bash
git clone https://github.com/lqnhat/3h-tetris.git
cd 3h-tetris
python3 -m venv venv              # Windows: python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Không có MySQL vẫn chơi được. Muốn đăng nhập và có bảng xếp hạng thì xem mục [Database](#database).

## Phím

Khi đang chơi:

| Phím | Chức năng |
|---|---|
| ← → hoặc A D | di chuyển |
| ↓ hoặc S | rơi nhanh |
| Space | thả thẳng xuống đáy |
| ↑, X hoặc W | xoay theo chiều kim đồng hồ |
| Z | xoay ngược chiều kim đồng hồ |
| C | giữ khối, mỗi khối một lần |
| P, Esc hoặc Q | tạm dừng |

Ở các màn hình khác:

| Màn hình | Phím |
|---|---|
| Đăng nhập | Tab chuyển ô, Enter đăng nhập, Esc thoát |
| Menu | Enter hoặc Space để chơi, ← → chọn level bắt đầu, L mở bảng xếp hạng, Q hoặc Esc thoát |
| Tạm dừng | R, P, Esc hoặc Enter để chơi tiếp, M về menu, Q thoát |
| Game over | R hoặc Enter để chơi lại, M hoặc Esc về menu, Q thoát |
| Bảng xếp hạng | Esc, B hoặc Enter để quay lại, Q thoát |

Trừ trang đăng nhập và bảng xếp hạng, lúc nào cũng có thể nhấn **T** để đổi giao diện và **N** để đổi âm thanh (đủ tiếng → không nhạc → tắt hết). Các nút trên màn hình bấm được bằng chuột.

## Tính điểm

Chỉ xoá hàng mới có điểm, và xoá càng nhiều hàng cùng lúc càng có lợi:

| Số hàng xoá cùng lúc | Điểm |
|---|---|
| 1 | 100 × level |
| 2 | 300 × level |
| 3 | 900 × level |
| 4 | 2700 × level |

Cứ xoá được 10 hàng thì lên một level (cao nhất là 20) và khối rơi nhanh hơn.

## Database

Người chơi và điểm từng ván lưu trong MySQL 8.4 chạy bằng Docker. Không có MySQL game vẫn chơi được, chỉ không có đăng nhập và bảng xếp hạng.

### Bật và tắt MySQL

```bash
docker compose up -d      # bật; lần đầu đợi khoảng 20 giây để MySQL tạo bảng
docker compose down       # tắt; dữ liệu vẫn còn
docker compose down -v    # tắt và xoá hết dữ liệu
```

MySQL chỉ mở cổng 3308 trên máy đang chạy (`127.0.0.1`).

### Chạy game với MySQL

Game chỉ dùng MySQL khi có biến môi trường `TETRIS_DB_HOST`:

```bash
TETRIS_DB_HOST=127.0.0.1 python main.py
```

Windows (PowerShell):

```powershell
$env:TETRIS_DB_HOST="127.0.0.1"; python main.py
```

| Biến môi trường | Ý nghĩa | Mặc định |
|---|---|---|
| `TETRIS_DB_HOST` | địa chỉ MySQL; không đặt thì game không dùng database | (không có) |
| `TETRIS_DB_PORT` | cổng | `3308` |
| `TETRIS_DB_USER` | tên đăng nhập MySQL | `tetris` |
| `TETRIS_DB_PASSWORD` | mật khẩu MySQL | `tetris` |
| `TETRIS_DB_NAME` | tên database | `tetris` |

Muốn đổi mật khẩu MySQL: chép `.env.example` thành `.env` và sửa trước lần bật đầu tiên, rồi khi chạy game đặt thêm `TETRIS_DB_PASSWORD` cho khớp. File `.env` không được đưa lên git.

### Các bảng

| Bảng | Cột |
|---|---|
| `players` | `id`, `name` (không trùng, tối đa 20 ký tự), `password_hash`, `created_at` |
| `games` | `id`, `player`, `score`, `lines_cleared`, `level`, `played_at` |

Hai bảng được tạo bởi `database/init.sql` khi MySQL bật lần đầu. Mật khẩu người chơi không lưu dạng chữ: cột `password_hash` chỉ chứa `muối$mã băm` (PBKDF2-SHA256, 100.000 vòng, mỗi người một muối riêng).

Xem và xoá dữ liệu:

```bash
docker compose exec mysql mysql --default-character-set=utf8mb4 -utetris -ptetris tetris -e "SELECT * FROM games"
docker compose exec mysql mysql -utetris -ptetris tetris -e "DELETE FROM games; DELETE FROM players"
```

### Khi không có MySQL

| Trường hợp | Game làm gì |
|---|---|
| Không đặt `TETRIS_DB_HOST` | bỏ qua trang đăng nhập, lưu điểm cao nhất vào file `~/.3h-tetris_best.json` |
| Có đặt nhưng MySQL chưa bật hoặc sai mật khẩu | in một dòng báo lỗi ra cửa sổ dòng lệnh, rồi chạy như trường hợp trên |
| MySQL tắt giữa lúc đang chơi | ván đang chơi không bị dừng; điểm cao nhất được ghi vào file |

Game chỉ thử kết nối lại khi mở lần sau. Menu luôn ghi đang lưu ở đâu: `Saved in MySQL` hoặc `No database: saving to a file`.

## Nhóm 3H

| Thành viên | Phụ trách |
|---|---|
| Lê Quang Nhật | review code, theo dõi tiến độ, slide, báo cáo |
| Dương Hoà Long | khung chương trình, tích hợp |
| Hoàng Xuân Phong | luật chơi |
| Lê Hưng Phát | giao diện, phím bấm, hiệu ứng, âm thanh |
| Nguyễn Văn Hùng | database |

## Nguồn

- Thư viện: [pygame-ce](https://github.com/pygame-community/pygame-ce) và [PyMySQL](https://github.com/PyMySQL/PyMySQL).
