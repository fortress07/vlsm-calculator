const formNhap = document.querySelector("#form-nhap");
const oKhoiMang = document.querySelector("#khoi-mang");
const oDuPhong = document.querySelector("#du-phong");
const oKhoiIpv6 = document.querySelector("#khoi-ipv6");
const thanBangNhap = document.querySelector("#bang-nhap tbody");
const khungTest = document.querySelector("#khung-test");
const khungCham = document.querySelector("#cham-test");
const khungLoi = document.querySelector("#khung-loi");
const khungKetQua = document.querySelector("#khung-ket-qua");
const danhSachTest = document.querySelector("#danh-sach-test");
const tongKetTest = document.querySelector("#tong-ket-test");
const nutChayHet = document.querySelector("#nut-chay-het");

const COT_IPV4 = ["STT", "Tên", "Số host", "Sau dự phòng", "Prefix", "Subnet mask", "Network",
  "Dải host dùng được", "Gateway", "Broadcast", "Dùng được"];
const COT_IPV6 = ["STT", "Tên", "Subnet ID", "IPv6 đầy đủ", "IPv6 rút gọn"];
const LOI_KET_NOI = "Không kết nối được tới máy chủ. Kiểm tra cửa sổ terminal đang chạy app.py còn mở không.";

let boTest = [];
let testDangChon = null;
let ketQuaHienTai = null;

// Mọi chữ đưa lên trang đều gán qua textContent, không dùng innerHTML,
// nên tên subnet có chứa thẻ HTML cũng chỉ hiện ra như chữ thường.
function taoPhanTu(the, chu, lop) {
  const phanTu = document.createElement(the);
  if (chu !== undefined) phanTu.textContent = chu;
  if (lop) phanTu.className = lop;
  return phanTu;
}

function taoO(lop, giaTri, goiY) {
  const o = taoPhanTu("input", undefined, lop);
  o.value = giaTri ?? "";
  o.placeholder = goiY;
  return o;
}

function themDong(subnet = {}) {
  const oLoai = taoPhanTu("select", undefined, "o-loai");
  for (const [giaTri, nhan] of [["lan", "LAN"], ["link", "Đường nối router"]]) {
    const luaChon = taoPhanTu("option", nhan);
    luaChon.value = giaTri;
    oLoai.append(luaChon);
  }
  oLoai.value = subnet.loai || "lan";
  const oSoHost = taoO("o-so-host", subnet.so_host, "60");
  oSoHost.inputMode = "numeric";
  const nutXoa = taoPhanTu("button", "×", "nut-xoa-dong");
  nutXoa.type = "button";
  nutXoa.title = "Xóa dòng này";

  const dong = document.createElement("tr");
  for (const thanhPhan of [taoO("o-ten", subnet.ten, "Dev"), oSoHost, oLoai, taoO("o-ma-v6", subnet.ma_v6, "tự động"), nutXoa]) {
    const oBang = document.createElement("td");
    oBang.append(thanhPhan);
    dong.append(oBang);
  }
  nutXoa.addEventListener("click", () => {
    dong.remove();
    if (!thanBangNhap.rows.length) themDong();
    boChonTest();
  });
  thanBangNhap.append(dong);
  return dong;
}

function docForm() {
  return {
    khoi_mang: oKhoiMang.value,
    du_phong: oDuPhong.value,
    khoi_ipv6: oKhoiIpv6.value,
    subnet: [...thanBangNhap.rows].map((dong) => ({
      ten: dong.querySelector(".o-ten").value,
      so_host: dong.querySelector(".o-so-host").value,
      loai: dong.querySelector(".o-loai").value,
      ma_v6: dong.querySelector(".o-ma-v6").value,
    })),
  };
}

function dienForm(dauVao) {
  oKhoiMang.value = dauVao.khoi_mang;
  oDuPhong.value = dauVao.du_phong;
  oKhoiIpv6.value = dauVao.khoi_ipv6;
  thanBangNhap.replaceChildren();
  dauVao.subnet.forEach((subnet) => themDong(subnet));
  if (!dauVao.subnet.length) themDong();
}

async function guiTinh(dauVao, maTest) {
  let phanHoi;
  try {
    phanHoi = await fetch("/api/tinh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ dau_vao: dauVao, ma_test: maTest ?? null }),
    });
  } catch {
    throw new Error(LOI_KET_NOI);
  }
  const duLieu = await phanHoi.json();
  if (!phanHoi.ok) throw new Error(duLieu.loi || `Máy chủ trả về mã ${phanHoi.status}`);
  return duLieu;
}

function taoHang(the, cacGiaTri) {
  const hang = document.createElement("tr");
  for (const giaTri of cacGiaTri) hang.append(taoPhanTu(the, String(giaTri)));
  return hang;
}

function veBang(bang, tieuDe, cacDong) {
  const dauBang = document.createElement("thead");
  dauBang.append(taoHang("th", tieuDe));
  const thanBang = document.createElement("tbody");
  for (const dong of cacDong) thanBang.append(taoHang("td", dong));
  bang.replaceChildren(dauBang, thanBang);
}

function veKetQua(kq) {
  document.querySelector("#dong-khoi").textContent =
    `Khối ${kq.khoi_mang} ( ${kq.tong_dia_chi} địa chỉ ), dự phòng ${kq.du_phong}%`;
  veBang(document.querySelector("#bang-ipv4"), COT_IPV4, kq.subnet.map((s) => {
    const laLan = s.loai === "lan";
    return [s.stt, s.ten, s.so_host, laLan ? s.so_can : "đường nối", `/${s.prefix}`, s.mask, s.network,
      `${s.host_dau} - ${s.host_cuoi}`, laLan ? s.gateway : "-", s.broadcast, s.dung_duoc];
  }));
  const vungTrong = kq.vung_trong.length ? kq.vung_trong.join(", ") : "không còn";
  document.querySelector("#dong-tong-ket").textContent =
    `Đã cấp ${kq.da_cap} địa chỉ cho ${kq.subnet.length} subnet, còn trống ${kq.con_trong} địa chỉ: ${vungTrong}`;
  document.querySelector("#phan-ipv6").hidden = !kq.khoi_ipv6;
  if (kq.khoi_ipv6) {
    veBang(document.querySelector("#bang-ipv6"), COT_IPV6,
      kq.subnet.map((s) => [s.stt, s.ten, s.ipv6.ma, s.ipv6.day_du, s.ipv6.rut_gon]));
  }
}

function hienPhanHoi({ ket_qua: ketQua, loi, cham }) {
  ketQuaHienTai = ketQua;
  khungLoi.textContent = loi || "";
  khungLoi.hidden = !loi;
  khungKetQua.hidden = !ketQua;
  if (ketQua) veKetQua(ketQua);
  if (cham && testDangChon) {
    hienCham(cham);
    danhDauTest(testDangChon.id, cham.dat);
  }
}

function hienCham(cham) {
  khungCham.className = cham.dat ? "cham dat" : "cham truot";
  khungCham.replaceChildren(taoPhanTu("strong", cham.dat ? "ĐẠT: kết quả khớp kỳ vọng" : "KHÔNG ĐẠT"));
  for (const dong of cham.chi_tiet) khungCham.append(taoPhanTu("div", dong));
  khungCham.hidden = false;
}

function danhDauTest(ma, dat) {
  const dau = danhSachTest.querySelector(`[data-ma="${ma}"] .dau-test`);
  dau.textContent = dat ? "✓" : "✗";
  dau.className = dat ? "dau-test dat" : "dau-test truot";
}

function veDanhSachTest() {
  let nhomTruoc = null;
  for (const ca of boTest) {
    if (ca.nhom !== nhomTruoc) {
      danhSachTest.append(taoPhanTu("h3", ca.nhom));
      nhomTruoc = ca.nhom;
    }
    const nut = taoPhanTu("button", undefined, "nut-test");
    nut.type = "button";
    nut.dataset.ma = ca.id;
    nut.append(taoPhanTu("span", String(ca.id), "so-test"), taoPhanTu("span", ca.ten, "ten-test"),
      taoPhanTu("span", "", "dau-test"));
    nut.addEventListener("click", () => chonTest(ca));
    danhSachTest.append(nut);
  }
}

function chonTest(ca) {
  dienForm(ca.dau_vao);
  testDangChon = ca;
  for (const nut of danhSachTest.querySelectorAll(".nut-test")) {
    nut.classList.toggle("dang-chon", nut.dataset.ma === String(ca.id));
  }
  document.querySelector("#ten-test").textContent = `Test ${ca.id}: ${ca.ten}`;
  document.querySelector("#mo-ta-test").textContent = ca.mo_ta;
  document.querySelector("#ky-vong-test").textContent = ca.ky_vong;
  khungCham.hidden = true;
  khungTest.hidden = false;
  khungLoi.hidden = true;
  khungKetQua.hidden = true;
  ketQuaHienTai = null;
  formNhap.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function boChonTest() {
  if (!testDangChon) return;
  testDangChon = null;
  khungTest.hidden = true;
  danhSachTest.querySelector(".dang-chon")?.classList.remove("dang-chon");
}

async function chayCaBoTest() {
  nutChayHet.disabled = true;
  tongKetTest.textContent = "Đang chạy...";
  let soDat = 0;
  try {
    for (const ca of boTest) {
      const { cham } = await guiTinh(ca.dau_vao, ca.id);
      danhDauTest(ca.id, cham.dat);
      if (cham.dat) soDat += 1;
    }
    tongKetTest.textContent = `${soDat}/${boTest.length} test đạt`;
  } catch (loi) {
    tongKetTest.textContent = loi.message;
  } finally {
    nutChayHet.disabled = false;
  }
}

function taiCsv() {
  if (!ketQuaHienTai) return;
  // Thêm BOM vào đầu tệp để Excel nhận ra UTF-8 và hiện đúng chữ có dấu.
  const tep = new Blob(["\ufeff" + ketQuaHienTai.csv], { type: "text/csv;charset=utf-8" });
  const duongDan = URL.createObjectURL(tep);
  const lienKet = document.createElement("a");
  lienKet.href = duongDan;
  lienKet.download = "ket_qua_vlsm.csv";
  document.body.append(lienKet);
  lienKet.click();
  lienKet.remove();
  setTimeout(() => URL.revokeObjectURL(duongDan), 1000);
}

function xoaHet() {
  boChonTest();
  dienForm({ khoi_mang: "", du_phong: "20", khoi_ipv6: "", subnet: [] });
  khungLoi.hidden = true;
  khungKetQua.hidden = true;
  ketQuaHienTai = null;
}

formNhap.addEventListener("submit", async (suKien) => {
  suKien.preventDefault();
  try {
    hienPhanHoi(await guiTinh(docForm(), testDangChon?.id));
  } catch (loi) {
    hienPhanHoi({ ket_qua: null, loi: loi.message });
  }
  const phanCanXem = testDangChon ? khungTest : (khungLoi.hidden ? khungKetQua : khungLoi);
  phanCanXem.scrollIntoView({ behavior: "smooth", block: "start" });
});
formNhap.addEventListener("input", boChonTest);
document.querySelector("#nut-them").addEventListener("click", () => {
  boChonTest();
  themDong().querySelector(".o-ten").focus();
});
document.querySelector("#nut-xoa-het").addEventListener("click", xoaHet);
document.querySelector("#nut-csv").addEventListener("click", taiCsv);
nutChayHet.addEventListener("click", chayCaBoTest);

themDong();
fetch("/api/bo-test")
  .then((phanHoi) => phanHoi.json())
  .then((duLieu) => {
    boTest = duLieu;
    veDanhSachTest();
  })
  .catch(() => {
    tongKetTest.textContent = LOI_KET_NOI;
  });
