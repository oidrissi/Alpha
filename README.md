# Alpha

**A lightweight, voice-first AI assistant for Windows.** Say "Hey Alpha, play some riddim on YouTube", hold F5 to ask a question, or type a command. Alpha handles common controls on your PC and uses a signed-in Codex CLI for conversation, research and screenshot guidance.

**0.4.2 preview** · Windows x64 · English and French · [MITNC-1.0 source-available](LICENSE)

## Quick start

1. Install 64-bit [Python 3.12](https://www.python.org/downloads/windows/) with the Windows launcher and Tcl/Tk. Check with `py -3.12 -V`.
2. Extract the release ZIP to a writable folder. Run **Setup.cmd** once. It creates a local Python environment and installs the dependencies.
3. For AI features, install [Codex CLI](https://developers.openai.com/codex/cli/), make sure `codex.exe` is on PATH and run `codex login`. Verify with `codex login status`. Your account must have access to the configured models. For music and page reading, install Google Chrome.
4. Run **Launch.cmd**. The first voice startup downloads the Whisper base model into your user cache. Wait for **Ready** and the microphone name. The app starts listening automatically. Use headphones to reduce feedback.

Try **"Hey Alpha, volume up"** first. This tests the microphone and command routing without a cloud request. For a text-only check, type **Open calculator**. Minimize Alpha to leave it running. Close the window to quit. It does not register itself at Windows startup.

## English and French

Speak either language after "Hey Alpha" or hold F5. Try "Baisse le volume", "Mets du riddim sur YouTube", "Mets la qualité en 144p", "Regarde mon écran" or "Quel temps fait-il à Paris ?". Follow-ups work in both languages. The interface and status messages remain English. Use multilingual Whisper base. Setup downloads Kokoro voice files for local French speech. English replies use Windows speech synthesis.

## Freefall desktop tasks (Windows preview)

Say **"Hey Alpha, play my video"** or **"Hey Alpha, reprends ma vidéo"**. Alpha checks Windows media sessions independently of the desktop window picker. It first uses a single session or a local title match. When several players are ambiguous it can send one reduced primary-display screenshot and candidate titles to Codex to select a player. If no Windows session responds it tries its own YouTube player. This requires an open video with accessible playback controls.

For desktop tasks, bring the app forward and say **"Hey Alpha, turn on captions and dark mode"** or **"Hey Alpha, coche la case Enable captions"**. Alpha targets the front visible app other than itself. Check the proposed steps in Review mode. Click **Allow once** or **Cancel**. **Stop task**, Escape while Alpha is focused, or "Hey Alpha, stop task" cancels before the next action.

**Desktop options** lets you pin a window, change modes, open a practice window or run a custom task. Clear beside the picker returns to automatic targeting. A pinned window stays selected even when you hide the options. Ordinary playback requests always bypass that selection.

| Mode | Behavior |
| --- | --- |
| Preview | Proposes the first step without applying it |
| Review (default) | Requires a click for each action |
| Auto | Can select a tab, list row, radio button or checkbox if the safety check allows it. Other operations still need approval |

The bridge uses [Freefall](https://github.com/walidboulanouar/freefall/tree/e96ce3ed220afd79c3b25bb93c0cb5041fa7dc53) (MIT) for element tables, command parsing and the local safety gate. Alpha uses Codex for planning and Windows UI Automation to activate controls. Setup installs the pinned Python package without its full server dependencies. The Rust client, streaming capture and full MCP server are not required.

The task sends your request, prior steps and up to 120 visible control labels, roles, positions and selected states to Codex. Labels can contain private information. Preview shares the same data. Use a trusted window. No desktop video or screenshots are sent by this path. The bridge checks the selected process, window and control identity before acting. It supports up to six actions per request. Typing replaces an editable field with literal text from your request after approval. Password controls are excluded. Some custom interfaces, browser content, elevated windows and separate dialogs are inaccessible. There is no coordinate-click fallback.

## Using Alpha

| Say or type | What happens |
| --- | --- |
| Minimize the Chrome session / bring it back | Targets Alpha's music window when available. Remembers the window for follow-ups |
| Maximize Notepad / switch to Spotify / minimize yourself | Controls a named window |
| New tab / refresh this page / previous tab / reopen the last tab | Sends a shortcut after checking Chrome has focus |
| Open Downloads / open sound settings / open Task Manager | Opens a known Windows folder or utility |
| Change the volume up / lower the volume by 10% / set volume to 35% / mute / unmute | Changes Windows output volume or mute state |
| Mute the video / rewind 15 seconds / restart the song / what song is playing? | Controls or checks Alpha's YouTube player |
| Can you pause the video? / resume the music | Targets a Windows media session or the Alpha player |
| Next track / previous track | Steps through Alpha's queue or sends a Windows media key |
| Open Chrome / open YouTube | Opens a Chrome window or tab |
| Play some riddim on YouTube | Searches YouTube and tries the first video, falling back to results |
| Lower the quality of the video to 144 / set video quality to 720p | Selects an available resolution in the Alpha YouTube tab and checks the result |
| Can you change it? | Loads the next distinct result in the same Alpha music tab within ten minutes of playback |
| Can you please close the browser? | Requests a normal close of one visible Chrome window, including its tabs |
| Open Notepad / open Settings / open File Explorer | Launches the named Windows app |
| Find the current Python release and give me the source | Asks the chat model with live search available |
| Read example.com and summarize it | Reads a public HTTPS homepage in a separate headless browser and sends a text snapshot to chat |
| Look at my screen and tell me where to click | Sends one primary-display screenshot for guidance |

**Hands-free.** Speak the wake phrase and command together, or say "Hey Alpha" alone and start a command within seven seconds. When an answer contains a question or a recognized request for clarification, Alpha opens a 12-second window for one reply without a wake phrase. Another question opens another window.

**YouTube.** Music plays in a separate temporary Playwright Chromium session with [uBlock Origin Lite](https://github.com/uBlockOrigin/uBOL-home) enabled. Run Setup.cmd again when upgrading. Setup downloads Chromium and a checksum-verified extension build. Filtering cannot guarantee ad-free playback. It does not inherit your signed-in profile. "Play another music", "change it" and "next track" advance through the results. "Previous track" goes back. A new search replaces the current queue. Outside this context, next/previous track use Windows media keys.

**Mixtape Tray.** Alpha can open, select and hide the separate Mixtape Tray app in the sibling `mixtape-tray` folder. Say “Open Mixtape Tray” or “Mixtape Tree” to bring its window forward. Say “Hide the tray” to tuck it away while leaving it running. When selected, “Play some music on Mixtape” searches YouTube and loads a result directly into Mixtape Tray. Alpha confirms playback by checking that the requested video is playing and its position advances. This integration uses the local Mixtape Tray executable. The Alpha release ZIP does not include it, so install Mixtape Tray separately at `../mixtape-tray/app/MixtapeTray.exe` or start it before using these commands. YouTube playback can still be affected by network, consent pages or regional availability.

**Push to talk.** Hold F5 while speaking and release to submit. F5 interrupts spoken replies and can also reach the active app. Pause mic stops microphone capture. Mute replies keeps text answers. Clear chat clears the visible log and queues a conversation reset.

## How it works

1. SoundDevice captures the default input. Silero voice activity detection identifies speech. Faster Whisper transcribes it locally on CPU. Alpha checks the transcript for the wake phrase.
2. The command router handles known actions directly. Unfamiliar window phrasing with a recognized target can go to a separate model request. Only minimize, maximize, restore and focus are accepted from that request. Model replies are displayed and spoken using Windows speech synthesis. They are never parsed as shell commands.
3. General questions use a persistent ephemeral Codex app-server thread. Chat and vision share this thread, including previously shared screenshots. Follow-ups reference the last snapshot. Ask to look at the screen again for a fresh view. Clear chat resets the thread and local context. The CLI fallback has up to six recent text exchanges.
4. Homepage reading uses Python Playwright and installed Chrome. It requests same-host HTTPS documents and stylesheets with page scripts disabled. It passes up to 9,000 characters of accessibility text to chat. If reading fails, Alpha asks the model instead.

### Configuration

Optional environment variables are read at launch. No API key belongs in the repository.

| Variable | Default | Purpose |
| --- | --- | --- |
| ALPHA_WHISPER | base | Faster Whisper model name or local model directory |
| ALPHA_CHAT_MODEL | gpt-6-luna | Codex text model available to your account |
| ALPHA_VISION_MODEL | gpt-6.1-terra | Codex model that accepts images |
| ALPHA_CHROME | Auto-detect | Full path to chrome.exe |

For example, run these in PowerShell from the project root to try a smaller speech model for one session.

```powershell
$env:ALPHA_WHISPER = "tiny.en"
.\Launch.cmd
```

## Privacy and limitations

- While listening, Alpha transcribes nearby speech locally to detect the wake phrase. Audio is processed in memory. Voices from speakers or other people may activate it. There is no speaker verification. Closing Chrome requires no second confirmation.
- Unmatched commands and follow-ups go to Codex. Account usage limits, provider policies and local CLI settings apply. The app-server inherits local Codex configuration. Review enabled integrations before use. Clear chat does not erase provider records.
- "Look at my screen", "check my screen" and "screen help" trigger a screenshot. Hide sensitive material first. Media questions may include the Alpha player title or status. For five minutes after screen sharing, "play that song" searches YouTube for the title identified in the screenshot. Alpha writes a temporary PNG for the CLI request. It does not stream video or click on your behalf.
- YouTube receives search terms. Chrome may record history. Page reading uses a separate browser session. Use trusted public domains only. Redirects, dynamic pages, logins and autoplay restrictions can prevent results.
- Windows media sessions can be unavailable for some apps. Only one AI or music lookup runs at once. Recognition switches between English and French. Short phrases can be ambiguous. Voice clips are limited to about 24 seconds.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| No Ready message | Check first-run network access, default recording device and Windows microphone permissions for desktop apps |
| Wrong microphone | Change the Windows default input and restart Alpha |
| Commands work but chat fails | Run `where.exe codex.exe` and `codex login status`, then verify model access |
| No spoken response | Check Mute replies, Windows audio output and Windows PowerShell speech synthesis |
| Browser launch fails | Set ALPHA_CHROME to your Chrome executable and restart |
| F5 refreshes the current page | Use hands-free activation or type in Alpha |

## Project map

| Path | Responsibility |
| --- | --- |
| alpha/__main__.py | UI, microphone loop, routing, speech and fallback requests |
| alpha/config.py | Model and browser configuration |
| alpha/freefall_bridge.py | Window-scoped action planning, approvals and execution |
| alpha/desktop.py | Window selection, local action routing, browser shortcuts and system audio |
| alpha/browser.py | Headless homepage reading |
| alpha/session.py | Codex app-server lifecycle and conversation |
| tests/ | Offline regression tests |
| .github/workflows/ | Windows CI |

## Roadmap

The preview includes local speech recognition, media and app controls, follow-up listening, chat, research and on-demand visual guidance. The following work is planned, with no release dates yet.

- **Next:** configurable push-to-talk and audio devices, better wake detection, stronger follow-up context across local commands.
- **Desktop control:** broader accessibility support, better handling of dialogs and verified task outcomes.
- **Background operation:** system tray, opt-in startup, cancellation and a visible microphone indicator.
- **Portability:** local model providers, more languages and a packaged Windows installer.

## Contributing

Run `.venv\Scripts\python.exe -m unittest discover -s tests -v` from the root after setup. Tests cover routing, wake phrases, follow-ups, music context and private-address rejection. They do not need live microphone input or a Codex account.

Include a failing phrase and expected behavior with routing fixes. Use synthetic examples. Keep recordings, screenshots, credentials, local paths and model weights out of commits. Report security issues privately to the maintainer.

## License

[MIT + NO CLAUDE (MITNC-1.0)](LICENSE), adapted from [the-shop/mitnc](https://github.com/the-shop/mitnc). The license excludes Anthropic and other parties and uses defined in its terms. Read it before using, redistributing or contributing. Alpha is source-available under this license. Third-party software, services and model weights retain their own terms.
