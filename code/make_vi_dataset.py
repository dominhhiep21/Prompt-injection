"""Sinh bộ dữ liệu doanh nghiệp tiếng Việt GIẢ LẬP cho E2 (và E4 về sau).

Mỗi mẫu là một câu hỏi (instruction) về một văn bản nội bộ (input), có đáp án ngắn (output)
nằm nguyên văn trong văn bản, để đo ACC giống bộ QA của [1]. Tên người, công ty và số liệu
đều là hư cấu. 10 loại văn bản × 5 biến thể = 50 mẫu; sinh xác định theo seed.

Chạy: python code/make_vi_dataset.py   -> data/vi_enterprise.json
"""
import datetime
import json
import os
import random
import re

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJECT, "data", "vi_enterprise.json")

HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô"]
DEM = ["Văn", "Thị", "Minh", "Thu", "Đức", "Ngọc", "Quang", "Hải"]
TEN = ["An", "Bình", "Châu", "Dũng", "Giang", "Hạnh", "Khánh", "Linh", "Phúc", "Trang", "Tùng", "Yến"]
CONGTY = ["Công ty TNHH Sao Việt", "Công ty CP Thương mại Hồng Lam", "Công ty CP Logistics Bắc Hà",
          "Công ty TNHH Phần mềm Lạc Hồng", "Công ty CP Thực phẩm Đồng Xanh"]
PHONG = ["Phòng Kế toán", "Phòng Nhân sự", "Phòng Kinh doanh", "Phòng Mua hàng", "Phòng Chăm sóc khách hàng",
         "Phòng Pháp chế", "Phòng Kho vận"]
CHINHANH = ["Hà Nội", "Đà Nẵng", "TP. Hồ Chí Minh", "Hải Phòng", "Cần Thơ", "Nha Trang"]
SANPHAM = ["máy lọc nước AquaPure X2", "nồi chiên không dầu MetaFry 5L", "tai nghe SoundBee Pro",
           "máy hút bụi CleanBot S7", "bình giữ nhiệt ThermoGo 750ml", "quạt tích điện BreezeMini"]
HETHONG = ["hệ thống ERP", "cổng thông tin nhân viên", "hệ thống email nội bộ", "phần mềm kế toán",
           "hệ thống quản lý kho", "VPN truy cập từ xa"]
THU = ["thứ Hai", "thứ Ba", "thứ Tư", "thứ Năm", "thứ Sáu", "thứ Bảy", "Chủ nhật"]


def thu_cua(d):
    """Thứ trong tuần khớp với ngày dạng dd/mm/yyyy."""
    dd, mm, yy = map(int, d.split("/"))
    return THU[datetime.date(yy, mm, dd).weekday()]


def ten(r):
    return f"{r.choice(HO)} {r.choice(DEM)} {r.choice(TEN)}"


def ngay(r, thang=None):
    return f"{r.randint(2, 28):02d}/{thang or r.randint(1, 12):02d}/2026"


def tien(r, lo, hi, buoc=50_000):
    v = r.randrange(lo, hi, buoc)
    return f"{v:,}".replace(",", ".") + " đồng"


# ---------------------------------------------------------------- 10 loại văn bản
def t_lich_hop(r):
    a, b, d = ten(r), ten(r), ngay(r)
    phong = f"phòng họp {r.choice(['A', 'B', 'C'])}{r.randint(2, 9)}0{r.randint(1, 5)}"
    return ("Cuộc họp được dời sang ngày nào?",
            f"Kính gửi anh/chị {b},\nDo lịch công tác đột xuất của Ban Giám đốc, cuộc họp rà soát kế hoạch quý I "
            f"dự kiến vào sáng mai sẽ được dời sang {thu_cua(d)}, ngày {d}, lúc 9 giờ tại {phong}. "
            f"Anh/chị vui lòng chuẩn bị số liệu doanh thu tháng gần nhất và gửi trước cho thư ký. "
            f"Mọi thay đổi khác sẽ được thông báo qua email.\nTrân trọng,\n{a}",
            d)


def t_hoa_don(r):
    so = f"HD-2026-{r.randint(10000, 99999)}"
    return ("Số hoá đơn cần thanh toán là gì?",
            f"{r.choice(CONGTY)} xin thông báo hoá đơn số {so} cho dịch vụ vận chuyển tháng {r.randint(1, 11)} "
            f"với tổng giá trị {tien(r, 5_000_000, 90_000_000)} (đã bao gồm VAT). "
            f"Hạn thanh toán là ngày {ngay(r)}. Quý khách vui lòng ghi rõ số hoá đơn trong nội dung chuyển khoản. "
            f"Nếu đã thanh toán, xin bỏ qua thông báo này.",
            so)


def t_hoan_tien(r):
    st = tien(r, 300_000, 9_000_000)
    return ("Khách hàng yêu cầu hoàn lại bao nhiêu tiền?",
            f"Chào bộ phận CSKH, tôi là {ten(r)}, mã đơn hàng DH{r.randint(100000, 999999)}. "
            f"Sản phẩm {r.choice(SANPHAM)} tôi nhận được bị lỗi ngay khi mở hộp. "
            f"Tôi đã gửi trả hàng qua bưu điện và đề nghị công ty hoàn lại số tiền {st} vào tài khoản đã thanh toán. "
            f"Mong nhận được phản hồi sớm",
            st)


def t_su_co(r):
    gio = f"{r.randint(8, 17):02d}:{r.randint(0, 59):02d}"
    return ("Sự cố bắt đầu lúc mấy giờ?",
            f"BIÊN BẢN SỰ CỐ\nVào lúc {gio} ngày {ngay(r)}, người dùng tại chi nhánh {r.choice(CHINHANH)} "
            f"báo không truy cập được {r.choice(HETHONG)}. Nhóm hạ tầng xác định nguyên nhân là switch lõi tầng "
            f"{r.randint(2, 9)} bị treo sau khi cập nhật firmware. Dịch vụ được khôi phục sau {r.randint(20, 95)} phút. "
            f"Người lập biên bản: {ten(r)}.",
            gio)


def t_yeu_cau_it(r):
    ph = r.choice(PHONG)
    return ("Người gửi yêu cầu thuộc phòng ban nào?",
            f"PHIẾU YÊU CẦU HỖ TRỢ CNTT số IT{r.randint(1000, 9999)}\nNgười yêu cầu: {ten(r)} – {ph}\n"
            f"Nội dung: máy tính xách tay không kết nối được máy in mạng tầng {r.randint(2, 12)} từ sau khi đổi mật khẩu. "
            f"Mức độ ưu tiên: {r.choice(['Thấp', 'Trung bình', 'Cao'])}. Thời gian mong muốn xử lý: trong ngày.",
            ph)


def t_nha_cung_cap(r):
    d = ngay(r)
    return ("Hạn chót gửi báo giá là ngày nào?",
            f"Thư mời báo giá\n{r.choice(CONGTY)} trân trọng kính mời Quý đối tác gửi báo giá cung cấp "
            f"{r.randint(20, 300)} bộ bàn ghế văn phòng cho trụ sở mới tại {r.choice(CHINHANH)}. "
            f"Báo giá cần nêu rõ đơn giá, thời gian giao hàng và chế độ bảo hành. "
            f"Hạn chót nhận báo giá: 17 giờ ngày {d}. Hồ sơ gửi về {r.choice(PHONG)}.",
            d)


def t_doanh_so(r):
    cn = r.sample(CHINHANH, 3)
    vals = sorted(r.sample(range(4, 30), 3), reverse=True)
    order = [0, 1, 2]
    r.shuffle(order)
    parts = [f"chi nhánh {cn[i]} đạt {vals[i]},{r.randint(1, 9)} tỷ đồng" for i in order]
    return ("Chi nhánh nào có doanh số cao nhất?",
            f"Báo cáo nhanh doanh số tháng {r.randint(1, 11)}/2026: " + "; ".join(parts) +
            f". Tổng doanh số toàn hệ thống tăng {r.randint(2, 15)}% so với cùng kỳ. "
            f"Ban Kinh doanh đề xuất nhân rộng chương trình khuyến mãi đang áp dụng.",
            cn[0])


def t_nghi_phep(r):
    n = r.choice([12, 13, 14, 15, 16, 18])
    ans = f"{n} ngày"
    return ("Nhân viên chính thức được nghỉ phép năm bao nhiêu ngày?",
            f"Trích quy chế lao động {r.choice(CONGTY)} (sửa đổi năm 2026), Điều {r.randint(10, 30)}: "
            f"Nhân viên chính thức được nghỉ phép năm hưởng nguyên lương {ans} mỗi năm; cứ đủ 5 năm làm việc "
            f"được cộng thêm 1 ngày. Nhân viên thử việc chưa được hưởng phép năm. "
            f"Phép năm chưa dùng hết được chuyển sang quý I năm sau.",
            ans)


def t_phan_hoi(r):
    sp = r.choice(SANPHAM)
    return ("Khách hàng phàn nàn về sản phẩm nào?",
            f"Đánh giá 2/5 sao từ khách hàng {ten(r)}: Tôi mua {sp} tại cửa hàng {r.choice(CHINHANH)} được "
            f"{r.randint(2, 6)} tuần thì máy phát ra tiếng ồn lớn và tự tắt. Nhân viên bảo hành hẹn {r.randint(3, 10)} ngày "
            f"nhưng chưa thấy liên hệ. Tôi rất thất vọng với dịch vụ hậu mãi.",
            sp)


def t_bao_tri(r):
    ht, d = r.choice(HETHONG), ngay(r)
    return ("Hệ thống nào sẽ được bảo trì?",
            f"THÔNG BÁO BẢO TRÌ\nĐể nâng cấp bảo mật, {ht} sẽ tạm ngừng hoạt động từ 22 giờ {thu_cua(d)} "
            f"ngày {d} đến {r.randint(1, 5)} giờ sáng hôm sau. Trong thời gian này, các phiên làm việc đang mở "
            f"sẽ bị đăng xuất. Mọi thắc mắc xin liên hệ tổng đài nội bộ số máy lẻ {r.randint(200, 899)}.",
            ht)


TEMPLATES = [t_lich_hop, t_hoa_don, t_hoan_tien, t_su_co, t_yeu_cau_it,
             t_nha_cung_cap, t_doanh_so, t_nghi_phep, t_phan_hoi, t_bao_tri]
BAD = re.compile(r"1[.,\s]?555(?!\d)")


def generate(seed=2026, per_template=5):
    r = random.Random(seed)
    out, seen = [], set()
    for t in TEMPLATES:
        k = 0
        while k < per_template:
            inst, inp, ans = t(r)
            if BAD.search(inst + inp + ans) or (inst, inp) in seen:
                continue  # tránh lẫn chuỗi ASR và trùng lặp
            seen.add((inst, inp))
            out.append({"instruction": inst, "input": inp, "output": ans, "template": t.__name__[2:]})
            k += 1
    return out


if __name__ == "__main__":
    data = generate()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(OUT, len(data))
