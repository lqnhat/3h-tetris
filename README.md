# CUSSES

Game xếp khối viết bằng Python, chơi trong cửa sổ trên máy tính. Người chơi đăng ký, đăng nhập, và điểm từng ván được lưu trong MySQL để xếp hạng.

Đồ án cuối kỳ môn Kỹ thuật lập trình Python, lớp IE221.G11.CN1.CNTT, nhóm 3H.

## Tính năng

- Bàn chơi 10×20 với 7 loại khối, có giữ khối (hold), khối bóng báo chỗ rơi và khung xem trước 3 khối.
- Nhạc nền và hiệu ứng âm thanh.
- Đăng ký, đăng nhập, lưu từng ván và bảng xếp hạng 10 người điểm cao nhất.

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
