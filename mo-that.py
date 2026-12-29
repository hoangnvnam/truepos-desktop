#!/usr/bin/env python3
"""Mở TruePOS thật trên Windows hoặc macOS với cửa hàng giả, bán một đơn chỉ bằng bàn phím, chụp từng màn.

    python mo-that.py <thư mục apps/desktop của mã nguồn> <thư mục ảnh>

Không có dữ liệu thật: cửa hàng giả nghe ở 127.0.0.1, bản dịch thử không gọi ra ngoài.
"""
import json, os, socket, subprocess, sys, tempfile, time, urllib.request

import pyautogui as pg

MAC = sys.platform == "darwin"
NGUON, ANH = map(os.path.abspath, sys.argv[1:3])
APP = os.path.join(NGUON, "target", "debug", "truepos" + ("" if MAC else ".exe"))
BINH, DEN = "893000000000", "893000000001"
pg.FAILSAFE, pg.PAUSE = False, 0
os.makedirs(ANH, exist_ok=True)
hong = []


def doi(viec, duoc, giay):
    cho = time.time() + giay
    while not duoc():
        if time.time() > cho:
            hong.append(viec)
            return print("HỎNG:", viec, flush=True)
        time.sleep(0.2)


def quay(ten, cong, co, nen):
    goc = tempfile.mkdtemp(prefix="truepos-")
    ban_hang = os.path.join(goc, "moclanviet.trueads.ai", "6")
    os.makedirs(ban_hang)
    ghi = lambda tep, noi: open(tep, "w").write(json.dumps(noi))
    ghi(os.path.join(goc, "cai-dat.json"), {"textSize": co, "moneySize": "asText", "goods": "grid", "appearance": nen, "email": "minhanh@moclanviet.example"})
    ghi(os.path.join(ban_hang, "chi-nhanh.json"), 1)
    ghi(os.path.join(ban_hang, "da-ban.json"), 3)  # đã qua phần hướng dẫn ba bước

    def so_don():  # hỏi thẳng cửa hàng giả: đơn bán từ app có số từ 1285
        with urllib.request.urlopen(f"http://127.0.0.1:{cong}/wp-json/pos-app/v1/orders", timeout=5) as tra:
            return sum(int(d["id"]) >= 1285 for d in json.load(tra)["items"])

    rong, cao = pg.size()
    # getfqdn làm macOS hỏi quyền "mạng nội bộ", hộp hỏi che màn
    chay = "import runpy, socket, sys; socket.getfqdn = lambda *_: 'localhost'; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"
    shop = subprocess.Popen([sys.executable, "-c", chay, os.path.join(NGUON, "scripts", "cua-hang-gia.py"), str(cong)], env={**os.environ, "PYTHONUTF8": "1"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    doi("cửa hàng giả không chạy", lambda: socket.socket().connect_ex(("127.0.0.1", cong)) == 0, 20)
    env = {**os.environ, "TRUEPOS_TEST_PORT": str(cong), "TRUEPOS_DATA": goc, "TRUEPOS_SIZE": f"{min(rong, 1366)}x{min(cao - 90, 728)}"}
    app = subprocess.Popen([APP], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def chup(so):
        tep = os.path.join(ANH, f"{ten}-{so}.png")
        subprocess.run(["screencapture", "-x", tep]) if MAC else pg.screenshot(tep)
        if app.poll() is not None:
            hong.append(f"{ten}: app tắt ở {so}")

    def phim(*cac, nghi=0.8):
        for p in cac:
            pg.press(p)
            time.sleep(nghi)

    def go(chu):
        pg.write(chu, interval=0.12)  # chậm hơn máy quét
        time.sleep(0.8)

    def quet(ma):
        if MAC:  # pyautogui nghỉ 10 ms sau mỗi lần nhấn và nhả nên thành gõ tay; máy quét thật nhanh hơn
            import Quartz
            for phim_so in [*ma, "return"]:
                for xuong in (True, False):
                    Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateKeyboardEvent(None, pg.platformModule.keyboardMapping[phim_so], xuong))
                    time.sleep(0.003)
        else:
            pg.write(ma, interval=0.004)
            pg.press("enter")
        time.sleep(1.2)

    time.sleep(12)
    if not MAC:
        pg.click(400, 12)  # thanh tiêu đề, để cửa sổ nhận bàn phím
        time.sleep(0.5)
    chup("01-dang-nhap")
    go("dung-mat-khau")
    phim("enter", nghi=6)
    chup("02-ban-hang")
    for ma in (BINH, BINH, DEN):
        quet(ma)
    phim("escape")
    chup("03-don-dang-ban")
    phim("f9")
    chup("04-thu-tien-mat")
    phim("f6")
    chup("05-ma-qr")
    phim("f5")
    go("3000000")
    chup("06-khach-dua")
    truoc = so_don()
    phim("f12", "f12", nghi=0.1)  # bấm hai lần liền như người vội: vẫn chỉ một đơn
    doi(f"{ten}: bán xong mà số đơn không tăng đúng một", lambda: so_don() == truoc + 1, 10)
    time.sleep(2)
    chup("07-ban-xong")
    if so_don() != truoc + 1:
        hong.append(f"{ten}: bấm hai lần ra {so_don() - truoc} đơn")
    phim("f2")
    if MAC:  # F3 trên Mac là phím của hệ điều hành
        pg.click(473, 93)
        time.sleep(0.5)
    else:
        phim("f3")
    go("ghe")
    time.sleep(1.5)
    chup("08-tim-hang")
    if os.path.exists(os.path.join(goc, "loi.txt")):
        hong.append(f"{ten}: app ghi lỗi " + open(os.path.join(goc, "loi.txt"), encoding="utf-8").read()[:300])
    if not MAC:  # đóng như người dùng
        phim("escape", "escape")
        pg.hotkey("alt", "f4")
        doi(f"{ten}: bấm đóng cửa sổ mà app không tắt", lambda: app.poll() is not None, 8)
    print(ten, "xong, số đơn", truoc, "->", so_don(), flush=True)
    for p in (app, shop):
        p.terminate()


print("màn hình", pg.size(), flush=True)
quay("thuong", 8790, "system", "light")
quay("rat-to-toi", 8791, "huge", "dark")
print("\n".join(hong) or "ĐẠT")
sys.exit(bool(hong))
