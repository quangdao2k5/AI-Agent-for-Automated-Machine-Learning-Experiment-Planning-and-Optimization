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


def exercise(browser, url):
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    start = page.locator("#start")
    expect(start).to_be_disabled()
    page.locator("#navDemo").click()
    expect(page.locator(".timeline > .trace")).to_have_count(3)
    expect(page.locator(".timeline")).to_contain_text("Python đối chiếu kế hoạch trước")
    expect(page.locator(".trend circle")).to_have_count(24)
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
    page.locator("#minimum").fill("0.5")
    expect(start).to_be_enabled()
    start.click()
    expect(page.locator("#output")).to_contain_text("Test độc lập", timeout=90000)
    expect(page.locator("#runSubtitle")).to_contain_text("0,801")
    first_id = page.url.split("/")[-1]
    fast = page.request.get(url + "/api/runs/" + first_id).json()
    assert fast["stop_code"] == "target_met" and fast["calls"] == 0

    page.locator("#navNew").click()
    page.locator("#mode").select_option("maximize")
    page.locator("#sideOn").uncheck()
    start.click()
    expect(page.locator("#output")).to_contain_text("Test độc lập", timeout=180000)
    trial_groups = page.locator(".timeline > details > summary")
    expect(trial_groups).to_have_count(3)
    expect(page.locator(".timeline > .trace")).to_have_count(3)
    order = page.locator(".timeline > :not(h2)").evaluate_all("(xs) => xs.map(x => x.tagName)")
    assert order == ["DETAILS", "ARTICLE"] * 3
    expect(page.locator(".timeline")).to_contain_text("Đối chiếu kỳ vọng sau khi chạy")
    trial_groups.first.click()
    page.locator("#trial0 > summary").click()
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
        assert metadata["run"] == full_id and metadata["cutoff"] == result["selected"]["cutoff"]
        assert "note" not in metadata["features"] and "flag" in metadata["features"]

    page.reload()
    expect(page.locator(".timeline > .trace")).to_have_count(3)
    page.locator("#navHistory").click()
    expect(page.locator(".historyrow")).to_have_count(2)
    expect(page.locator(".historyrow").first).to_contain_text("24/24 cấu hình")
    expect(page.locator(".historyrow").first).to_contain_text("Accuracy trên test")
    page.set_viewport_size({"width": 375, "height": 812})
    page.locator(".historyrow a").first.click()
    expect(page.locator("#runTitle")).to_have_text("Iris test.csv")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#navNew").click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(url + "/#run/" + "0" * 32)
    expect(page.locator("#progress a")).to_have_text("Mở lịch sử phiên")
    expect(page.locator("#runSubtitle")).to_have_text("")
    page.locator("#progress a").click()
    expect(page.locator(".historyrow")).to_have_count(2)
    assert not errors, errors
    return dict(browser=browser.version, widths=[1280, 375], target_trials=len(fast["trials"]),
                maximize_trials=len(result["trials"]), verified_decisions=len(result["decisions"]),
                history_rows=2, export_matches_session=True, model_zip=True, page_errors=errors)


def main():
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
            assert chat.call_count == 3
            print(json.dumps(dict(result, simulated_gpt_calls=chat.call_count, api_usd=0), indent=2))
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
