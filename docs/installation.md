# Cài đặt

Cần [uv](https://docs.astral.sh/uv/) (`brew install uv`).

```bash
git clone https://github.com/phuvinh010701/mezon-captcha-solver.git
cd mezon-captcha-solver
uv sync
uv run playwright install chromium   # chỉ cần cho e2e.py
cp .env.example .env                 # điền key của bạn, chỉ cần cho e2e.py
```

## Biến môi trường

| Biến | Ý nghĩa |
| --- | --- |
| `MEZON_SITE_KEY` | Site key của bạn, bắt buộc cho `e2e.py` |
| `MEZON_SECRET_KEY` | Tuỳ chọn. Có thì `e2e.py` xác thực `passToken` qua `POST /v1/verify` |

## Tham số của solver.py

| Tham số | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `--mode` | `chat_spoiler_hard` | `chat_spoiler` hoặc `chat_spoiler_hard` |
| `--theme` | `dark` | `dark` hoặc `light` |
| `-n` | `5` | Số challenge |
| `--delay` | `2.0` | Số giây tối thiểu trước khi gửi đáp án |
