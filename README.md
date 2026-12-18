# Thiết kế định tuyến dự phòng OTP đa kênh (ZNS -> SMS Brandname -> Voice)

> **Nhóm chuyên môn:** Tích hợp Web/App & Fintech Việt Nam | **Kho độc lập:** `vbc-official/fnt-sms-brandname-failover-router` | **Giấy phép:** MIT

Thiết kế bộ định tuyến gửi mã OTP đa kênh thông minh (Zalo ZNS -> SMS Brandname Viettel/VNPT/MobiFone qua eSMS/SpeedSMS -> Voice OTP), tối ưu chi phí, tự động chuyển kênh khi lỗi và chống spam OTP (OTP Bombing).

---

## 1. Chức năng cốt lõi của Skill

Skill này giúp AI Agent và người dùng thực hiện trọn vẹn nghiệp vụ **Thiết kế định tuyến dự phòng OTP đa kênh (ZNS -> SMS Brandname -> Voice)** theo quy trình chuẩn hóa:
1. **Kiểm tra & thu thập đủ đầu vào bắt buộc:** Tự động rà soát 4 trường dữ liệu đầu vào trước khi xử lý.
2. **Thực thi theo quy trình 5 bước chuẩn:** Dẫn dắt từng bước từ phân tích điều kiện, áp dụng căn cứ pháp lý đến hoàn thiện hồ sơ/kết quả đầu ra.
3. **Kiểm soát rủi ro & nghiệm thu:** Áp dụng các quy tắc kiểm soát bắt buộc, cảnh báo lỗi thường gặp và xuất checklist nghiệm thu 4 điểm.

## 2. Khi nào kích hoạt & Câu lệnh gọi mẫu

- Hệ thống cần tỷ lệ giao OTP thành công gần 100% nhưng vẫn tối ưu chi phí bằng cách ưu tiên kênh rẻ (ZNS) trước khi dùng SMS Brandname hoặc Voice.
- Nhà mạng hoặc một nhà cung cấp SMS gateway gặp sự cố nghẽn mạng cần tự động chuyển sang nhà cung cấp dự phòng.
- Hệ thống đang bị bot tấn công spam gửi OTP hàng loạt gây đốt tiền doanh nghiệp.

**Ví dụ câu lệnh gọi AI Agent (Prompt mẫu):**
- *"Áp dụng skill `fnt-sms-brandname-failover-router` để thực hiện: Thiết kế định tuyến dự phòng OTP đa kênh (ZNS -> SMS Brandname -> Voice)."*
- *"Kiểm tra dữ liệu đầu vào và lập checklist nghiệm thu cho nghiệp vụ Thiết kế định tuyến dự phòng OTP đa kênh (ZNS -> SMS Brandname -> Voice)."*
- *"Hướng dẫn chi tiết từng bước và cảnh báo lỗi thường gặp khi làm Thiết kế định tuyến dự phòng OTP đa kênh (ZNS -> SMS Brandname -> Voice)."*

## 3. Căn cứ pháp lý & Chuẩn nghiệp vụ

- Nghị định 91/2020/NĐ-CP về chống tin nhắn rác, thư điện tử rác, cuộc gọi rác (yêu cầu đăng ký Brandname chính chủ khi gửi SMS doanh nghiệp).
- Quy định định tuyến nội mạng (On-net) và liên mạng của các nhà mạng Việt Nam (Viettel, MobiFone, Vinaphone).
- Nguyên tắc bảo mật xác thực OTP: thời gian sống ngắn (TTL 3-5 phút), giới hạn số lần nhập sai (max 5 lần) và Rate Limit theo SĐT + IP + Device.

## 4. Dữ liệu đầu vào cần chuẩn bị

| Trường dữ liệu | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Cấu hình các kênh gửi OTP** | Thứ tự ưu tiên (ví dụ: 1. Zalo ZNS, 2. SMS Brandname chính, 3. SMS Brandname dự phòng / Voice OTP). |
| **Thông tin kết nối nhà cung cấp** | Credentials của Zalo ZNS và ít nhất 1-2 cổng SMS Brandname (eSMS, SpeedSMS, Viettel, VNPT, Stringee). |
| **Chính sách chống spam (Rate Limit)** | Khoảng cách tối thiểu giữa 2 lần gửi lại (cooldown 60s), giới hạn tối đa/giờ/SĐT (ví dụ 5 lần) và tối đa/ngày/IP. |
| **Cơ chế lưu mã OTP an toàn** | Redis lưu hash của OTP (SHA-256/HMAC) kèm `attempts_left` và `expires_at`, không lưu OTP dạng plaintext. |

**Mẫu JSON đầu vào (`input.json`):**
```json
{
  "Cấu hình các kênh gửi OTP": "<Thứ tự ưu tiên (ví dụ: 1. Zalo ZNS, 2. SMS Brand>",
  "Thông tin kết nối nhà cung cấp": "<Credentials của Zalo ZNS và ít nhất 1-2 cổng SMS>",
  "Chính sách chống spam (Rate Limit)": "<Khoảng cách tối thiểu giữa 2 lần gửi lại (cooldo>",
  "Cơ chế lưu mã OTP an toàn": "<Redis lưu hash của OTP (SHA-256/HMAC) kèm `attem>"
}
```

## 5. Quy trình thực hiện chi tiết từng bước

### Bước 1: Triển khai lớp bảo vệ chống OTP Bombing trước khi định tuyến
  - Kiểm tra cooldown 60 giây cho mỗi số điện thoại; áp dụng sliding window rate limit theo SĐT (tối đa 5 OTP/giờ), theo IP và yêu cầu CAPTCHA nếu phát hiện bất thường.
  - Sinh mã OTP ngẫu nhiên an toàn bằng `crypto.randomInt(100000, 1000000)`, lưu bản băm HMAC-SHA256 vào Redis với TTL 300 giây và bộ đếm `attempts = 0`.

### Bước 2: Thiết kế Router định tuyến theo thứ tự ưu tiên chi phí
  - Bước 1 (Kênh ưu tiên): Kiểm tra nếu SĐT chưa bị đánh dấu 'không có Zalo' trong cache, gọi gửi qua Zalo ZNS với timeout ngắn (<= 3 giây).
  - Bước 2 (Failover ngay lập tức): Nếu ZNS trả lỗi không có tài khoản (-108), chặn tin (-114), hết tiền (-109) hoặc timeout, lập tức chuyển sang SMS Brandname không cần chờ người dùng bấm gửi lại.

### Bước 3: Xử lý dự phòng chéo nhà cung cấp SMS & Voice OTP
  - Nếu cổng SMS Brandname chính trả lỗi HTTP 5xx hoặc Circuit Breaker đang mở, chuyển sang cổng SMS dự phòng.
  - Khi người dùng bấm nút 'Không nhận được SMS - Gọi điện đọc mã' hoặc sau 2 lần SMS thất bại, kích hoạt kênh Voice OTP.

### Bước 4: Xác thực OTP an toàn và thu hồi ngay sau khi dùng
  - Khi user nhập OTP, kiểm tra `attempts < 5`; nếu sai tăng `attempts`, nếu đạt 5 lần sai thì xóa khóa OTP buộc gửi lại mã mới.
  - Khi khớp đúng OTP bằng so sánh hằng thời gian, xóa ngay khóa OTP trong Redis để đảm bảo mã chỉ dùng được 1 lần.

### Bước 5: Theo dõi Delivery Report (DLR) và tự động tối ưu kênh
  - Lưu vết kết quả gửi từng kênh (channel_used, provider_msg_id, latency_ms, cost_estimate, status).
  - Nếu một số điện thoại từng báo lỗi không dùng Zalo (-108), cache cờ `no_zalo` trong 7 ngày để các lần OTP sau đi thẳng qua SMS giảm độ trễ.

## 6. Công thức, Định mức & Quy tắc kiểm soát

- Luôn sinh OTP bằng CSPRNG (`crypto.randomInt`), tuyệt đối không dùng `Math.random()`.
- Giới hạn xác thực: tối đa 5 lần nhập sai cho 1 mã OTP; quá 5 lần phải vô hiệu hóa mã đó để chống brute-force 6 chữ số.
- Thời gian chờ timeout gọi API ZNS trước khi failover sang SMS tối đa 3000ms để không làm người dùng chờ lâu.

## 7. Lỗi thường gặp & Checklist nghiệm thu

### Lỗi thực tế cần tránh
- [!] Không đặt Rate Limit hoặc CAPTCHA ở API gửi OTP khiến kẻ xấu dùng script gửi hàng chục nghìn tin SMS đốt sạch tiền tài khoản.
- [!] Sinh OTP mới khác với OTP cũ khi failover từ ZNS sang SMS làm người dùng nhận được mã khác hoặc nhập mã cũ bị báo sai.
- [!] Lưu OTP dạng plaintext trong log ứng dụng gây lộ mã xác thực nếu lộ file log.

### Checklist đầu ra bắt buộc
- [ ] OtpService với CSPRNG, lưu hash trong Redis và giới hạn 5 lần nhập sai.
- [ ] MultiChannelOtpRouter hỗ trợ định tuyến ZNS -> SMS Brandname -> Voice OTP với Circuit Breaker.
- [ ] Middleware Rate Limiter đa tầng (SĐT, IP, Cooldown 60s).
- [ ] Bảng log `otp_dispatch_logs` theo dõi tỷ lệ thành công và chi phí theo từng kênh.

## 8. Hướng dẫn Cài đặt & Cấu trúc Kho

### Cài đặt trực tiếp vào dự án / công cụ AI
```bash
git clone https://github.com/vbc-official/fnt-sms-brandname-failover-router.git
```

- **Antigravity Plugin:** chép thư mục này vào `%USERPROFILE%\.gemini\config\plugins\fnt-sms-brandname-failover-router` (Windows) hoặc `~/.gemini/config/plugins/fnt-sms-brandname-failover-router` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** chép `skills/fnt-sms-brandname-failover-router/` vào `.agents/skills/fnt-sms-brandname-failover-router` hoặc `.claude/skills/fnt-sms-brandname-failover-router`.

### Cấu trúc tệp trong Repository
```text
fnt-sms-brandname-failover-router/
├── SKILL.md                              # Hướng dẫn chuẩn cho AI Agent (YAML + 6 mục)
├── skills/fnt-sms-brandname-failover-router/SKILL.md         # Bản tương thích Plugin/Agents
├── plugin.json                           # Metadata Antigravity Plugin
├── README.md                             # Tài liệu hướng dẫn đầy đủ
└── assets/icon.svg
```

## Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
