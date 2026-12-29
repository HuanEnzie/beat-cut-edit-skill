---
name: beat-cut-edit
description: Dựng video edit cắt theo nhịp nhạc dài 18 giây, ngang 1920x1080, kiểu fan edit idol / cầu thủ / tuyển thủ - 4 cụm ảnh có người tách nền đứng giữa 4 ô rồi gập 3D, loạt ảnh chớp với khung khép dần thành vạch, dải chữ nét cọ kiểu "Video by ...", rồi 8 cảnh có người trồi lên đè cảnh trước và chớp sáng; pha hạ gục, bàn thắng rơi đúng phách. Xuất MP4 bằng Python + OpenCV + ffmpeg từ một file config.json. Dùng khi người dùng muốn "làm video edit như video này", "fan edit", "edit theo nhịp", "video highlight cầu thủ / tuyển thủ", "video cắt theo beat", "video giới thiệu bản thân kiểu idol", "ghép ảnh và clip thành edit", hoặc đưa một loạt ảnh, vài clip và muốn ra video ngắn chất chơi - kể cả khi không gọi tên skill.
---

# beat-cut-edit

Một file `config.json` mô tả ảnh, clip và chữ. `prep.py` cắt cảnh, `build.py` vẽ từng khung bằng OpenCV rồi ghép MP4. Khung thời gian cố định, nên thay người chỉ là thay config.

| Khung (30 fps) | Phần | Cần |
|---|---|---|
| 0–128 | 4 cụm, mỗi cụm 1 người tách nền + 4 ô mở lần lượt, cuối cụm gập 3D | 4 × (1 + 4) = 20 ảnh |
| 130–204 | Ảnh chớp, 3 khung một tấm, khung khép dần thành vạch | 25 tấm, lấy lại từ trên |
| 205–273 | Dải chữ: chữ mờ và giãn, vạch sáng loang thành dải, chữ khép dần | `title` |
| 274–539 | 8 cảnh, cắt ở 274, 307, 342, 375, 410, 444, 479, 513 | 8 clip hoặc ảnh |

## Cần có

Python 3.10+ với `opencv-python numpy pillow onnxruntime`, `ffmpeg` trong PATH, mô hình tách nền `u2net_human_seg.onnx` (chạy `matte.py`, thiếu thì nó in chỗ tải). Windows đặt `PYTHONUTF8=1`. Kiểm tra máy bằng bộ mẫu tự vẽ: `python scripts/demo.py demo`, rồi làm theo dòng hướng dẫn đầu file đó.

## Quy trình

1. **Xem video gốc nếu người dùng đưa.** Quét bằng `frames.py`, nhạc bằng `beats.py`. Khung thời gian ở đây hợp với nhạc khoảng 108 BPM (mỗi cảnh ~1,1 giây, 4 nhịp nhỏ). Nhạc khác nhịp thì đổi `cuts`.
2. **Gom nguồn** theo [references/nguon.md](references/nguon.md). Đọc file này trước khi tạo hoặc tải ảnh người thật.
3. **Đọc tâm mặt**: `grid.py ra.jpg anh*.jpg` cho tờ ảnh có vạch 10%, điền `faces`: `[cx, cy, rộng]` theo tỉ lệ ảnh.
4. **Tách nền** 4 người đứng giữa: `matte.py vao.jpg ra.png`. Ghép lên nền màu lạ để soát mép tóc, tay bị mất, mảng nền dính vào.
5. **Tìm cảnh**: quét thô `frames.py ra.jpg v.mp4 0 600 0.2`, dò điểm cắt `shots.py ra.jpg v.mp4:53:8 ...`, soi pha mấu chốt `frames.py ra.jpg v.mp4 213 3.4 10`.
6. **Viết config** theo [references/config.md](references/config.md). Nhiều video cùng bộ thì viết một file Python sinh ra các config, ghi file bằng UTF-8.
7. **Chuẩn bị và soát**: `prep.py config.json`, rồi `build.py config.json --stills 28,58,92,124,131,150,176,240,272,290,324,360,392,430,461,500,530`. Mở `work/.../stills.jpg` và nhìn thật kỹ trước khi xuất.
8. **Tiếng thật** (bình luận, khán giả) nếu có: `mix.py config.json`.
9. **Xuất** `build.py config.json` (khoảng 1 phút, chạy nền). Kiểm bằng `ffprobe` (540 khung, 18 giây) và một tờ ảnh cả phim. Bạn không nghe được: nhắc người dùng nghe lại.

## Điều người dùng thật đã sửa

- **Đổi góc máy từng tấm.** 20 ảnh chính diện bị chê "có mỗi một góc". Trong một cụm phải có: nghiêng, 3/4, từ dưới lên, từ trên xuống, qua vai, cận mắt, toàn cảnh.
- **Mỗi cụm một màu áo** (đội, giai đoạn, bối cảnh). Trộn áo trong một cụm nhìn rối.
- **Highlight chỉ lấy đúng khoảnh khắc**: mạng hạ gục, bàn thắng, tường vừa bung. Không chạy cả pha 6 giây, sẽ mất nhịp. Dùng `hit_at`, cú mấu chốt rơi vào khung 17.
- **Nửa sau phải có chuyển động thật.** Ảnh tĩnh có hiệu ứng máy quay chỉ để lấp chỗ thiếu.
- **Dải chữ sống nhờ chữ khép dần**, không phải nhờ font. Chữ Latin và chữ Hán đều chạy được.

## Lỗi hay gặp

| Thấy | Do | Sửa |
|---|---|---|
| Mặt ở ô trái bị người đứng giữa che | Mặt nằm giữa ảnh | `pos`: ô trái `[0.34, 1.05]`, ô phải `[0.67, 1.05]` |
| Mất trán hoặc mắt ở ảnh cận | `faces` ghi bề rộng quá lớn hoặc `dy` lớn | Ghi rộng 0.1, `dy` 0.1–0.4 |
| Người trồi lên dính mảng nền | Khung đầu cảnh 1, 3, 5, 7 có nền rối, nhiều người | Đổi thứ tự cảnh, để cảnh một người rõ ở số lẻ |
| Khung đầu là cảnh khác | `a` nằm sát điểm cắt | `shots.py`, lùi vào 0,1 giây |
| Logo, bảng điểm, thanh máu lọt vào | Quên cắt khung | `crop` 16:9 quanh chủ thể |
| Người bị bóng đôi | Ảnh tĩnh có nhiều người, tách nền ôm cả nhóm | `"flat": 1` |
| Hai đầu áo cụt thẳng ở người đứng giữa | Ảnh gốc cắt sát vai | Làm mềm mép alpha 5% hoặc đổi ảnh |
| Tờ `stills.jpg` không đổi | Lệnh trước lỗi, đang xem file cũ | Xoá file rồi chạy lại, xem mã thoát |
