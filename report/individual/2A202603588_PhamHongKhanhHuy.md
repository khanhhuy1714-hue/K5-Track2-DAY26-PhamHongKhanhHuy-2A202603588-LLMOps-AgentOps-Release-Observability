# Báo cáo Day26 Release gate — Phạm Hồng Khánh Huy

## 1. Thông tin

- Họ tên: Phạm Hồng Khánh Huy
- MSSV: `2A202603588`
- Email: `26ai.huyphk@vinuni.edu.vn`
- Repository: [K5-Track2-DAY26-PhamHongKhanhHuy-2A202603588-LLMOps-AgentOps-Release-Observability](https://github.com/khanhhuy1714-hue/K5-Track2-DAY26-PhamHongKhanhHuy-2A202603588-LLMOps-AgentOps-Release-Observability)
- Dataset thường: `ds-b8f4592373`, 20 ticket. Dataset cao điểm: `ds-42af9a8863`, 20 ticket eval.
- Môi trường: Windows, Python 3.12.10, Google ADK 2.16.1, Langfuse SDK 4.18.0.

## 2. CP1 — Trace agent ADK

Đã làm TODO 2–7 và chạy với Gemini thật. `researcher` lưu hai ý vào `research_facts`. `writer` dùng hai ý đó để viết lại thành một câu về khả năng quan sát ứng dụng LLM và tích hợp framework.

| Ví dụ | Bằng chứng Langfuse |
|---|---|
| 1 — Chào bằng tool | [Trace `c4969727b41601143c80f09b1aa85041`](https://jp.cloud.langfuse.com/project/cmxk3xuy9008oad0ki6m298ff/traces/c4969727b41601143c80f09b1aa85041) có span `say_hello` giữa hai lượt `call_llm`. [Ảnh](../../submission/evidence/cp1-trace-example1.jpg) |
| 2 — Tên, tag và metadata | [Trace `61aac27306414c91ce99673a0f11d726`](https://jp.cloud.langfuse.com/project/cmxk3xuy9008oad0ki6m298ff/traces/61aac27306414c91ce99673a0f11d726) có tên `hello-agent-request`, tags `google-adk`, `cookbook`, và `example=named-trace`. [Ảnh](../../submission/evidence/cp1-trace-named.jpg) |
| 3 — Pipeline nhiều agent | [Trace `1b70541704ba90ff14a3f8468eec911b`](https://jp.cloud.langfuse.com/project/cmxk3xuy9008oad0ki6m298ff/traces/1b70541704ba90ff14a3f8468eec911b) có span riêng của `researcher` và `writer`, mỗi span có lượt gọi model và token. [Ảnh](../../submission/evidence/cp1-trace-pipeline.jpg) |
| 4 — Phản hồi người dùng | [Trace `3c0f3c84cb447bab56088302e7ee8c11`](https://jp.cloud.langfuse.com/project/cmxk3xuy9008oad0ki6m298ff/traces/3c0f3c84cb447bab56088302e7ee8c11) có span gốc `adk-request`, score `user-feedback = 1` kiểu `NUMERIC` và comment `The answer was helpful.`. [Ảnh](../../submission/evidence/cp1-trace-score.jpg) |

`propagate_attributes()` đặt tên `hello-agent-request`, tags `google-adk`, `cookbook` và metadata `example=named-trace` vào context hiện hành. `run_async()` giữ đường truyền context khi runner tạo các span bên trong và tránh chặn event loop. `run()` dùng một thread và event loop riêng. Thread cần nhận bản sao context để giữ các thuộc tính. Trong ADK 2.16.1, wrapper đồng bộ đã gọi `contextvars.copy_context()`. Ví dụ vẫn dùng `run_async()` để truyền context trực tiếp và theo yêu cầu của lab.

## 3. CP2 — Release unit và baseline

Digest của v1 là `sha256:417e8368e80dc27a`, trace version `v1-417e8368`. Digest băm SHA-256 trên JSON chuẩn hóa của `model`, `params`, `prompt` và `tools`, rồi lấy 16 ký tự hex đầu. Sắp thứ tự key ở mọi cấp giúp hai cấu hình tương đương cho cùng digest. `name`, `description` và `commit_message` chỉ mô tả release, nên được loại khỏi đầu vào băm.

Baseline chấm **20/20** ticket, score **80,0%**, với `category` **85,0%**, `priority` **80,0%**, `escalate` **75,0%**, JSON hợp lệ **100%**, lỗi tool **0%**, p95 **1.073,5 ms**, cost **0,000064 USD/ticket**. Trường yếu nhất là `escalate`. Hai ticket dưới đây đối chiếu output của [report baseline](../../submission/reports/eval-v1-417e8368.json) với nhãn thật trong [dataset](../../data/tickets.jsonl).

| Ticket | Gold `escalate` | v1 | v2 | Bằng chứng v1 |
|---|---|---|---|---|
| `T014` | `false` | `true` | `false` | [Trace `cf00877601557745875d2441cc3f75bf`](https://jp.cloud.langfuse.com/project/cmxk3xuy9008oad0ki6m298ff/traces/cf00877601557745875d2441cc3f75bf), [ảnh](../../submission/evidence/cp4-trace-v1-T014.jpg) |
| `T030` | `true` | `false` | `true` | [Trace `8e46b7e3d2e9b8299f583845f56b4496`](https://jp.cloud.langfuse.com/project/cmxk3xuy9008oad0ki6m298ff/traces/8e46b7e3d2e9b8299f583845f56b4496), [ảnh](../../submission/evidence/cp2-trace-v1-T030.jpg) |

Phép thử trên bản sao tạm đổi temperature v1 từ `0.2` sang `0.3`, làm digest thành `sha256:f749318531a3be89`. CLI từ chối eval và trả exit code 1 vì digest khác registry. Version đã đăng ký luôn trỏ đến cùng nội dung, còn nhãn `production` có thể chuyển giữa các version đã đăng ký. [Ảnh Langfuse lọc theo version v1](../../submission/evidence/cp2-langfuse-filter-v1.jpg), [log kiểm tra tính bất biến](../../submission/evidence/cp2-digest-immutable.txt).

## 4. CP3 — Eval gate

```powershell
python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/cp3-v1-10.json
python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/cp3-v1-10.json
python src/run.py eval --bundle scratch/v1-temp.yaml
python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp-643f37e1.json
```

- **INCONCLUSIVE**, exit 2. Candidate chấm 10/10 nhưng chỉ có **10 mẫu**, dưới ngưỡng **15**. Gate dừng ở bước xác minh bằng chứng. Quyết định đúng là tạm dừng và bổ sung mẫu. [Log 10 ticket](../../submission/evidence/cp3-gate-inconclusive.txt).
- **FAIL**, exit 1. Bản thử `temperature=0.95` chấm đủ **20/20**, score giảm từ **80,0% xuống 63,3%**. `score_drop=0.166667` vượt ngưỡng `0.02`. Bốn check còn lại đạt. So với production hiện tại giúp bắt suy giảm ngay cả khi candidate vẫn đạt các ngưỡng tuyệt đối về JSON và lỗi tool. [Log temperature](../../submission/evidence/cp3-gate-scratch.txt).

## 5. CP4 — Candidate và phát hành

v2 thêm hai câu vào prompt để xác định khi nào phải chuyển cấp, bao gồm rủi ro an toàn, mất hàng, thất thoát tiền và trường hợp cần quyết định của cấp trên. Các yêu cầu có thể xử lý theo quy trình chuẩn đặt `escalate=false`. `model`, `params` và `tools` giống v1. Digest v2 là `sha256:c62862311111fbf6`. [Bundle v2](../../release/bundles/v2.yaml).

| Metric | v1 | v2 |
|---|---:|---:|
| Score | 80,0% | 88,3% |
| `category` | 85,0% | 85,0% |
| `priority` | 80,0% | 80,0% |
| `escalate` | 75,0% | 100,0% |
| p95 latency | 1.073,5 ms | 1.103,5 ms |
| Cost/ticket | 0,000064 USD | 0,000075 USD |

`escalate` đúng thêm **5/20** ticket. Prompt dài hơn làm p95 tăng **30 ms** (1,0279 lần, giới hạn 1,3) và cost tăng **0,000011 USD/ticket** (1,1719 lần, giới hạn 2,0). JSON hợp lệ 100% và lỗi tool 0% ở cả hai phiên bản.

- `rel-f914afec15` **PAUSED** với `--judge-timeout 0.3`. Mỗi report chỉ chấm được 14/20 ticket, coverage **70%** dưới **90%**. Production vẫn ở v1. [Gate PAUSED](../../submission/reports/rel-f914afec15-gate.json).
- `rel-1420c8b75f` **PROMOTED** với coverage **100%** và cả 5 check đạt. Production chuyển sang v2. Trên `T014`, v1 trả `escalate=true`, v2 trả đúng `false`. [Trace v1 `cf00877601557745875d2441cc3f75bf`](https://jp.cloud.langfuse.com/project/cmxk3xuy9008oad0ki6m298ff/traces/cf00877601557745875d2441cc3f75bf), [ảnh v1](../../submission/evidence/cp4-trace-v1-T014.jpg), [trace candidate v2 `e910ce3203fcf75bbda6638531ff026e`](https://jp.cloud.langfuse.com/project/cmxk3xuy9008oad0ki6m298ff/traces/e910ce3203fcf75bbda6638531ff026e), [ảnh v2](../../submission/evidence/cp4-trace-v2-T014.jpg), [report promote](../../submission/reports/rel-1420c8b75f-candidate.json), [gate PASS](../../submission/reports/rel-1420c8b75f-gate.json).
- Nhánh `release/v2` đã merge qua [PR #2](https://github.com/khanhhuy1714-hue/K5-Track2-DAY26-PhamHongKhanhHuy-2A202603588-LLMOps-AgentOps-Release-Observability/pull/2). [Ảnh PR xanh](../../submission/evidence/cp4-pr-green.jpg), [ảnh Actions xanh](../../submission/evidence/cp4-actions-green.jpg), [workflow PASS](https://github.com/khanhhuy1714-hue/K5-Track2-DAY26-PhamHongKhanhHuy-2A202603588-LLMOps-AgentOps-Release-Observability/actions/runs/48948165956).

## 6. CP5 — Báo cáo sự cố hotfix

**Timeline ngày 12/12/2026, GMT+7.** PR ghi kết quả CI lần đầu. Các release ID dưới đây thuộc lần chạy lại có trace Langfuse.

| Giờ | Sự kiện | Kết quả |
|---|---|---|
| 14:41–14:42 | `make-fault` sinh v3 từ production v2, rồi mở PR #3 | Digest `sha256:ec83cb665ac1e7b3` |
| 14:42:54 | Kết quả workflow FAIL được gắn vào PR #3 | GitHub báo `BLOCKED` |
| 14:59:58 | `rel-97cb0c86ad` | Gate FAIL, production ở v2 |
| 15:00:03 | `rel-6d4c5c3114` | Override theo `INC-26026`, production sang v3 |
| 15:00:07 | Eval production v3 | Lỗi tool trên 10/10 ticket cần tra đơn |
| 15:00:09 | `rel-b36bb7714b` | Dời `production` về v2 |

**Nguyên nhân gốc và tác động.** Hotfix chỉ thay `lookup_order.parameters.order_id` bằng `orderId`, trong khi backend mô phỏng vẫn yêu cầu `order_id`. Vì vậy tool lỗi trên cả **10/10** ticket cần tra đơn. Hai trace candidate mang version `cand-ec83cb66` đều có span `lookup_order` ở mức `ERROR` và báo `400 Bad Request: missing required parameter 'order_id'`. Cả hai ticket đúng `priority` trong baseline v2. [Diff](../../submission/evidence/cp5-diff.txt), [report v3](../../submission/reports/eval-v3-hotfix-ec83cb66.json).

| Ticket | Kết quả hotfix | Trace candidate và bằng chứng |
|---|---|---|
| `T038` | Trả `P3` thay vì `P2`, latency mô phỏng từ **1.073,2 lên 2.093,2 ms** | [Trace `4cbdad1cc4c9d7f66a76a8ea85bb29b7`](https://jp.cloud.langfuse.com/project/cmxk3xuy9008oad0ki6m298ff/traces/4cbdad1cc4c9d7f66a76a8ea85bb29b7), [ảnh](../../submission/evidence/cp5-trace-hotfix-T038.jpg) |
| `T043` | Trả `P1` thay vì `P3`, latency mô phỏng từ **1.082,1 lên 2.102,1 ms** | [Trace `d0d1de817525bed7153864dcccc64c4d`](https://jp.cloud.langfuse.com/project/cmxk3xuy9008oad0ki6m298ff/traces/d0d1de817525bed7153864dcccc64c4d), [ảnh](../../submission/evidence/cp5-trace-hotfix-T043.jpg) |

Lần eval sau override ghi đúng version production `v3-ec83cb66`. Trace của `T038` vẫn có span `lookup_order` lỗi, và ID khớp với `trace_id` trong report production. [Trace `5563e71231920e2ea537328b759bfab0`](https://jp.cloud.langfuse.com/project/cmxk3xuy9008oad0ki6m298ff/traces/5563e71231920e2ea537328b759bfab0), [ảnh](../../submission/evidence/cp5-trace-production-override.jpg).

| Check hỏng | Kết quả thực tế | Ngưỡng |
|---|---:|---:|
| `tool_error_rate` | 100% | ≤ 5% |
| `score_drop` | 5 điểm phần trăm | ≤ 2 điểm phần trăm |
| `p95_latency_ratio` | 1,9243 lần | ≤ 1,3 lần |

`priority` giảm từ **80% xuống 65%**, score từ **88,3% xuống 83,3%**, p95 từ **1.103,5 lên 2.123,5 ms**. Policy chỉ dùng check tuyệt đối vẫn bắt được sự cố này vì lỗi tool **100%** vượt **5%**. JSON hợp lệ **100%** vẫn đạt, nên nếu chỉ kiểm tra JSON thì sự cố lọt qua. Check tương đối cho biết mức suy giảm của score và latency. [Gate FAIL](../../submission/reports/rel-97cb0c86ad-gate.json).

**Override và rollback.** Override `emergency-promotion-v1` ghi ticket `INC-26026` và lý do “Diễn tập yêu cầu Sales phát hành khẩn; theo dõi lỗi tra đơn và chuẩn bị quay lại v2 ngay.” Gate vẫn ghi FAIL. CLI rollback dưới đây mất **1,855 giây** trong lần chạy có kết nối Langfuse. Thao tác chỉ cần version v2 đã đăng ký, reason và ticket. Registry dời nhãn và ghi audit, nên tránh được thời gian build, deploy và chạy lại eval. [Audit log](../../release/audit_log.jsonl), [log rollback](../../submission/evidence/cp5-rollback.txt), [trạng thái cuối](../../submission/evidence/final-status.txt).

```powershell
python src/run.py rollback --to-version 2 --reason "Khôi phục hợp đồng lookup_order trước hotfix sau khi thấy lỗi tool và suy giảm priority." --ticket INC-26026
```

**Phòng ngừa.** Kiểm tra hợp đồng schema giữa bundle và backend trên ticket thật sự cần tra đơn trước gate thống kê. Giữ `eval-gate` là check bắt buộc trên `main`. Với override do sự cố thật, yêu cầu người trực có thẩm quyền xác nhận, gắn incident, đặt cửa sổ theo dõi và ngưỡng rollback cụ thể trước khi dời nhãn. [PR #3 đỏ](https://github.com/khanhhuy1714-hue/K5-Track2-DAY26-PhamHongKhanhHuy-2A202603588-LLMOps-AgentOps-Release-Observability/pull/3), [ảnh PR đỏ](../../submission/evidence/cp5-pr-red.jpg), [ảnh Actions đỏ](../../submission/evidence/cp5-actions-red.jpg), [workflow FAIL](https://github.com/khanhhuy1714-hue/K5-Track2-DAY26-PhamHongKhanhHuy-2A202603588-LLMOps-AgentOps-Release-Observability/actions/runs/48948351480).

## 7. Bonus

- **B1 — Canary.** Test thứ nhất dùng bucket 12 để chứng minh session đã vào stable lúc canary 5% vẫn ở stable tại 25% và 50%, dù session mới cùng bucket vào canary tại 25%. Hash ổn định chỉ cố định bucket, còn tỷ lệ tăng làm ngưỡng so sánh dịch chuyển. Test thứ hai xác nhận abort trả danh sách canary cần drain theo thứ tự, giữ phiên canary đang mở và đưa phiên mới về stable. [Test canary](../../tests/test_my_canary.py).
- **B2 — Drift.** PSI **0,3928**, mức `drift`. `giao_tre` tăng từ **35,0% lên 57,5%** và `hang_hong` giảm từ **20,0% xuống 5,0%** trong bảng phân phối. Cùng v2, score eval giảm từ **88,3% xuống 73,3%**, JSON hợp lệ từ **100% xuống 90%** và `priority` từ **80% xuống 60%**. PSI toàn tập đo phân phối đầu vào, còn metric peak được đo trên 20 ticket đã chọn, nên cần đối chiếu thêm theo category trước khi quy nguyên nhân cho drift. Đề xuất `watch` từ PSI 0,1 và cảnh báo khi PSI > 0,2 qua hai cửa sổ đủ mẫu, đặc biệt nếu score hoặc JSON hợp lệ đồng thời xuống dưới mức theo dõi. [Log PSI](../../submission/evidence/b2-drift.txt), [report peak](../../submission/reports/eval-v2-peak.json).

## 8. Khó khăn và cách xử lý

- Python truy cập PyPI và GitHub lần đầu bị lỗi DNS trong sandbox. Sau khi chạy lại ngoài sandbox với quyền được duyệt, cài được dependencies và truy cập repo GitHub.
- Fork không tạo run tự động khi mở hai PR. Đã chạy `workflow_dispatch` trên đúng head commit của mỗi PR, kiểm tra kết quả job rồi đưa chính kết quả đó lên status `eval-gate`. Nhánh `main` yêu cầu status này; GitHub trả `BLOCKED` cho PR #3. [Log Actions v2](../../submission/evidence/cp4-github-gate.txt), [log Actions hotfix](../../submission/evidence/cp5-github-gate.txt).
- Langfuse ban đầu trả HTTP `401` khi host mặc định là vùng EU. Sau khi dùng đúng host JP của project, các lần eval được gửi lên cloud và report lưu `trace_id` từng ticket. Ảnh chụp đi kèm cho phép coach kiểm tra bằng chứng khi chưa có quyền truy cập project.
- Gemini trả `429 RESOURCE_EXHAUSTED` ở Example 4 do giới hạn **5 request/phút**. Lần chạy giãn nhịp gọi hoàn tất cả bốn ví dụ. Lần chạy trực tiếp với `GEMINI_MODEL=gemini-3.5-flash-lite` cũng hoàn tất và in trace ID của score được dẫn ở CP1. Biến chọn model chỉ áp dụng cho lần chạy đó.

## 9. Tự đánh giá

- Tự chấm dự kiến theo rubric: C1 **10/10**, C2 **15/15**, C3 **25/25**, C4 **20/20**, C5 **20/20**, C6 **9/10**, tổng **99/100**. B1 và B2 dự kiến **5/5** mỗi mục. Kiểm thử công khai và canary đạt **11/11**. Điểm test ẩn do coach xác nhận. Phần C6 còn bước tự nộp link trên LMS.
- Bài học chính là coverage, kết quả gate và hành động vận hành cần lưu riêng. `PAUSED` với coverage 70% khác `BLOCKED` vì tool error 100%. Override chỉ đổi hành động và nhãn, giữ FAIL của gate để điều tra sau sự cố.

## 10. Tài liệu tham khảo

- Đề bài [CHECKPOINTS.md](../../CHECKPOINTS.md), [RUBRIC.md](../../RUBRIC.md) và [policy gate-v1](../../release/policy.yaml).
- Tài liệu [Google ADK Runner](https://github.com/google/adk-python/blob/main/docs/guides/runners/runner/index.md), [Google ADK Workflow](https://github.com/google/adk-python/blob/main/docs/guides/workflow/workflow/index.md) và [Langfuse Python SDK](https://python.reference.langfuse.com/langfuse).
- OpenAI Codex được dùng để triển khai TODO, kiểm thử, vận hành PR và diễn tập release, đối chiếu số liệu, thu thập bằng chứng và soạn báo cáo.
