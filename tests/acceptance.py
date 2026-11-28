"""Runs the real queue from a phone viewport, verifies output and submits a revision."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = os.getenv("AMAI_URL","http://127.0.0.1:8765")
OUT = Path(os.getenv("AMAI_EVIDENCE","test-results"))
OUT.mkdir(parents=True,exist_ok=True)
TITLE = "Taipei Flight Club"
FIRST = ("Build a mobile-first FAQ for Taipei Flight Club, an independent aviation club in Taipei. "
         "Include three interactive FAQ disclosures about a Saturday meetup, what beginners need, "
         "and where flight simulator practice happens. Use an elegant navy and cream palette.")
REVISION = ("Revise the existing FAQ. Change the meeting day from Saturday to Wednesday. "
            "Keep the Taipei Flight Club name, all three interactive question disclosures, and navy and cream style.")


def main():
    with sync_playwright() as driver:
        args = {"args":["--no-sandbox"]}
        if os.getenv("AMAI_BROWSER"):
            args["executable_path"] = os.environ["AMAI_BROWSER"]
        browser = driver.chromium.launch(**args)
        page = browser.new_page(**driver.devices["iPhone 13"])
        page.goto(BASE, wait_until="domcontentloaded")

        def submit():
            with page.expect_response(lambda r:r.url.endswith("/api/jobs") and r.request.method == "POST") as ev:
                page.get_by_role("button",name="送入佇列").tap()
            assert ev.value.status == 201, ev.value.text()
            return ev.value.json()["id"]

        first = os.getenv("AMAI_FIRST_JOB")
        if first:
            page.goto(BASE + "/?job=" + first,wait_until="domcontentloaded")
            page.get_by_role("button",name="恢復").tap()
            page.wait_for_timeout(4000)
        else:
            page.locator("#title").fill(TITLE)
            page.locator("#brief").fill(FIRST)
            first = submit()
        print("First job",first,flush=True)
        def wait_for_job(key):
            last = None
            for _ in range(720):
                job = page.request.get(BASE+"/api/jobs/"+key).json()
                current = (job["status"],job["stage"],len(job["events"]))
                if current != last:
                    print(key,*current,flush=True)
                    last = current
                if job["status"] in {"completed","failed","cancelled","paused"}:
                    assert job["status"] == "completed", job.get("error")
                    roles = {e["payload"]["model"] for e in job["events"] if e["kind"]=="model"}
                    assert roles == {"Qwen2.5-Coder-1.5B-Instruct","SmolLM2-1.7B-Instruct"},roles
                    assert any(e["kind"]=="research" and any(ref.get("http")==200 for ref in e["payload"]) for e in job["events"])
                    return job
                page.wait_for_timeout(2000)
            raise TimeoutError("Job deadline exceeded")

        initial = wait_for_job(first)
        page.get_by_role("button",name="接續修改").wait_for(timeout=12000)
        first_frame = page.frame_locator("iframe")
        assert first_frame.locator("h1").inner_text() == TITLE
        assert first_frame.locator("details").count() >= 3
        assert "Saturday" in first_frame.locator("main").text_content()
        disclosure = first_frame.locator("summary").first
        disclosure.tap()
        assert disclosure.locator("..").get_attribute("open") is not None
        page.screenshot(path=OUT/"phone-first.png",full_page=True)
        page.get_by_role("button",name="接續修改").tap()
        page.locator("#brief").fill(REVISION)
        second = submit()
        print("Created revision job",second,flush=True)
        revised = wait_for_job(second)
        page.get_by_role("button",name="查看 index.html").tap(timeout=15000)
        assert "Wednesday" in page.locator("pre.source").text_content()
        frame = page.frame_locator("iframe")
        assert frame.locator("h1").inner_text() == TITLE
        assert frame.locator("details").count() >= 3
        assert "Wednesday" in frame.locator("main").text_content()
        assert "Saturday" not in frame.locator("main").text_content()
        assert revised["project"] == initial["project"] and revised["base"] == initial["version"]["id"]
        assert revised["version"]["commit_sha"] != initial["version"]["commit_sha"]
        page.screenshot(path=OUT/"phone-revision.png",full_page=True)
        listing = page.request.get(BASE+"/api").json()
        listing["details"] = {first:initial, second:revised}
        for collection in ["projects","jobs","versions"]:
            listing[collection] = [row for row in listing[collection]
                if row.get("project",row["id"])==initial["project"]]
        (OUT/"workspace.json").write_text(json.dumps(listing,ensure_ascii=False,indent=2))
        for key in first,second:
            text = page.request.get(BASE+"/source/"+key).text()
            (OUT/(key+".txt")).write_text(text)
        browser.close()
        print("PASS mobile input, independent review, real preview and same-project revision",flush=True)


if __name__ == "__main__":
    main()
