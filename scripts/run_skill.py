#!/usr/bin/env python3
"""Python runner and input validator for fnt-sms-brandname-failover-router."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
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
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def export_markdown_report(payload: Dict[str, Any], out_path: Path) -> None:
    """Write a complete Markdown audit and checklist report to disk."""
    validation = validate_payload(payload)
    sections = [
        render_runbook(payload),
        "",
        "## Readiness Assessment",
        f"- Ready: {validation['ready']}",
        f"- Readiness Score: {validation['readinessPercent']}%",
        f"- Missing Fields: {', '.join(validation['missingFields']) or 'None'}",
        "",
        "## Key Rules & Guardrails",
    ]
    for rule in SKILL_SPEC["rules"]:
        sections.append(f"- {rule}")
    sections.append("")
    sections.append("## Common Pitfalls")
    for pitfall in SKILL_SPEC["pitfalls"]:
        sections.append(f"- {pitfall}")
    out_path.write_text("\n".join(sections) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
