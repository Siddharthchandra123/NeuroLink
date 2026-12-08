"""Record actual browser actions and preserve their /v4 responses."""
import argparse,asyncio,json
from pathlib import Path
from playwright.async_api import async_playwright
from boards import DEMO,EVIDENCE,read
from record import shot

APP="http://127.0.0.1:8511/"
CASES={
    "capital":"What is the capital of India?",
    "code":"Write a Python function is_even(n) that returns a Boolean. Only show the function.",
    "design":"Design a fault-tolerant distributed payment processing architecture with idempotency, retry policies and recovery. Give three brief points.",
    "interest":"Calculate compound interest on ₹50,000 at 8% annually for five years.",
    "knowledge":"According to the runtime guide, what is the telemetry retention window?",
    "escalation":"According to the reference lab manual, how often does the archive worker flush its queue?",
    "limit":"What is the capital of India?",
}
async def main(work,media_only=False):
    folder=EVIDENCE/"final"
    screens=folder/"screenshots";screens.mkdir(exist_ok=True)
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(channel="chrome",args=["--disable-background-networking","--disable-notifications"])
        context=await browser.new_context(viewport={"width":1440,"height":810},device_scale_factor=4/3)
        await context.route("**/*",lambda route:route.continue_() if route.request.url.startswith((APP,"file://")) else route.abort())
        app=await context.new_page(); board=await context.new_page()
        errors=[];app.on("pageerror",lambda err:errors.append(str(err)))
        await app.goto(APP)
        await app.wait_for_function("document.documentElement.dataset.adaptive === 'ready'",timeout=15000)
        base=(DEMO/"final-visuals.html").as_uri()
        results={}
        for _,_,key,duration,_ in read(DEMO/"final-cues.json"):
            if media_only and key!="vision":
                continue
            if key=="vision":
                import skimage
                sample=Path(skimage.__file__).parent/"data"/"chelsea.png"
                await app.locator("#workspace").click()
                if not await app.locator("#media").is_visible(): await app.locator("#limits summary").click()
                await app.locator("#callcap").fill("")
                await app.locator("#media").set_input_files(str(sample))
                await app.locator("#prompt").fill("What is the main animal in this image?")
                async def image_run():
                    async with app.expect_response(lambda r:r.url.endswith("/api/v4/execute"),timeout=165000) as response:
                        await app.locator("#execute").click()
                    result=await (await response.value).json()
                    assert result["termination"]=="accepted" and "cat" in result["media"]["label"].lower()
                    await app.locator("#response .answer").wait_for()
                    await app.locator("#results").evaluate("(e)=>e.scrollIntoView({block:'start',behavior:'smooth'})")
                    await app.wait_for_timeout(650)
                    (folder/"browser-vision.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
                await shot(app,work,key,duration,image_run)
                await app.screenshot(path=str(screens/(key+".png")))
                continue
            if key in {"intro","problem","architecture","bench","conclusion"}:
                await board.goto(base+"#"+key);await board.locator("#"+key).wait_for()
                await shot(board,work,key,duration,lambda:board.wait_for_timeout(200))
                continue
            if key=="fallback":
                await app.locator("#runtime").click()
                await app.get_by_role("heading",name="Recorded provider fallback").wait_for()
                await shot(app,work,key,duration,lambda:app.locator("#fallback-panel").scroll_into_view_if_needed())
                await app.screenshot(path=str(screens/(key+".png")))
                continue
            await app.locator("#workspace").click()
            await app.locator("#prompt").fill(CASES[key])
            if key=="limit":
                if not await app.locator("#callcap").is_visible():await app.locator("#limits summary").click()
                await app.locator("#callcap").fill("0")
            await app.locator("#preview").click()
            await app.get_by_role("heading",name="Generated pathway").wait_for()
            async def interaction():
                async with app.expect_response(lambda r:r.url.endswith("/api/v4/execute"),timeout=180000) as received:
                    await app.locator("#execute").click()
                r=await received.value
                assert r.ok
                results[key]=await r.json()
                await app.wait_for_function("document.querySelector('#feedback').textContent === ''")
                if key in {"design","escalation","limit"}:
                    await app.locator('[data-tab="trace"]').click()
                    target=app.locator("#trace h4").last
                    if key=="limit":target=app.get_by_role("heading",name="Resource budget")
                else:target=app.locator("#results")
                await target.evaluate("(e)=>e.scrollIntoView({block:'start',behavior:'smooth'})")
                await app.wait_for_timeout(700)
            await shot(app,work,key,duration,interaction)
            await app.screenshot(path=str(screens/(key+".png")))
            (folder/"browser-integration.json").write_text(json.dumps({"runs":results,"js_errors":errors},indent=2),encoding="utf-8")
        if media_only:
            assert not errors
            await browser.close()
            return
        assert results["capital"]["answer"]["model"]=="qwen2.5:0.5b"
        assert results["code"]["answer"]["model"]=="qwen2.5-coder:3b"
        assert results["design"]["answer"]["model"]=="qwen2.5:7b"
        assert results["interest"]["tool"]["value"]==23466.4
        assert results["knowledge"]["answer"]["confidence"]["factors"]["grounded_quote"]
        assert any(x["cause"]=="confidence_escalation" for x in results["escalation"]["rounds"])
        assert results["limit"]["termination"]=="budget_model_calls" and not results["limit"]["attempts"]
        assert not errors
        await browser.close()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path)
    parser.add_argument("--media-only",action="store_true")
    args=parser.parse_args()
    asyncio.run(main(args.work,args.media_only))
