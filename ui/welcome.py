"""Welcome-screen pieces as static HTML strings (no Streamlit import, no user or paper text).

Only numbers from core.config.LIMITS / core.citations.STYLES are interpolated. Rendering goes through
ui.components.static_html, the single audited place that may use unsafe_allow_html.
"""
from core.config import LIMITS


def brand() -> str:
    return '<div class="pa-brand"><span class="pa-logo"></span><span class="pa-brand-name">Paper Assistant</span></div>'


def topbar_badge() -> str:
    return (
        '<div class="pa-top-status">'
        f'<span class="pa-top-pill">Up to {LIMITS.max_files} papers \u00b7 In-memory</span>'
        '</div>'
    )


def hero_intro() -> str:
    return (
        '<div class="pa-xl">'
        '<span class="pa-eyebrow">Research Workspace</span>'
        '<h1>Read less.<br><em>Understand more.</em></h1>'
        '<p>Drop in your research papers and get instant summaries, side-by-side comparisons, '
        'ready-to-use citations and answers to your questions, all in one calm workspace.</p>'
        '</div>'
    )


def hero_trust() -> str:
    return (
        '<div class="pa-trust">'
        '<span>PDF \u00b7 DOCX \u00b7 TXT</span>'
        f'<span>Up to {LIMITS.max_files} papers</span>'
        '<span>Processed in memory</span>'
        '</div>'
    )


def how_it_works() -> str:
    steps = (
        ("01", "Upload", f"Add 1 to {LIMITS.max_files} PDF, DOCX, or TXT files. Scanned PDFs work too when OCR is installed."),
        ("02", "Analyze", "Read structured summaries, key information, and research gaps, generated automatically."),
        ("03", "Compare &amp; Ask", f"Compare 2 to {LIMITS.max_files} papers or run 1-click Gemini prompts over paper excerpts."),
    )
    cols = "".join(f'<div class="pa-step"><div class="pa-step-no">{n}</div><h4>{t}</h4><p>{b}</p></div>' for n, t, b in steps)
    return f'<div class="pa-section"><div class="pa-kicker">How it works</div><div class="pa-steps">{cols}</div></div>'


def feature_grid() -> str:
    feats = (
        ("\U0001F4DD", "Smart Summaries", "Summaries of 100, 250, 500 or custom length, plus per-section digests and key information."),
        ("\u2696\ufe0f", "Cross-Paper Comparison", "A readable side-by-side view of methods, datasets, findings, and reported metrics."),
        ("\U0001F50D", "Research Insights", "Explore reading ease, keyword frequency, section coverage, and reference patterns."),
        ("\U0001F9E9", "Gaps &amp; Contributions", "Spot stated limitations, future work, and the contributions the authors claim."),
        ("\U0001F4DA", "Citations &amp; Reports",
         "Citations in APA, MLA, IEEE, Harvard, Chicago, BibTeX and RIS, plus PDF and Word reports, and Excel for comparisons."),
        ("\U0001F4D3", "Gemini Q&amp;A", "Ask questions over paper excerpts when Gemini is configured."),
    )
    cards = "".join(f'<div class="pa-feature"><div class="pa-ico">{i}</div><h4>{t}</h4><p>{b}</p></div>' for i, t, b in feats)
    return f'<div class="pa-section"><div class="pa-kicker">Everything in one place</div><div class="pa-features">{cards}</div></div>'


def privacy_note() -> str:
    return (
        '<div class="pa-privacy"><div>'
        '<div class="pa-kicker pa-kicker-light">Private by design</div>'
        '<h3>Your papers stay in your session.</h3>'
        '<p>Papers are read and analyzed in memory and are not saved to disk by the app. '
        'Clear everything at any time with <b>Clear session data</b>. '
        'Gemini Q&amp;A is opt-in: only excerpts relevant to your question are sent to Google, '
        'and only after you tick the consent box.</p></div>'
        '<div class="pa-privacy-list"><span>In-memory processing</span><span>Opt-in Q&amp;A</span><span>One-click clear</span></div>'
        '</div>'
    )


def footer() -> str:
    return '<div class="pa-footer">Paper Assistant \u00b7 Built for careful readers</div>'


def kpi_cards(loaded: int) -> str:
    """Dashboard strip for the workspace. Only whole numbers go in (cast with int), so nothing from a paper reaches the HTML."""
    loaded = int(loaded)
    cap = LIMITS.max_files
    pct = lambda n, d: max(0, min(100, round(100 * n / d))) if d else 0
    cards = (
        ("hot", "\U0001F4DA", "Library", f"{loaded}<small> / {cap}</small>", "Papers loaded", pct(loaded, cap)),
    )
    out = "".join(
        f'<div class="pa-kpi {cls}"><div class="pa-kpi-top"><div class="pa-ico">{ico}</div><span class="pa-kpi-tag">{tag}</span></div>'
        f'<div class="pa-kpi-num">{num}</div><div class="pa-kpi-label">{label}</div>'
        f'<div class="pa-bar"><i style="width:{w}%"></i></div></div>'
        for cls, ico, tag, num, label, w in cards)
    return f'<div class="pa-kpis" style="grid-template-columns:minmax(0,1fr)">{out}</div>'
