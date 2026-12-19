"""Lõi tính VLSM: cộng dự phòng, chọn prefix, cấp phát IPv4, cấp IPv6 /64 và xuất CSV."""

import csv
import io
import ipaddress
import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Optional

TOI_DA_SUBNET = 200
TOI_DA_DO_DAI_TEN = 40
TIEU_DE_IPV4 = ["STT", "Tên", "Số host", "Sau dự phòng", "Prefix", "Subnet mask", "Network",
                "Dải host dùng được", "Gateway", "Broadcast", "Dùng được"]
TIEU_DE_IPV6 = ["Subnet ID", "IPv6 đầy đủ", "IPv6 rút gọn"]


@dataclass
class Subnet:
    ten: str
    so_host: int
    loai: str = "lan"
    ma_v6: Optional[int] = None
    thu_tu: int = 0


@dataclass
class PhanBo:
    subnet: Subnet
    so_can: int
    mang: ipaddress.IPv4Network
    mang_v6: Optional[ipaddress.IPv6Network] = None
    ma_v6: Optional[int] = None


def tinh_so_can(so_host, du_phong):
    # Dùng Fraction vì số thực sai ở đúng phép này: 50 * 1.1 = 55.00000000000001, làm tròn lên thành 56.
    return math.ceil(Fraction(so_host) * (100 + du_phong) / 100)


def chon_prefix(so_can):
    # Bắt đầu từ /30: theo công thức 2^(32 - n) - 2 thì /31 và /32 không còn địa chỉ dùng được.
    for prefix in range(30, 0, -1):
        if 2 ** (32 - prefix) - 2 >= so_can:
            return prefix
    raise ValueError(f"{so_can} địa chỉ vượt quá khả năng của IPv4")


def cap_phat(khoi, danh_sach, du_phong):
    can_cap = []
    for subnet in danh_sach:
        so_can = max(subnet.so_host, 2) if subnet.loai == "link" else tinh_so_can(subnet.so_host, du_phong)
        can_cap.append((so_can, subnet))
    # Subnet cần nhiều địa chỉ được cấp trước; bằng nhau thì giữ thứ tự nhập.
    can_cap.sort(key=lambda muc: (-muc[0], muc[1].thu_tu))

    cuoi_khoi = int(khoi.broadcast_address) + 1
    con_tro = int(khoi.network_address)
    ket_qua = []
    for so_can, subnet in can_cap:
        prefix = chon_prefix(so_can)
        kich_thuoc = 2 ** (32 - prefix)
        # Đưa con trỏ lên bội số gần nhất của kích thước subnet ( -(-a // b) là phép chia làm tròn lên ).
        con_tro = -(-con_tro // kich_thuoc) * kich_thuoc
        if con_tro + kich_thuoc > cuoi_khoi:
            tong = sum(2 ** (32 - chon_prefix(so)) for so, _ in can_cap)
            raise ValueError(f"Khối {khoi} có {khoi.num_addresses} địa chỉ, "
                             f"không đủ cho {tong} địa chỉ cần cấp")
        ket_qua.append(PhanBo(subnet, so_can, ipaddress.IPv4Network((con_tro, prefix))))
        con_tro += kich_thuoc
    return ket_qua


def tim_vung_trong(khoi, phan_bo):
    da_cap = sorted((int(p.mang.network_address), int(p.mang.broadcast_address)) for p in phan_bo)
    vung_trong = []
    dau_trong = int(khoi.network_address)
    # Đoạn giả nằm ngay sau khối giúp xét luôn khoảng trống ở cuối khối.
    for dau, cuoi in da_cap + [(int(khoi.broadcast_address) + 1, None)]:
        if dau > dau_trong:
            # Một khoảng bất kỳ phải tách thành nhiều khối CIDR, vì khối nào cũng phải bắt đầu ở bội số kích thước của nó.
            vung_trong += ipaddress.summarize_address_range(ipaddress.IPv4Address(dau_trong),
                                                            ipaddress.IPv4Address(dau - 1))
        if cuoi is not None:
            dau_trong = max(dau_trong, cuoi + 1)
    return vung_trong


def cap_ipv6(phan_bo, khoi6):
    if khoi6.prefixlen > 64:
        raise ValueError("Khối IPv6 phải có prefix từ /64 trở xuống, ví dụ /48")
    gioi_han = 2 ** (64 - khoi6.prefixlen)
    da_chon = [p.subnet.ma_v6 for p in phan_bo if p.subnet.ma_v6 is not None]
    trung = sorted({ma for ma in da_chon if da_chon.count(ma) > 1})
    if trung:
        raise ValueError("Subnet ID IPv6 bị trùng: " + ", ".join(f"{ma:x}" for ma in trung))
    if any(not 0 <= ma < gioi_han for ma in da_chon):
        raise ValueError(f"Subnet ID IPv6 phải nằm trong 0 tới {gioi_han - 1:x}")

    da_dung, ma_ke_tiep = set(da_chon), 0
    dau_khoi = int(khoi6.network_address)
    for p in phan_bo:
        ma = p.subnet.ma_v6
        if ma is None:
            while ma_ke_tiep in da_dung:
                ma_ke_tiep += 1
            if ma_ke_tiep >= gioi_han:
                raise ValueError("Khối IPv6 đã hết subnet ID")
            ma = ma_ke_tiep
            da_dung.add(ma)
        # Subnet ID nằm ngay trước 64 bit cuối của địa chỉ: dịch trái 64 bit rồi cộng vào đầu khối.
        p.mang_v6, p.ma_v6 = ipaddress.IPv6Network((dau_khoi + (ma << 64), 64)), ma


def lam_sach(gia_tri):
    return "" if gia_tri is None else str(gia_tri).strip()


def doc_dau_vao(dau_vao):
    if not isinstance(dau_vao, dict):
        raise ValueError("Dữ liệu nhập không hợp lệ")

    chu_khoi = lam_sach(dau_vao.get("khoi_mang"))
    if not chu_khoi:
        raise ValueError("Chưa nhập khối mạng IPv4")
    try:
        if "/" not in chu_khoi:
            raise ValueError
        khoi = ipaddress.IPv4Network(chu_khoi)
    except ValueError:
        raise ValueError(f"Khối mạng '{chu_khoi}' không hợp lệ, cần địa chỉ mạng dạng a.b.c.d/n") from None

    chu_du_phong = lam_sach(dau_vao.get("du_phong")) or "20"
    try:
        du_phong = Fraction(chu_du_phong.replace(",", "."))
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"Tỉ lệ dự phòng '{chu_du_phong}' không hợp lệ") from None
    if not 0 <= du_phong <= 1000:
        raise ValueError("Tỉ lệ dự phòng phải từ 0 tới 1000%")

    chu_ipv6 = lam_sach(dau_vao.get("khoi_ipv6"))
    khoi6 = None
    if chu_ipv6:
        try:
            khoi6 = ipaddress.IPv6Network(chu_ipv6)
        except ValueError:
            raise ValueError(f"Khối IPv6 '{chu_ipv6}' không hợp lệ, cần địa chỉ mạng dạng 2001:db8:1::/48") from None

    cac_dong = dau_vao.get("subnet")
    if not isinstance(cac_dong, list):
        raise ValueError("Danh sách subnet không hợp lệ")
    if len(cac_dong) > TOI_DA_SUBNET:
        raise ValueError(f"Tối đa {TOI_DA_SUBNET} subnet")

    danh_sach, loi = [], []
    for so_dong, dong in enumerate(cac_dong, 1):
        if not isinstance(dong, dict):
            loi.append(f"Dòng {so_dong}: dữ liệu không hợp lệ")
            continue
        ten, chu_host, chu_ma = (lam_sach(dong.get(khoa)) for khoa in ("ten", "so_host", "ma_v6"))
        if not (ten or chu_host or chu_ma):
            continue
        loai = lam_sach(dong.get("loai")).lower() or "lan"

        loi_dong = []
        if not ten:
            loi_dong.append("chưa nhập tên subnet")
        elif len(ten) > TOI_DA_DO_DAI_TEN:
            loi_dong.append(f"tên dài quá {TOI_DA_DO_DAI_TEN} ký tự")
        so_host = None
        if not chu_host:
            loi_dong.append("chưa nhập số host")
        else:
            try:
                so_host = int(chu_host)
            except ValueError:
                loi_dong.append(f"số host '{chu_host}' không phải số nguyên")
            else:
                if so_host <= 0:
                    loi_dong.append("số host phải lớn hơn 0")
        if loai not in ("lan", "link"):
            loi_dong.append(f"loại '{loai}' không hợp lệ, chỉ nhận lan hoặc link")
        ma_v6 = None
        if chu_ma:
            try:
                ma_v6 = int(chu_ma, 16)
            except ValueError:
                loi_dong.append(f"subnet ID IPv6 '{chu_ma}' không phải số hex")

        if loi_dong:
            nhan = f"Dòng {so_dong} ( {ten[:TOI_DA_DO_DAI_TEN]} )" if ten else f"Dòng {so_dong}"
            loi.append(f"{nhan}: " + ", ".join(loi_dong))
        else:
            danh_sach.append(Subnet(ten, so_host, loai, ma_v6, len(danh_sach)))
    if loi:
        raise ValueError("\n".join(loi))
    if not danh_sach:
        raise ValueError("Chưa có subnet nào")

    da_gap, trung = set(), []
    for subnet in danh_sach:
        if subnet.ten.lower() in da_gap:
            trung.append(subnet.ten)
        da_gap.add(subnet.ten.lower())
    if trung:
        raise ValueError("Tên subnet bị trùng ( không phân biệt hoa thường ): " + ", ".join(trung))
    return khoi, du_phong, khoi6, danh_sach


def dong_ket_qua(stt, p):
    la_lan = p.subnet.loai == "lan"
    host_dau = p.mang.network_address + 1
    return {
        "stt": stt,
        "ten": p.subnet.ten,
        "loai": p.subnet.loai,
        "so_host": p.subnet.so_host,
        "so_can": p.so_can,
        "prefix": p.mang.prefixlen,
        "cidr": str(p.mang),
        "network": str(p.mang.network_address),
        "mask": str(p.mang.netmask),
        "host_dau": str(host_dau),
        "host_cuoi": str(p.mang.broadcast_address - 1),
        "gateway": str(host_dau) if la_lan else None,
        "broadcast": str(p.mang.broadcast_address),
        "dung_duoc": p.mang.num_addresses - 2,
        "ipv6": None if p.mang_v6 is None else {
            "ma": f"{p.ma_v6:04x}",
            "day_du": p.mang_v6.exploded,
            "rut_gon": p.mang_v6.compressed,
        },
    }


def chong_cong_thuc(chu):
    # Excel hiểu ô bắt đầu bằng = + - @ là công thức; thêm dấu ' để ô giữ nguyên là chữ.
    return "'" + chu if chu[:1] in ("=", "+", "-", "@") else chu


def tao_csv(cac_dong, co_ipv6):
    vung_dem = io.StringIO()
    ghi = csv.writer(vung_dem)
    ghi.writerow(TIEU_DE_IPV4 + (TIEU_DE_IPV6 if co_ipv6 else []))
    for d in cac_dong:
        la_lan = d["loai"] == "lan"
        hang = [d["stt"], chong_cong_thuc(d["ten"]), d["so_host"], d["so_can"] if la_lan else "đường nối",
                f"/{d['prefix']}", d["mask"], d["network"], f"{d['host_dau']} - {d['host_cuoi']}",
                d["gateway"] if la_lan else "không có", d["broadcast"], d["dung_duoc"]]
        if co_ipv6:
            hang += [d["ipv6"]["ma"], d["ipv6"]["day_du"], d["ipv6"]["rut_gon"]]
        ghi.writerow(hang)
    return vung_dem.getvalue()


def xu_ly(dau_vao):
    khoi, du_phong, khoi6, danh_sach = doc_dau_vao(dau_vao)
    phan_bo = cap_phat(khoi, danh_sach, du_phong)
    if khoi6 is not None:
        cap_ipv6(phan_bo, khoi6)
    cac_dong = [dong_ket_qua(stt, p) for stt, p in enumerate(phan_bo, 1)]
    da_cap = sum(p.mang.num_addresses for p in phan_bo)
    return {
        "khoi_mang": str(khoi),
        "tong_dia_chi": khoi.num_addresses,
        "du_phong": f"{float(du_phong):g}".replace(".", ","),
        "khoi_ipv6": None if khoi6 is None else str(khoi6),
        "subnet": cac_dong,
        "da_cap": da_cap,
        "con_trong": khoi.num_addresses - da_cap,
        "vung_trong": [str(vung) for vung in tim_vung_trong(khoi, phan_bo)],
        "csv": tao_csv(cac_dong, khoi6 is not None),
    }


def tinh_hoac_bao_loi(dau_vao):
    try:
        return xu_ly(dau_vao), None
    except ValueError as loi:
        return None, str(loi)
