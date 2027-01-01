#!/usr/bin/env python3
"""Mở TruePOS thật trên Windows hoặc macOS với cửa hàng giả, bán một đơn chỉ bằng bàn phím, chụp từng màn.

    python mo-that.py <thư mục apps/desktop của mã nguồn> <thư mục ảnh>

Không có dữ liệu thật: cửa hàng giả nghe ở 127.0.0.1, bản dịch thử không gọi ra ngoài.
"""
import json, os, socket, subprocess, sys, tempfile, time, urllib.request

import pyautogui as pg
from PIL import Image

MAC = sys.platform == "darwin"
NGUON, ANH = map(os.path.abspath, sys.argv[1:3])
APP = os.path.join(NGUON, "target", "debug", "truepos" + ("" if MAC else ".exe"))
BINH, DEN = "893000000000", "893000000001"
pg.FAILSAFE, pg.PAUSE = False, 0
os.makedirs(ANH, exist_ok=True)
hong = []


# Trên Mac bấm bằng ⌘ như chữ ghi trên nút
LENH = {**{f"f{n}": str(n) for n in range(2, 10)}, "f12": "enter", "thoat": "q"} if MAC else {}


def nghi_dung(giay):
    """macOS kéo dài mỗi lần sleep ngắn thêm chục mili giây, máy quét giả thành người gõ tay. Nghỉ ngắn thì đứng đếm giờ."""
    if giay > 0.02:
        return time.sleep(giay)
    het = time.perf_counter() + giay
    while time.perf_counter() < het:
        pass


def bam(p):
    if not MAC:
        return pg.press(p)
    # pyautogui trên Mac bấm phím F xong để kẹt phím fn: số gõ sau đó bị bỏ qua, chữ h thành fn+H (hiện màn hình nền). Nó còn nghỉ 10 ms mỗi nhịp, chậm hơn máy quét
    import Quartz
    for xuong in (True, False):
        su_kien = Quartz.CGEventCreateKeyboardEvent(None, pg.platformModule.keyboardMapping[LENH.get(p, p)], xuong)
        Quartz.CGEventSetFlags(su_kien, Quartz.kCGEventFlagMaskCommand if p in LENH else 0)
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, su_kien)
        nghi_dung(0.003)


def do_nhip():
    """Máy ảo có phát nhịp vẽ màn hình không? App vẽ theo nhịp này; máy không có nhịp thì cửa sổ đứng hình dù app vẫn chạy."""
    import AppKit
    from Foundation import NSDate, NSObject, NSRunLoop

    lan = []

    class Dem(NSObject):
        def nhip_(self, _):
            lan.append(1)

    AppKit.NSApplication.sharedApplication()
    man = AppKit.NSScreen.mainScreen()
    day = man.displayLinkWithTarget_selector_(Dem.alloc().init(), "nhip:")
    day.addToRunLoop_forMode_(NSRunLoop.mainRunLoop(), "kCFRunLoopDefaultMode")
    NSRunLoop.mainRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(3))
    day.invalidate()
    print("nhịp màn hình trong 3 giây:", len(lan), "tối đa mỗi giây", man.maximumFramesPerSecond(), flush=True)


def cho_may_ranh():
    """Máy ảo Mac vừa bật còn lập chỉ mục, tải gấp mấy lần số nhân: phím giả cũng gõ chậm, app tưởng là người gõ tay. Đợi rảnh rồi mới thử."""
    luc = time.time()
    tai = os.getloadavg()[0]
    while os.getloadavg()[0] > 1.5 * os.cpu_count() and time.time() - luc < 600:
        time.sleep(5)
    print(f"số nhân {os.cpu_count()}, tải lúc đầu {tai:.0f}, đợi {time.time() - luc:.0f} giây, còn {os.getloadavg()[0]:.0f}", flush=True)


def ket_o_dau(pid, tep):
    """App chậm ở đâu: ghi ngăn xếp của app, máy đang bận gì và lỗi card màn hình vào tệp đi kèm ảnh."""
    chay = lambda *lenh: subprocess.run(lenh, capture_output=True, text=True).stdout
    with open(tep, "w") as ra:
        ra.write(chay("sample", str(pid), "3") + "\n=== top\n" + chay("top", "-l", "2", "-n", "12", "-o", "cpu", "-stats", "pid,command,cpu,mem"))
        ra.write("\n=== log\n" + "\n".join(chay("log", "show", "--last", "1m", "--style", "compact", "--predicate", f"processID == {pid}").splitlines()[-150:]))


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
    shop = subprocess.Popen([sys.executable, "-c", chay, os.path.join(NGUON, "scripts", "cua-hang-gia.py"), str(cong)], env={**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": os.path.join(NGUON, "scripts")}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    doi("cửa hàng giả không chạy", lambda: socket.socket().connect_ex(("127.0.0.1", cong)) == 0, 20)
    env = {**os.environ, "TRUEPOS_TEST_PORT": str(cong), "TRUEPOS_DATA": goc, "TRUEPOS_SIZE": f"{min(rong, 1366)}x{min(cao - 90, 728)}"}
    app = subprocess.Popen([APP], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    man_truoc, do_roi = [None], []

    def chup(so):
        tep, luc = os.path.join(ANH, f"{ten}-{so}.png"), time.time()
        while MAC:
            subprocess.run(["screencapture", "-x", tep])
            with Image.open(tep) as anh:  # bỏ thanh đồng hồ phía trên và Dock phía dưới
                man = anh.convert("RGB").crop((0, 60, int(anh.width * 0.5), int(anh.height * 0.6))).tobytes()
            if man != man_truoc[0]:
                man_truoc[0] = man
                if time.time() - luc > 1.5:
                    print(f"{ten}-{so}: màn đổi trễ {time.time() - luc:.1f} giây", flush=True)
                break
            if time.time() - luc > 8:
                hong.append(f"{ten}-{so}: 8 giây màn vẫn không vẽ lại")
                print(hong[-1], flush=True)
                if not do_roi:
                    do_roi.append(1)
                    ket_o_dau(app.pid, os.path.join(ANH, f"{ten}-{so}-do.txt"))
                break
            time.sleep(0.4)
        if not MAC:
            pg.screenshot(tep)
        if app.poll() is not None:
            hong.append(f"{ten}: app tắt ở {so}")

    def phim(*cac, nghi=0.8):
        for p in cac:
            bam(p)
            nghi_dung(nghi)

    def go(chu):
        phim(*chu, nghi=0.12)  # chậm hơn máy quét
        time.sleep(0.8)

    def quet(ma):
        luc = time.perf_counter()
        phim(*ma, "enter", nghi=0.004)
        nhip = (time.perf_counter() - luc) / (len(ma) + 1) * 1000
        print(f"{ten}: quét {ma}, mỗi phím {nhip:.0f} ms (app nhận là máy quét khi dưới 35), tải {os.getloadavg()[0] if MAC else 0:.0f}", flush=True)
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
    phim("f2", "f3")
    go("ghe")
    time.sleep(1.5)
    chup("08-tim-hang")
    if os.path.exists(os.path.join(goc, "loi.txt")):
        hong.append(f"{ten}: app ghi lỗi " + open(os.path.join(goc, "loi.txt"), encoding="utf-8").read()[:300])
    phim("escape", "escape")
    if MAC:  # đóng như người dùng
        phim("thoat")
    else:
        pg.hotkey("alt", "f4")
    doi(f"{ten}: bấm đóng cửa sổ mà app không tắt", lambda: app.poll() is not None, 8)
    print(ten, "xong, số đơn", truoc, "->", so_don(), flush=True)
    for p in (app, shop):
        p.terminate()


print("màn hình", pg.size(), flush=True)
if MAC:
    cho_may_ranh()
    try:
        do_nhip()
    except Exception as loi:  # chỉ để đo, hỏng thì vẫn bán thử
        print("không đo được nhịp:", loi, flush=True)
quay("thuong", 8790, "system", "light")
quay("rat-to-toi", 8791, "huge", "dark")
print("\n".join(hong) or "ĐẠT")
sys.exit(bool(hong))
