"""Capture genuine browser frames, saving the edit decision list in a scratch directory."""
import argparse
import asyncio
import base64
import json
from pathlib import Path
from time import monotonic
from playwright.async_api import async_playwright
from boards import DEMO, EVIDENCE, read

async def shot(page, work, key, duration, action):
    folder=work/key
    folder.mkdir(parents=True,exist_ok=True)
    cdp=await page.context.new_cdp_session(page)
    frames=[]
    tasks=[]
    def frame(event):
        file=folder/f"{len(frames):04}.jpg"
        file.write_bytes(base64.b64decode(event["data"]))
        frames.append((monotonic(),file.name))
        tasks.append(asyncio.create_task(cdp.send("Page.screencastFrameAck",{"sessionId":event["sessionId"]})))
    cdp.on("Page.screencastFrame",frame)
    await cdp.send("Page.startScreencast",{"format":"jpeg","quality":91,"maxWidth":1920,"maxHeight":1080})
    await page.wait_for_timeout(180)
    await action()
    await page.wait_for_timeout(550)
    await cdp.send("Page.stopScreencast")
    await asyncio.gather(*tasks,return_exceptions=True)
    await cdp.detach()
    await page.screenshot(path=str(folder/"end.jpg"),quality=95,animations="disabled")
    frames.append((monotonic(),"end.jpg"))
    if key in {"overview","runtime","ranking","medium","answer","trace","fallback","comparison"}:
        await page.screenshot(path=str(EVIDENCE/"screenshots"/(key+".png")),animations="disabled")
    # Retain event timing for movement, with the settled screen held for narration.
    start=frames[0][0]
    movement=frames[-1][0]-start
    ratio=min(1,(duration-1)/max(movement,.001))
    entries=[(round((at-start)*ratio,4),name) for at,name in frames]
    (folder/"frames.json").write_text(json.dumps(entries),encoding="utf-8")
    print(key,len(frames),"frames",flush=True)

async def main(work):
    work.mkdir(parents=True,exist_ok=True)
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(channel="chrome",headless=True,
            args=["--disable-background-networking","--disable-notifications"])
        context=await browser.new_context(viewport={"width":1440,"height":810},device_scale_factor=4/3)
        await context.route("**/*",lambda route:route.continue_() if route.request.url.startswith(("http://127.0.0.1:8510/","file://")) else route.abort())
        app=await context.new_page()
        board=await context.new_page()
        errors=[]
        app.on("pageerror",lambda err: errors.append(str(err)))
        await app.goto("http://127.0.0.1:8510/")
        await app.wait_for_function("document.querySelector('#health').textContent === 'Backend online'")
        base=(DEMO/"visuals.html").as_uri()
        await board.goto(base+"#title")
        async def click(selector):
            target=app.locator(selector)
            await target.scroll_into_view_if_needed()
            await target.hover()
            await app.wait_for_timeout(220)
            await target.click()
        async def scroll(selector):
            await app.locator(selector).evaluate("(e)=>e.scrollIntoView({behavior:'smooth',block:'start'})")
            await app.wait_for_timeout(680)
        async def top():
            await app.evaluate("window.scrollTo({top:0,behavior:'smooth'})")
            await app.wait_for_timeout(560)
        async def preview(index):
            await top()
            await click(f'[data-preset="{index}"]')
            await click("#preview")
            await app.wait_for_function("document.querySelector('#state').textContent === 'preview' && !document.querySelector('#results').hidden")
        actual=None
        for _,_,key,duration,_ in read(DEMO/"cues.json"):
            if key in {"title","workloads","architecture","measures","fallback","comparison","roadmap"}:
                await board.goto(base+"#"+key)
                await board.locator("#"+key).wait_for()
                await shot(board,work,key,duration,lambda:board.wait_for_timeout(100))
                continue
            async def interact():
                nonlocal actual
                if key=="overview":
                    await top()
                elif key=="runtime":
                    await click("#runtime")
                    await app.get_by_role("cell",name="ollama",exact=True).wait_for()
                elif key=="ranking":
                    await click("#workspace")
                    await preview(0)
                    await scroll("#results")
                elif key in {"simple","reasoning","coding"}:
                    await preview({"simple":0,"reasoning":1,"coding":2}[key])
                elif key=="medium":
                    await app.locator("#prompt").fill("Design a distributed database architecture with security checks.")
                    await click("#preview")
                    await app.locator("#profile").get_by_text("medium · 43/100",exact=True).wait_for()
                elif key=="submit":
                    await click('[data-preset="0"]')
                    await click("#execute")
                    await app.wait_for_function("document.querySelector('#feedback').textContent.startsWith('Executing route')")
                elif key=="answer":
                    await scroll("#results")
                elif key=="answerdetail":
                    await scroll("#response")
                elif key=="trace":
                    await click('[data-tab="trace"]')
                    await scroll("#results")
            if key=="answer":
                await app.wait_for_function("document.querySelector('#state').textContent === 'completed'",timeout=660000)
                await app.locator("#response .answer").wait_for()
                actual=await app.locator("#response").inner_text()
            await shot(app,work,key,duration,interact)
        assert actual and "qwen2.5:7b" in actual and not errors, (actual,errors)
        (EVIDENCE/"browser-check.json").write_text(json.dumps({
            "browser":"Google Chrome / Playwright", "capture":"Chrome DevTools Page.startScreencast",
            "javascript_errors":errors, "recorded_live_response_panel":actual,
            "verified_views":["overview","runtime","ranking","three requested previews","medium preview","generated response","DAG and telemetry"]},indent=2),encoding="utf-8")
        await browser.close()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path)
    asyncio.run(main(parser.parse_args().work))
