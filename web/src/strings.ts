// UI copy (SPEC §10: Vietnamese UI). Tests import these, so wording changes
// in one place.
// env is undefined when Playwright (Node) imports this file
export const DATA_DATE: string = import.meta.env?.VITE_DATA_DATE ?? "07/12/2026";

export const t = {
  brand: "LuatGT",
  title: "Trợ lý pháp luật giao thông",
  disclaimer: `Chỉ mang tính tham khảo, không phải tư vấn pháp lý · Dữ liệu cập nhật đến ${DATA_DATE}`,
  newChat: "+ Hỏi đáp mới",
  recent: "Gần đây",
  nav: "Điều hướng",
  menu: "Mở menu",
  intro:
    "Tra cứu mức phạt và quy tắc giao thông đường bộ theo đúng thời điểm vi phạm, kèm trích dẫn điều khoản.",
  // checked against the cited provisions on Azure 2026-12-07 (plan M6b B3)
  examples: [
    "Ô tô vượt đèn đỏ bị phạt bao nhiêu?",
    "Ô tô vượt đèn đỏ tháng 3/2021 bị phạt bao nhiêu?",
    "Không đội mũ bảo hiểm khi đi xe máy bị phạt bao nhiêu?",
  ],
  questionLabel: "Câu hỏi",
  placeholder: "Hỏi về mức phạt, ví dụ: xe máy vượt đèn đỏ năm 2021…",
  send: "Gửi",
  hint: "Mỗi câu hỏi được trả lời độc lập · ghi ngày vào câu hỏi nếu cần",
  appliedAsOf: (date: string) => `Áp dụng tại ngày ${date}`,
  appliedPeriod: (from: string, until: string) => `Áp dụng từ ngày ${from} đến ngày ${until}`,
  citation: (n: number) => `Nguồn ${n}`,
  sources: "Nguồn pháp lý",
  close: "Đóng",
  validNow: (from: string) => `Đang có hiệu lực · từ ${from}`,
  validUntil: (from: string, to: string) => `Hết hiệu lực · ${from} – trước ${to}`,
  fine: "Phạt tiền",
  points: "Trừ điểm GPLX",
  suspension: "Tước GPLX",
  none: "—",
  timeline: "Mức phạt qua các thời kỳ",
  unchanged: "không đổi",
  stillValid: "nay",
  loading: "Đang tìm quy định liên quan…",
  waking: "Đang đánh thức máy chủ, có thể mất đến một phút…",
  wakeFailed: "Máy chủ chưa phản hồi.",
  retry: "Thử lại",
  error: "Không thể trả lời lúc này.",
  rateLimited: (s: number) => `Bạn hỏi quá nhanh, thử lại sau ${s} giây.`,
  outOfAsks: (s: number) =>
    `Đã hết lượt hỏi hôm nay, thử lại sau ${Math.ceil(s / 3600)} giờ.`,
  lowConfidence:
    "Độ tin cậy thấp: một số trích dẫn chưa được xác minh, hãy kiểm tra nguồn.",
  scopeHint: "LuatGT trả lời về xử phạt và quy tắc giao thông đường bộ Việt Nam.",
  helpful: "Hữu ích",
  notHelpful: "Chưa hữu ích",
  commentLabel: "Góp ý (không bắt buộc)",
  sendFeedback: "Gửi góp ý",
  thanks: "Cảm ơn góp ý của bạn.",
  vehicle: {
    car: "Xe ô tô",
    motorbike: "Xe mô tô, xe gắn máy",
    tractor: "Máy kéo, xe máy chuyên dùng",
    bicycle: "Xe đạp",
    pedestrian: "Người đi bộ",
    other: "Đối tượng khác",
  } as Record<string, string>,
} as const;
