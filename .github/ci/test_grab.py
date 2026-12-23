#!/usr/bin/env python3
"""Tests of grab without a receiver.

Usage: test_grab.py <test binary> [switches of configure]   (grab linked with wrap.c, see ci.yml)

The OSD comes from a socket that answers as Enigma2 does (e2egl) or from a
file in place of the framebuffer, the video from a file in place of the device
of ARM Broadcom receivers. The other decoders need a receiver and are not covered.
"""
import io
import os
import re
import socket
import struct
import subprocess
import sys
import tempfile
import threading

from PIL import Image

SOCKET = "/tmp/e2egl-osd.socket"
GRAB = os.path.abspath(sys.argv[1])
WEBP = "--enable-webp" in sys.argv[2:]
FALLBACK = "--enable-osd-fb-fallback" in sys.argv[2:]
failed = []


def pattern(width, height, seed=0):
    """BGRA picture in which every pixel differs from its neighbours, no pixel is empty."""
    return b"".join(bytes(((x * 3 + seed) & 255, (y * 5) & 255, (x + y) & 255, 128 + (x * y + seed) % 128))
                    for y in range(height) for x in range(width))


def rgba(bgra, width, height):
    return Image.frombytes("RGBA", (width, height), bgra, "raw", "BGRA")


class Enigma2:
    """The e2egl capture socket; picture None: refuse the capture (close without a header)."""

    def __init__(self, picture=None, width=0, height=0):
        self.answer = b"" if picture is None else struct.pack("<8sIIII", b"E2EGL01", width, height, width * 4, 1) + picture

    def __enter__(self):
        if os.path.exists(SOCKET):
            os.unlink(SOCKET)
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server.bind(SOCKET)
        self.server.listen(4)
        threading.Thread(target=self.serve, daemon=True).start()
        return self

    def serve(self):
        while True:
            try:
                client = self.server.accept()[0]
            except OSError:
                return
            with client:
                try:
                    client.sendall(self.answer)
                except OSError:
                    pass

    def __exit__(self, *args):
        self.server.close()
        os.unlink(SOCKET)


def grab(*args, framebuffer=None, size=(0, 0), files=None):
    """Run grab, return (exit code, stdout, stderr, number of TCP connections)."""
    with tempfile.TemporaryDirectory() as root:
        contents = {"proc/fb": b"0 test\n"}
        contents.update(files or {"proc/stb/info/chipset": b"7252S\n"})
        env = dict(os.environ, GRAB_TEST_ROOT=root)
        if framebuffer is not None:
            contents["dev/fb0"] = framebuffer
            env["GRAB_TEST_FB"] = f"{size[0]}x{size[1]}"
        for name, data in contents.items():
            path = os.path.join(root, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
        run = subprocess.run([GRAB, *args], capture_output=True, env=env, timeout=60, check=False)
        log = os.path.join(root, "connect.log")
        connections = 0
        if os.path.exists(log):
            with open(log, encoding="ascii") as f:
                connections = len(f.readlines())
        return run.returncode, run.stdout, run.stderr, connections


def check(name, good, info=""):
    print(("ok    " if good else "FAIL  ") + name + ("" if good else "  " + str(info)))
    if not good:
        failed.append(name)


def picture(data):
    return Image.open(io.BytesIO(data)).convert("RGBA")


def test_usage():
    """Every option of the help text has to be in the README and the other way round."""
    text = grab("-h")[2].decode()
    options = set(re.findall(r"^-(\w) ", text, re.MULTILINE))
    with open(os.path.join(os.path.dirname(__file__), "../../README.md"), encoding="utf-8") as f:
        documented = set(re.findall(r"^\| `-(\w)[ `]", f.read(), re.MULTILINE))
    if not WEBP:
        documented.discard("w")
    check("help and README list the same options", options and options == documented, options ^ documented)


def test_formats():
    width, height = 100, 60
    osd = pattern(width, height)
    want = rgba(osd, width, height)
    with Enigma2(osd, width, height):
        rc, out, err, _ = grab("-q", "-s", "-o", "-p")
        check("png: the OSD with alpha", rc == 0 and picture(out).tobytes() == want.tobytes(), err)
        check("-q prints nothing", err == b"", err)
        for level in ("0", "1", "9"):
            rc, out, err, _ = grab("-q", "-s", "-o", "-p", "-z", level)
            check(f"png -z {level}: the same picture", rc == 0 and picture(out).tobytes() == want.tobytes(), err)
        for level in ("-1", "10"):
            check(f"png -z {level} is refused", grab("-s", "-o", "-p", "-z", level)[0] == 1)

        rc, out, err, _ = grab("-q", "-s", "-o", "-j", "90")
        check("jpg: size and format", rc == 0 and Image.open(io.BytesIO(out)).size == (width, height), err)

        rc, out, err, _ = grab("-q", "-s", "-o", "-r", "61")
        size, pixels, wide, high, bits = (struct.unpack_from("<I", out, 2)[0], struct.unpack_from("<I", out, 10)[0],
                                          *struct.unpack_from("<II", out, 18), struct.unpack_from("<H", out, 28)[0])
        check("bmp: header", rc == 0 and (wide, high, bits) == (61, 36, 32), (wide, high, bits, err))
        check("bmp: file size", size == len(out) == pixels + wide * high * 4, (size, len(out)))

        rc, out, err, _ = grab("-q", "-s", "-o", "-l", "-p")
        bar = bytes(width * 10 * 4)
        check("letterbox: bars above and below", rc == 0 and picture(out).tobytes() == bar + want.tobytes() + bar, err)

        rc, out, err, _ = grab("-q", "-s", "-o", "-b", "-r", "198", "-p")
        check("bicubic scaling by exactly 1:2", rc == 0 and picture(out).size == (198, 118), err)

        check("negative width is refused", grab("-s", "-o", "-r", "-5")[0] == 1)
        rc, out, err, _ = grab("-q", "-s", "-o", "-r", "1", "-p")
        check("width 1 keeps one line", rc == 0 and picture(out).size == (1, 1), err)

        for name, args in (("bmp", ()), ("png", ("-p",)), ("jpg", ("-j", "90"))):
            rc = grab("-q", "-o", *args, "/dev/full")[0]
            check(f"{name}: full drive is an error", rc == 1, rc)


def test_jpeg_sampling():
    width, height = 101, 61
    with Enigma2(pattern(width, height), width, height):
        for quality, want in (("89", 2), ("90", 1)):
            rc, out, err, _ = grab("-q", "-s", "-o", "-j", quality)
            check(f"jpg {quality}: colour resolution 1/{want}",
                  rc == 0 and Image.open(io.BytesIO(out)).layer[0][1:3] == (want, want), err)


def test_webp():
    width, height = 101, 61
    osd = pattern(width, height)
    with Enigma2(osd, width, height):
        rc, out, err, _ = grab("-q", "-s", "-o", "-w", "100")
        if not WEBP:
            check("built without webp: -w is refused", rc == 1 and not out and b"without webp" in err, (rc, err))
            return
        check("webp 100: lossless with alpha",
              rc == 0 and out[8:12] == b"WEBP" and picture(out).tobytes() == rgba(osd, width, height).tobytes(), err)
        for quality in ("0", "80", "99"):
            rc, out, err, _ = grab("-q", "-s", "-o", "-w", quality)
            check(f"webp {quality}", rc == 0 and picture(out).size == (width, height) and err == b"", err)
        for quality in ("-1", "101", "x"):
            check(f"webp {quality} is refused", grab("-s", "-o", "-w", quality)[0] == 1)
        for quality in ("50", "100"):
            check(f"webp {quality}: full drive is an error", grab("-q", "-o", "-w", quality, "/dev/full")[0] == 1)


def test_jpeg_colours():
    width, height = 64, 32
    with Enigma2(bytes((200, 100, 50, 255)) * (width * height), width, height):
        rc, out, err, _ = grab("-q", "-s", "-o", "-j", "100")
    left = Image.open(io.BytesIO(out)).convert("RGB").crop((0, 0, 2, height)).tobytes() if rc == 0 else b""
    worst = max((abs(left[i] - 50) + abs(left[i + 1] - 100) + abs(left[i + 2] - 200) for i in range(0, len(left), 3)),
                default=999)
    check("jpg of the OSD: colours of the first two columns", worst < 12, (worst, err))


def test_framebuffer():
    width, height = 80, 45
    drawn, empty = pattern(width, height, 7), bytes(width * height * 4)
    want = rgba(drawn, width, height).tobytes()
    if os.path.exists(SOCKET):
        os.unlink(SOCKET)
    rc, out, err, _ = grab("-q", "-s", "-o", "-p", framebuffer=drawn, size=(width, height))
    check("no e2egl: framebuffer", rc == 0 and picture(out).tobytes() == want, err)
    square = pattern(100, 80)
    rc, out, err, _ = grab("-q", "-s", "-o", "-r", "1920", "-p", framebuffer=square, size=(100, 80))
    check("5:4 picture scaled to 1920", rc == 0 and picture(out).size == (1920, 1536), err)
    with Enigma2():
        rc, out, err, _ = grab("-q", "-s", "-o", "-p", framebuffer=drawn, size=(width, height))
        if FALLBACK:
            check("e2egl refused: framebuffer", rc == 0 and picture(out).tobytes() == want, err)
        else:
            check("e2egl refused: error", rc == 1 and not out, (rc, len(out)))
        rc, out, err, _ = grab("-q", "-s", "-o", "-p", framebuffer=empty, size=(width, height))
        check("e2egl refused, framebuffer empty: error", rc == 1 and not out, (rc, len(out)))


def test_merge():
    """Video and OSD: white stays white, no OSD leaves the video as it is."""
    width, height = 1920, 1080
    white, clear, half = bytes((255, 255, 255, 255)), bytes(4), bytes((255, 0, 100, 128))
    osd = (white * 640 + clear * 640 + half * 640) * height
    video = (bytes((0, 0, 0)) * 640 + bytes((255, 100, 1)) * 640 + bytes((0, 255, 200)) * 640) * height
    files = {"proc/stb/info/chipset": b"7252S\n", "dev/dvb/adapter0/video0": video}
    with Enigma2(osd, width, height):
        rc, out, err, _ = grab("-q", "-s", "-p", files=files)
    row = [picture(out).getpixel((x, 500))[:3] for x in (100, 900, 1700)] if rc == 0 else []
    check("merge of video and OSD", row == [(255, 255, 255), (1, 100, 255), (150, 127, 128)], (row, err))


def test_mini_tv():
    """A video window: the driver reports it in 720x576, hexadecimal."""
    width, height = 1920, 1080
    window = {"left": 360, "top": 288, "width": 180, "height": 144}
    files = {"proc/stb/info/chipset": b"7252S\n", "dev/dvb/adapter0/video0": bytes((10, 20, 30)) * (width * height)}
    files.update({f"proc/stb/vmpeg/0/dst_{name}": b"%x\n" % value for name, value in window.items()})
    with Enigma2(bytes(4) * (width * height), width, height):
        rc, out, err, _ = grab("-q", "-s", "-p", files=files)
    box = picture(out).convert("RGB").getbbox() if rc == 0 else None
    check("mini TV: place and size of the video", box == (960, 540, 1440, 810), (box, err))


def test_numbers():
    for args in (("-r", "abc"), ("-r", "12x"), ("-j", ""), ("-z", "one"), ("-i", "x")):
        rc, out, _, _ = grab("-s", "-o", *args)
        check(f"{' '.join(args)}: not a number is an error", rc == 1 and not out, rc)
    with Enigma2(pattern(40, 30), 40, 30):
        rc, _, err, _ = grab("-q", "-s", "-o", "-i 1")
    check("'-i 1' in one argument, as OpenWebif calls it", rc == 0, err)


test_usage()
test_formats()
test_jpeg_sampling()
test_jpeg_colours()
test_webp()
test_framebuffer()
test_merge()
test_mini_tv()
test_numbers()
print(f"{len(failed)} failed" if failed else "all tests passed")
sys.exit(1 if failed else 0)
