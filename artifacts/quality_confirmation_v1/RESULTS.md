# Chẩn đoán chọn cấu hình cuối — kết quả đầy đủ

30 phiên, cùng quy tắc xác nhận CV. Đây là dữ liệu đã xem, không phải benchmark xác nhận độc lập.

| Dataset / seed | Phương pháp | Test cũ | Test chọn lại | Đổi incumbent | Bằng chứng |
| --- | --- | ---: | ---: | --- | --- |
| Blood / 42 | Random Search | 0.605193 | 0.627267 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/c9d40f78ee71a755309476dd/result.json) |
| Blood / 42 | Optuna TPE | 0.621424 | 0.621424 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/12c36b5a5265bac430076944/result.json) |
| Blood / 42 | Theo luật | 0.585157 | 0.585157 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/7ddf2b3d2738382db2eb8204/result.json) |
| Blood / 42 | Agent v4 | 0.573799 | 0.573799 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/796d75cfb2ea8f474af6abc3/result.json) |
| Blood / 42 | LLM không feedback | 0.669958 | 0.669958 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/907275c552991f445386b926/result.json) |
| Blood / 42 | Agent v5 | 0.669958 | 0.669958 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/907275c552991f445386b926/result.json) |
| Blood / 137 | Random Search | 0.598675 | 0.527938 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/8571157c47c398810e93e3db/result.json) |
| Blood / 137 | Optuna TPE | 0.609035 | 0.516972 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/b89b7dcaeb524f5010ddf47e/result.json) |
| Blood / 137 | Theo luật | 0.560213 | 0.518541 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/ed223c9e3b46c73b162fd806/result.json) |
| Blood / 137 | Agent v4 | 0.522459 | 0.522459 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/45c435d4bc0f1f92e296bab4/result.json) |
| Blood / 137 | LLM không feedback | 0.613040 | 0.583217 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/240ba260459abb7f2efef9e4/result.json) |
| Blood / 137 | Agent v5 | 0.593247 | 0.613040 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/4990758ee971bc2b26b082cb/result.json) |
| Blood / 2026 | Random Search | 0.627500 | 0.609669 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/0691ab069f68dafcaac57086/result.json) |
| Blood / 2026 | Optuna TPE | 0.627500 | 0.627500 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/b4b43a842c6a4ea37a82f627/result.json) |
| Blood / 2026 | Theo luật | 0.627500 | 0.650563 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/2048f2250a025d68ccda218f/result.json) |
| Blood / 2026 | Agent v4 | 0.576544 | 0.576544 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/2735e3d2e83a04b931842cd3/result.json) |
| Blood / 2026 | LLM không feedback | 0.605928 | 0.605928 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/137d8e706d89dea34b5a9b8e/result.json) |
| Blood / 2026 | Agent v5 | 0.557938 | 0.657471 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/bc62b3e580d830106399f195/result.json) |
| KC2 / 42 | Random Search | 0.684158 | 0.750712 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/809f10a1d8efce8831ee110b/result.json) |
| KC2 / 42 | Optuna TPE | 0.710832 | 0.710832 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/a9cdb18472c73160a8a8bf76/result.json) |
| KC2 / 42 | Theo luật | 0.691176 | 0.691176 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/fd03aaff333843a45fb9230b/result.json) |
| KC2 / 42 | Agent v4 | 0.710832 | 0.710832 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/9a967fea2ae36046d2c79c5a/result.json) |
| KC2 / 42 | LLM không feedback | 0.691176 | 0.691176 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/fd03aaff333843a45fb9230b/result.json) |
| KC2 / 42 | Agent v5 | 0.691176 | 0.691176 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/fd03aaff333843a45fb9230b/result.json) |
| QSAR / 42 | Random Search | 0.839666 | 0.839666 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/39231b2767a98b88a2568f1a/result.json) |
| QSAR / 42 | Optuna TPE | 0.839666 | 0.839666 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/f6f63cb5dff90a19faca1527/result.json) |
| QSAR / 42 | Theo luật | 0.839666 | 0.839666 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/39231b2767a98b88a2568f1a/result.json) |
| QSAR / 42 | Agent v4 | 0.830181 | 0.839666 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/39231b2767a98b88a2568f1a/result.json) |
| QSAR / 42 | LLM không feedback | 0.839666 | 0.839666 | False | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/39231b2767a98b88a2568f1a/result.json) |
| QSAR / 42 | Agent v5 | 0.830181 | 0.839666 | True | [refit/test](../../artifacts/quality_confirmation_v1/test_evaluations/39231b2767a98b88a2568f1a/result.json) |
