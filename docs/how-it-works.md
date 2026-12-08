# Cách hoạt động

## Captcha này hoạt động thế nào

Người dùng thấy một khung ảnh toàn nhiễu và một "kính soi" trượt ngang. Trượt đúng vị trí thì một hình ẩn hiện ra, sau đó bấm vào icon tương ứng.

| Chế độ | Số icon đáp án | Dấu ✕ giả |
| --- | --- | --- |
| `chat_spoiler` (medium) | 6 | Không |
| `chat_spoiler_hard` (hard) | 8 | Có |

Ngoài phần tương tác, client còn phải giải một bài proof-of-work SHA-256.

## Điểm yếu

Server gửi **cả hai lớp ảnh** về client:

- `prompt_image`: ảnh nền nhiễu, 240×104.
- `lens_image`: mặt nạ của kính soi, 96×104, một nửa số pixel đặc và một nửa trong suốt.

Đây là *visual cryptography* hai mảnh. Chỉ tại đúng một offset, phép `nền XOR mặt nạ` làm nhiễu triệt tiêu và để lộ silhouette. Cả thảy chỉ có `240 - 96 + 1 = 145` offset, nên máy thử hết được ngay, không cần "trượt và nhìn".

## Cách solver giải

1. **Tìm offset:** với mỗi offset, XOR hai lớp rồi đo tỉ lệ pixel kề nhau giống nhau. Offset đúng đạt khoảng 0.98, offset sai khoảng 0.80–0.85. Ngưỡng đang dùng là 0.93.
2. **Chuẩn hoá hình:** cắt sát silhouette, đệm thành hình vuông (giữ tỉ lệ), thu về 32×32.
3. **Khớp icon:** bỏ viền tối của từng icon đáp án, thử xoay từ -15° đến +15°, chọn cặp có IoU cao nhất.
4. **Loại dấu ✕ giả:** dấu ✕ cũng giải ra sạch, nhưng không khớp tốt với icon nào nên tự bị loại.
5. **Giải PoW** và gửi đáp án.

Phần tính toán thường mất dưới 0.2 giây.
