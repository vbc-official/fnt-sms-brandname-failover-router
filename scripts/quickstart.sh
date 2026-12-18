#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="421"
SKILL_SLUG="fnt-sms-brandname-failover-router"
REPO_URL="https://github.com/vbc-official/fnt-sms-brandname-failover-router.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Cấu hình các kênh gửi OTP" "Thứ tự ưu tiên (ví dụ: 1. Zalo ZNS, 2. SMS Brandname chính, 3. SMS Brandname dự phòng / Voice OTP)."
  printf '  - %s: %s\n' "Thông tin kết nối nhà cung cấp" "Credentials của Zalo ZNS và ít nhất 1-2 cổng SMS Brandname (eSMS, SpeedSMS, Viettel, VNPT, Stringee)."
  printf '  - %s: %s\n' "Chính sách chống spam (Rate Limit)" "Khoảng cách tối thiểu giữa 2 lần gửi lại (cooldown 60s), giới hạn tối đa/giờ/SĐT (ví dụ 5 lần) và tối đa/ngày/IP."
  printf '  - %s: %s\n' "Cơ chế lưu mã OTP an toàn" "Redis lưu hash của OTP (SHA-256/HMAC) kèm `attempts_left` và `expires_at`, không lưu OTP dạng plaintext."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] OtpService với CSPRNG, lưu hash trong Redis và giới hạn 5 lần nhập sai."
  printf '%s\n' "2. [ ] MultiChannelOtpRouter hỗ trợ định tuyến ZNS -> SMS Brandname -> Voice OTP với Circuit Breaker."
  printf '%s\n' "3. [ ] Middleware Rate Limiter đa tầng (SĐT, IP, Cooldown 60s)."
  printf '%s\n' "4. [ ] Bảng log `otp_dispatch_logs` theo dõi tỷ lệ thành công và chi phí theo từng kênh."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
