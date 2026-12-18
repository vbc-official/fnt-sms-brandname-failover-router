import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
  "id": "421",
  "slug": "fnt-sms-brandname-failover-router",
  "title": "Thiết kế định tuyến dự phòng OTP đa kênh (ZNS -> SMS Brandname -> Voice)",
  "description": "Thiết kế bộ định tuyến gửi mã OTP đa kênh thông minh (Zalo ZNS -> SMS Brandname Viettel/VNPT/MobiFone qua eSMS/SpeedSMS -> Voice OTP), tối ưu chi phí, tự động chuyển kênh khi lỗi và chống spam OTP (OTP Bombing).",
  "category": "Tích hợp Web/App & Fintech Việt Nam",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Cấu hình các kênh gửi OTP",
      "detail": "Thứ tự ưu tiên (ví dụ: 1. Zalo ZNS, 2. SMS Brandname chính, 3. SMS Brandname dự phòng / Voice OTP)."
    },
    {
      "field": "Thông tin kết nối nhà cung cấp",
      "detail": "Credentials của Zalo ZNS và ít nhất 1-2 cổng SMS Brandname (eSMS, SpeedSMS, Viettel, VNPT, Stringee)."
    },
    {
      "field": "Chính sách chống spam (Rate Limit)",
      "detail": "Khoảng cách tối thiểu giữa 2 lần gửi lại (cooldown 60s), giới hạn tối đa/giờ/SĐT (ví dụ 5 lần) và tối đa/ngày/IP."
    },
    {
      "field": "Cơ chế lưu mã OTP an toàn",
      "detail": "Redis lưu hash của OTP (SHA-256/HMAC) kèm `attempts_left` và `expires_at`, không lưu OTP dạng plaintext."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Triển khai lớp bảo vệ chống OTP Bombing trước khi định tuyến",
      "actions": [
        "Kiểm tra cooldown 60 giây cho mỗi số điện thoại; áp dụng sliding window rate limit theo SĐT (tối đa 5 OTP/giờ), theo IP và yêu cầu CAPTCHA nếu phát hiện bất thường.",
        "Sinh mã OTP ngẫu nhiên an toàn bằng `crypto.randomInt(100000, 1000000)`, lưu bản băm HMAC-SHA256 vào Redis với TTL 300 giây và bộ đếm `attempts = 0`."
      ]
    },
    {
      "stepTitle": "Thiết kế Router định tuyến theo thứ tự ưu tiên chi phí",
      "actions": [
        "Bước 1 (Kênh ưu tiên): Kiểm tra nếu SĐT chưa bị đánh dấu 'không có Zalo' trong cache, gọi gửi qua Zalo ZNS với timeout ngắn (<= 3 giây).",
        "Bước 2 (Failover ngay lập tức): Nếu ZNS trả lỗi không có tài khoản (-108), chặn tin (-114), hết tiền (-109) hoặc timeout, lập tức chuyển sang SMS Brandname không cần chờ người dùng bấm gửi lại."
      ]
    },
    {
      "stepTitle": "Xử lý dự phòng chéo nhà cung cấp SMS & Voice OTP",
      "actions": [
        "Nếu cổng SMS Brandname chính trả lỗi HTTP 5xx hoặc Circuit Breaker đang mở, chuyển sang cổng SMS dự phòng.",
        "Khi người dùng bấm nút 'Không nhận được SMS - Gọi điện đọc mã' hoặc sau 2 lần SMS thất bại, kích hoạt kênh Voice OTP."
      ]
    },
    {
      "stepTitle": "Xác thực OTP an toàn và thu hồi ngay sau khi dùng",
      "actions": [
        "Khi user nhập OTP, kiểm tra `attempts < 5`; nếu sai tăng `attempts`, nếu đạt 5 lần sai thì xóa khóa OTP buộc gửi lại mã mới.",
        "Khi khớp đúng OTP bằng so sánh hằng thời gian, xóa ngay khóa OTP trong Redis để đảm bảo mã chỉ dùng được 1 lần."
      ]
    },
    {
      "stepTitle": "Theo dõi Delivery Report (DLR) và tự động tối ưu kênh",
      "actions": [
        "Lưu vết kết quả gửi từng kênh (channel_used, provider_msg_id, latency_ms, cost_estimate, status).",
        "Nếu một số điện thoại từng báo lỗi không dùng Zalo (-108), cache cờ `no_zalo` trong 7 ngày để các lần OTP sau đi thẳng qua SMS giảm độ trễ."
      ]
    }
  ],
  "rules": [
    "Luôn sinh OTP bằng CSPRNG (`crypto.randomInt`), tuyệt đối không dùng `Math.random()`.",
    "Giới hạn xác thực: tối đa 5 lần nhập sai cho 1 mã OTP; quá 5 lần phải vô hiệu hóa mã đó để chống brute-force 6 chữ số.",
    "Thời gian chờ timeout gọi API ZNS trước khi failover sang SMS tối đa 3000ms để không làm người dùng chờ lâu."
  ],
  "pitfalls": [
    "Không đặt Rate Limit hoặc CAPTCHA ở API gửi OTP khiến kẻ xấu dùng script gửi hàng chục nghìn tin SMS đốt sạch tiền tài khoản.",
    "Sinh OTP mới khác với OTP cũ khi failover từ ZNS sang SMS làm người dùng nhận được mã khác hoặc nhập mã cũ bị báo sai.",
    "Lưu OTP dạng plaintext trong log ứng dụng gây lộ mã xác thực nếu lộ file log."
  ],
  "checklist": [
    "OtpService với CSPRNG, lưu hash trong Redis và giới hạn 5 lần nhập sai.",
    "MultiChannelOtpRouter hỗ trợ định tuyến ZNS -> SMS Brandname -> Voice OTP với Circuit Breaker.",
    "Middleware Rate Limiter đa tầng (SĐT, IP, Cooldown 60s).",
    "Bảng log `otp_dispatch_logs` theo dõi tỷ lệ thành công và chi phí theo từng kênh."
  ]
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
