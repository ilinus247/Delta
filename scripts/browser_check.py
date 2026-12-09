"""Browser acceptance test over an actual isolated mock experiment."""
import argparse
import json
from pathlib import Path
import tempfile
from threading import Thread
from http.server import ThreadingHTTPServer
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright, expect

from delta.server import Controller, handler


def run(page,root,screenshot=None,screenshots=None):
    errors=[]
    page.on("pageerror",lambda exc:errors.append(str(exc)))
    page.get_by_role("button",name="Experiment",exact=True).click()
    page.get_by_role("button",name="Load short dry-run settings").click()
    page.get_by_role("button",name="Run live smoke and generation 1").click()
    expect(page.locator("#error")).to_contain_text("explicit authorization")
    page.get_by_role("button",name="Start dry run").click()
    expect(page.locator("#status")).to_have_text("research",timeout=20000)
    api = page.evaluate("async () => await (await fetch('/api')).json()")
    assert api["active"]
    experiment = api["active"]
    duplicate = page.request.post(urljoin(page.url,"/api/launch"),data={"mode":"mock"},headers={"X-Delta-Token":api["token"]})
    assert duplicate.status==409
    page.get_by_role("button",name="Experiment",exact=True).click()
    page.get_by_role("button",name="Pause",exact=True).click()
    expect(page.locator("#status")).to_have_text("paused",timeout=10000)
    page.get_by_role("button",name="Resume",exact=True).click()
    expect(page.locator("#status")).not_to_have_text("paused",timeout=10000)
    page.get_by_role("button",name="Stop",exact=True).click()
    expect(page.locator("#status")).to_have_text("stopped",timeout=25000)
    page.get_by_role("button",name="Resume selected archive").click()
    expect(page.locator("#status")).to_have_text("complete",timeout=110000)

    page.get_by_role("button",name="Arena",exact=True).click()
    page.locator("#match").select_option("final/s000-r0")
    expect(page.locator("#turn")).to_have_text("Turn 40 / 40",timeout=7000)
    page.get_by_role("button",name="Previous turn").click()
    expect(page.locator("#turn")).to_have_text("Turn 39 / 40")
    page.locator("#slider").evaluate("(node) => { node.value=12; node.dispatchEvent(new Event('input')); }")
    expect(page.locator("#turn")).to_have_text("Turn 12 / 40")
    page.get_by_role("button",name="Play",exact=True).click()
    expect(page.locator("#turn")).not_to_have_text("Turn 12 / 40")
    page.get_by_role("button",name="Pause",exact=True).click()
    page.locator("#layer").select_option("visibility")
    page.locator("#map").click(position={"x":70,"y":70})
    expect(page.locator("#inspect")).to_contain_text("Tile")
    if screenshot:
        page.screenshot(path=screenshot,full_page=True)
    if screenshots:
        page.locator("#layer").select_option("resources")
        page.screenshot(path=screenshots/"arena.png",full_page=True)
    page.context.set_offline(True)
    expect(page.locator("#status")).to_have_text("Disconnected",timeout=6000)
    page.context.set_offline(False)
    expect(page.locator("#status")).to_have_text("complete",timeout=6000)

    page.get_by_role("button",name="Research lab").click()
    page.locator("#generation").select_option("2")
    expect(page.locator("#researchers h2")).to_have_count(4)
    if screenshots:
        page.screenshot(path=screenshots/"research-lab.png",full_page=True)
    page.get_by_role("button",name="Browse workspace artifacts").first.click()
    page.locator("#source-file").select_option("development.json")
    expect(page.locator("#source-code")).to_contain_text('"candidate"')
    page.get_by_role("button",name="Tournaments",exact=True).click()
    expect(page.locator("#reports h2")).to_have_count(3)
    page.locator("#compare-seeds").fill("1")
    page.get_by_role("button",name="Run comparison").click()
    expect(page.locator("#reports h2")).to_have_count(4,timeout=15000)
    comparison = page.locator("#reports article").filter(has=page.locator("h2").filter(has_text="comparison-"))
    expect(comparison.locator("small")).to_contain_text("independent scenarios",timeout=30000)
    assert not errors,errors

    path=root/experiment
    assert len(list(path.glob("freeze-*/manifest.json")))==2
    assert len(list(path.glob("matches/*/s*/result.json")))==4
    assert json.loads((path/"final.json").read_text())["matches"]==1
    assert not any(row["execution_errors"] for row in json.loads((path/"final.json").read_text())["ranking"])
    assert len(list(path.glob("agent-*/g02/feedback-delivered.json")))==4
    assert len(list(path.glob("agent-*/g02/resources.json")))==4
    assert all("cost\":0" in p.read_text() for p in path.glob("agent-*/g*/response-*.json"))
    print("Browser acceptance passed: launch, pause/resume/stop/recover, replay, artifacts, reconnection and comparison.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chrome",default=None)
    parser.add_argument("--screenshot",default=None)
    parser.add_argument("--screenshots",type=Path,help="Save mock arena and lab screenshots")
    args=parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        root=Path(work)
        controller=Controller(root)
        server=ThreadingHTTPServer(("127.0.0.1",0),handler(controller))
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            browser=pw.chromium.launch(executable_path=args.chrome)
            page=browser.new_page(viewport={"width":1440,"height":1000})
            page.goto(f"http://127.0.0.1:{server.server_port}")
            expect(page.locator("#status")).to_have_text("Offline from experiments")
            run(page,root,args.screenshot,args.screenshots)
            browser.close()
        finally:
            if controller.active():
                controller.control("stop")
                controller.thread.join(timeout=30)
            server.shutdown()
            server.server_close()
            controller.lease.close()


if __name__=="__main__":
    main()
