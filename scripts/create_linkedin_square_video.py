import os
import sys
import time
import shutil
import subprocess
import http.server
import socketserver
import threading
from playwright.sync_api import sync_playwright

PORT = 8896
WORKSPACE_DIR = r"f:\Codex\Japanese flash cards"

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WORKSPACE_DIR, **kwargs)

def start_server():
    httpd = socketserver.TCPServer(("", PORT), Handler)
    httpd.serve_forever()

def record_linkedin_square_demo():
    print("Starting local HTTP server for Native 1:1 Square LinkedIn Demo...")
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    time.sleep(1.5)

    rec_dir = os.path.join(WORKSPACE_DIR, "recordings")
    os.makedirs(rec_dir, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-audio-output-resampling", "--no-sandbox"]
        )

        # Record natively in 1:1 Square aspect ratio (1080x1080)
        context = browser.new_context(
            viewport={"width": 1080, "height": 1080},
            device_scale_factor=1.5,
            record_video_dir=rec_dir,
            record_video_size={"width": 1080, "height": 1080}
        )

        page = context.new_page()
        page.goto(f"http://localhost:{PORT}/index.html")
        page.wait_for_load_state("networkidle")
        time.sleep(1.5)

        # Inject LinkedIn Branding Header, Footer, Laser Cursor, Spotlight Ring, and Side Callout Card formatted for 1080x1080
        page.evaluate("""() => {
            const lp = document.getElementById('login-prompt');
            if (lp) lp.remove();

            window.syncEnabled = true;

            // Top LinkedIn Header Bar (1080x1080 native)
            const topHeader = document.createElement('div');
            topHeader.id = 'linkedin-header';
            topHeader.style.cssText = `
                position: fixed; top: 0; left: 0; right: 0; height: 50px;
                background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
                color: #f8fafc; display: flex; align-items: center; justify-content: space-between;
                padding: 0 24px; font-family: 'Inter', system-ui, sans-serif;
                font-size: 13px; font-weight: 700; letter-spacing: 1px; text-transform: uppercase;
                z-index: 999990; border-bottom: 1.5px solid rgba(56, 189, 248, 0.4);
                box-shadow: 0 4px 14px rgba(0,0,0,0.4);
            `;
            topHeader.innerHTML = `
                <div style="display:flex; align-items:center; gap:10px;">
                    <span style="background:#0284c7; color:#fff; padding:3px 10px; border-radius:6px; font-size:11px; font-weight:800;">LINKEDIN SHOWCASE</span>
                    <span>JAPANESE FLASHCARDS APP</span>
                </div>
                <div style="color:#94a3b8; font-size:11px;">VANILLA JS &middot; WEB SPEECH &middot; FIREBASE</div>
            `;
            document.body.appendChild(topHeader);

            // Bottom LinkedIn Links & CTA Bar (1080x1080 native)
            const botBar = document.createElement('div');
            botBar.id = 'linkedin-footer';
            botBar.style.cssText = `
                position: fixed; bottom: 0; left: 0; right: 0; height: 44px;
                background: rgba(15, 23, 42, 0.96); color: #cbd5e1;
                display: flex; align-items: center; justify-content: space-between;
                padding: 0 24px; font-family: 'Inter', system-ui, sans-serif;
                font-size: 12px; font-weight: 600; z-index: 999990;
                border-top: 1.5px solid rgba(255,255,255,0.12); backdrop-filter: blur(10px);
            `;
            botBar.innerHTML = `
                <div>Live App: <span style="color:#38bdf8; font-weight:700;">japanese-flash-cards.web.app</span></div>
                <div>GitHub: <span style="color:#38bdf8; font-weight:700;">github.com/sanjaybp02/japanese_flashcards.io</span></div>
            `;
            document.body.appendChild(botBar);

            // End Screen Outro Card Overlay
            const endScreen = document.createElement('div');
            endScreen.id = 'linkedin-outro';
            endScreen.style.cssText = `
                position: fixed; inset: 0; background: rgba(15, 23, 42, 0.96);
                display: flex; flex-direction: column; align-items: center; justify-content: center;
                z-index: 9999999; opacity: 0; pointer-events: none;
                transition: opacity 0.5s ease; font-family: 'Inter', system-ui, sans-serif; text-align: center;
                backdrop-filter: blur(14px);
            `;
            endScreen.innerHTML = `
                <div style="background: rgba(30, 41, 59, 0.85); border: 2px solid rgba(56, 189, 248, 0.5); padding: 44px 54px; border-radius: 28px; box-shadow: 0 30px 60px rgba(0,0,0,0.6); max-width: 620px;">
                    <div style="font-size: 12px; font-weight: 800; letter-spacing: 2px; text-transform: uppercase; color: #38bdf8; margin-bottom: 10px;">THANK YOU FOR WATCHING</div>
                    <div style="font-size: 32px; font-weight: 800; color: #ffffff; margin-bottom: 14px;">Japanese Flashcards</div>
                    <p style="font-size: 15px; color: #94a3b8; margin-bottom: 28px; line-height: 1.55;">Single-page Japanese learning web app built with Vanilla JS, Web Speech API, and Cloud Firestore sync.</p>

                    <div style="display:flex; flex-direction:column; gap:12px; margin-bottom: 28px; text-align:left;">
                        <div style="background:rgba(15,23,42,0.85); padding:12px 20px; border-radius:12px; font-size:13px; color:#f8fafc; border-left:4px solid #38bdf8;">
                            <strong>Live Demo:</strong> https://japanese-flash-cards.web.app
                        </div>
                        <div style="background:rgba(15,23,42,0.85); padding:12px 20px; border-radius:12px; font-size:13px; color:#f8fafc; border-left:4px solid #2ecc71;">
                            <strong>GitHub Repo:</strong> github.com/sanjaybp02/japanese_flashcards.io
                        </div>
                    </div>

                    <div style="font-size: 14px; font-weight: 700; color: #cbd5e1;">Created with ❤️ by Sanjay BP</div>
                </div>
            `;
            document.body.appendChild(endScreen);

            window.showOutro = () => {
                endScreen.style.pointerEvents = 'all';
                endScreen.style.opacity = '1';
            };

            // Laser cursor dot (14px for 1080x1080)
            const c = document.createElement('div');
            c.id = 'demo-cursor';
            c.style.cssText = `
                position: fixed; width: 14px; height: 14px;
                background: rgba(231, 76, 60, 0.95);
                border: 2px solid #ffffff; border-radius: 50%;
                pointer-events: none; z-index: 999999;
                box-shadow: 0 3px 12px rgba(0,0,0,0.5);
                transition: transform 0.15s ease, opacity 0.2s ease;
                top: -40px; left: -40px; transform: translate(-50%, -50%);
            `;
            document.body.appendChild(c);

            // Spotlight Ring Box
            const spot = document.createElement('div');
            spot.id = 'demo-spotlight';
            spot.style.cssText = `
                position: fixed; pointer-events: none; z-index: 99998;
                border: 3px solid #38bdf8; border-radius: 14px;
                box-shadow: 0 0 24px rgba(56, 189, 248, 0.85), 0 0 0 9999px rgba(15, 23, 42, 0.42);
                transition: all 0.35s cubic-bezier(0.16, 1, 0.3, 1);
                top: 0; left: 0; width: 0; height: 0; opacity: 0;
            `;
            document.body.appendChild(spot);

            // SVG Dotted Connecting Pointer Line
            const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
            svg.id = 'demo-svg-line';
            svg.style.cssText = `
                position: fixed; inset: 0; width: 100%; height: 100%;
                pointer-events: none; z-index: 99997;
            `;
            svg.innerHTML = `
                <path id="demo-line" d="" stroke="#38bdf8" stroke-width="3" stroke-dasharray="7,5" fill="none" style="transition: d 0.35s ease, opacity 0.3s ease; opacity: 0; filter: drop-shadow(0 0 8px #38bdf8);" />
            `;
            document.body.appendChild(svg);

            // Side-Panel Annotation Callout Card (positioned in left margin of 1080 square canvas)
            const ann = document.createElement('div');
            ann.id = 'demo-annotation';
            ann.style.cssText = `
                position: fixed; top: 320px; left: 24px; width: 280px;
                background: rgba(15, 23, 42, 0.94); color: #ffffff;
                padding: 18px 22px; border-radius: 20px;
                font-family: 'Inter', system-ui, -apple-system, sans-serif;
                box-shadow: 0 20px 45px rgba(0,0,0,0.6); z-index: 99999;
                backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
                border: 1.5px solid rgba(56, 189, 248, 0.4);
                transition: opacity 0.35s cubic-bezier(0.16, 1, 0.3, 1), transform 0.35s cubic-bezier(0.16, 1, 0.3, 1);
                opacity: 0; transform: translateX(-20px); pointer-events: none;
            `;
            ann.innerHTML = `
                <div id="ann-badge" style="display:inline-block; font-size:10px; font-weight:800; letter-spacing:1.5px; text-transform:uppercase; color:#38bdf8; background:rgba(56,189,248,0.12); padding:4px 10px; border-radius:12px; border:1px solid rgba(56,189,248,0.3); margin-bottom:10px;">FEATURE</div>
                <div id="ann-title" style="font-size:16px; font-weight:800; color:#f8fafc; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:8px;">FEATURE TITLE</div>
                <div id="ann-desc" style="font-size:13px; font-weight:500; color:#cbd5e1; line-height:1.5; margin-bottom:12px;">Feature description...</div>
                <div id="ann-action" style="font-size:11px; font-weight:600; color:#38bdf8; background:rgba(30,41,59,0.85); padding:8px 14px; border-radius:10px; border-left:3px solid #38bdf8;">ACTION: Interactive prompt</div>
            `;
            document.body.appendChild(ann);

            window.highlightFeature = (selectorOrBox, category, title, description, actionText, side='left') => {
                let box = null;
                if (typeof selectorOrBox === 'string') {
                    const el = document.querySelector(selectorOrBox);
                    if (el) box = el.getBoundingClientRect();
                } else if (selectorOrBox && selectorOrBox.width) {
                    box = selectorOrBox;
                }

                const pad = 8;
                if (box && box.width > 0) {
                    spot.style.left = (box.left - pad) + 'px';
                    spot.style.top = (box.top - pad) + 'px';
                    spot.style.width = (box.width + pad * 2) + 'px';
                    spot.style.height = (box.height + pad * 2) + 'px';
                    spot.style.opacity = '1';
                } else {
                    spot.style.opacity = '0';
                }

                document.getElementById('ann-badge').textContent = category;
                document.getElementById('ann-title').textContent = title;
                document.getElementById('ann-desc').textContent = description;
                document.getElementById('ann-action').innerHTML = `<strong>ACTION:</strong> ${actionText}`;

                if (side === 'right') {
                    ann.style.left = 'auto';
                    ann.style.right = '24px';
                    ann.style.transform = 'translateX(20px)';
                } else {
                    ann.style.right = 'auto';
                    ann.style.left = '24px';
                    ann.style.transform = 'translateX(-20px)';
                }

                setTimeout(() => {
                    ann.style.opacity = '1';
                    ann.style.transform = 'translateX(0)';
                }, 80);

                const pathLine = document.getElementById('demo-line');
                if (box && box.width > 0) {
                    const annRect = ann.getBoundingClientRect();
                    let startX = (side === 'right') ? annRect.left : annRect.right;
                    let startY = annRect.top + annRect.height / 2;

                    let endX = (side === 'right') ? (box.left + box.width + pad) : (box.left - pad);
                    let endY = box.top + box.height / 2;

                    const controlX = (startX + endX) / 2;
                    pathLine.setAttribute('d', `M ${startX} ${startY} Q ${controlX} ${(startY + endY)/2} ${endX} ${endY}`);
                    pathLine.style.opacity = '1';
                } else {
                    pathLine.style.opacity = '0';
                }
            };

            window.updateCursor = (x, y, click=false) => {
                c.style.left = x + 'px';
                c.style.top = y + 'px';
                if (click) {
                    c.style.transform = 'translate(-50%, -50%) scale(0.75)';
                    setTimeout(() => c.style.transform = 'translate(-50%, -50%) scale(1)', 180);
                }
            };
        }""")

        def click_and_highlight(target, category, title, description, action_text, side="left", delay_after=1.8):
            box = None
            if isinstance(target, str):
                box = page.locator(target).bounding_box()
            elif hasattr(target, "bounding_box"):
                box = target.bounding_box()
            elif isinstance(target, (tuple, list)):
                box = {"x": target[0]-10, "y": target[1]-10, "width": 20, "height": 20}

            if not box:
                print(f"Warning: could not get bounding box for {target}")
                return

            x = box["x"] + box["width"] / 2
            y = box["y"] + box["height"] / 2

            cat = category.replace("'", "\\'")
            t = title.replace("'", "\\'")
            d = description.replace("'", "\\'")
            act = action_text.replace("'", "\\'")

            page.evaluate(f"window.highlightFeature({{left:{box['x']}, top:{box['y']}, width:{box['width']}, height:{box['height']}}}, '{cat}', '{t}', '{d}', '{act}', '{side}')")

            page.evaluate(f"window.updateCursor({x}, {y})")
            page.mouse.move(x, y, steps=20)
            time.sleep(0.25)

            page.evaluate(f"window.updateCursor({x}, {y}, true)")
            page.mouse.click(x, y)
            time.sleep(delay_after)

        # ── SCENE 1: Learn Mode & 3D Interactive Card ──
        print("Scene 1: Learn Mode & 3D Tilt (Native 1:1 Square)...")
        card = page.locator("#card-inner")
        cbox = card.bounding_box()
        cx, cy = cbox["x"] + cbox["width"]/2, cbox["y"] + cbox["height"]/2

        page.evaluate(f"window.highlightFeature('#card-scene', 'CORE STUDY ENGINE', '3D PARALLAX CARD TILT', 'Perspective tilt responds dynamically to cursor movements for a realistic 3D feel', 'Hover mouse over card face', 'left')")
        time.sleep(1.2)

        page.evaluate(f"window.updateCursor({cx - 60}, {cy - 45})")
        page.mouse.move(cx - 60, cy - 45, steps=14)
        time.sleep(0.5)
        page.evaluate(f"window.updateCursor({cx + 60}, {cy + 45})")
        page.mouse.move(cx + 60, cy + 45, steps=14)
        time.sleep(0.6)

        click_and_highlight((cx, cy), "CORE STUDY ENGINE", "3D CARD FLIP", "Flips card 3D to reveal Romaji pill and pronunciation options", "Click card face", delay_after=1.8)
        click_and_highlight("#speaker-back", "SPEECH ENGINE", "NATIVE AUDIO PRONUNCIATION", "Uses Web Speech API (lang: ja-JP) for native Japanese voice pronunciation", "Click speaker button on card back", delay_after=1.8)
        click_and_highlight("#sound-toggle-btn", "AUDIO FX", "SYNTHESIZED SOUND EFFECTS", "Synthesizes card flip clicks and chime tones using Web Audio API", "Click sound icon in top header", delay_after=1.8)
        click_and_highlight("#mark-btn", "PROGRESS SYSTEM", "MARK KNOWN TRACKING", "Tracks known cards per character string and updates live progress bar", "Click Mark Known button", delay_after=1.8)

        click_and_highlight("#next-btn", "NAVIGATION", "NEXT CARD NAVIGATION", "Advances to next flashcard in active deck", "Click next arrow button", delay_after=1.4)
        click_and_highlight((cx, cy), "NAVIGATION", "FLIP CARD BACK", "Flips card to review pronunciation", "Click card face", delay_after=1.4)
        click_and_highlight("#mark-btn", "PROGRESS SYSTEM", "MARK SECOND CARD KNOWN", "Updates deck mastery percentage", "Click Mark Known button", delay_after=1.6)

        # ── SCENE 2: Specialized Decks & Badges ──
        print("Scene 2: Specialized Decks...")
        click_and_highlight('button[data-script="katakana"]', "THEMED DECKS", "KATAKANA DECK (BLUE)", "46 Katakana characters styled with individual blue color palette", "Click Katakana tab button", delay_after=1.8)
        click_and_highlight((cx, cy), "THEMED DECKS", "KATAKANA CHARACTER BACK", "Reveals Katakana romaji pill", "Click card face", delay_after=1.5)

        click_and_highlight('button[data-script="numbers"]', "NUMBERS DECK", "ARABIC NUMERAL BADGES", "Displays top-right Arabic numeral badges on card back face", "Select Numbers deck", delay_after=1.8)
        click_and_highlight((cx, cy), "NUMBERS DECK", "NUMERAL BADGE DISPLAY", "Shows Arabic numeral 1-9, 10, 100, 1000 badge in corner", "Click card face", delay_after=1.8)

        click_and_highlight('button[data-script="kanji"]', "KANJI DECK", "JLPT N5 KANJI & MEANINGS", "Displays foundational N5 Kanji with readings, romaji, and meanings", "Select Kanji deck", delay_after=1.8)
        click_and_highlight((cx, cy), "KANJI DECK", "KANJI READINGS & MEANINGS", "Shows hiragana reading and English translation", "Click card face", delay_after=1.8)

        click_and_highlight('button[data-script="both"]', "COMBINED DECK", "BOTH HIRAGANA & KATAKANA", "Concatenates both syllabaries into a single 92-card review deck", "Select Both tab button", delay_after=1.8)
        click_and_highlight((cx, cy), "COMBINED DECK", "COMBINED DECK CARD BACK", "Full review of all 92 syllabary cards", "Click card face", delay_after=1.5)

        # ── SCENE 3: Character Grid & Matrix ──
        print("Scene 3: Character Grid & Matrix...")
        click_and_highlight('button[data-script="hiragana"]', "NAVIGATION", "SWITCH BACK TO HIRAGANA", "Return to main Hiragana deck", "Click Hiragana tab button", delay_after=1.2)
        click_and_highlight("#grid-btn", "CHARACTER MATRIX", "INTERACTIVE GRID MODAL", "Displays full character matrix with mastered checkmark badges", "Click Grid button in secondary bar", delay_after=2.5)

        pills = page.locator(".grid-filter-pill")
        if pills.count() > 1:
            click_and_highlight(pills.nth(1), "MATRIX FILTERS", "FILTER MASTERED CARDS", "Filter grid view to show only mastered cards", "Click Mastered filter pill", delay_after=1.8)
            click_and_highlight(pills.nth(2), "MATRIX FILTERS", "FILTER UNMASTERED CARDS", "Filter grid view to show unmastered cards", "Click Unmastered filter pill", delay_after=1.8)
            click_and_highlight(pills.nth(0), "MATRIX FILTERS", "ALL CHARACTERS GRID", "Show full deck matrix view", "Click All filter pill", delay_after=1.5)

        tiles = page.locator(".grid-tile")
        if tiles.count() > 8:
            click_and_highlight(tiles.nth(8), "CHARACTER MATRIX", "DIRECT CARD JUMP", "Clicking any matrix tile jumps directly to that flashcard", "Click character tile in grid matrix", delay_after=2.0)

        page.evaluate("if(document.getElementById('grid-prompt')) document.getElementById('grid-prompt').classList.remove('visible');")

        # ── SCENE 4: Secondary Controls & Keyboard Shortcuts ──
        print("Scene 4: Secondary Controls & Shortcuts...")
        click_and_highlight("#shuffle-btn", "DECK CONTROL", "RANDOM DECK SHUFFLE", "Shuffles deck order with glassmorphic toast notification feedback", "Click Shuffle button", delay_after=1.8)
        click_and_highlight("#kbd-help-btn", "KEYBOARD SUPPORT", "FULL SHORTCUT CONTROLS", "Supports arrow navigation, Space to flip, 1-3 for quiz choices, and G for grid", "Click Keyboard Help button", delay_after=2.5)
        page.evaluate("if(document.getElementById('kbd-prompt')) document.getElementById('kbd-prompt').classList.remove('visible');")
        time.sleep(1.2)

        # ── SCENE 5: Dark Theme & Revision Quiz Mode ──
        print("Scene 5: Revision Quiz & Dark Mode...")
        click_and_highlight("#theme-toggle-btn", "THEME ENGINE", "SMOOTH DARK THEME TRANSITION", "Detects system preferences and persists custom theme choice", "Click moon icon in top header", delay_after=2.0)
        click_and_highlight("#mode-revision-btn", "REVISION MODE", "MIDNIGHT FOCUS 3-CHOICE QUIZ", "Distraction-free theme presenting interactive 3-choice quiz options", "Click Revision mode toggle button", delay_after=2.0)
        click_and_highlight((cx, cy), "REVISION MODE", "REVEAL 3-CHOICE QUIZ", "Presents 1 correct answer + 2 distractors with keyboard badges", "Click card to flip", delay_after=1.8)

        opts = page.locator(".quiz-option-btn")
        if opts.count() > 0:
            click_and_highlight(opts.nth(0), "INTERACTIVE QUIZ", "MULTIPLE CHOICE & STREAKS", "Selecting correct option pops green with sound chimes and increments streak", "Click correct choice option", delay_after=2.0)

        click_and_highlight("#next-btn", "REVISION MODE", "NEXT QUIZ CARD", "Advance to next quiz question", "Click next arrow button", delay_after=1.4)
        click_and_highlight((cx, cy), "REVISION MODE", "REVEAL NEXT QUIZ", "Presents next multiple choice question", "Click card to flip", delay_after=1.4)
        if opts.count() > 0:
            click_and_highlight(opts.nth(0), "INTERACTIVE QUIZ", "STREAK COUNTER INCREMENT", "Streak counter advances with celebratory toasts", "Click correct choice option", delay_after=2.0)

        # ── SCENE 6: Celebration & LinkedIn Outro End Screen ──
        print("Scene 6: Celebration & Outro...")
        page.evaluate(f"window.highlightFeature('#mastery-badge', 'GAMIFICATION', '100% DECK MASTERY FIREWORKS', 'Particle fireworks burst upon reaching deck mastery or quiz streak milestones', 'Master all cards in deck', 'left')")
        page.evaluate("""() => {
            if (typeof fireConfetti === 'function') fireConfetti();
            if (typeof showToast === 'function') showToast('Hiragana Deck Mastered! 100%');
        }""")
        time.sleep(3.5)

        print("Displaying LinkedIn Outro End Screen...")
        page.evaluate("window.showOutro();")
        time.sleep(4.5)

        video_obj = page.video
        context.close()
        video_path = video_obj.path()
        browser.close()

    print(f"Playwright Native Square video recorded at: {video_path}")

    output_mp4 = os.path.join(WORKSPACE_DIR, "Japanese_Flashcards_LinkedIn_Square.mp4")
    artifact_mp4 = r"C:\Users\Sanjay\.gemini\antigravity\brain\71c1f96a-5852-4dd1-9d4a-9403e6d26283\Japanese_Flashcards_LinkedIn_Square.mp4"
    ffmpeg_exe = r"C:\Users\Sanjay\AppData\Local\Microsoft\WinGet\Packages\yt-dlp.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-N-124716-g054dffd133-win64-gpl\bin\ffmpeg.exe"

    cmd = [
        ffmpeg_exe, "-y",
        "-i", video_path,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        output_mp4
    ]

    print("Encoding final Native Square MP4 video with FFmpeg...")
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode == 0 and os.path.exists(output_mp4):
        print(f"SUCCESS: Native Square LinkedIn Video generated at {output_mp4}")
        shutil.copyfile(output_mp4, artifact_mp4)
        print(f"Copied to artifact path: {artifact_mp4}")
    else:
        print("FFmpeg error:", res.stderr)

if __name__ == "__main__":
    record_linkedin_square_demo()
