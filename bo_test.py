"""18 bộ test dùng chung cho trang web ( bấm để điền sẵn, tính xong thì chấm ) và cho unittest."""

import ipaddress
import unittest

from vlsm import tinh_hoac_bao_loi


def lan(ten, so_host, ma_v6=""):
    return {"ten": ten, "so_host": so_host, "loai": "lan", "ma_v6": ma_v6}


def duong_noi(ten, so_host="2", ma_v6=""):
    return {"ten": ten, "so_host": so_host, "loai": "link", "ma_v6": ma_v6}


def dau_vao(khoi_mang, subnet, du_phong="20", khoi_ipv6=""):
    return {"khoi_mang": khoi_mang, "du_phong": du_phong, "khoi_ipv6": khoi_ipv6, "subnet": subnet}


DU_LIEU_NHOM = dau_vao("172.16.10.0/23", [
    lan("Dev", "60", "10"),
    lan("Test", "30", "20"),
    lan("NhanSu", "15", "30"),
    lan("KeToan", "12", "40"),
    lan("Server", "10", "50"),
    lan("ChiNhanh", "25", "60"),
    duong_noi("WAN_TS_CN", "2", "ff"),
], khoi_ipv6="2001:db8:1::/48")

BANG_NHOM = {
    "Dev": "172.16.10.0/25",
    "Test": "172.16.10.128/26",
    "ChiNhanh": "172.16.10.192/27",
    "NhanSu": "172.16.10.224/27",
    "KeToan": "172.16.11.0/27",
    "Server": "172.16.11.32/28",
    "WAN_TS_CN": "172.16.11.48/30",
}

NHAN_TRUONG = {
    "so_can": "sau dự phòng", "prefix": "prefix", "cidr": "mạng", "dung_duoc": "dùng được",
    "gateway": "gateway", "broadcast": "broadcast", "ipv6.rut_gon": "IPv6 rút gọn",
    "ipv6.day_du": "IPv6 đầy đủ", "da_cap": "đã cấp", "con_trong": "còn trống", "vung_trong": "vùng trống",
}


def lay_truong(du_lieu, duong_dan):
    for khoa in duong_dan.split("."):
        du_lieu = du_lieu.get(khoa) if isinstance(du_lieu, dict) else None
    return du_lieu


def khop_subnet(mong_doi):
    def kiem(ket_qua):
        theo_ten = {s["ten"]: s for s in ket_qua["subnet"]}
        sai = []
        for ten, cac_truong in mong_doi.items():
            for truong, gia_tri in cac_truong.items():
                thuc_te = lay_truong(theo_ten.get(ten), truong)
                if thuc_te != gia_tri:
                    sai.append(f"{ten}, {NHAN_TRUONG[truong]}: mong đợi {gia_tri}, thực tế {thuc_te}")
        return sai
    return kiem


def khop_chung(mong_doi):
    def kiem(ket_qua):
        return [f"{NHAN_TRUONG[khoa]}: mong đợi {gia_tri}, thực tế {ket_qua.get(khoa)}"
                for khoa, gia_tri in mong_doi.items() if ket_qua.get(khoa) != gia_tri]
    return kiem


def so_dong_csv(so_dong):
    def kiem(ket_qua):
        thuc_te = len(ket_qua["csv"].splitlines())
        return [] if thuc_te == so_dong else [f"File CSV: mong đợi {so_dong} dòng, thực tế {thuc_te}"]
    return kiem


def khong_chong_lan(ket_qua):
    khoi = ipaddress.IPv4Network(ket_qua["khoi_mang"])
    sai, da_xet = [], []
    for s in ket_qua["subnet"]:
        mang = ipaddress.IPv4Network(f"{s['network']}/{s['prefix']}", strict=False)
        if str(mang.network_address) != s["network"]:
            sai.append(f"{s['ten']}: {s['network']}/{s['prefix']} lệch ranh giới")
        if not mang.subnet_of(khoi):
            sai.append(f"{s['ten']}: {mang} nằm ngoài khối {khoi}")
        sai += [f"{s['ten']}: {mang} chồng lên {khac}" for khac in da_xet if mang.overlaps(khac)]
        da_xet.append(mang)
    return sai


def du_cho(ket_qua):
    return [f"{s['ten']}: cần {s['so_can']} nhưng chỉ có {s['dung_duoc']} địa chỉ dùng được"
            for s in ket_qua["subnet"] if s["dung_duoc"] < s["so_can"]]


BO_TEST = [
    {
        "nhom": "Dự phòng", "ma": "vi_du_du_phong", "ten": "Ví dụ dự phòng trong đề",
        "mo_ta": "Cộng 20% dự phòng vào số host rồi làm tròn lên.",
        "ky_vong": "KeToan 12 host cần 15 ( 12 × 1,2 = 14,4 -> 15 ), ChiNhanh 25 host cần 30.",
        "dau_vao": dau_vao("192.168.1.0/24", [lan("KeToan", "12"), lan("ChiNhanh", "25")]),
        "kiem": [khop_subnet({"KeToan": {"so_can": 15}, "ChiNhanh": {"so_can": 30}})],
    },
    {
        "nhom": "Dự phòng", "ma": "lam_tron_len", "ten": "Phần lẻ luôn làm tròn lên",
        "mo_ta": "Phần lẻ dù nhỏ cũng làm tròn lên, không bao giờ làm tròn xuống.",
        "ky_vong": "A 15 host cần 18, B 60 host cần 72, C 1 host cần 2 ( 1,2 -> 2 ).",
        "dau_vao": dau_vao("192.168.1.0/24", [lan("A", "15"), lan("B", "60"), lan("C", "1")]),
        "kiem": [khop_subnet({"A": {"so_can": 18}, "B": {"so_can": 72}, "C": {"so_can": 2}})],
    },
    {
        "nhom": "Dự phòng", "ma": "khong_loi_so_thuc", "ten": "Không dính lỗi làm tròn của số thực",
        "mo_ta": "Dự phòng 10%. Nhân bằng số thực thì 50 × 1.1 = 55.00000000000001 và "
                 "100 × 1.1 = 110.00000000000001, làm tròn lên sẽ thừa 1.",
        "ky_vong": "A 50 host cần 55, B 100 host cần 110 ( số thực sẽ cho 56 và 111 ).",
        "dau_vao": dau_vao("192.168.1.0/24", [lan("A", "50"), lan("B", "100")], du_phong="10"),
        "kiem": [khop_subnet({"A": {"so_can": 55}, "B": {"so_can": 110}})],
    },
    {
        "nhom": "Chọn prefix", "ma": "vi_du_prefix", "ten": "Ví dụ chọn prefix trong đề",
        "mo_ta": "Chọn subnet nhỏ nhất có số địa chỉ dùng được 2^( 32 - n ) - 2 không nhỏ hơn số cần. "
                 "Dự phòng đặt 0% để thử riêng phần chọn prefix.",
        "ky_vong": "Cần 30 địa chỉ -> /27, có đúng 30 địa chỉ dùng được ( 1 trong số đó làm gateway ).",
        "dau_vao": dau_vao("192.168.1.0/24", [lan("A", "30")], du_phong="0"),
        "kiem": [khop_subnet({"A": {"prefix": 27, "dung_duoc": 30}})],
    },
    {
        "nhom": "Chọn prefix", "ma": "bien_prefix", "ten": "Sát biên giữa hai prefix",
        "mo_ta": "Số cần nằm ngay hai bên ranh giới giữa hai prefix. Dự phòng 0%.",
        "ky_vong": "14 -> /28, 15 -> /27, 72 -> /25, 2 -> /30.",
        "dau_vao": dau_vao("192.168.1.0/24", [lan("A", "14"), lan("B", "15"), lan("C", "72"), lan("D", "2")],
                           du_phong="0"),
        "kiem": [khop_subnet({"A": {"prefix": 28}, "B": {"prefix": 27}, "C": {"prefix": 25}, "D": {"prefix": 30}})],
    },
    {
        "nhom": "Dữ liệu nhóm 01", "ma": "bang_phan_bo", "ten": "Bảng phân bổ của nhóm",
        "mo_ta": "Khối 172.16.10.0/23 với 7 subnet của Đề 1, dự phòng 20%.",
        "ky_vong": "Dev 172.16.10.0/25, Test .10.128/26, ChiNhanh .10.192/27, NhanSu .10.224/27, "
                   "KeToan .11.0/27, Server .11.32/28, WAN_TS_CN .11.48/30.",
        "dau_vao": DU_LIEU_NHOM,
        "kiem": [khop_subnet({ten: {"cidr": mang} for ten, mang in BANG_NHOM.items()})],
    },
    {
        "nhom": "Dữ liệu nhóm 01", "ma": "khong_chong_lan", "ten": "Không chồng lấn, đúng ranh giới",
        "mo_ta": "Mọi subnet nằm trong khối, địa chỉ mạng chia hết cho kích thước subnet, "
                 "không hai subnet nào chồng lên nhau.",
        "ky_vong": "Không subnet nào vi phạm.",
        "dau_vao": DU_LIEU_NHOM,
        "kiem": [khong_chong_lan],
    },
    {
        "nhom": "Dữ liệu nhóm 01", "ma": "du_cho", "ten": "Đủ chỗ sau dự phòng",
        "mo_ta": "Số địa chỉ dùng được của mỗi subnet không nhỏ hơn số cần sau dự phòng.",
        "ky_vong": "Cả 7 subnet đều đủ; sát nhất là ChiNhanh cần 30 và /27 có đúng 30.",
        "dau_vao": DU_LIEU_NHOM,
        "kiem": [du_cho],
    },
    {
        "nhom": "Dữ liệu nhóm 01", "ma": "gateway_broadcast", "ten": "Gateway và broadcast",
        "mo_ta": "Gateway là địa chỉ dùng được đầu tiên, broadcast là địa chỉ cuối cùng của subnet.",
        "ky_vong": "Dev: gateway 172.16.10.1, broadcast 172.16.10.127. KeToan: gateway 172.16.11.1.",
        "dau_vao": DU_LIEU_NHOM,
        "kiem": [khop_subnet({"Dev": {"gateway": "172.16.10.1", "broadcast": "172.16.10.127"},
                              "KeToan": {"gateway": "172.16.11.1"}})],
    },
    {
        "nhom": "Dữ liệu nhóm 01", "ma": "vung_trong", "ten": "Vùng còn trống",
        "mo_ta": "Phần chưa cấp của khối được viết lại thành các khối CIDR.",
        "ky_vong": "Đã cấp 308, còn 204 địa chỉ: 172.16.11.52/30, 172.16.11.56/29, 172.16.11.64/26, 172.16.11.128/25.",
        "dau_vao": DU_LIEU_NHOM,
        "kiem": [khop_chung({"da_cap": 308, "con_trong": 204, "vung_trong": [
            "172.16.11.52/30", "172.16.11.56/29", "172.16.11.64/26", "172.16.11.128/25"]})],
    },
    {
        "nhom": "Dữ liệu nhóm 01", "ma": "ipv6", "ten": "IPv6 mỗi subnet một /64",
        "mo_ta": "Subnet ID IPv6 ( hex ) đặt trùng số VLAN, kết quả ghi cả dạng đầy đủ và rút gọn.",
        "ky_vong": "Dev 2001:db8:1:10::/64, dạng đầy đủ 2001:0db8:0001:0010:0000:0000:0000:0000/64; "
                   "WAN_TS_CN 2001:db8:1:ff::/64.",
        "dau_vao": DU_LIEU_NHOM,
        "kiem": [khop_subnet({
            "Dev": {"ipv6.rut_gon": "2001:db8:1:10::/64",
                    "ipv6.day_du": "2001:0db8:0001:0010:0000:0000:0000:0000/64"},
            "WAN_TS_CN": {"ipv6.rut_gon": "2001:db8:1:ff::/64"},
        })],
    },
    {
        "nhom": "Báo lỗi", "ma": "khoi_khong_du", "ten": "Khối không đủ chỗ",
        "mo_ta": "Dữ liệu của nhóm đặt vào khối /24, chỉ có 256 địa chỉ.",
        "ky_vong": "Báo lỗi: khối có 256 địa chỉ, không đủ cho 308 địa chỉ cần cấp.",
        "dau_vao": {**DU_LIEU_NHOM, "khoi_mang": "172.16.10.0/24", "khoi_ipv6": ""},
        "cum_loi": ["không đủ", "308"],
    },
    {
        "nhom": "Báo lỗi", "ma": "ten_trung", "ten": "Tên subnet trùng",
        "mo_ta": "Tên subnet được so sánh không phân biệt chữ hoa, chữ thường.",
        "ky_vong": "Báo lỗi tên bị trùng vì A và a được coi là một.",
        "dau_vao": dau_vao("192.168.1.0/24", [lan("A", "10"), lan("a", "5")]),
        "cum_loi": ["trùng"],
    },
    {
        "nhom": "Báo lỗi", "ma": "so_host_khong_hop_le", "ten": "Số host không hợp lệ",
        "mo_ta": "Số host phải là số nguyên lớn hơn 0; dòng nào sai đều được báo cùng một lần.",
        "ky_vong": "Báo lỗi cả 3 dòng: Dev ( abc ), Test ( 0 ), NhanSu ( -5 ).",
        "dau_vao": dau_vao("192.168.1.0/24", [lan("Dev", "abc"), lan("Test", "0"), lan("NhanSu", "-5")]),
        "cum_loi": ["( Dev )", "( Test )", "( NhanSu )"],
    },
    {
        "nhom": "Báo lỗi", "ma": "ma_ipv6_trung", "ten": "Subnet ID IPv6 trùng",
        "mo_ta": "Hai subnet được đặt cùng một subnet ID IPv6.",
        "ky_vong": "Báo lỗi subnet ID IPv6 bị trùng: 1.",
        "dau_vao": dau_vao("192.168.1.0/24", [lan("A", "10", "1"), lan("B", "5", "1")], khoi_ipv6="2001:db8:1::/48"),
        "cum_loi": ["Subnet ID IPv6 bị trùng"],
    },
    {
        "nhom": "Chạy tổng hợp", "ma": "du_lieu_nhom_csv", "ten": "Dữ liệu nhóm kèm IPv6 và CSV",
        "mo_ta": "Chạy trọn dữ liệu của nhóm như khi demo, kiểm tra cả nội dung file CSV.",
        "ky_vong": "ChiNhanh 172.16.10.192/27 với IPv6 2001:db8:1:60::/64; "
                   "file CSV có 1 dòng tiêu đề và 7 dòng subnet.",
        "dau_vao": DU_LIEU_NHOM,
        "kiem": [khop_subnet({"ChiNhanh": {"cidr": "172.16.10.192/27", "ipv6.rut_gon": "2001:db8:1:60::/64"}}),
                 so_dong_csv(8)],
    },
    {
        "nhom": "Chạy tổng hợp", "ma": "khoi_khac", "ten": "Khối khác có đường nối router",
        "mo_ta": "Khối 192.168.1.0/24 với hai LAN và một đường nối giữa 2 router ( không cộng dự phòng ).",
        "ky_vong": "A 50 host -> 192.168.1.0/26, B 20 host -> 192.168.1.64/27, R1-R2 -> 192.168.1.96/30.",
        "dau_vao": dau_vao("192.168.1.0/24", [lan("A", "50"), lan("B", "20"), duong_noi("R1-R2")]),
        "kiem": [khop_subnet({"A": {"cidr": "192.168.1.0/26"}, "B": {"cidr": "192.168.1.64/27"},
                              "R1-R2": {"cidr": "192.168.1.96/30"}})],
    },
    {
        "nhom": "Chạy tổng hợp", "ma": "bao_loi_than_thien", "ten": "Báo lỗi dễ hiểu khi khối sai",
        "mo_ta": "Nhập một địa chỉ còn bit host thay cho địa chỉ mạng.",
        "ky_vong": "Báo lỗi: khối mạng '172.16.10.1/23' không hợp lệ, cần địa chỉ mạng dạng a.b.c.d/n.",
        "dau_vao": dau_vao("172.16.10.1/23", [lan("A", "10")]),
        "cum_loi": ["không hợp lệ", "địa chỉ mạng"],
    },
]

for so_thu_tu, ca in enumerate(BO_TEST, 1):
    ca["id"] = so_thu_tu
TRA_THEO_MA = {ca["id"]: ca for ca in BO_TEST}


def cham(ca, ket_qua, loi):
    if "cum_loi" in ca:
        if loi is None:
            sai = ["Mong đợi báo lỗi nhưng công cụ vẫn tính ra kết quả"]
        else:
            sai = [f"Câu báo lỗi thiếu cụm '{cum}'" for cum in ca["cum_loi"] if cum not in loi]
    elif loi is not None:
        sai = [f"Không mong đợi lỗi: {loi}"]
    else:
        sai = [dong for kiem in ca["kiem"] for dong in kiem(ket_qua)]
    return {"dat": not sai, "chi_tiet": sai}


def danh_sach_cho_web():
    return [{khoa: ca[khoa] for khoa in ("id", "nhom", "ten", "mo_ta", "ky_vong", "dau_vao")} for ca in BO_TEST]


class KiemThu(unittest.TestCase):
    pass


def tao_ham_test(ca):
    def ham_test(self):
        ket_qua = cham(ca, *tinh_hoac_bao_loi(ca["dau_vao"]))
        self.assertTrue(ket_qua["dat"], "\n".join(ket_qua["chi_tiet"]))
    return ham_test


# Sinh test_01_..., test_02_... từ danh sách trên để unittest đếm đủ 18 bài.
for ca in BO_TEST:
    setattr(KiemThu, f"test_{ca['id']:02d}_{ca['ma']}", tao_ham_test(ca))

if __name__ == "__main__":
    unittest.main(verbosity=2)
