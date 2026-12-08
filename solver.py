import argparse
import base64
import hashlib
import io
import itertools
import json
import time
import urllib.error
import urllib.request

import numpy as np
from PIL import Image

BASE = "https://captcha.mezon.ai"
CLEAN = 0.93


def post(path, body):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "captcha-research"},
    )
    with urllib.request.urlopen(req, timeout=20) as res:
        return json.load(res)


def load(data_url):
    raw = base64.b64decode(data_url.split(",", 1)[1])
    return Image.open(io.BytesIO(raw)).convert("RGBA")


def reveal(stage, lens):
    gray = np.array(stage.convert("L"), dtype=float)
    bits = gray > (gray.min() + gray.max()) / 2
    mask = np.array(lens)[..., 3] > 128
    width = mask.shape[1]

    found = []
    for x in range(bits.shape[1] - width + 1):
        v = bits[:, x : x + width] ^ mask
        score = ((v[:, 1:] == v[:, :-1]).mean() + (v[1:] == v[:-1]).mean()) / 2
        if score > CLEAN:
            border = np.concatenate([v[0], v[-1], v[:, 0], v[:, -1]])
            found.append((x, v != (border.mean() > 0.5)))
    return found


def normalize(shape):
    ys, xs = np.nonzero(shape)
    crop = shape[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    h, w = crop.shape
    side = max(h, w)
    square = np.zeros((side, side), bool)
    top, left = (side - h) // 2, (side - w) // 2
    square[top : top + h, left : left + w] = crop
    img = Image.fromarray(square.astype(np.uint8) * 255).resize((32, 32), Image.BILINEAR)
    return np.array(img) > 127


def templates(icon):
    rgba = np.array(icon)
    fill = (rgba[..., 3] > 128) & (rgba[..., :3].max(axis=2) > 40)
    img = Image.fromarray(fill.astype(np.uint8) * 255)
    return [
        normalize(np.array(img.rotate(angle, Image.BILINEAR, expand=True)) > 127)
        for angle in range(-15, 16, 5)
    ]


def iou(a, b):
    return (a & b).sum() / (a | b).sum()


def pick_option(chat):
    candidates = reveal(load(chat["prompt_image"]), load(chat["spoiler"]["lens_image"]))
    if not candidates:
        raise ValueError("no clean offset found: the puzzle format has changed")
    icons = [templates(load(o["image"])) for o in chat["options"]]
    return max(
        (iou(normalize(shape), icon), x, i)
        for x, shape in candidates
        if shape.any()
        for i, variants in enumerate(icons)
        for icon in variants
    )


def solve_pow(salt, difficulty):
    limit = 1 << (256 - difficulty)
    for nonce in itertools.count():
        digest = hashlib.sha256(f"{salt}:{nonce}".encode()).digest()
        if int.from_bytes(digest, "big") < limit:
            return nonce


def run_once(mode, theme, delay):
    ch = post("/api/portal/demo-challenge", {"mode": mode, "theme": theme, "locale": "en"})
    started = time.monotonic()
    score, x, index = pick_option(ch["chat"])
    nonce = solve_pow(ch["pow"]["salt"], ch["pow"]["difficulty"])
    solve_time = time.monotonic() - started
    time.sleep(max(0.0, delay - solve_time))

    info = f"offset={x:3d} option={index} iou={score:.2f} compute={solve_time:.2f}s"
    try:
        post(
            "/v1/solve",
            {
                "challenge_id": ch["challenge_id"],
                "pow_nonce": nonce,
                "option_id": ch["chat"]["options"][index]["id"],
            },
        )
    except urllib.error.HTTPError as err:
        if err.code == 429:
            raise
        print(f"FAIL {info} {err.read().decode()[:100]}")
        return False
    print(f"PASS {info}")
    return True


def main():
    p = argparse.ArgumentParser(description='Proof-of-concept solver for the Mezon Captcha "optical spoiler" PLAYGROUND.')
    p.add_argument("--mode", default="chat_spoiler_hard", choices=["chat_spoiler", "chat_spoiler_hard"])
    p.add_argument("--theme", default="dark", choices=["dark", "light"])
    p.add_argument("-n", type=int, default=5, help="number of challenges")
    p.add_argument("--delay", type=float, default=2.0, help="minimum seconds before submitting")
    args = p.parse_args()

    passed = total = 0
    try:
        for _ in range(args.n):
            passed += run_once(args.mode, args.theme, args.delay)
            total += 1
    except urllib.error.HTTPError as err:
        print(f"stopped: HTTP {err.code} {err.read().decode()[:100]}")
    print(f"{passed}/{total} passed")


if __name__ == "__main__":
    main()
