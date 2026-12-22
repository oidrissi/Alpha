from urllib.parse import parse_qs, urlsplit

from .extension import EXTENSION, VERSION


class Player:
    def __init__(self):
        self.driver = self.browser = self.page = None
        self.urls = []
        self.index = -1

    def open(self):
        from playwright.sync_api import sync_playwright

        if self.driver is None:
            self.driver = sync_playwright().start()
        if not self.browser or not self.browser.is_connected():
            self.context = music_context(self.driver)
            self.browser = self.context.browser
            self.page = self.context.pages[0] if self.context.pages else None
        if (
            not self.page
            or self.page.is_closed()
            or urlsplit(self.page.url).hostname
            not in ("www.youtube.com", "consent.youtube.com", None)
        ):
            self.page = self.context.new_page()
        return self.page

    def process_id(self):
        if not self.browser or not self.browser.is_connected():
            return None
        session = self.browser.new_browser_cdp_session()
        try:
            processes = session.send("SystemInfo.getProcessInfo")["processInfo"]
            return next((p["id"] for p in processes if p["type"] == "browser"), None)
        finally:
            session.detach()

    def available(self):
        return bool(
            self.page
            and not self.page.is_closed()
            and urlsplit(self.page.url).hostname == "www.youtube.com"
            and self.index >= 0
        )

    def control(self, action, amount=0):
        if not self.available():
            return "No managed YouTube video. Ask Alpha to play a song first."
        if action in ("fullscreen", "exitfullscreen"):
            desired = action == "fullscreen"
            if self.page.evaluate("!!document.fullscreenElement") != desired:
                self.page.locator("#movie_player .ytp-fullscreen-button").first.click(
                    timeout=2500, force=True
                )
                self.page.wait_for_function(
                    "state=>!!document.fullscreenElement===state",
                    arg=desired,
                    timeout=3000,
                )
            return "YouTube fullscreen " + ("on" if desired else "off")
        if action == "title":
            return self.page.title()
        return self.page.locator("#movie_player video").first.evaluate(
            """async (v,[action,n])=>{
            switch(action) {
              case 'volume': {
                const p=document.getElementById('movie_player');
                const read=()=>Math.round(p.getVolume?.() ?? v.volume*100);
                const before=read();
                const goal=Math.max(0,Math.min(100,Array.isArray(n)?before+n[1]:n));
                if(p.setVolume) p.setVolume(goal); else v.volume=goal/100;
                await new Promise(resolve=>setTimeout(resolve,200));
                const actual=read();
                return 'YouTube volume '+actual+'%'+(actual===goal?'':' (requested '+goal+'%)')+(v.muted?' (muted)':'');
              }
              case 'pause': v.pause(); break;
              case 'resume': await Promise.race([v.play(),new Promise((_,reject)=>setTimeout(()=>reject(Error("Resume timed out")),4000))]); break;
              case 'mute': v.muted=true; break;
              case 'unmute': v.muted=false; break;
              case 'restart':
              case 'seek': {
                if(!Number.isFinite(v.duration)) return "This video has no fixed duration.";
                const target = action==='restart'?0:Math.max(0,Math.min(v.duration,v.currentTime+n));
                const player=document.getElementById('movie_player');
                if(typeof player.seekTo==='function') player.seekTo(target,true);
                else v.currentTime=target;
                for(let i=0;i<20;i++){
                  await new Promise(resolve=>setTimeout(resolve,150));
                  if(!v.seeking && Math.abs(v.currentTime-target)<2) break;
                }
                if(v.seeking || Math.abs(v.currentTime-target)>=2) return "Could not verify the new playback position.";
                break;
              }
              default: throw Error("Unknown playback command");
            }
            return "YouTube " + (v.paused?"paused":"playing") + (v.muted?", muted":"") + " at " + Math.round(v.currentTime) + "s";
        }""",
            [action, amount],
            timeout=3000,
        )

    def select(self, index):
        if not 0 <= index < len(self.urls):
            return "No more results. Ask for a new song or genre."
        page = self.open()
        target = self.urls[index]
        page.goto(target, wait_until="commit", timeout=12000)
        if "watch?" not in target:
            return "Opened search results. Pick a video in Chrome."
        self.index = index
        expected = parse_qs(urlsplit(target).query)["v"]
        if parse_qs(urlsplit(page.url).query).get("v") != expected:
            return "Check the YouTube window for consent or a sign-in prompt."
        try:
            page.locator("video").first.wait_for(state="attached", timeout=6000)
            page.wait_for_function(
                "() => [...document.querySelectorAll('video')].some(v=>!v.paused && v.currentTime>0)",
                timeout=4000,
            )
        except Exception:
            return (
                "Opened "
                + target
                + " but playback is unconfirmed. Check the YouTube window."
            )
        return "Playing in Chromium with uBlock Origin Lite    " + target

    def play(self, urls):
        self.urls = list(dict.fromkeys(urls))
        self.index = -1
        return self.select(0)

    def skip(self, direction):
        if (
            not self.page
            or self.page.is_closed()
            or urlsplit(self.page.url).hostname != "www.youtube.com"
        ):
            return "No Alpha YouTube tab is open. Ask me to play music first."
        return self.select(self.index + direction)

    def quality(self, height):
        import re

        from playwright.sync_api import TimeoutError

        page = self.page
        if (
            not page
            or page.is_closed()
            or urlsplit(page.url).hostname != "www.youtube.com"
        ):
            return "No Alpha YouTube tab is open. Ask me to play music first."
        settings = page.locator("#movie_player .ytp-settings-button").first
        panel = page.locator("#movie_player .ytp-settings-menu")

        def menu():
            if settings.get_attribute("aria-expanded", timeout=2000) == "true":
                settings.click(force=True, timeout=1500)
            settings.click(force=True, timeout=2000)
            row = (
                panel.locator(".ytp-menuitem")
                .filter(
                    has_text=re.compile(
                        r"quality|qualité|calidad|qualität|qualità|qualidade|الجودة",
                        re.I,
                    )
                )
                .first
            )
            row.click(timeout=3000)
            choices = panel.locator("[role=menuitemradio]")
            choices.first.wait_for(timeout=3000)
            return choices

        try:
            choices = menu()
            option = (
                choices.filter(
                    has_text=re.compile(r"^\s*" + str(height) + r"\s*p", re.I)
                )
                .filter(has_not_text=re.compile("premium", re.I))
                .first
            )
            if not option.count():
                return f"{height}p unavailable. YouTube offers: " + ", ".join(
                    choices.all_text_contents()
                )
            option.click(timeout=2500)
            try:
                page.wait_for_function(
                    "h=>document.querySelector('#movie_player video')?.videoHeight===h",
                    arg=height,
                    timeout=5000,
                )
                return f"YouTube quality set to {height}p."
            except TimeoutError:
                pass
            menu()
            if option.get_attribute("aria-checked", timeout=2000) == "true":
                return f"YouTube quality set to {height}p."
            return f"Could not verify {height}p."
        except TimeoutError:
            return "YouTube quality menu unavailable. Try again after ads or loading."
        finally:
            if (
                not page.is_closed()
                and settings.count()
                and settings.get_attribute("aria-expanded", timeout=1500) == "true"
            ):
                settings.click(force=True, timeout=1500)


def music_context(driver, *, test=False):
    if not (EXTENSION / "manifest.json").is_file():
        raise RuntimeError("Run Setup.cmd to install uBlock Origin Lite.")
    context = driver.chromium.launch_persistent_context(
        "",
        channel="chromium",
        headless=test,
        args=[
            f"--disable-extensions-except={EXTENSION}",
            f"--load-extension={EXTENSION}",
        ]
        + (["--mute-audio"] if test else []),
    )
    try:
        worker = next(iter(context.service_workers), None) or context.wait_for_event(
            "serviceworker", timeout=10000
        )
        version, rules = worker.evaluate(
            "async () => [chrome.runtime.getManifest().version, await chrome.declarativeNetRequest.getEnabledRulesets()]"
        )
        if version != VERSION or not rules:
            raise RuntimeError("uBlock Origin Lite filtering rules unavailable.")
        return context
    except Exception:
        context.close()
        raise
