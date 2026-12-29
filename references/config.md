# config.json

Đường dẫn tính từ thư mục đang đứng khi chạy lệnh. Bản chạy được: `python scripts/demo.py demo` rồi mở `demo/config.json`.

| Ô | Ý nghĩa |
|---|---|
| `title` | Chữ trên dải. Dưới 16 ký tự Latin hoặc 6 chữ Hán |
| `font`, `fsize`, `track` | File .ttf nét cọ, cỡ (128 cho Latin, 112 cho chữ Hán), khoảng cách chữ lúc cuối. Bỏ `font` thì tự tìm STXingkai rồi Brush Script trên máy |
| `work`, `out` | Thư mục tạm riêng cho từng video; file MP4 ra. Bản không nhạc thêm đuôi `-khong-nhac` |
| `audio` | Nhạc ghép vào video. Bỏ trống thì chỉ ra bản không nhạc |
| `faces` | `{"ten_file": [cx, cy, rộng]}` theo tỉ lệ ảnh, tên không có đuôi |
| `pos` | `{"ten_file": [tx, zoom]}`: đưa mặt về `tx` của ô, phóng tối thiểu `zoom`. Một ảnh dùng ở hai ô khác phía thì chép thành hai tên |
| `groups` | 4 cụm `{"panels": [trái trên, phải trên, trái dưới, phải dưới], "cut": "nguoi.png", "h": 0.88}`. `h` là chiều cao người so với khung: bán thân rộng 0.70, nửa người 0.88, toàn thân 0.98 |
| `rapid` | 25 ảnh. Toàn cảnh ở đầu, cận mặt ở cuối vì khung chỉ còn một khe; tấm cuối nên nền sáng để thành vạch |
| `clips` | 8 cảnh, xem dưới |
| `cuts`, `strong`, `cutout` | Chỉ khi cần độ dài khác: danh sách khung cắt (số đầu 274, số cuối là tổng số khung), cảnh chớp mạnh, cảnh có người trồi lên |

## Cảnh trong `clips`

Cảnh số 1, 3, 5, 7 có người tách nền trồi lên đè cảnh trước.

```json
{"src": "a.mp4", "a": 53.9, "b": 55.4, "crop": "1640:922:60:110"}
{"src": "a.mp4", "hit_at": 215.6, "crop": "1160:652:480:118"}
{"src": "a.mp4", "parts": [[200.42, 17], [201.9, null]], "hit": 17}
{"img": "x.jpg", "tx": 0.5, "z": 1.1, "dy": 0.4, "dx": -50, "move": "out", "flat": 1}
```

- `a`–`b`: đoạn ngắn hơn cảnh thì tự kéo chậm bằng nội suy khung. Đừng kéo quá 1,6 lần.
- `hit_at`: giây của khoảnh khắc trong video gốc. Cảnh chạy tốc độ thật, có giật phóng và loé nhẹ. Đổi `hit` nếu `beats.py` cho phách mạnh ở khung khác.
- `parts`: nối mẩu, ví dụ cú kết liễu rồi nhảy thẳng tới dòng chữ thông báo.
- `img`: `tx` vị trí ngang của mặt, `z` phóng, `dy` hạ tâm khung xuống dưới mặt (theo bề rộng mặt), `dx` trượt ngang, `flat` tắt tách lớp.
- `eq`: bộ lọc ffmpeg thêm, ví dụ `"eq=gamma=1.7"` cho cảnh quá tối.

## Tiếng thật

```json
"music": "nhac.mp3", "audio": "work/tron.m4a", "duck": 0.5,
"voice": [{"src": "tran.mp4", "from": 215.03, "len": 2.3, "at": 375, "gain": 2.3}]
```

`at` là khung hình bắt đầu. Để tiếng khớp hình ở cảnh `hit_at`, đặt `from = hit_at - hit/30` và `at` = khung đầu cảnh. Câu nói được tràn sang cảnh sau, không cần kéo dài cảnh. Có `faster-whisper` thì chép lời file đã trộn: máy còn đọc ra được là tiếng đủ rõ.
