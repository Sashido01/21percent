#!/usr/bin/env python3
"""Download the actual file, then open it offline with no server or assets."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from urllib.request import urlopen

from browser_diagnostics import browser_process

from check_portal_visual import DevTools, ensure, serve

ROOT = Path(__file__).resolve().parents[1]
chrome = next((shutil.which(n) for n in ("google-chrome", "chromium", "chromium-browser") if shutil.which(n)), None)
ensure(chrome, "Chrome or Chromium required")
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    document = root / "USB copy" / "digital-ruble.html"
    document.parent.mkdir()
    profile = root / "profile"
    profile.mkdir()
    with browser_process([chrome, "--headless", "--no-sandbox", "--disable-dev-shm-usage",
        "--disable-background-networking", "--no-first-run", "--remote-debugging-port=0",
        "--remote-debugging-address=127.0.0.1", "--user-data-dir=" + str(profile),
        "--window-size=1440,900", "about:blank"], label="ruble-offline") as process:
        dev = None
        try:
            target = None
            started = time.monotonic()
            deadline = started + 30
            polls = 0
            ready_port = False
            last_state = "port-file-not-ready"
            while time.monotonic() < deadline and process.poll() is None:
                polls += 1
                try:
                    lines = (profile / "DevToolsActivePort").read_text().splitlines()
                    if lines and lines[0].isdigit() and 0 < int(lines[0]) < 65536:
                        ready_port = True
                        with urlopen(f"http://127.0.0.1:{lines[0]}/json/list", timeout=2) as response:
                            target = next((x for x in json.load(response) if x.get("type") == "page" and x.get("webSocketDebuggerUrl")), None)
                        last_state = "page-ready" if target else "no-page-target"
                        if target:
                            break
                    else:
                        last_state = "port-file-not-ready"
                except (OSError, ValueError, IndexError) as exc:
                    last_state = type(exc).__name__
                # Also wait after a successful HTTP response with an empty target list.
                time.sleep(.1)
            print(json.dumps({"event":"ruble_devtools_ready","status":"PASS" if target else "FAIL",
                              "polls":polls,"port_ready":ready_port,"last_state":last_state,
                              "elapsed_ms":round((time.monotonic()-started)*1000),
                              "process_returncode":process.poll()}), flush=True)
            ensure(target, "DevTools unavailable")
            dev = DevTools(target["webSocketDebuggerUrl"])
            dev.call("Page.enable")
            dev.call("Emulation.setEmulatedMedia", features=[{"name":"prefers-reduced-motion","value":"reduce"}])
            dev.call("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)
            def wait_for(expression, label, timeout=15):
                deadline = time.monotonic() + timeout
                while time.monotonic() < deadline:
                    if dev.evaluate(expression):
                        return
                    time.sleep(.1)
                raise RuntimeError(label)
            ready = "document.readyState==='complete' && document.body?.classList.contains('live-ready')"
            with serve(ROOT / "docs") as url:
                dev.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(document.parent))
                dev.call("Page.navigate", url=url+"ruble/")
                wait_for(ready, "Online presentation did not initialize")
                dev.call("Runtime.evaluate", expression="document.getElementById('opening-download').click()", userGesture=True)
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline and not document.is_file():
                    time.sleep(.1)
                ensure(document.is_file(), "Download button did not create an HTML file")
                ensure(document.read_bytes() == (ROOT / "docs/ruble/offline.html").read_bytes(), "Downloaded bytes differ")
            dev.call("Network.enable")
            dev.call("Network.setBlockedURLs", urls=["http://*", "https://*"])
            dev.call("Network.emulateNetworkConditions", offline=True, latency=0, downloadThroughput=0, uploadThroughput=0)
            dev.call("Page.navigate", url=document.as_uri())
            wait_for(ready, "Standalone HTML did not initialize")
            result = dev.evaluate("""(()=>{
              const $=id=>document.getElementById(id),mode=()=>$('live-stage').dataset.mode;
              const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
              assert(location.protocol==='file:'&&mode()==='start','local file starts');
              assert(!navigator.onLine,'browser is offline');
              assert(getComputedStyle(document.documentElement).colorScheme==='dark','offline dark scheme');
              assert(!document.querySelector('script[src],link[rel=stylesheet],img:not([src^="data:"])'),'all assets embedded');
              assert([...document.querySelectorAll('.study-qr-link img')].every(i=>i.complete&&i.naturalWidth===410),'embedded QR codes');
              assert(document.querySelectorAll('[data-faq-item]').length===51,'all questions');
              $('show-all').click();
              assert(mode()==='overview'&&document.querySelectorAll('.live-node:not([hidden])').length===11,'all branches');
              $('show-all').click();
              $('opening-start').click();
              let count=0;
              for(let i=0;i<100&&mode()!=='final';i++){
                if(mode()==='focus'){
                  assert(document.querySelector('.r-chapter:not([hidden]) .research-visual'),'visual '+count);
                  $('live-text').click();
                  assert(document.querySelector('.r-chapter:not([hidden]) [data-full-text]').open,'details '+count);
                  $('live-text').click();
                  count++;
                }
                $('r-next').click();
              }
              assert(count===30&&mode()==='final'&&location.hash==='#final','full route');
              $('show-all').click();
              assert(mode()==='start'&&location.hash===''&&$('progress-label').textContent.startsWith('0 /'),'restart');
              return count;
            })()""")
            ensure(result == 30, "All 30 visual steps must work offline")
            dev.call("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=1, mobile=False)
            dev.call("Page.navigate", url=document.as_uri() + "#q-ios")
            wait_for("document.body?.classList.contains('live-ready') && document.querySelector('#engineering .live-lens [data-full-text]')?.open", "Offline deep question link failed")
            ensure(dev.evaluate("document.documentElement.scrollWidth<=392 && document.querySelector('#engineering .live-lens').textContent.includes('iPhone')"), "Offline mobile question")
            print("PASS: button download, standalone file, blocked network, 11 branches, 30 visuals, 51 questions, restart and mobile deep link")
        finally:
            if dev:
                try:
                    dev.call("Browser.close")
                except (OSError, RuntimeError):
                    # Chrome may close the socket before returning the command response.
                    pass
                finally:
                    dev.close()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            # Browser subprocesses can finish flushing the isolated profile after exit.
            deadline = time.monotonic() + 8
            while profile.exists():
                try:
                    shutil.rmtree(profile)
                except OSError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(.15)
