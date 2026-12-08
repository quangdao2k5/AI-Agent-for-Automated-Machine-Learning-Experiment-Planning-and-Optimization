# Kiểm tra kế hoạch và diễn giải thay đổi trước khi train

**Bản hiện hành: `grounded-derived-v4`.** Runtime v3 đã bổ sung protocol/plan binding nhưng mắc lỗi bắt LLM tự đếm diff cấu hình; v4 chuyển phép tính này về Python. Giữ nguyên dữ liệu và chi phí phiên v3 để truy vết, không dùng phiên đó chọn trần.

Phạm vi áp dụng là runner hiệu chỉnh mới, entrypoint [run_grounded_stage3.py](../scripts/run_grounded_stage3.py). Nguồn `src/` và entrypoint benchmark tuần 6 vẫn được giữ nguyên theo hợp đồng đóng băng; không mặc định coi mọi entrypoint lịch sử đã dùng schema mới.

Tên runtime v4 ở đây không phải `decision_version=3` của ablation không feedback. Runtime dùng nhánh feedback `decision_version=2` với extension schema và hash nguồn riêng.

## Context gửi gì thêm?

- `evaluation_protocol`: cùng development CV ba fold, seed và metric; không được đổi split, lặp CV, tạo feature, thêm dữ liệu hoặc dùng test.
- `allowed_plan_actions`: thao tác tương lai sinh từ registry: đổi model, tune tham số có thật, đổi preprocessing/class weight được hỗ trợ.
- `proposal_reference`: ID/cấu hình incumbent đo được.
- `latest_test`: ID thí nghiệm gần nhất, giả thuyết/kỳ vọng/kế hoạch đã dẫn tới chính thí nghiệm đó, và diff cấu hình so với incumbent trước khi chạy. Python tìm quyết định theo experiment ID, không lấy phần tử cuối của danh sách giả thuyết một cách tùy ý.

Khởi tạo có `plan_experiment_id=null`, `result_vs_incumbent=initial_baseline`; chưa có kế hoạch Agent đã được thử.

## Output và phần Python tự tính

`conditional_plan` là object, không còn là đoạn văn tự do. Ví dụ từ phản hồi đầu của MAGIC v4:

```json
{
  "if_improved": "tune_hyperparameters:random_forest:n_estimators",
  "otherwise": "switch_model:hist_gradient_boosting"
}
```

`reflection.reviewed_plan_experiment_id` phải bằng ID kế hoạch/thí nghiệm trong `latest_test` (null ở khởi tạo). Các trường observation/hypothesis/rationale/expected_outcome/plan_update vẫn chứa phần giải thích ngắn.

**Python tự tính `actual_changes` và `attribution`**, lưu ở `evidence_validation`, không yêu cầu LLM trả lại `change_summary`. Trong ví dụ MAGIC, diff xác nhận `model: logistic_regression → random_forest`. Đổi model cùng bộ tham số riêng tính là một thành phần model; preprocessing/class weight tính riêng; khi giữ model, từng hyperparameter được đếm riêng. Đây là quy ước mô tả, không phải chứng minh nhân quả.

[Phản hồi thật, diff do Python tính và kết quả thực thi](../artifacts/week7/grounded_stage3_v4/live/case_1120_42_target_2/decisions.jsonl).

## Kiểm tra trước train

1. Hai nhánh kế hoạch phải là action ID có trong registry. `repeat_cv`, model ngoài danh sách hoặc tham số không tồn tại bị từ chối.
2. Tham chiếu kế hoạch và ID/enum reflection phải khớp thí nghiệm gần nhất. Schema động và validator đều kiểm tra.
3. Đối chiếu các claim số liệu với memory; validate cấu hình, chuẩn hóa kiểu số và chống trùng trước khi train.
4. Tính diff độc lập từ cấu hình thực. Không từ chối cấu hình hợp lệ chỉ vì LLM diễn đạt cách đếm khác Python; không sửa response gốc để làm đẹp kết quả.
5. Giai đoạn chẩn đoán dừng toàn bộ khi một phiên có hai đề xuất liên tiếp không hợp lệ. Có cờ STOP kiểm tra trước API call tiếp theo để tránh tiếp tục chi tiền khi đã phát hiện lỗi hệ thống.

Kế hoạch là định hướng thử tiếp, không tự thực thi ngay hoặc hứa hẹn kết quả. Agent có thể cập nhật kế hoạch khi nhận feedback; việc cập nhật có hợp lý hay không vẫn phải đánh giá.

## Vì sao bỏ yêu cầu LLM tự tính change_summary?

V3 đã từ chối 16 đề xuất đổi model hợp lệ vì model khai thêm tên hyperparameter trong diff. Replay offline cả 16 phản hồi qua bản sửa thành công. Đây là lỗi thiết kế validator, không phải bằng chứng model ML ngoài action space hoặc target bất khả thi. [Bằng chứng và chi phí](../artifacts/week7/grounded_stage2_v3/disposition.json).

## Giới hạn khi trình bày

Trường có cấu trúc được kiểm tra bằng Python; văn bản hypothesis/rationale/plan_update vẫn cần đánh giá định tính. LLM vẫn có thể viết một câu yếu dù ID đúng. Diff được tính đúng không có nghĩa phần văn bản về nhân quả đúng. `free_text_semantics_verified=false`; không tuyên bố đã ngăn mọi hallucination.

## Mở code nào?

- [decision.py v4](../scripts/grounded_runtime_v4/decision.py): output schema, parser và phép tính change facts từ Python.
- [decision.py nền](../scripts/grounded_runtime_v3/decision.py): protocol, latest_test, action catalog và diff cấu hình.
- [runtime.py v4](../scripts/grounded_runtime_v4/runtime.py): nối kiểm tra vào proposer/runner, đối chiếu raw response/config trước train và resume.
- [tests v4](../tests/test_grounded_runtime_v4.py): replay 16 phản hồi thật từng bị từ chối, chặn kế hoạch/tham chiếu sai, kiểm tra STOP và dừng cả giai đoạn.
