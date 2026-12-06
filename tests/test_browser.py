"""Real Chromium tests; required only in native final browser lanes."""
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import urllib.request
import pytest

def test_browser_workflows(tmp_path):
    required=os.environ.get("AETHER_BROWSER_REQUIRED")=="1"
    if not required:pytest.skip("real browser required in final native browser lane")
    from playwright.sync_api import sync_playwright,expect
    with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    origin=f"http://127.0.0.1:{port}"
    proc=subprocess.Popen([sys.executable,"-m","aethernumerics.cli","serve","--workspace",str(tmp_path/"workspace"),"--port",str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(150):
            try:
                with urllib.request.urlopen(origin,timeout=1) as r:
                    if r.status==200:break
            except OSError:time.sleep(.1)
        else:raise AssertionError("studio did not become ready")
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            ctx=browser.new_context(viewport={"width":1440,"height":900},accept_downloads=True)
            external=[]
            def route(r):
                if r.request.url.startswith(origin+"/") or r.request.url.startswith("blob:"):r.continue_()
                else:external.append(r.request.url);r.abort()
            ctx.route("**/*",route)
            page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(origin)
            expect(page.locator("#title")).to_contain_text("Composite integration")
            def run():
                page.get_by_role("button",name="Run",exact=True).click()
                expect(page.locator("#status")).to_contain_text(re.compile("completed|converged|invalid_domain"),timeout=30000)
                expect(page.locator("#figure")).to_be_visible(timeout=30000)
            run()
            first=page.locator("#diagnostics").inner_text()
            page.get_by_label("panels",exact=True).fill("32")
            page.get_by_label("panels",exact=True).press("Tab")
            expect(page.locator("#status")).to_contain_text("Stale")
            run();assert page.locator("#diagnostics").inner_text()!=first
            with page.expect_download() as info:page.get_by_role("button",name="CSV",exact=True).click()
            assert info.value.suggested_filename=="table.csv"
            page.get_by_role("button",name="Save",exact=True).click()
            expect(page.locator("#message")).to_contain_text("Saved revision")
            other=ctx.new_page();other.goto(origin)
            other.locator("#projects button").filter(has_text="Q01").click()
            page.get_by_role("button",name="Save",exact=True).click()
            expect(page.locator("#message")).to_contain_text("Saved revision 2")
            other.get_by_role("button",name="Save",exact=True).click()
            expect(other.locator("#message")).to_contain_text("reload or clone")
            other.close()
            page.reload();page.locator("#projects button").filter(has_text="Q01").click()
            expect(page.get_by_label("panels",exact=True)).to_have_value("32")
            from aethernumerics import solve,Result
            def browser_result():
                with page.expect_download() as info:page.locator("#json").click()
                return Result.model_validate_json(Path(info.value.path()).read_bytes())
            def assert_sdk_parity():
                p=json.loads(page.locator("#raw").input_value())
                a=browser_result();b=solve(p)
                assert a.problem_digest==b.problem_digest and a.scientific_digest()==b.scientific_digest()
                return a
            page.locator("#gallery button").filter(has_text="L01").click();run()
            before=browser_result()
            page.get_by_label("rhs",exact=True).fill("[2,3]")
            page.get_by_label("rhs",exact=True).press("Tab")
            run();after=assert_sdk_parity();assert after.outputs["solution"]!=before.outputs["solution"]
            page.get_by_role("button",name="Save",exact=True).click()
            expect(page.locator("#message")).to_contain_text("Saved revision")
            page.reload();page.locator("#projects button").filter(has_text="L01").click()
            assert json.loads(page.locator("#raw").input_value())["inputs"]["rhs"]==[2,3]
            page.locator("#gallery button").filter(has_text="D01").click();run()
            before=browser_result()
            page.get_by_label("panels",exact=True).fill("24");page.get_by_label("panels",exact=True).press("Tab")
            run();after=assert_sdk_parity();assert len(after.outputs["nodes"])!=len(before.outputs["nodes"])
            page.get_by_role("button",name="Save",exact=True).click()
            expect(page.locator("#message")).to_contain_text("Saved revision")
            page.reload();page.locator("#projects button").filter(has_text="D01").click()
            expect(page.get_by_label("panels",exact=True)).to_have_value("24");run()
            page.locator("#view").select_option("heat");expect(page.locator("#interactive")).to_be_visible()
            page.locator("#frame").fill("3");expect(page.locator("#plot-note")).to_contain_text("Recorded time")
            out=Path(os.environ["AETHER_ARTIFACTS"]);out.mkdir(parents=True,exist_ok=True)
            page.screenshot(path=str(out/"heat-studio.png"),full_page=True)
            page.locator("#gallery button").filter(has_text="O03").click();run()
            r=assert_sdk_parity();assert r.outputs["events"][0]["times"][0]==pytest.approx(2,abs=1e-8)
            page.locator("#view").select_option("events")
            expect(page.locator("#interactive")).to_be_visible()
            with page.expect_download() as info:page.locator("#svg").click()
            assert "event 0 / state 0" in Path(info.value.path()).read_text(encoding="utf-8")
            page.screenshot(path=str(out/"event-studio.png"),full_page=True)
            page.locator("#gallery button").filter(has_text="R01").click();run()
            with page.expect_download() as info:page.locator("#png").click()
            assert info.value.suggested_filename=="figure.png"
            assert Path(info.value.path()).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            page.locator("#publication-controls summary").click()
            page.locator("#pub-size").select_option("640x480")
            page.locator("#pub-frames").fill("3")
            page.locator("#pub-fps").fill("3")
            page.locator("#publish").click()
            expect(page.locator("#status")).to_have_text("Publication completed",timeout=60000)
            with page.expect_download() as info:page.get_by_role("button",name="publication.json",exact=True).click()
            manifest=json.loads(Path(info.value.path()).read_bytes())
            assert manifest["artifacts"] and manifest["result_digest"]
            page.locator("#pub-frames").fill("450")
            page.locator("#publish").click()
            expect(page.locator("#cancel")).to_be_enabled(timeout=10000)
            page.locator("#cancel").click()
            expect(page.locator("#status")).to_contain_text("cancelled",timeout=30000)
            expect(page.locator("#png")).to_be_enabled()
            page.locator("#gallery button").filter(has_text="R02").click();run()
            expect(page.locator("#status")).to_contain_text("rejected")
            page.locator("#gallery button").filter(has_text="Q01").click()
            page.get_by_text("Refinement and convergence study",exact=True).click()
            page.locator("#sweep-parameter").select_option("panels")
            page.locator("#sweep-reference").fill(str(1/3))
            page.locator("#compare").click()
            expect(page.locator("#study-rows")).to_contain_text("Observed slope: 2.00000",timeout=60000)
            page.screenshot(path=str(out/"convergence-studio.png"),full_page=True)
            page.set_viewport_size({"width":390,"height":844})
            page.screenshot(path=str(out/"mobile-studio.png"),full_page=True)
            assert not errors,errors
            assert not external,external
            browser.close()
    finally:
        proc.terminate()
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
