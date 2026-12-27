"""Exercise the local Studio in Chromium. Needs Playwright only for this check."""
import json
import os
from pathlib import Path
import tempfile
import threading
from zipfile import ZipFile
from http.server import ThreadingHTTPServer
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from sklearn.datasets import load_iris

from scripts import studio_engine, studio_web
from scripts.check_studio_http import QuietHandler, fixture_response
from src.proposer import ProposerBudgetExhausted


def check_guide_rules(page):
    """Synthetic display cases exercise group boundaries without changing saved runs."""
    for features, minority, missing, reason in [
        (30, 20, 0., "không thiếu giá trị"),
        (31, 20, 0., "Hơn 30 đặc trưng"),
        (30, 19, 0., "một lớp chiếm dưới 20%"),
        (30, 20, .1, "có giá trị thiếu"),
    ]:
        profile = studio_engine.data_profile(dict(n_features=features, minority_fraction=minority/100,
                                                   missing_fraction=missing, has_categorical=False))
        for mode, target in [('maximize', None), ('target', .51), ('target', 1.)]:
            goal = dict(mode=mode, target=target, metric="accuracy")
            group = studio_engine.group_key(profile, goal, .5)
            state = dict(group=group, cap=studio_engine.POLICY['groups'][group]['cap_usd'])
            html = page.evaluate("s => budgetView(s)", state)
            assert reason in html and "NaN" not in html
            assert ("Nhóm A" if profile == "numeric" else "Nhóm B") in html
            assert f"{state['cap']:.3f} USD".replace(".", ",") in html
            assert "<details" not in html and "Vì sao" not in html


def check_prediction_text(page):
    """A pre-measurement prediction needs only the recorded action and its parent."""
    state = dict(features=60, trials=[dict(id='base', values=dict(macro_f1=.858604))])
    event = dict(parent='base', signal='macro_f1', parameter='max_features', old='sqrt', new=1.0,
                 plan=dict(update='Thử max_features 1.0.', mechanism='Đổi max_features 1.0 để giảm nhiễu.'))
    for parameter, new, text in [
        ('max_features', 1.0, 'Đổi max_features 1.0 để giảm nhiễu.'),
        ('max_depth', 10, 'Kỳ vọng đạt 99% khi đổi max_depth 10.'),
    ]:
        event.update(parameter=parameter, new=new)
        event['plan']['mechanism'] = text
        event['warnings'] = studio_web.display_warnings(event)
        shown = page.evaluate('([s,d]) => predictionText(s,d)', [state, event])
        assert 'Macro-F1' in shown and '0,85860' in shown and 'lượt 1' in shown
        assert '99%' not in shown and 'unverified_number' not in shown and 'Đã ẩn' not in shown
        if parameter == 'max_features':
            assert 'cả 60 đặc trưng' in shown

    # A recorded move may contradict its free-text explanation. Keep the
    # actual depth limit and parent score in the forecast, the quote in details.
    state.update(evaluation='full_cv')
    state['trials'][0]['cutoff'] = .4
    event.update(old=None, after=1, context=dict(menu={'m1': ['base', 'max_depth', 20]}), new=20)
    event['plan'].update(move='m1', mechanism='Tăng max_depth để đạt 99%.')
    event['warnings'] = studio_web.display_warnings(event)
    forecast, original = page.evaluate(
        '([s,d]) => [predictionText(s,d), evidenceDetails(s,d)]', [state, event])
    assert 'tối đa ở mức 20' in forecast and '0,40' in forecast and '0,85860' in forecast
    assert '99%' not in forecast and 'Tăng max_depth' not in forecast
    assert 'Tăng max_depth' in original and 'sai chiều' in original
    assert 'không giới hạn → 20' in original


def exercise(browser, url):
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    check_prediction_text(page)
    start = page.locator("#start")
    expect(start).to_be_disabled()
    expect(page.locator("#strategy")).to_have_value("hypothesis-v1")
    expect(page.locator("#strategyNote")).to_contain_text("16 lần gọi")
    page.locator("#navDemo").click()
    expect(page.locator("#runTitle")).to_have_text("Taiwanese Bankruptcy")
    expect(page.locator("#runSubtitle")).to_contain_text("Kiểm chứng từng lượt")
    expect(page.locator(".timeline .paired")).to_have_count(16)
    expect(page.locator(".exports .model")).to_have_count(0)
    expect(page.locator(".exports a")).to_have_attribute("href", "/api/demo-steps")
    expect(page.locator("#output")).to_contain_text("Test độc lập")
    expect(page.locator(".timeline .errorCheck")).to_have_count(16)
    page.locator('.tradeoffs [data-jump="17"]').click()
    expect(page.locator("#trialReason")).to_contain_text("chiều ngược lại")
    expect(page.locator("#trialReason")).to_contain_text("0,07953")
    expect(page.locator("#trialReason .editHistory")).to_contain_text("Lượt 13")
    expect(page.locator("#trialReason .editHistory")).to_contain_text("Lượt 17")
    expect(page.locator("#trialReason .editHistory")).not_to_contain_text("Lượt 18")
    expect(page.locator("#trialReason .errorCounts")).to_contain_text("134,67 → 130,67")
    expect(page.locator("#trialReason .errorCounts")).to_contain_text("75,33 → 75,67")
    expect(page.locator("#trialReason")).to_contain_text("Macro-F1 tăng nhưng số ca bỏ sót cũng tăng")
    page.locator("#later").click()
    expect(page.locator("#trialReason")).to_contain_text("100 → 200")
    expect(page.locator("#trialReason")).to_contain_text("nhầm chiều")
    expect(page.locator("#trialReason")).not_to_contain_text("Giảm max_iter")
    page.locator("#openDecision").click()
    expect(page.locator("#evidence18 pre").last).to_contain_text("Giảm max_iter")
    page.locator("#otherDemo").click()
    expect(page.locator("#runSubtitle")).to_contain_text("Theo nhóm · 079")
    expect(page.locator(".timeline > .trace")).to_have_count(3)
    expect(page.locator(".timeline")).to_contain_text("Python đối chiếu kế hoạch trước")
    expect(page.locator(".trend circle")).to_have_count(24)
    expect(page.locator(".budget")).to_contain_text("Tối đa 30 đặc trưng")
    check_guide_rules(page)
    expect(page.locator("#trialTitle")).to_contain_text("Lượt 9 · Logistic Regression")
    expect(page.locator("#trialReason")).to_contain_text("GPT chọn hướng sau lượt 8")
    page.locator("#point7").click()
    expect(page.locator("#trialReason")).to_contain_text("Lịch khởi tạo")
    page.locator("#point7").press("ArrowRight")
    expect(page.locator("#point8")).to_have_attribute("aria-pressed", "true")
    page.locator("#phase16").click()
    expect(page.locator("#trialReason")).to_contain_text("chuyển sang SVC ở lượt 10")
    page.locator("#openDecision").click()
    expect(page.locator("#reason1 p").first).to_be_visible()
    page.locator("#later").click()
    expect(page.locator("#trialReason")).to_contain_text("Python xếp xen kẽ")
    page.locator("#earlier").click()
    page.locator("#openTrial").click()
    expect(page.locator("#trial16 pre")).to_be_visible()
    expect(page.locator("#trial16 .why")).to_have_text(page.locator("#trialReason .why").text_content())
    expect(page.locator("#decision2")).to_contain_text("chưa đạt")
    for i in range(24):
        page.locator(f"#point{i} circle").click()
        expect(page.locator("#trialTitle")).to_contain_text(f"Lượt {i+1} ·")
        expect(page.locator("#trialReason")).not_to_contain_text("Phiên lưu trước đây")
    expect(page.locator("#later")).to_be_disabled()
    expect(page.locator("#trialReason")).to_contain_text("ngưỡng 0,50")
    expect(page.locator(".exports .model")).to_have_count(0)
    assert page.request.get(url + "/api/runs/" + "0" * 32 + "/model.zip").status == 404
    page.locator("#navHistory").click()
    expect(page.locator("#historyList")).to_contain_text("Chưa có phiên nào")
    page.get_by_role("link", name="Tạo thực nghiệm đầu tiên").click()
    page.locator("#file").set_input_files(dict(name="bad.csv", mimeType="text/csv", buffer=b"x,y\n10,2,0\n20,4,1"))
    expect(page.get_by_role("alert").filter(has_text="Dòng 2")).to_be_visible()
    expect(start).to_be_disabled()
    page.locator("#sample").click()
    expect(page.locator("#positive")).to_have_value("malignant")
    expect(start).to_be_enabled()
    expect(page.locator("#uploadError")).to_be_hidden()

    frame = load_iris(as_frame=True).frame.query("target > 0").copy()
    frame["flag"] = frame.index % 2
    frame["note"] = "row " + frame.index.astype(str)
    page.locator("#file").set_input_files(dict(name="Iris test.csv", mimeType="text/csv", buffer=frame.to_csv(index=False).encode()))
    expect(page.locator("#label")).to_have_value("")
    expect(start).to_be_disabled()
    page.locator("#label").select_option("target")
    page.locator("#positive").select_option("2")
    expect(page.locator("#startHint")).to_contain_text("note")
    expect(start).to_be_disabled()
    page.locator('#excludes input[value="note"]').check()
    page.locator("#metric").select_option("accuracy")
    page.locator("#mode").select_option("target")
    page.locator("#target").fill("")
    expect(start).to_be_disabled()
    page.locator("#target").fill("0.801")
    page.locator("#sideOn").check()
    page.locator("#secondary").select_option("recall")
    page.locator("#minimum").fill("1,5")
    expect(start).to_be_disabled()
    page.locator("#minimum").fill("0,5")
    expect(start).to_be_enabled()
    start.click()
    expect(page.locator("#output")).to_contain_text("100/100 mẫu (100%)", timeout=90000)
    expect(page.locator("#runSubtitle")).to_contain_text("0,801")
    first_id = page.url.split("/")[-1]
    fast = page.request.get(url + "/api/runs/" + first_id).json()
    assert fast['goal']['minimum'] == .5
    expect(page.locator("#output")).not_to_contain_text("Test độc lập")
    assert "test" not in fast and fast["cv_rows"] == fast["train_rows"] == 100
    assert fast["stop_code"] == "target_met" and fast["calls"] == 0
    assert fast["strategy"] == "hypothesis-v1"
    expect(page.locator(".budget")).to_contain_text("Trần API cho cả phiên · Nhóm A")
    expect(page.locator(".trend")).to_have_count(0)
    expect(page.locator("#trial0")).to_contain_text("Mốc ban đầu")

    page.locator("#navNew").click()
    page.locator("#mode").select_option("maximize")
    page.locator("#sideOn").uncheck()
    page.locator("#strategy").select_option("079")
    expect(page.locator("#strategyNote")).to_contain_text("3 lần gọi")
    start.click()
    expect(page.locator("#output")).to_contain_text("100/100 mẫu (100%)", timeout=180000)
    trial_groups = page.locator(".timeline > details > summary")
    expect(trial_groups).to_have_count(3)
    expect(page.locator(".timeline > .trace")).to_have_count(3)
    order = page.locator(".timeline > :not(h2)").evaluate_all("(xs) => xs.map(x => x.tagName)")
    assert order == ["DETAILS", "ARTICLE"] * 3
    expect(page.locator(".timeline")).to_contain_text("Đối chiếu kỳ vọng sau khi chạy")
    trial_groups.first.click()
    page.locator("#trial0 > summary").click()
    expect(page.locator("#trial0 .why")).to_be_visible()
    page.locator("#raw0 > summary").click()
    expect(page.locator("#trial0 pre")).to_be_visible()
    full_id = page.url.split("/")[-1]
    with page.expect_download() as downloaded:
        page.get_by_role("link", name="Tải bản ghi phiên (.json)").click()
    result = json.loads(downloaded.value.path().read_text())
    assert result["id"] == full_id and result["stop_code"] == "search_complete"
    assert len(result["trials"]) == 24 and len(result["decisions"]) == 3
    assert result["charged"] == 0
    with page.expect_download() as bundle:
        page.get_by_role("link", name="Tải mô hình (.zip)").click()
    with ZipFile(bundle.value.path()) as archive:
        metadata = json.loads(archive.read("metadata.json"))
        assert metadata["train_rows"] == metadata["cv_rows"] == 100 and metadata["evaluation"] == "full_cv"
        assert metadata["run"] == full_id and metadata["cutoff"] == result["selected"]["cutoff"]
        assert "note" not in metadata["features"] and "flag" in metadata["features"]

    page.reload()
    expect(page.locator(".timeline > .trace")).to_have_count(3)
    page.locator("#navHistory").click()
    expect(page.locator(".historyrow")).to_have_count(2)
    expect(page.locator(".historyrow").first).to_contain_text("24/24 cấu hình")
    expect(page.locator(".historyrow").first).to_contain_text("Accuracy trên CV")
    page.set_viewport_size({"width": 375, "height": 812})
    page.locator(".historyrow a").first.click()
    expect(page.locator("#runTitle")).to_have_text("Iris test.csv")
    page.locator("#phase16").click()
    expect(page.locator("#trialTitle")).to_contain_text("Lượt 17")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#navNew").click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(url + "/#run/" + "0" * 32)
    expect(page.locator("#progress a")).to_have_text("Mở lịch sử phiên")
    expect(page.locator("#runSubtitle")).to_have_text("")
    page.locator("#progress a").click()
    expect(page.locator(".historyrow")).to_have_count(2)
    page.locator("#navNew").click()
    expect(page.locator("#strategy")).to_have_value("hypothesis-v1")
    binary = frame.drop(columns=["flag", "note"])
    page.locator("#file").set_input_files(dict(name="ML_Studio_Iris_experiment_long_filename.csv",
                                              mimeType="text/csv", buffer=binary.to_csv(index=False).encode()))
    expect(page.locator("#label")).to_have_value("target")
    page.locator("#positive").select_option("2")
    page.locator("#metric").select_option("accuracy")
    page.locator("#mode").select_option("maximize")
    expect(page.locator("#strategyNote")).to_contain_text("16 lần gọi")
    expect(start).to_be_enabled()
    start.click()
    expect(page.locator("#output")).to_contain_text("100/100 mẫu (100%)", timeout=180000)
    expect(page.locator(".timeline .paired")).to_have_count(16)
    expect(page.locator(".exports .model")).to_have_count(1)
    expect(page.locator(".hypSummary")).to_contain_text("/16")
    page.locator('[data-point="8"]').click()
    expect(page.locator("#trialReason")).to_contain_text("Đề xuất ngoại tuyến")
    expect(page.locator("#trialReason")).to_contain_text("Giữ ngưỡng")
    page.locator("#openDecision").click()
    expect(page.locator("#evidence8 pre").first).to_contain_text("no_prior_plan")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(page.url+"/17")
    expect(page.locator("#trialTitle")).to_contain_text("Lượt 17")
    page.locator("#navHistory").click()
    expect(page.locator(".historyrow")).to_have_count(3)
    expect(page.locator(".historyrow").first).to_contain_text("Kiểm chứng từng lượt")
    page.locator("#navNew").click()
    with patch.object(studio_engine.RequestBudgetClient, "chat",
                      side_effect=ProposerBudgetExhausted("case_usd_limit")) as stopped:
        start.click()
        expect(page.locator("#output")).to_contain_text("100/100 mẫu (100%)", timeout=90000)
        expect(page.locator("#progress")).to_contain_text("Dừng theo trần API")
        expect(page.locator(".exports .model")).to_contain_text("khi dừng")
        assert stopped.call_count == 1
    page.locator("#navHistory").click()
    expect(page.locator(".historyrow")).to_have_count(4)
    expect(page.locator(".historyrow").first).to_contain_text("8/24 cấu hình")
    assert not errors, errors
    return dict(browser=browser.version, widths=[1280, 375], target_trials=len(fast["trials"]),
                maximize_trials=len(result["trials"]), verified_decisions=len(result["decisions"]),
                hypothesis_decisions=16, history_rows=4, budget_stop_zip=True, export_matches_session=True,
                model_zip=True, page_errors=errors)


def main():
    studio_web.configure_live_model()
    with tempfile.TemporaryDirectory() as tmp, patch.object(studio_web, "DATA", Path(tmp)), patch.dict(
        os.environ, OPENAI_API_KEY="offline", OPENAI_BASE_URL="http://127.0.0.1:1/v1"
    ), patch.object(studio_engine.RequestBudgetClient, "chat", autospec=True, side_effect=fixture_response) as chat, \
            ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler) as server:
        (studio_web.DATA / "uploads").mkdir()
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=os.getenv('STUDIO_CHROMIUM'))
                try:
                    result = exercise(browser, f"http://127.0.0.1:{server.server_port}")
                finally:
                    browser.close()
            assert chat.call_count == 3 + 16
            print(json.dumps(dict(result, simulated_gpt_calls=chat.call_count, api_usd=0), indent=2))
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
