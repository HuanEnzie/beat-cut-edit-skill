# beat-cut-edit

Skill cho [Claude Code](https://claude.com/claude-code) (và agent nào đọc được `SKILL.md`): dựng **video edit cắt theo nhịp dài 18 giây**, 1920×1080, kiểu fan edit idol, cầu thủ, tuyển thủ. Bạn đưa 20 ảnh, 8 clip và một bản nhạc; mọi thứ nằm trong một file `config.json`.

![Phim mẫu, nhân vật vẽ bằng mã](docs/demo.gif)

*Phim mẫu ở trên do `scripts/demo.py` tự vẽ, không dùng ảnh hay nhạc của ai.*

| Giây | Phần |
|---|---|
| 0–4,3 | 4 cụm ảnh: người tách nền đứng giữa, 4 ô mở lần lượt, cả cụm gập 3D |
| 4,3–6,8 | 25 ảnh chớp, khung khép dần thành một vạch |
| 6,8–9,1 | Dải chữ nét cọ, chữ giãn rồi khép dần |
| 9,1–18 | 8 cảnh, người của cảnh sau trồi lên đè cảnh trước rồi chớp sáng. Bàn thắng, pha hạ gục rơi đúng phách |

## Cài đặt

```bash
git clone https://github.com/HuanEnzie/beat-cut-edit-skill.git ~/.claude/skills/beat-cut-edit
pip install -r ~/.claude/skills/beat-cut-edit/requirements.txt
```

Trên Windows (PowerShell):

```powershell
git clone https://github.com/HuanEnzie/beat-cut-edit-skill.git "$HOME\.claude\skills\beat-cut-edit"
```

Máy cần Python 3.10+, ffmpeg, và mô hình tách nền [u2net_human_seg.onnx](https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx) (176 MB) đặt trong `~/.u2net/`.

Rồi nói với Claude, ví dụ: *"làm video edit theo nhịp về đội bóng lớp tôi, ảnh và clip ở thư mục này"*.

## Chạy thử không cần agent

```bash
python scripts/demo.py demo
cd demo
python ../scripts/prep.py config.json
python ../scripts/build.py config.json     # out/demo.mp4
```

Ý nghĩa từng ô: [references/config.md](references/config.md). Cách tìm nguồn ảnh, clip và giới hạn với người thật: [references/nguon.md](references/nguon.md).

## Các file

- `build.py`: mỗi khung hình là một hàm của số khung, vẽ bằng OpenCV, chạy 4 tiến trình.
- `prep.py`: cắt cảnh, kéo chậm, đặt pha mấu chốt vào phách, tách nền người trồi lên.
- `matte.py`: tách nền người, giữ mép tóc.
- `mix.py`: trộn tiếng bình luận, nhạc tự nhỏ lại.
- `frames.py`, `shots.py`, `grid.py`, `beats.py`: tìm khoảnh khắc, điểm cắt, tâm mặt, phách nhạc.

Ảnh, clip và nhạc bạn đưa vào phải là thứ bạn được phép dùng. Repo không kèm phông, nhạc hay hình của người khác. Nhịp cắt lấy cảm hứng từ một fan edit trên mạng, mã viết lại từ đầu.

---

**English.** A Claude Code skill that renders an 18 s, 1920×1080 beat-cut edit from one `config.json`: four photo clusters with a cut-out figure, a flash-frame run closing to a line, a brush-lettered title band, then eight clips whose key moment lands on the beat. Python, OpenCV and ffmpeg. Try it with `scripts/demo.py`, which draws its own footage. MIT licensed.
