import argparse
import json
import os
import pathlib
import time
import urllib.error
import urllib.request

from playwright.sync_api import sync_playwright

import solver

ORIGIN = "http://localhost:8765"
OUT = pathlib.Path(__file__).parent / "recordings"

PAGE = """<!doctype html><meta charset="utf-8"><title>captcha e2e</title>
<body style="background:#0c0f1b;color:#edf1ff;font:13px monospace;padding:20px">
<div id="captcha-slot"></div><pre id="log" style="white-space:pre-wrap"></pre>
<script src="https://captcha.mezon.ai/sdk/mezon-captcha.js"></script>
<script type="module">
  const log = (m) => (document.querySelector("#log").textContent += m + "\\n");
  window.log = log;
  const client = new MezonCaptcha.Client({
    baseUrl: "https://captcha.mezon.ai", siteKey: "__SITE_KEY__", theme: "dark",
  });
  try {
    const r = await client.execute({ action: "login", chatStyle: "__STYLE__", container: "#captcha-slot" });
    log("PASS mode=" + r.mode + " token=" + r.passToken.slice(0, 16) + "...");
    window.token = r.passToken;
    window.result = "pass";
  } catch (e) {
    log("ERROR " + (e.code || e.message));
    window.result = "error: " + (e.code || e.message);
  }
</script>"""


def load_env():
    path = pathlib.Path(__file__).parent / ".env"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        key, sep, value = line.partition("=")
        if sep and not key.lstrip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def verify(secret, token, site_key, action="login"):
    req = urllib.request.Request(
        solver.BASE + "/v1/verify",
        data=json.dumps({"pass_token": token, "expected_action": action, "expected_site_key": site_key}).encode(),
        headers={
            "Authorization": f"Bearer {secret}",
            "Content-Type": "application/json",
            "User-Agent": "captcha-research",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            return res.status, json.load(res)
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode()[:200]


def solve_widget(page, chat):
    score, x, index = solver.pick_option(chat)
    message = f"solver: offset={x} option={index} iou={score:.2f}"
    print(message)
    page.evaluate("m => window.log(m)", message)
    time.sleep(1.5)

    spoiler = chat["spoiler"]
    stage = page.locator(".mzc-spoiler-stage")
    box = stage.bounding_box()
    border = (box["width"] - spoiler["stage_width"]) / 2
    left, y = box["x"] + border, box["y"] + box["height"] / 2
    grab = spoiler["lens_width"] / 2
    page.mouse.move(left + spoiler["initial_offset_x"] + grab, y)
    page.mouse.down()
    page.mouse.move(left + x + grab, y, steps=40)
    page.mouse.up()

    time.sleep(1.5)
    page.screenshot(path=str(OUT / "revealed.png"))
    page.locator(".mzc-pill").nth(index).click()


def main():
    p = argparse.ArgumentParser(description="E2E run of the real widget with YOUR OWN site key, recorded to video.")
    load_env()
    p.add_argument("--site-key", default=os.environ.get("MEZON_SITE_KEY"))
    p.add_argument("--chat-style", default="auto")
    args = p.parse_args()
    if not args.site_key:
        p.error("set MEZON_SITE_KEY in .env or pass --site-key")
    OUT.mkdir(exist_ok=True)
    html = PAGE.replace("__SITE_KEY__", args.site_key).replace("__STYLE__", args.chat_style)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        size = {"width": 460, "height": 560}
        context = browser.new_context(viewport=size, record_video_dir=str(OUT), record_video_size=size)
        page = context.new_page()
        page.route(ORIGIN + "/**", lambda route: route.fulfill(content_type="text/html", body=html))

        challenges = []

        def on_response(res):
            if res.url.endswith(("/v1/challenge", "/v1/solve")) and res.request.method == "POST":
                body = res.json()
                print(res.status, res.url.rsplit("/", 1)[1], body.get("mode", ""), body.get("risk_tier", ""), body.get("error", ""))
                if body.get("chat"):
                    challenges.append(body["chat"])

        page.on("response", on_response)
        page.goto(ORIGIN + "/")

        handled = 0
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline and not page.evaluate("window.result || null"):
            if len(challenges) > handled:
                chat = challenges[handled]
                handled += 1
                if handled > 3:
                    break
                if not chat.get("spoiler"):
                    print("got a classic sticker puzzle, which solver.py does not handle")
                    break
                page.locator(".mzc-spoiler-stage").wait_for()
                solve_widget(page, chat)
            page.wait_for_timeout(500)

        page.wait_for_timeout(2500)
        print("result:", page.evaluate("window.result || null"))
        page.screenshot(path=str(OUT / "final.png"))
        secret = os.environ.get("MEZON_SECRET_KEY")
        token = page.evaluate("window.token || null")
        if secret and token:
            print("verify:", *verify(secret, token, args.site_key))
        video = page.video
        context.close()
        video.save_as(str(OUT / "e2e.webm"))
        video.delete()
        browser.close()


if __name__ == "__main__":
    main()
