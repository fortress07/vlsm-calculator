"""Chạy trang web của VLSM Calculator trên máy và tự mở trình duyệt."""

import json
import os
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from bo_test import TRA_THEO_MA, cham, danh_sach_cho_web
from vlsm import tinh_hoac_bao_loi

THU_MUC_WEB = Path(__file__).resolve().parent / "web"
# Chỉ trả về đúng các tệp này, không lấy đường dẫn trong yêu cầu để đọc ổ đĩa.
TEP_WEB = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
TOI_DA_BYTE = 64 * 1024


class XuLyYeuCau(BaseHTTPRequestHandler):
    timeout = 10

    def do_GET(self):
        duong_dan = self.path.split("?", 1)[0]
        if duong_dan == "/api/bo-test":
            self.gui_json(200, danh_sach_cho_web())
        elif duong_dan in TEP_WEB:
            ten_tep, kieu = TEP_WEB[duong_dan]
            self.gui(200, (THU_MUC_WEB / ten_tep).read_bytes(), kieu)
        elif duong_dan == "/favicon.ico":
            self.gui(204, b"", "image/x-icon")
        else:
            self.gui_json(404, {"loi": "Không tìm thấy"})

    def do_POST(self):
        if self.path != "/api/tinh":
            return self.gui_json(404, {"loi": "Không tìm thấy"})
        try:
            do_dai = int(self.headers.get("Content-Length") or 0)
            if not 0 < do_dai <= TOI_DA_BYTE:
                raise ValueError
            yeu_cau = json.loads(self.rfile.read(do_dai))
            dau_vao, ma_test = yeu_cau["dau_vao"], yeu_cau.get("ma_test")
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.gui_json(400, {"loi": "Dữ liệu gửi lên không hợp lệ"})

        try:
            ket_qua, loi = tinh_hoac_bao_loi(dau_vao)
        except Exception:
            traceback.print_exc()
            ket_qua, loi = None, "Lỗi không mong muốn, xem chi tiết trong cửa sổ terminal"
        phan_hoi = {"ket_qua": ket_qua, "loi": loi}
        if isinstance(ma_test, int) and ma_test in TRA_THEO_MA:
            phan_hoi["cham"] = cham(TRA_THEO_MA[ma_test], ket_qua, loi)
        self.gui_json(200, phan_hoi)

    def gui_json(self, ma, du_lieu):
        self.gui(ma, json.dumps(du_lieu, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def gui(self, ma, noi_dung, kieu):
        self.send_response(ma)
        self.send_header("Content-Type", kieu)
        self.send_header("Content-Length", str(len(noi_dung)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'")
        self.end_headers()
        self.wfile.write(noi_dung)

    def log_message(self, *_):
        pass


class MayChu(ThreadingHTTPServer):
    # Trên Windows, cờ này cho phép giành cổng mà chương trình khác đang dùng nên phải tắt.
    # Trên Linux, macOS thì bật để tắt rồi chạy lại ngay vẫn lấy được cổng cũ.
    allow_reuse_address = os.name != "nt"


def main():
    try:
        may_chu = MayChu(("127.0.0.1", 8000), XuLyYeuCau)
    except OSError:
        # Cổng 8000 bận thì truyền cổng 0 để hệ điều hành tự chọn một cổng còn trống.
        may_chu = MayChu(("127.0.0.1", 0), XuLyYeuCau)
    dia_chi = f"http://127.0.0.1:{may_chu.server_address[1]}"
    print(f"VLSM Calculator dang chay tai {dia_chi} ( bam Ctrl+C de tat )")
    webbrowser.open(dia_chi)
    try:
        may_chu.serve_forever()
    except KeyboardInterrupt:
        print("Da tat.")
    finally:
        may_chu.server_close()


if __name__ == "__main__":
    main()
