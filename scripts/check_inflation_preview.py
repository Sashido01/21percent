#!/usr/bin/env python3
"""Real browser checks for the unpublished inflation canvas."""
import base64
import json
from pathlib import Path
import shutil
import tempfile
import time

from browser_diagnostics import browser_process
from check_portal_visual import DevTools, serve, ensure
from measure_portal import endpoint, wait_for, summarize

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "visual-qa" / "inflation-preview"


def main():
    chrome = next((shutil.which(n) for n in ("google-chrome", "chromium", "chromium-browser")
                   if shutil.which(n)), None)
    ensure(chrome, "Chrome required")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, serve(ROOT) as url:
        profile = Path(tmp) / "profile"
        profile.mkdir()
        with browser_process([chrome, "--headless", "--no-sandbox", "--disable-dev-shm-usage",
                              "--disable-background-networking", "--no-first-run",
                              "--remote-debugging-port=0", "--remote-debugging-address=127.0.0.1",
                              "--user-data-dir=" + str(profile), "about:blank"], "inflation-preview") as proc:
            dev = DevTools(wait_for(lambda: endpoint(profile), proc, 20))
            try:
                dev.call("Page.enable")
                dev.call("Page.addScriptToEvaluateOnNewDocument", source="""
                    window.__previewErrors=0;
                    addEventListener('error',()=>window.__previewErrors++,true);
                    addEventListener('unhandledrejection',()=>window.__previewErrors++);
                """)
                dev.call("Emulation.setEmulatedMedia", features=[{"name":"prefers-reduced-motion","value":"reduce"}])
                page = url + "research/inflation/preview/"

                def check(expr, label):
                    ensure(dev.evaluate(expr), label)

                def click(id):
                    dev.evaluate("document.getElementById(" + json.dumps(id) + ").click()")

                def frames():
                    dev.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")

                def viewport(w, h):
                    dev.call("Emulation.setDeviceMetricsOverride", width=w, height=h,
                             deviceScaleFactor=1, mobile=False)
                    frames()
                    check("document.documentElement.scrollWidth<=document.documentElement.clientWidth+2",
                          "Horizontal overflow " + str(w))

                def capture(name):
                    frames()
                    data = dev.call("Page.captureScreenshot", format="png")["data"]
                    (OUT / (name + ".png")).write_bytes(base64.b64decode(data))

                def open_page(suffix=""):
                    dev.call("Page.navigate", url="about:blank")
                    wait_for(lambda: dev.evaluate("location.href==='about:blank'"), proc)
                    dev.call("Page.navigate", url=page + suffix)
                    wait_for(lambda: dev.evaluate("document.body?.dataset.previewReady==='true'"), proc)
                    frames()

                def mode():
                    return dev.evaluate("document.getElementById('live-stage').dataset.mode")

                open_page()
                viewport(1440, 900)
                check("document.querySelectorAll('.preview-node:not([hidden])').length===0", "Only core at start")
                check("document.documentElement.dataset.motion==='paused'&&document.getElementById('motion-toggle').disabled",
                      "Reduced motion")
                capture("opening-desktop")
                click("live-text")
                check("document.getElementById('reading').open&&document.querySelectorAll('#reading-body a').length===4", "Opening text")
                click("reading-close")
                click("show-all")
                check("document.querySelectorAll('.preview-node:not([hidden])').length===7", "Overview nodes")
                capture("overview-desktop")
                click("show-all")
                ensure(mode() == "start", "Return to starting frame")
                click("opening-start")
                ensure(mode() == "map", "First map node")
                check("document.querySelectorAll('.preview-node:not([hidden])').length===1", "Accumulation")
                click("r-next")
                ensure(mode() == "focus", "First focus")
                check("!!document.querySelector('#lens-visual .research-visual')&&!document.getElementById('detail-text').open", "Visual first")
                capture("focus-desktop")
                click("live-text")
                check("document.getElementById('detail-text').open", "Open detail")
                dev.evaluate("document.querySelector('#question-links button').click()")
                check("location.hash==='#q-official'&&document.getElementById('lens-title').textContent.includes('усреднить')", "Embedded question")
                click("r-next")
                check("location.hash==='#official-index'&&document.getElementById('detail-text').open", "Retained detail")
                click("find-question")
                dev.evaluate("const s=document.getElementById('question-search');s.value='траты снизились';s.dispatchEvent(new Event('input'))")
                check("document.querySelectorAll('#question-results button').length===1", "Question search")
                dev.evaluate("document.querySelector('#question-results button').click()")
                check("location.hash==='#q-spending'", "Question search navigation")
                # Restart a fresh document for complete sequential route.
                open_page()
                viewport(1440, 900)
                count=0
                samples=[]
                start=time.monotonic()
                click("opening-start")
                for _ in range(40):
                    if mode()=="final":
                        break
                    if mode()=="focus":
                        count+=1
                        check("!!document.querySelector('#lens-visual .research-visual')", "Every step has visual")
                        frames()
                        check("""(()=>{const n=document.querySelector('.preview-node[data-active]').getBoundingClientRect(),
                          m=document.getElementById('map-window').getBoundingClientRect();
                          return n.left>=m.left-2&&n.right<=m.right+2&&n.top>=m.top-2&&n.bottom<=m.bottom+2})()""",
                              "Active node within camera lane")
                        if dev.evaluate("!document.getElementById('lens-model').hidden"):
                            check("document.getElementById('model-result').textContent.includes('12,5%')", "Default basket")
                            dev.evaluate("const field=document.querySelectorAll('#lens-model input')[1];field.value='40';field.dispatchEvent(new Event('input'))")
                            check("document.getElementById('model-result').textContent.includes('-11,5%')", "Price versus actual spending")
                            for w,h in [(320,568),(390,844),(768,1024),(1440,900)]:
                                viewport(w,h)
                            viewport(390,844)
                            capture("practice-mobile")
                            viewport(1440,900)
                    samples.append(dev.evaluate("(()=>{const t=performance.now();document.getElementById('r-next').click();return performance.now()-t})()"))
                    frames()
                ensure(mode()=="final" and count==11, "All eleven focus steps")
                check("document.querySelectorAll('.preview-node[data-complete]').length===7", "All seven branches complete")
                capture("final-desktop")
                duration=round((time.monotonic()-start)*1000,3)
                click("show-all")
                ensure(mode()=="start", "Restart")
                check("document.querySelectorAll('.preview-node:not([hidden])').length===0", "Restart cleared map")
                viewport(320,568)
                capture("opening-mobile")
                open_page("#q-spending")
                check("location.hash==='#q-spending'&&document.getElementById('lens-title').textContent.includes('траты снизились')",
                      "Direct question link")
                viewport(390,844)
                capture("question-mobile")
                check("window.__previewErrors===0", "No page errors")
                dev.call("Emulation.setEmulatedMedia", features=[{"name":"prefers-reduced-motion","value":"no-preference"}])
                frames()
                click("motion-toggle")
                check("document.documentElement.dataset.motion==='paused'", "Manual pause")
                print("INFLATION_PREVIEW "+json.dumps({"status":"PASS","branches":7,"focus_steps":count,
                    "route_with_checks_ms":duration,"sync_transition_ms":summarize(samples),"widths":[320,390,768,1440],
                    "screenshots":7,"errors_observed":0},sort_keys=True),flush=True)
            finally:
                try:
                    dev.call("Browser.close")
                except (OSError, RuntimeError, ValueError, EOFError):
                    pass
                finally:
                    dev.close()


if __name__=="__main__":
    main()
