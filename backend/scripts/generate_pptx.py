from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

BG_DARK = RGBColor(15, 23, 42)         # #0F172A
CARD_BG = RGBColor(30, 41, 59)         # #1E293B
ACCENT_INDIGO = RGBColor(99, 102, 241) # #6366F1
ACCENT_EMERALD = RGBColor(16, 185, 129)# #10B981
ACCENT_AMBER = RGBColor(245, 158, 11)  # #F59E0B
TEXT_WHITE = RGBColor(248, 250, 252)   # #F8FAFC
TEXT_MUTED = RGBColor(148, 163, 184)   # #94A3B8
BORDER_SUBTLE = RGBColor(51, 65, 85)   # #334155

TOTAL_SLIDES = 12


def set_bg(slide, color=BG_DARK):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, eyebrow, title, slide_num):
    tb_eye = slide.shapes.add_textbox(Inches(0.6), Inches(0.32), Inches(11.0), Inches(0.28))
    p_eye = tb_eye.text_frame.paragraphs[0]
    p_eye.text = eyebrow.upper()
    p_eye.font.size = Pt(11)
    p_eye.font.bold = True
    p_eye.font.color.rgb = ACCENT_INDIGO

    tb_title = slide.shapes.add_textbox(Inches(0.6), Inches(0.58), Inches(12.1), Inches(0.55))
    p_title = tb_title.text_frame.paragraphs[0]
    p_title.text = title
    p_title.font.size = Pt(25)
    p_title.font.bold = True
    p_title.font.color.rgb = TEXT_WHITE

    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.18), Inches(12.13), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER_SUBTLE
    line.line.fill.background()

    tb_foot = slide.shapes.add_textbox(Inches(0.6), Inches(7.05), Inches(12.13), Inches(0.3))
    p_foot = tb_foot.text_frame.paragraphs[0]
    p_foot.text = f"CoachMate AI  |  PVPIT Bavdhan, Pune (B.E. Computer Engineering 2026-27)  |  Slide {slide_num}/{TOTAL_SLIDES}"
    p_foot.font.size = Pt(10)
    p_foot.font.color.rgb = TEXT_MUTED
    p_foot.alignment = PP_ALIGN.RIGHT


def add_card(slide, left, top, width, height, title, bullets, accent=ACCENT_INDIGO, title_size=14, body_size=11.5):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = BORDER_SUBTLE
    shape.line.width = Pt(1)

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(0.06))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + 0.16), Inches(width - 0.4), Inches(height - 0.26))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.size = Pt(title_size)
    p0.font.bold = True
    p0.font.color.rgb = TEXT_WHITE
    p0.space_after = Pt(7)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"• {b}"
        p.font.size = Pt(body_size)
        p.font.color.rgb = TEXT_MUTED
        p.space_after = Pt(4.5)


def add_styled_table(slide, left, top, width, height, headers, rows, highlight_col=None):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = shape.table
    for c_idx, h in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = ACCENT_EMERALD if c_idx == highlight_col else ACCENT_INDIGO
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = TEXT_WHITE

    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG if r_idx % 2 else BG_DARK
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(11)
            p.font.bold = (c_idx == highlight_col)
            p.font.color.rgb = ACCENT_EMERALD if c_idx == highlight_col else TEXT_WHITE


def build_presentation(out_path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ------------------------------------------------------------------
    # Slide 1: Title
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_bg(s1)
    pill = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.75), Inches(6.2), Inches(0.42))
    pill.fill.solid()
    pill.fill.fore_color.rgb = CARD_BG
    pill.line.color.rgb = ACCENT_INDIGO
    p_pill = pill.text_frame.paragraphs[0]
    p_pill.text = "B.E. PROJECT STAGE-I  •  SPPU COMPUTER ENGINEERING (2026-27)"
    p_pill.font.size = Pt(10.5)
    p_pill.font.bold = True
    p_pill.font.color.rgb = ACCENT_INDIGO
    p_pill.alignment = PP_ALIGN.CENTER

    tb1 = s1.shapes.add_textbox(Inches(0.8), Inches(1.4), Inches(11.7), Inches(1.75))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p = tf1.paragraphs[0]
    p.text = "CoachMate AI"
    p.font.size = Pt(46)
    p.font.bold = True
    p.font.color.rgb = TEXT_WHITE
    p2 = tf1.add_paragraph()
    p2.text = "Cognitive Chess Tutor, Behavioral Weakness Profiler & Physical-to-Digital Board Digitizer"
    p2.font.size = Pt(21)
    p2.font.color.rgb = ACCENT_EMERALD

    add_card(
        s1, 0.8, 3.6, 5.7, 2.9,
        "Project Team (PVPIT, Bavdhan, Pune)",
        [
            "Shreya Joshi (Team Leader)",
            "Himesh Kolcharlwar",
            "Pradnya Dokh",
            "Pranita Chavan",
        ],
        accent=ACCENT_INDIGO,
    )
    add_card(
        s1, 6.8, 3.6, 5.7, 2.9,
        "Academic Mentorship & Core Technology",
        [
            "Project Guide: Prof. Krupa P",
            "Coordinator: Prof. Khushbu Konde  |  HOD: Prof. Rahul Dhongade",
            "Backend: FastAPI, StockfishPool NNUE, python-chess, Scikit-Learn, OpenCV",
            "Frontend: Next.js 16, NextAuth, TypeScript, Tailwind CSS, Chart.js",
        ],
        accent=ACCENT_EMERALD,
    )

    # ------------------------------------------------------------------
    # Slide 2: Problem Statement
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    set_bg(s2)
    add_header(s2, "01 / Problem Statement", "Why Existing Chess Engines & Apps Fail Improving Players", 2)
    add_card(
        s2, 0.6, 1.48, 5.9, 2.55,
        "The Evaluation Paradox",
        [
            "Stockfish outputs raw evaluations (+2.45 vs -1.80) with zero pedagogical reasoning.",
            "Players see 'Blunder' badges without knowing if they missed a fork, pin, skewer, or back-rank luft.",
            "Commercial platforms immediately spoil answers with 1-line templates instead of building calculation.",
        ],
        accent=ACCENT_AMBER,
    )
    add_card(
        s2, 6.8, 1.48, 5.9, 2.55,
        "Longitudinal & OTB Blindspots",
        [
            "Single-game analysis misses recurring habits across 20-50 matches.",
            "Existing tools ignore [%clk] time trouble (<90s) and Tilt Cascades (blunders right after errors).",
            "Physical over-the-board (OTB) matches still require slow, error-prone manual FEN entry.",
        ],
        accent=ACCENT_AMBER,
    )
    add_card(
        s2, 0.6, 4.3, 12.13, 2.45,
        "The CoachMate AI Paradigm Shift",
        [
            "Socratic Discovery First: Coach never spoils the answer; draws verifiable board arrows and evaluates student moves live.",
            "Cognitive Chess DNA: Combines Lichess Win% calibration, bitboard detectors, clock ratios, Tilt Index, and K-Means clustering.",
            "Closed-Loop Curriculum: Auto-converts blunders into MultiPV SM-2 puzzles & Shadow Replay sparring + OpenCV OTB scanner.",
        ],
        accent=ACCENT_EMERALD,
    )

    # ------------------------------------------------------------------
    # Slide 3: Four Differentiators
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    set_bg(s3)
    add_header(s3, "02 / Core Innovations", "Four Closed-Loop Differentiators Overshadowing Existing Platforms", 3)
    add_card(
        s3, 0.6, 1.48, 5.9, 2.55,
        "1. Board-in-Loop Socratic AI Tutor",
        [
            "Multi-provider LLM (Gemini, OpenAI, Claude, local Ollama) + zero-key deterministic fallback.",
            "Anti-spoiler regex/UCI guardrail prevents answer leaks before Hint Level 2.",
            "Live candidate-move drag evaluation returns Stockfish refutation PVs in ~389 ms.",
        ],
        accent=ACCENT_INDIGO,
    )
    add_card(
        s3, 6.8, 1.48, 5.9, 2.55,
        "2. 6-Axis Chess DNA & Tilt Profiler",
        [
            "Scores Tactical Vision, Opening Repertoire, Middlegame Strategy, Endgame Conversion, King Safety, Time Mgt.",
            "Computes Tilt Cascade multiplier and <90s Clock-Pressure blunder ratio.",
            "Scikit-Learn K-Means surfaces multi-game behavioral anomaly clusters.",
        ],
        accent=ACCENT_EMERALD,
    )
    add_card(
        s3, 0.6, 4.28, 5.9, 2.5,
        "3. Shadow Replay & MultiPV SM-2",
        [
            "Auto-generates mistake puzzles storing all MultiPV-accepted winning moves.",
            "Shadow Replay lets users spar 3 consecutive sound moves vs Stockfish from their own blunders.",
            "SM-2 spaced repetition prioritizes user mistakes and weakest DNA axis.",
        ],
        accent=ACCENT_AMBER,
    )
    add_card(
        s3, 6.8, 4.28, 5.9, 2.5,
        "4. Hybrid OpenCV OTB Scanner",
        [
            "Adaptive Canny + quadrilateral homography warps skewed photos to 512x512 in 37.7 ms.",
            "Pluggable 64-square classifier: local ONNX weights, Vision LLM, or offline occupancy heuristic.",
            "1-click piece-palette FEN verification board launches Socratic coaching immediately.",
        ],
        accent=ACCENT_INDIGO,
    )

    # ------------------------------------------------------------------
    # Slide 4: 3-Layer System Architecture
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    set_bg(s4)
    add_header(s4, "03 / System Architecture", "Three-Layer Cognitive Pipeline & Full-Stack Integration", 4)
    add_card(
        s4, 0.6, 1.5, 3.85, 5.2,
        "Layer 1: Ingestion & Digitization",
        [
            "Manual PGN / FEN paste with [%clk H:MM:SS] parser.",
            "Async Lichess NDJSON & Chess.com monthly archive sync.",
            "external_game_id deduplication prevents duplicate stats.",
            "OpenCV OTB camera/photo scanner -> verified FEN.",
        ],
        accent=ACCENT_INDIGO,
    )
    add_card(
        s4, 4.74, 1.5, 3.85, 5.2,
        "Layer 2: Evaluation & Analytics",
        [
            "Thread-safe persistent StockfishPool (single-pass MultiPV=3).",
            "Lichess logistic Win% calibration & phase classification.",
            "python-chess bitboard detectors (fork, pin, skewer, back-rank, hanging, king shield).",
            "Scikit-Learn StandardScaler + K-Means behavioral profiler.",
        ],
        accent=ACCENT_EMERALD,
    )
    add_card(
        s4, 8.88, 1.5, 3.85, 5.2,
        "Layer 3: Pedagogical Delivery",
        [
            "Stateful SocraticSession & SocraticTurn persistence.",
            "Server-Sent Events (SSE) live analysis progress stream.",
            "MultiPV SM-2 puzzle engine + Shadow Replay sparring.",
            "Next.js 16 workspace, WebSocket live play & coach tools.",
        ],
        accent=ACCENT_AMBER,
    )

    # ------------------------------------------------------------------
    # Slide 5: Complete Product Feature & Module Map
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    set_bg(s5)
    add_header(s5, "04 / Product Inventory", "Complete CoachMate AI Subsystems, Routes & Endpoints", 5)
    add_styled_table(
        s5, 0.6, 1.48, 12.13, 5.25,
        ["Product Module", "Frontend Route / UI", "Backend API / Engine", "Core Capability"],
        [
            ["Unified Auth & Proxy", "/login, /register, /api/backend/*", "/api/auth/login-json, ws-token", "NextAuth -> HS256 JWT BFF bridge + SQLite fallback"],
            ["Game Ingestion & Sync", "/analyze, OtbScannerModal", "/api/chess/import_{game,lichess,chesscom}", "PGN [%clk], Lichess/Chess.com sync, OTB scanner"],
            ["Analysis Workspace", "/analyze/[id], InteractiveChessboard", "/api/chess/{id}, /stream (SSE)", "Live SSE progress, clickable Win% SVG graph, motifs"],
            ["Cognitive Chess DNA", "/dashboard, /profile, Charts.tsx", "/api/profile, profiler.py", "6-Axis Radar, Tilt Index, Clock Ratio, K-Means"],
            ["Socratic AI Coach", "/coach-ai, SocraticBoardCoach", "/api/coach-ai/sessions/*", "Anti-spoiler tutor, board arrows, live refutation PV"],
            ["Puzzles & Shadow Replay", "/puzzles", "/api/puzzles/curriculum, shadow-replay/*", "MultiPV accepted_moves, SM-2, 3-ply sparring"],
            ["Live Play & Academy", "/play, /coach, /learning", "/ws/play/{id}, /api/coach/*, /learning/*", "WebSocket matchmaking, coach rosters & homework"],
        ],
    )

    # ------------------------------------------------------------------
    # Slide 6: Unified Auth, Database & One-Click Launcher
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    set_bg(s6)
    add_header(s6, "05 / Platform Engineering", "Unified Session Security, Schema & Windows Launcher", 6)
    add_card(
        s6, 0.6, 1.5, 5.9, 2.5,
        "Eliminating Split-Brain Auth & Imports",
        [
            "Removed brittle localStorage JWTs and Prisma-bypassed game imports.",
            "Next.js BFF proxy (/api/backend/[...path]) mints short-lived HS256 JWTs signed with shared AUTH_SECRET.",
            "Supports JSON, multipart/form-data (OTB photos), and text/event-stream (SSE).",
        ],
        accent=ACCENT_INDIGO,
    )
    add_card(
        s6, 6.8, 1.5, 5.9, 2.5,
        "Extended Relational Schema (Alembic + SQLAlchemy)",
        [
            "GameMove & Mistake store phase, Win%, clock_time, is_time_pressure, multipv_json, tactical_motifs.",
            "PlayerProfile stores 6-axis DNA scores, tilt_index, clock_blunder_ratio, K-Means clusters.",
            "SocraticSession, SocraticTurn, Puzzle.accepted_moves & SM-2 ease_factor/interval_days.",
        ],
        accent=ACCENT_EMERALD,
    )
    add_card(
        s6, 0.6, 4.25, 12.13, 2.5,
        "One-Click Deployment & Zero-Config Local Fallback (start_coachmate.bat)",
        [
            "Tests PostgreSQL/Supabase connectivity at startup; automatically switches to local SQLite (sql_app.db) if unreachable.",
            "Initializes all SQLAlchemy tables and seeds starter tactical puzzles automatically.",
            "Launches FastAPI (:8000) and Next.js 16 (:3000) in dedicated terminal windows and opens http://localhost:3000.",
        ],
        accent=ACCENT_AMBER,
    )

    # ------------------------------------------------------------------
    # Slide 7: StockfishPool & Deterministic Detectors
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    set_bg(s7)
    add_header(s7, "06 / Engine & Symbolic Layer", "Persistent StockfishPool & Zero-Hallucination Bitboard Detectors", 7)
    add_card(
        s7, 0.6, 1.5, 5.9, 5.2,
        "Single-Pass StockfishPool (8.85x Speedup)",
        [
            "Replaces legacy twice-per-move subprocess spawning with persistent UCI worker pool.",
            "Reuses ply t post-move MultiPV=3 evaluation as ply t+1 pre-move baseline.",
            "Converts centipawns to Lichess Winning Chances: W = 50 + 50*(2/(1+exp(-0.00368208*cp)) - 1).",
            "Classifies moves cleanly by Win% loss (best, great, good, inaccuracy, mistake, blunder).",
            "Streams per-ply progress via AnalysisProgressBus over SSE.",
        ],
        accent=ACCENT_INDIGO,
    )
    add_card(
        s7, 6.8, 1.5, 5.9, 5.2,
        "Deterministic python-chess Detectors (100% Precision)",
        [
            "Phase Classifier: Opening / Middlegame / Endgame from material & ply.",
            "Tactical Motifs: Fork, Pin (pre/post move), Skewer, Back-Rank Luft, Hanging Piece, Missed Mate/Check/Capture.",
            "King Safety Flags: Uncastled central king (>= move 10) & compromised castled pawn shield.",
            "Visual Grounding: Emits exact square arrows & highlights rendered on InteractiveChessboard.",
            "Average execution overhead: 1.816 ms per position.",
        ],
        accent=ACCENT_EMERALD,
    )

    # ------------------------------------------------------------------
    # Slide 8: 6-Axis Cognitive Chess DNA & Tilt Profiler
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    set_bg(s8)
    add_header(s8, "07 / Behavioral Analytics", "6-Axis Cognitive Chess DNA, Tilt Cascades & K-Means Clustering", 8)
    add_card(
        s8, 0.6, 1.5, 5.9, 2.55,
        "6-Axis Strength Matrix (0-100 Scale)",
        [
            "Tactical Vision, Opening Repertoire, Middlegame Strategy, Endgame Conversion, King Safety, Time Management.",
            "Computed from recent 30-game Win% delta & ECO opening collapse rate at ply 24.",
            "Automatically identifies weakest axis to steer daily SM-2 puzzle curation.",
        ],
        accent=ACCENT_INDIGO,
    )
    add_card(
        s8, 6.8, 1.5, 5.9, 2.55,
        "Tilt Cascade & Clock-Pressure Equations",
        [
            "Tilt Index = P(error within 1-6 plies after prior error) / Baseline Error Rate.",
            "Clock Ratio = Error Rate (<90s remaining) / Normal Clock Error Rate.",
            "Flags concrete behavioral alerts directly on the Dashboard (e.g., '2.8x blunder rate <90s').",
        ],
        accent=ACCENT_AMBER,
    )
    add_card(
        s8, 0.6, 4.3, 12.13, 2.45,
        "Scikit-Learn Behavioral Anomaly Clustering",
        [
            "Encodes every mistake into a 5-D feature vector: [phase, win_prob_before, clock_sec, piece_code, win_prob_loss].",
            "StandardScaler + KMeans (K <= 3) partitions recurring errors to surface high-loss multi-factor blindspots.",
            "Drives both the Socratic Tutor's DNA context ('Connect to My Chess DNA') and Dashboard insights.",
        ],
        accent=ACCENT_EMERALD,
    )

    # ------------------------------------------------------------------
    # Slide 9: Socratic Coach, Shadow Replay & SM-2
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    set_bg(s9)
    add_header(s9, "08 / Pedagogical Engine", "Board-in-Loop Socratic Tutor, Shadow Replay & SM-2 Drills", 9)
    add_card(
        s9, 0.6, 1.5, 5.9, 5.2,
        "Anti-Spoiler Socratic Discovery Loop",
        [
            "Starts from any analyzed blunder, OTB scan FEN, or auto-picked weakest DNA mistake.",
            "Multi-provider LLM adapter: Gemini, OpenAI, Claude, local Ollama LLaMA-3 + deterministic fallback.",
            "Anti-spoiler filter redacts best_move_san/uci at Hint Levels 0 and 1.",
            "Student drags candidate moves on board -> Stockfish returns red refutation PV (~389 ms) or green solve.",
            "Solving unlocks Shadow Replay sparring directly from that position.",
        ],
        accent=ACCENT_INDIGO,
    )
    add_card(
        s9, 6.8, 1.5, 5.9, 5.2,
        "MultiPV SM-2 Curriculum & Shadow Replay",
        [
            "Auto-generated mistake puzzles store all MultiPV lines within 4% Win% in accepted_moves.",
            "Accepts all equivalent winning moves instead of rejecting valid alternatives.",
            "SM-2 Scheduler: I(1)=1d, I(2)=6d, I(n)=round(I(n-1)*EF), adapting EF by recall outcome.",
            "Shadow Replay: Student must play 3 consecutive strong moves (<=8% Win% loss) against Stockfish replies.",
        ],
        accent=ACCENT_EMERALD,
    )

    # ------------------------------------------------------------------
    # Slide 10: Hybrid OTB Scanner
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    set_bg(s10)
    add_header(s10, "09 / Physical-to-Digital Bridge", "Hybrid OpenCV OTB Board Scanner & 1-Click FEN Verifier", 10)
    add_card(
        s10, 0.6, 1.5, 3.85, 5.2,
        "Stage 1: OpenCV Rectification",
        [
            "Accepts smartphone camera capture or uploaded image.",
            "Gaussian blur + Canny edges + 4-point contour detection.",
            "Planar homography warps board to 512x512 top-down view.",
            "Slices into 64 canonical 64x64 cells in 37.67 ms avg.",
        ],
        accent=ACCENT_INDIGO,
    )
    add_card(
        s10, 4.74, 1.5, 3.85, 5.2,
        "Stage 2: Pluggable Classifier",
        [
            "Tier 1: Local ONNX / YOLOv8 weights if CHESS_VISION_MODEL_PATH is configured.",
            "Tier 2: Multimodal Vision LLM (Gemini/OpenAI) with python-chess FEN validation.",
            "Tier 3: Zero-key offline OpenCV occupancy + light/dark heuristic.",
        ],
        accent=ACCENT_EMERALD,
    )
    add_card(
        s10, 8.88, 1.5, 3.85, 5.2,
        "Stage 3: 1-Click FEN Verifier",
        [
            "Displays 512x512 warped image alongside interactive board.",
            "Piece palette lets user adjust any misclassified square in 1 click.",
            "Directly launches Board-in-Loop Socratic Coach on the verified FEN.",
        ],
        accent=ACCENT_AMBER,
    )

    # ------------------------------------------------------------------
    # Slide 11: Measured Benchmarks
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    set_bg(s11)
    add_header(s11, "10 / Verification & Benchmarks", "Live Measured System Performance & Test Coverage", 11)
    add_styled_table(
        s11, 0.6, 1.48, 12.13, 4.35,
        ["Subsystem / Metric", "Legacy / Baseline", "CoachMate AI Measured", "Outcome / Gain"],
        [
            ["16-Ply MultiPV=3 Analysis (D=10)", "14.531 s (spawn/ply)", "1.641 s (StockfishPool)", "8.85x Speedup"],
            ["Live Socratic Candidate Refutation", "N/A (static apps)", "389.1 ms (depth 12)", "Real-Time Board Loop"],
            ["Bitboard Motif Detectors (6 FENs)", "Not supported", "6/6 hits (100.0%), 1.816 ms", "Zero-Hallucination Facts"],
            ["OpenCV OTB Warp + Slice (10 imgs)", "800 ms PPT target", "100% contour, 37.67 ms avg (51.55 ms P95)", "21x Faster than Target"],
            ["Backend Test Suite (pytest)", "6/7 legacy", "15 / 15 passed in 9.43 s", "100% Automated Pass"],
            ["Frontend Build (Next.js 16)", "Split auth / mocks", "0 ESLint errs, 21 routes compiled", "Production Ready"],
        ],
        highlight_col=3,
    )
    tb_note = s11.shapes.add_textbox(Inches(0.6), Inches(6.05), Inches(12.13), Inches(0.7))
    tf_n = tb_note.text_frame
    tf_n.word_wrap = True
    pn = tf_n.paragraphs[0]
    pn.text = "Measured via backend/scripts/run_benchmarks.py on Windows 11 x86-64 (Stockfish AVX2). All engine assistance runs strictly post-game per fair-play rules."
    pn.font.size = Pt(11)
    pn.font.color.rgb = TEXT_MUTED

    # ------------------------------------------------------------------
    # Slide 12: Competitive Matrix, Roadmap & References
    # ------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    set_bg(s12)
    add_header(s12, "11 / Competitive Edge & Roadmap", "Competitive Matrix, Stage-II Plan & Key References", 12)
    add_styled_table(
        s12, 0.6, 1.48, 12.13, 2.75,
        ["Dimension", "Chess.com", "Lichess", "Aimchess", "CoachMate AI (Ours)"],
        [
            ["Coaching & Testing", "1-line blurbs ($)", "Raw PV lines", "Static stats ($)", "Socratic Board + Live Refutation"],
            ["Behavioral & Drills", "Basic accuracy", "Single-move retry", "Generic drills", "6-Axis DNA, Tilt Index, Shadow Replay"],
            ["OTB & Privacy", "No OTB scanner", "No OTB / No LLM", "No OTB scanner", "37.7ms OpenCV OTB + Local/Cloud LLM"],
        ],
        highlight_col=4,
    )
    add_card(
        s12, 0.6, 4.48, 5.9, 2.3,
        "Stage-II Roadmap",
        [
            "Train custom YOLOv8/ONNX piece classifier on multi-lighting OTB photo datasets.",
            "Conduct 90-day controlled cohort study (<1400 Elo) to measure real rating climb (+15% target).",
            "Expand WebRTC coach classroom & voice-interactive Socratic mode.",
        ],
        accent=ACCENT_EMERALD,
    )
    add_card(
        s12, 6.8, 4.48, 5.9, 2.3,
        "Key IEEE & Academic References",
        [
            "Stockfish Developers (2024) — Stockfish NNUE Architecture; Nasu (2018).",
            "Shridhar et al. (ACM 2024) — Guardrailed Socratic LLM Tutoring.",
            "Masood et al. (IEEE 2023) — Chessboard CV; Wozniak (1990) — SM-2; Lichess (2023) — Win%.",
        ],
        accent=ACCENT_INDIGO,
    )

    prs.save(out_path)
    print(f"Saved 12-slide presentation to {out_path}")


if __name__ == "__main__":
    build_presentation(r"c:\Users\himes\Desktop\chess\CoachMate_AI_Stage1_Defense.pptx")
