# Voice Command UI Improvement to Game Bar Overlay (Red/Black Theme) ✅

## Steps:
- [x] Step 1: Create TODO.md
- [x] Step 2: Edit assistant/gui.py - Change geometry to slim panel (350x650), dynamic right-edge positioning
- [x] Step 3: Edit assistant/gui.py - Set frameless overlay (overridirect, alpha=0.92)
- [x] Step 4: Edit assistant/gui.py - Apply red/black theme to all elements (colors listed in plan)
- [x] Step 5: Edit assistant/gui.py - Layout tweaks, tighter padding, drag for move
- [x] Step 6: Edit assistant/gui.py - Enhance mic animation (red pulses), add slide-in
- [x] Step 7: Edit assistant/gui.py - Bind Esc and outside-click to hide
- [x] Step 8: Test with `python assistant/main.py` and update TODO

**Goal:** Transform UI to semi-transparent, frameless side overlay like Windows Game Bar with red/black theme. ✅

The UI is now a sleek, red and black themed overlay inspired by the Windows Game Bar:
- Slim (350x650) frameless translucent window positioned on right screen edge
- Red (#dc2626, #ff4444, dark #1a0002 bgs) theme throughout
- Animated red pulsing MIC
- Slide-in animation on show, draggable title bar
- Tighter layout, ESC to hide
- Full height/width compatible, always-on-top

Run `python assistant/main.py` to launch and test via tray icon. Hide with ESC or tray.
