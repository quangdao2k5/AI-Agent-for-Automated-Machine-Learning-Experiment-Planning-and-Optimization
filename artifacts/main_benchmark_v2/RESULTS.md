# Kết quả 5 phương pháp theo trần v2

Ngày 16/11/2026. Replay prefix + bổ sung; không phải 45 phiên mới độc lập. Tối đa 24 lượt ML; chọn cấu hình bằng CV.

| Phương pháp | KC2 | Blood Transfusion | QSAR |
| --- | ---: | ---: | ---: |
| Random Search | 0,644529 | 0,610456 | 0,846874 |
| Optuna TPE | 0,698302 | 0,619320 | 0,835801 |
| Theo luật | 0,663978 | 0,590957 | 0,859808 |
| LLM có feedback | 0,691827 | 0,557601 | 0,849917 |
| LLM không feedback | 0,678844 | 0,629642 | 0,839252 |

## Mean và sample standard deviation

| Dataset | Phương pháp | CV mean ± std | Test mean ± std |
| --- | --- | ---: | ---: |
| KC2 | Random Search | 0,745887 ± 0,019060 | 0,644529 ± 0,051331 |
| KC2 | Optuna TPE | 0,747679 ± 0,004612 | 0,698302 ± 0,046741 |
| KC2 | Theo luật | 0,738614 ± 0,003537 | 0,663978 ± 0,037532 |
| KC2 | LLM có feedback | 0,758632 ± 0,013118 | 0,691827 ± 0,028306 |
| KC2 | LLM không feedback | 0,745067 ± 0,015296 | 0,678844 ± 0,034378 |
| Blood Transfusion | Random Search | 0,666240 ± 0,013012 | 0,610456 ± 0,015116 |
| Blood Transfusion | Optuna TPE | 0,671901 ± 0,016878 | 0,619320 ± 0,009411 |
| Blood Transfusion | Theo luật | 0,680000 ± 0,015546 | 0,590957 ± 0,034017 |
| Blood Transfusion | LLM có feedback | 0,670896 ± 0,025901 | 0,557601 ± 0,030465 |
| Blood Transfusion | LLM không feedback | 0,638305 ± 0,097968 | 0,629642 ± 0,035095 |
| QSAR | Random Search | 0,856781 ± 0,004418 | 0,846874 ± 0,007825 |
| QSAR | Optuna TPE | 0,853817 ± 0,005927 | 0,835801 ± 0,004198 |
| QSAR | Theo luật | 0,860134 ± 0,000953 | 0,859808 ± 0,017486 |
| QSAR | LLM có feedback | 0,863864 ± 0,004956 | 0,849917 ± 0,022965 |
| QSAR | LLM không feedback | 0,855392 ± 0,003301 | 0,839252 ± 0,004549 |

## Từng phiên và bằng chứng

Chi phí dưới đây là chi phí prefix tính vào ngân sách, không phải tiền mới chi. Khoản lịch sử ngoài prefix vẫn nằm trong sổ chi phí toàn nghiên cứu.

| Dataset / seed | Phương pháp | ML cũ → v2 | CV | Test | USD prefix / cap | Test | Log nguồn |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| KC2 / 42 | Random Search | 24 → 24 | 0,729729 | 0,684158 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_42_maximize/random_search/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_42_maximize/random_search/local_journal.json) |
| KC2 / 42 | Optuna TPE | 24 → 24 | 0,743998 | 0,710832 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_42_maximize/optuna_tpe/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/local_tpe_v3/sessions/case_1063_42_maximize/optuna_tpe/local_journal.json) |
| KC2 / 42 | Theo luật | 24 → 24 | 0,738443 | 0,691176 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_42_maximize/rule_based/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_42_maximize/rule_based/local_journal.json) |
| KC2 / 42 | LLM có feedback | 24 → 21 | 0,743998 | 0,710832 | 0.07941450 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_42_maximize/llm_agent/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_42_maximize/llm_agent/decisions.jsonl) |
| KC2 / 42 | LLM không feedback | 24 → 24 | 0,738443 | 0,691176 | 0.05689950 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_42_maximize/llm_no_feedback/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_42_maximize/llm_no_feedback/decisions.jsonl) |
| KC2 / 137 | Random Search | 24 → 24 | 0,766907 | 0,586543 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_137_maximize/random_search/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_137_maximize/random_search/local_journal.json) |
| KC2 / 137 | Optuna TPE | 24 → 24 | 0,746187 | 0,646573 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_137_maximize/optuna_tpe/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/local_tpe_v3/sessions/case_1063_137_maximize/optuna_tpe/local_journal.json) |
| KC2 / 137 | Theo luật | 24 → 24 | 0,742233 | 0,621157 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_137_maximize/rule_based/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_137_maximize/rule_based/local_journal.json) |
| KC2 / 137 | LLM có feedback | 24 → 20 | 0,769338 | 0,659296 | 0.08169850 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_137_maximize/llm_agent/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_137_maximize/llm_agent/decisions.jsonl) |
| KC2 / 137 | LLM không feedback | 3 → 3 | 0,734200 | 0,640000 | 0.02662875 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_137_maximize/llm_no_feedback/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_137_maximize/llm_no_feedback/decisions.jsonl) |
| KC2 / 2026 | Random Search | 24 → 24 | 0,741027 | 0,662885 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_2026_maximize/random_search/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_2026_maximize/random_search/local_journal.json) |
| KC2 / 2026 | Optuna TPE | 24 → 24 | 0,752852 | 0,737500 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_2026_maximize/optuna_tpe/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/local_tpe_v3/sessions/case_1063_2026_maximize/optuna_tpe/local_journal.json) |
| KC2 / 2026 | Theo luật | 24 → 24 | 0,735166 | 0,679599 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_2026_maximize/rule_based/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_2026_maximize/rule_based/local_journal.json) |
| KC2 / 2026 | LLM có feedback | 24 → 21 | 0,762559 | 0,705354 | 0.08116325 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_2026_maximize/llm_agent/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_2026_maximize/llm_agent/decisions.jsonl) |
| KC2 / 2026 | LLM không feedback | 24 → 24 | 0,762559 | 0,705354 | 0.05482275 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1063_2026_maximize/llm_no_feedback/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1063_2026_maximize/llm_no_feedback/decisions.jsonl) |
| Blood Transfusion / 42 | Random Search | 24 → 24 | 0,656895 | 0,605193 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_42_maximize/random_search/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_42_maximize/random_search/local_journal.json) |
| Blood Transfusion / 42 | Optuna TPE | 24 → 24 | 0,663665 | 0,621424 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_42_maximize/optuna_tpe/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/local_tpe_v3/sessions/case_1464_42_maximize/optuna_tpe/local_journal.json) |
| Blood Transfusion / 42 | Theo luật | 24 → 24 | 0,687004 | 0,585157 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_42_maximize/rule_based/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_42_maximize/rule_based/local_journal.json) |
| Blood Transfusion / 42 | LLM có feedback | 24 → 21 | 0,692685 | 0,573799 | 0.08092525 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_42_maximize/llm_agent/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_42_maximize/llm_agent/decisions.jsonl) |
| Blood Transfusion / 42 | LLM không feedback | 24 → 24 | 0,685728 | 0,669958 | 0.05486375 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_42_maximize/llm_no_feedback/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_42_maximize/llm_no_feedback/decisions.jsonl) |
| Blood Transfusion / 137 | Random Search | 24 → 24 | 0,681101 | 0,598675 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_137_maximize/random_search/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_137_maximize/random_search/local_journal.json) |
| Blood Transfusion / 137 | Optuna TPE | 24 → 24 | 0,691315 | 0,609035 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_137_maximize/optuna_tpe/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/local_tpe_v3/sessions/case_1464_137_maximize/optuna_tpe/local_journal.json) |
| Blood Transfusion / 137 | Theo luật | 24 → 24 | 0,690812 | 0,560213 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_137_maximize/rule_based/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_137_maximize/rule_based/local_journal.json) |
| Blood Transfusion / 137 | LLM có feedback | 24 → 21 | 0,677744 | 0,522459 | 0.07985050 / 0.089 | [refit mới](../../artifacts/main_benchmark_v2/evaluations/case_1464_137_maximize/llm_agent/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_137_maximize/llm_agent/decisions.jsonl) |
| Blood Transfusion / 137 | LLM không feedback | 24 → 24 | 0,703538 | 0,613040 | 0.05658650 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_137_maximize/llm_no_feedback/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_137_maximize/llm_no_feedback/decisions.jsonl) |
| Blood Transfusion / 2026 | Random Search | 24 → 24 | 0,660723 | 0,627500 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_2026_maximize/random_search/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_2026_maximize/random_search/local_journal.json) |
| Blood Transfusion / 2026 | Optuna TPE | 24 → 24 | 0,660723 | 0,627500 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_2026_maximize/optuna_tpe/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/local_tpe_v3/sessions/case_1464_2026_maximize/optuna_tpe/local_journal.json) |
| Blood Transfusion / 2026 | Theo luật | 24 → 24 | 0,662184 | 0,627500 | 0.00000000 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_2026_maximize/rule_based/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_2026_maximize/rule_based/local_journal.json) |
| Blood Transfusion / 2026 | LLM có feedback | 18 → 18 | 0,642259 | 0,576544 | 0.06844750 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_2026_maximize/llm_agent/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_2026_maximize/llm_agent/decisions.jsonl) |
| Blood Transfusion / 2026 | LLM không feedback | 1 → 1 | 0,525650 | 0,605928 | 0.02254800 / 0.089 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1464_2026_maximize/llm_no_feedback/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1464_2026_maximize/llm_no_feedback/decisions.jsonl) |
| QSAR / 42 | Random Search | 24 → 24 | 0,859196 | 0,839666 | 0.00000000 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_42_maximize/random_search/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1494_42_maximize/random_search/local_journal.json) |
| QSAR / 42 | Optuna TPE | 24 → 24 | 0,860655 | 0,839666 | 0.00000000 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_42_maximize/optuna_tpe/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/local_tpe_v3/sessions/case_1494_42_maximize/optuna_tpe/local_journal.json) |
| QSAR / 42 | Theo luật | 24 → 24 | 0,859196 | 0,839666 | 0.00000000 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_42_maximize/rule_based/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1494_42_maximize/rule_based/local_journal.json) |
| QSAR / 42 | LLM có feedback | 20 → 22 | 0,864684 | 0,830181 | 0.09729675 / 0.104 | [refit mới](../../artifacts/main_benchmark_v2/evaluations/case_1494_42_maximize/llm_agent/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v2/recovery_01/extensions/case_1494_42_maximize/llm_agent/decisions.jsonl) |
| QSAR / 42 | LLM không feedback | 24 → 24 | 0,859196 | 0,839666 | 0.05457650 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_42_maximize/llm_no_feedback/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1494_42_maximize/llm_no_feedback/decisions.jsonl) |
| QSAR / 137 | Random Search | 24 → 24 | 0,859465 | 0,855196 | 0.00000000 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_137_maximize/random_search/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1494_137_maximize/random_search/local_journal.json) |
| QSAR / 137 | Optuna TPE | 24 → 24 | 0,850654 | 0,831335 | 0.00000000 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_137_maximize/optuna_tpe/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/local_tpe_v3/sessions/case_1494_137_maximize/optuna_tpe/local_journal.json) |
| QSAR / 137 | Theo luật | 24 → 24 | 0,860107 | 0,868667 | 0.00000000 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_137_maximize/rule_based/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1494_137_maximize/rule_based/local_journal.json) |
| QSAR / 137 | LLM có feedback | 20 → 23 | 0,858550 | 0,844447 | 0.09493475 / 0.104 | [refit mới](../../artifacts/main_benchmark_v2/evaluations/case_1494_137_maximize/llm_agent/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v2/recovery_01/extensions/case_1494_137_maximize/llm_agent/decisions.jsonl) |
| QSAR / 137 | LLM không feedback | 24 → 24 | 0,853283 | 0,834510 | 0.05634975 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_137_maximize/llm_no_feedback/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1494_137_maximize/llm_no_feedback/decisions.jsonl) |
| QSAR / 2026 | Random Search | 24 → 24 | 0,851681 | 0,845760 | 0.00000000 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_2026_maximize/random_search/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1494_2026_maximize/random_search/local_journal.json) |
| QSAR / 2026 | Optuna TPE | 24 → 24 | 0,850143 | 0,836402 | 0.00000000 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_2026_maximize/optuna_tpe/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/local_tpe_v3/sessions/case_1494_2026_maximize/optuna_tpe/local_journal.json) |
| QSAR / 2026 | Theo luật | 24 → 24 | 0,861101 | 0,871093 | 0.00000000 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_2026_maximize/rule_based/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1494_2026_maximize/rule_based/local_journal.json) |
| QSAR / 2026 | LLM có feedback | 21 → 24 | 0,868359 | 0,875123 | 0.09433475 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_2026_maximize/llm_agent/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v2/recovery_01/extensions/case_1494_2026_maximize/llm_agent/decisions.jsonl) |
| QSAR / 2026 | LLM không feedback | 24 → 24 | 0,853698 | 0,843580 | 0.05576275 / 0.104 | [dùng lại](../../artifacts/main_benchmark_v2/evaluations/case_1494_2026_maximize/llm_no_feedback/final_evaluation.json) | [quyết định](../../artifacts/main_benchmark_v1/sessions/case_1494_2026_maximize/llm_no_feedback/decisions.jsonl) |
