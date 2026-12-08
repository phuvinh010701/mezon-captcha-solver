# mezon-captcha-solver

> [!WARNING]
> Chỉ dành cho mục đích nghiên cứu.

Automated resolver cho câu đố **"optical spoiler"** của [Mezon Captcha](https://captcha.mezon.ai).

## Kết quả

<p>
  <img src="docs/e2e-1.gif" width="32%" alt="E2E lần 1">
  <img src="docs/e2e-2.gif" width="32%" alt="E2E lần 2">
  <img src="docs/e2e-3.gif" width="32%" alt="E2E lần 3">
  <img src="docs/e2e-4.gif" width="32%" alt="E2E lần 4">
  <img src="docs/e2e-5.gif" width="32%" alt="E2E lần 5">
</p>

## Chạy

```bash
uv run solver.py -n 3 --delay 7   # playground, không cần key
uv run e2e.py                     # widget thật, key trong .env, quay video vào recordings/
```

## Tài liệu

- [Cài đặt và cấu hình](docs/installation.md)
- [Captcha hoạt động thế nào và điểm yếu](docs/how-it-works.md)
