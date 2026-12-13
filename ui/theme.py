"""Modern web-app palettes (soft blue) and CSS text (no Streamlit import, so it can be tested anywhere).

SECURITY: constant strings we wrote. No user or paper content is ever interpolated.
"""
LIGHT = dict(
    accent="#3368A0",
    button_bg="#3368A0",
    button_ink="#FFFFFF",
    surface="#FBFAF6",
    border="#C8DFDB",
    muted="#2F4A66",
    soft="#E4EEEA",
    hero_from="#E4EEEA",
    hero_to="#C8DFDB",
    hero_ink="#17304A",
    pill_bg="rgba(255,255,255,.78)",
    pill_border="#A7CBD3",
    bg_page="#F2EFE7",
    glass="rgba(255,255,255,.55)",
    glass_strong="rgba(255,255,255,.78)",
    glass_border="rgba(255,255,255,.85)",
    hot_from="#3368A0",
    hot_to="#66A3BF",
    bar_track="rgba(51,104,160,.14)",
    mesh="radial-gradient(900px 620px at 6% 4%, rgba(102,163,191,.55), transparent 62%), radial-gradient(820px 600px at 94% 10%, rgba(200,223,219,.80), transparent 62%), radial-gradient(900px 700px at 72% 104%, rgba(102,163,191,.40), transparent 62%), radial-gradient(720px 520px at 0% 92%, rgba(242,239,231,.90), transparent 62%)",
    shadow="0 1px 2px rgba(23,48,74,.04), 0 10px 28px rgba(23,48,74,.07)",
    shadow_hover="0 6px 14px rgba(51,104,160,.16), 0 16px 32px rgba(23,48,74,.10)",
)

DARK = dict(
    accent="#66A3BF",
    button_bg="#66A3BF",
    button_ink="#0B1B2B",
    surface="#14222F",
    border="#24394B",
    muted="#C5D6E2",
    soft="#1B3042",
    hero_from="#17304A",
    hero_to="#1F4468",
    hero_ink="#EAF3F8",
    pill_bg="rgba(13,22,32,.55)",
    pill_border="rgba(102,163,191,.35)",
    bg_page="#0D1620",
    glass="rgba(20,34,47,.55)",
    glass_strong="rgba(20,34,47,.84)",
    glass_border="rgba(102,163,191,.18)",
    hot_from="#2A5788",
    hot_to="#3368A0",
    bar_track="rgba(255,255,255,.16)",
    mesh="radial-gradient(900px 620px at 6% 4%, rgba(51,104,160,.45), transparent 62%), radial-gradient(820px 600px at 94% 10%, rgba(102,163,191,.25), transparent 62%), radial-gradient(900px 700px at 72% 104%, rgba(51,104,160,.30), transparent 62%)",
    shadow="0 2px 8px rgba(0,0,0,.35)",
    shadow_hover="0 6px 20px rgba(0,0,0,.45)",
)

_RULES = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&display=swap');

html, body, [class*="css"] {
  font-family: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Noto Sans', 'Ubuntu', 'Helvetica Neue', Arial, sans-serif;
}
.block-container {
  padding: .75rem 2.25rem 3rem 2.25rem;
  max-width: 1380px;
}
h1, h2, h3, h4, h5 {
  letter-spacing: -.02em;
  font-weight: 700;
}
h1, h2, h3 { font-family: 'Fraunces', Georgia, 'Noto Serif', 'DejaVu Serif', 'Times New Roman', serif; }

/* No sidebar: everything lives in the top bar */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {
  display: none !important;
}
header[data-testid="stHeader"] { height: 2rem; background: transparent; }
body, [data-testid="stApp"] {
  background: radial-gradient(1200px 520px at 85% -10%, rgba(200,223,219,.55), transparent 60%), var(--pa-bg-page);
}

/* Compact horizontal top bar */
.pa-hero, .pa-band {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem 1.5rem;
  background: linear-gradient(120deg, var(--pa-hero-from) 0%, var(--pa-hero-to) 100%);
  border: 1px solid var(--pa-pill-border);
  border-radius: 18px;
  padding: 1.15rem 1.6rem;
  margin-bottom: 1.25rem;
  box-shadow: var(--pa-shadow);
}
.pa-band h2 { margin: .15rem 0 .35rem 0; font-size: 1.55rem; line-height: 1.2; color: var(--pa-hero-ink); padding: 0; }
.pa-band p { margin: 0; color: var(--pa-hero-ink); opacity: .86; font-size: .92rem; line-height: 1.45; }
.pa-hero-main {
  flex: 1 1 380px;
}
.pa-eyebrow {
  display: inline-block;
  font-size: .68rem;
  font-weight: 700;
  letter-spacing: .09em;
  text-transform: uppercase;
  color: var(--pa-accent);
  background: var(--pa-pill-bg);
  border: 1px solid var(--pa-pill-border);
  padding: .2rem .7rem;
  border-radius: 999px;
  margin-bottom: .55rem;
}
.pa-hero h1 {
  font-size: 1.6rem !important;
  line-height: 1.15;
  margin: 0 0 .25rem 0;
  padding: 0;
  font-weight: 800;
  color: var(--pa-hero-ink) !important;
}
.pa-hero p {
  margin: 0;
  color: var(--pa-hero-ink);
  opacity: .86;
  font-size: .92rem;
}
.pa-pills {
  display: flex;
  flex-wrap: wrap;
  gap: .4rem;
  justify-content: flex-end;
  max-width: 460px;
}
.pa-pill {
  display: inline-flex;
  align-items: center;
  padding: .24rem .7rem;
  border-radius: 999px;
  background: var(--pa-pill-bg);
  border: 1px solid var(--pa-pill-border);
  color: var(--pa-hero-ink);
  font-size: .74rem;
  font-weight: 600;
}

/* Sleek feature cards */
.pa-card {
  background: var(--pa-surface);
  border: 1px solid var(--pa-border);
  border-left: 4px solid var(--pa-accent);
  border-radius: 14px;
  padding: 1rem 1.2rem;
  margin-bottom: .75rem;
  box-shadow: var(--pa-shadow);
  transition: transform .15s ease, box-shadow .15s ease;
}
.pa-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--pa-shadow-hover);
}
.pa-card h4 {
  margin: 0 0 .3rem 0;
  font-size: .98rem;
  font-weight: 700;
}
.pa-card p {
  margin: 0;
  color: var(--pa-muted);
  font-size: .88rem;
  line-height: 1.48;
}

/* Containers & KPI metrics */
[data-testid="stVerticalBlockBorderWrapper"] {
  border-radius: 16px !important;
  border-color: var(--pa-border) !important;
  background: var(--pa-surface);
  box-shadow: var(--pa-shadow);
}
[data-testid="stMetric"] {
  background: var(--pa-surface);
  border: 1px solid var(--pa-border);
  border-radius: 14px;
  padding: .8rem 1rem;
  box-shadow: var(--pa-shadow);
}
[data-testid="stMetricLabel"] {
  color: var(--pa-muted);
  font-size: .74rem !important;
  font-weight: 600 !important;
  text-transform: uppercase;
  letter-spacing: .04em;
}
[data-testid="stMetricValue"] {
  font-weight: 800 !important;
  letter-spacing: -.02em;
}

/* Uniform, aligned buttons everywhere */
.stButton, .stDownloadButton, [data-testid="stFormSubmitButton"] {
  width: 100%;
}
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
  width: 100%;
  height: 2.5rem;
  min-height: 2.5rem;
  padding: 0 .9rem;
  border-radius: 10px;
  font-weight: 600;
  font-size: .85rem;
  line-height: 1.2;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: .35rem;
  border: 1px solid var(--pa-border);
  background: var(--pa-surface);
  box-shadow: 0 1px 2px rgba(15,23,42,.04);
  transition: all .15s ease;
}
.stButton > button p, .stDownloadButton > button p, [data-testid="stFormSubmitButton"] > button p {
  margin: 0 !important;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
button[kind="primary"], button[kind="primaryFormSubmit"],
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
  background: var(--pa-button-bg) !important;
  border-color: var(--pa-button-bg) !important;
  color: var(--pa-button-ink) !important;
}
button[kind="primary"] *, button[kind="primaryFormSubmit"] *,
[data-testid="stBaseButton-primary"] *, [data-testid="stBaseButton-primaryFormSubmit"] * {
  color: var(--pa-button-ink) !important;
}
.stButton > button:hover, .stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
  border-color: var(--pa-accent);
  background: var(--pa-soft);
  box-shadow: 0 3px 10px rgba(51,104,160,.12);
}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover,
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {
  filter: brightness(1.06);
  background: var(--pa-button-bg) !important;
}
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible,
[data-testid="stFormSubmitButton"] > button:focus-visible {
  outline: 2px solid var(--pa-accent);
  outline-offset: 2px;
}
.stButton > button:disabled {
  opacity: .45;
}

/* Popover triggers in the top bar */
[data-testid="stPopover"] > button, [data-testid="stPopover"] button {
  width: 100%;
  height: 2.5rem;
  border-radius: 999px;
  font-weight: 600;
  font-size: .85rem;
  border: 1px solid var(--pa-border);
  background: var(--pa-surface);
  white-space: nowrap;
}
[data-testid="stPopover"] > button:hover { border-color: var(--pa-accent); background: var(--pa-soft); }

/* Sidebar & widgets */
[data-testid="stSidebar"] {
  border-right: 1px solid var(--pa-border);
}
[data-testid="stFileUploaderDropzone"] {
  border-radius: 14px !important;
  border: 1.5px dashed var(--pa-accent) !important;
  background: var(--pa-surface) !important;
}
[data-testid="stExpander"] {
  border-radius: 14px !important;
  border-color: var(--pa-border) !important;
  background: var(--pa-surface);
}
[data-testid="stDataFrame"] {
  border-radius: 12px;
  overflow: hidden;
}

/* ---------------- Top bar ---------------- */
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) {
  padding: .65rem 1.25rem !important;
  margin-bottom: 1.25rem !important;
  border-radius: 18px !important;
}
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) [data-testid="stVerticalBlock"] { gap: 0 !important; }
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) [data-testid="stElementContainer"],
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) [data-testid="stMarkdownContainer"] { margin: 0 !important; padding: 0 !important; }
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) [data-testid="stHorizontalBlock"] { align-items: center !important; gap: .6rem !important; }
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) [data-testid="stColumn"],
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) [data-testid="column"] { min-width: 0; }
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) [data-testid="stPopover"],
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) .stButton { width: 100%; margin: 0 !important; }
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) button { height: 2.5rem !important; min-height: 2.5rem !important; padding: 0 1rem !important; width: 100%; }
.pa-brand { display: flex; align-items: center; gap: .65rem; height: 2.5rem; }
.pa-logo { width: 38px; height: 38px; flex: 0 0 auto; border-radius: 11px; display: inline-block;
  background-size: contain; background-repeat: no-repeat; background-position: center;
  box-shadow: 0 4px 12px rgba(23,48,74,.18); }
.pa-brand-name { font-family: 'Fraunces', Georgia, 'Noto Serif', 'DejaVu Serif', serif; font-weight: 700; font-size: 1.22rem; letter-spacing: -.01em; line-height: 1.2; }
.pa-top-status { display: flex; justify-content: flex-end; align-items: center; height: 2.5rem; }
.pa-top-pill {
  display: inline-flex; align-items: center; height: 2.1rem; padding: 0 .9rem;
  border-radius: 999px; font-size: .78rem; font-weight: 600; white-space: nowrap;
  background: var(--pa-soft); border: 1px solid var(--pa-border); color: var(--pa-accent);
}

/* ---------------- Welcome page ---------------- */
.st-key-hero-xl {
  background: linear-gradient(160deg, var(--pa-hero-from) 0%, var(--pa-hero-to) 100%);
  border: 1px solid var(--pa-pill-border);
  border-radius: 28px;
  padding: 2.6rem 2rem 2.25rem 2rem;
  min-height: auto;
  box-shadow: var(--pa-shadow);
  position: relative;
  overflow: hidden;
  text-align: center;
}
.st-key-hero-xl::before, .st-key-hero-xl::after {
  content: ""; position: absolute; border-radius: 50%; pointer-events: none; background: rgba(255,255,255,.38);
}
.st-key-hero-xl::before { width: 380px; height: 380px; left: -140px; top: -170px; }
.st-key-hero-xl::after { width: 460px; height: 460px; right: -170px; bottom: -230px; }
.pa-xl { text-align: center; }
.pa-xl h1 {
  font-size: clamp(2.35rem, 4vw, 3.35rem) !important;
  line-height: 1.18;
  letter-spacing: -.025em;
  font-weight: 700;
  margin: .75rem 0 .9rem 0;
  padding: 0;
  color: var(--pa-hero-ink) !important;
}
.pa-xl h1 em { font-style: italic; font-weight: 600; color: var(--pa-accent); }
.pa-xl p {
  color: var(--pa-hero-ink); opacity: .86;
  font-size: 1.04rem; line-height: 1.6;
  margin: 0 auto 1.45rem auto; max-width: 580px;
}
.st-key-hero-xl [data-testid="stFileUploaderDropzone"] {
  min-height: 150px;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
  gap: .65rem;
  margin: .2rem 0;
  background: var(--pa-pill-bg) !important;
  border: 2px dashed var(--pa-accent) !important;
  border-radius: 20px !important;
}
.pa-trust { display: flex; flex-wrap: wrap; justify-content: center; gap: .5rem 1.5rem; margin-top: 1.1rem; }
.pa-trust span { font-size: .82rem; font-weight: 600; color: var(--pa-hero-ink); opacity: .85; }
.pa-trust span::before { content: "\\2713"; margin-right: .4rem; color: var(--pa-accent); font-weight: 800; }

.pa-section { margin-top: 2.25rem; }
.pa-kicker {
  font-size: .74rem; font-weight: 700; letter-spacing: .14em; text-transform: uppercase;
  color: var(--pa-accent); margin-bottom: .9rem;
}
.pa-kicker-light { color: var(--pa-pill-border); }
.pa-steps { display: grid; grid-template-columns: repeat(3, 1fr); border-top: 1px solid var(--pa-border); }
.pa-step { padding: 1.4rem 1.6rem; }
.pa-step + .pa-step { border-left: 1px solid var(--pa-border); }
.pa-step-no { font-family: 'Fraunces', Georgia, 'Noto Serif', 'DejaVu Serif', serif; font-size: 2.4rem; font-weight: 600; color: var(--pa-pill-border); line-height: 1; }
.pa-step h4 { margin: .55rem 0 .4rem 0; font-size: 1.12rem; }
.pa-step p { margin: 0; color: var(--pa-muted); font-size: .92rem; line-height: 1.55; }

.pa-features { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.15rem; }
.pa-feature {
  background: var(--pa-surface); border: 1px solid var(--pa-border); border-radius: 20px;
  padding: 1.35rem 1.45rem; box-shadow: var(--pa-shadow);
  transition: transform .15s ease, box-shadow .15s ease;
}
.pa-feature:hover { transform: translateY(-2px); box-shadow: var(--pa-shadow-hover); }
.pa-ico {
  width: 44px; height: 44px; display: flex; align-items: center; justify-content: center;
  font-size: 1.3rem; background: var(--pa-soft); border: 1px solid var(--pa-border);
  border-radius: 12px; margin-bottom: .9rem;
}
.pa-feature h4 { margin: 0 0 .35rem 0; font-size: 1.05rem; }
.pa-feature p { margin: 0; color: var(--pa-muted); font-size: .9rem; line-height: 1.55; }

.pa-privacy {
  margin-top: 2.25rem; border-radius: 24px; padding: 2rem 2.25rem;
  background: linear-gradient(145deg, var(--pa-hot-from), var(--pa-hot-to)); color: #fff;
  display: flex; flex-wrap: wrap; gap: 1.5rem 2.5rem; align-items: center; justify-content: space-between;
}
.pa-privacy > div:first-child { flex: 1 1 460px; }
.pa-privacy h3 { margin: 0 0 .5rem 0; font-size: 1.6rem; color: #fff; padding: 0; line-height: 1.2; }
.pa-privacy p { margin: 0; opacity: .9; font-size: .94rem; line-height: 1.6; max-width: 640px; }
.pa-privacy-list { display: flex; flex-direction: column; gap: .55rem; }
.pa-privacy-list span {
  padding: .5rem 1.1rem; border-radius: 999px; font-size: .85rem; font-weight: 600;
  background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.28);
}
.pa-footer { text-align: center; color: var(--pa-muted); font-size: .8rem; margin: 2rem 0 .5rem 0; }

@media (max-width: 1000px) {
  .pa-steps, .pa-features { grid-template-columns: 1fr; }
  .pa-step + .pa-step { padding-left: 0; border-left: 0; border-top: 1px solid var(--pa-border); margin-top: 1.4rem; }
  .pa-xl h1 { font-size: 2.4rem !important; }
  .st-key-hero-xl { padding: 1.6rem; }
}

/* ================= Glass dashboard theme (frosted cards over a soft blue mesh) ================= */
html, body, .stApp, [data-testid="stApp"], [data-testid="stAppViewContainer"] {
  background: var(--pa-mesh), var(--pa-bg-page) !important;
  background-attachment: fixed !important;
}
[data-testid="stHeader"], [data-testid="stToolbar"] { background: transparent !important; }

[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stMetric"], [data-testid="stExpander"],
.pa-feature, .pa-kpi, .pa-band, .pa-hero, :is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) {
  background: var(--pa-glass) !important;
  border: 1px solid var(--pa-glass-border) !important;
  -webkit-backdrop-filter: blur(18px) saturate(1.3);
  backdrop-filter: blur(18px) saturate(1.3);
  box-shadow: var(--pa-shadow);
}
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 22px !important; }
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--pa-glass-strong) !important;
  border-radius: 16px !important;
}
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) { border-radius: 18px; padding: .65rem 1.25rem; margin-bottom: 1.25rem; }
.st-key-hero-xl {
  background: var(--pa-glass) !important;
  border: 1px solid var(--pa-glass-border) !important;
  -webkit-backdrop-filter: blur(20px) saturate(1.3);
  backdrop-filter: blur(20px) saturate(1.3);
}
.st-key-hero-xl::before, .st-key-hero-xl::after { background: rgba(255,255,255,.28); }
[data-testid="stPopoverBody"], [data-baseweb="popover"] > div {
  background: var(--pa-glass-strong) !important;
  -webkit-backdrop-filter: blur(22px);
  backdrop-filter: blur(22px);
  border: 1px solid var(--pa-glass-border) !important;
  border-radius: 18px !important;
}
[data-testid="stFileUploaderDropzone"] { background: var(--pa-glass-strong) !important; }

/* Lift on hover, like the reference cards */
.pa-feature, .pa-kpi, [data-testid="stMetric"] { transition: transform .18s ease, box-shadow .18s ease; }
.pa-feature:hover, .pa-kpi:hover, [data-testid="stMetric"]:hover { transform: translateY(-5px); box-shadow: var(--pa-shadow-hover); }

/* Pill buttons: deep blue for primary and downloads, glass for the rest */
.stButton > button, .stDownloadButton > button, [data-testid="stPopover"] button { border-radius: 999px !important; }
.stDownloadButton > button, .stButton > button[kind="primary"] {
  background: var(--pa-button-bg) !important; color: var(--pa-button-ink) !important; border: 1px solid transparent !important;
}
.stDownloadButton > button p, .stButton > button[kind="primary"] p { color: var(--pa-button-ink) !important; }
.stDownloadButton > button:hover, .stButton > button[kind="primary"]:hover { filter: brightness(1.12); }

/* Dashboard KPI cards */
.pa-kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; margin: 0 0 1.4rem 0; }
.pa-kpi { border-radius: 22px; padding: 1.15rem 1.3rem 1.2rem 1.3rem; }
.pa-kpi-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: .9rem; }
.pa-kpi .pa-ico { margin: 0; width: 38px; height: 38px; font-size: 1.1rem; }
.pa-kpi-tag { font-size: .7rem; font-weight: 700; padding: .15rem .55rem; border-radius: 999px; background: var(--pa-soft); color: var(--pa-accent); }
.pa-kpi-num { font-family: 'Fraunces', Georgia, 'Noto Serif', 'DejaVu Serif', serif; font-size: 2.3rem; font-weight: 600; line-height: 1.05; letter-spacing: -.02em; }
.pa-kpi-num small { font-size: .5em; font-weight: 500; opacity: .7; }
.pa-kpi-label { font-size: .85rem; color: var(--pa-muted); margin-top: .25rem; font-weight: 500; }
.pa-bar { height: 6px; border-radius: 999px; background: var(--pa-bar-track); margin-top: .85rem; overflow: hidden; }
.pa-bar > i { display: block; height: 100%; border-radius: 999px; background: var(--pa-accent); }
.pa-kpi.hot {
  background: linear-gradient(145deg, var(--pa-hot-from) 0%, var(--pa-hot-to) 100%) !important;
  border-color: rgba(255,255,255,.25) !important; color: #fff;
}
.pa-kpi.hot .pa-kpi-label { color: rgba(255,255,255,.82); }
.pa-kpi.hot .pa-ico { background: rgba(255,255,255,.2); border-color: rgba(255,255,255,.3); }
.pa-kpi.hot .pa-kpi-tag { background: rgba(255,255,255,.22); color: #fff; }
.pa-kpi.hot .pa-bar { background: rgba(255,255,255,.28); }
.pa-kpi.hot .pa-bar > i { background: #fff; }
@media (max-width: 1000px) { .pa-kpis { grid-template-columns: repeat(2, 1fr); } }

/* ---------- Tabs: glass pill bar with a dark pill that glides to the chosen tab ---------- */
@keyframes pa-slide { from { opacity: 0; transform: translateX(24px); } 70% { opacity: 1; } to { opacity: 1; transform: translateX(0); } }
@keyframes pa-pop { 0% { transform: scale(.94); } 60% { transform: scale(1.03); } 100% { transform: scale(1); } }
.stTabs [data-baseweb="tab-list"] {
  position: relative;
  display: inline-flex;
  max-width: 100%;
  gap: 0;
  padding: .32rem;
  margin: .4rem .4rem 1.5rem;
  background: var(--pa-glass);
  border: 1px solid var(--pa-glass-border);
  border-radius: 999px;
  box-shadow: 0 0 0 4px var(--pa-soft), 0 0 0 5px var(--pa-pill-border), var(--pa-shadow);   /* oval frame, two rings */
  -webkit-backdrop-filter: blur(18px) saturate(1.3);
  backdrop-filter: blur(18px) saturate(1.3);
  overflow-x: auto;
  scrollbar-width: none;
}
.stTabs [data-baseweb="tab-list"]::-webkit-scrollbar { display: none; }
.stTabs [data-baseweb="tab"] {
  position: relative;
  z-index: 2;
  height: 2.4rem;
  padding: 0 1.3rem;
  border: 0 !important;
  border-radius: 999px !important;
  background: transparent !important;
  color: var(--pa-muted);
  font-weight: 600;
  font-size: .9rem;
  white-space: nowrap;
  transition: color .35s ease, transform .2s ease;
}
.stTabs [data-baseweb="tab"] p { color: inherit !important; font-weight: 600; transition: transform .35s cubic-bezier(.22, 1, .36, 1); }
.stTabs [data-baseweb="tab"]:hover { color: var(--pa-hero-ink); background: transparent !important; }
.stTabs [data-baseweb="tab"]:hover p { transform: translateY(-1px); }
.stTabs [data-baseweb="tab"]:active { transform: scale(.95); }
.stTabs [data-baseweb="tab"][aria-selected="true"] { color: var(--pa-button-ink) !important; background: transparent !important; }
.stTabs [data-baseweb="tab"][aria-selected="true"] p { transform: scale(1.04); }
.stTabs [data-baseweb="tab-highlight"] {
  display: block !important;
  z-index: 1;
  top: .32rem !important;
  bottom: .32rem !important;
  height: auto !important;
  background: linear-gradient(135deg, var(--pa-hot-from), var(--pa-hot-to)) !important;
  border-radius: 999px !important;
  box-shadow: 0 0 0 2px var(--pa-surface), 0 0 0 3px var(--pa-pill-border),      /* oval ring around the active tab */
              0 10px 22px rgba(23, 48, 74, .32), inset 0 1px 0 rgba(255, 255, 255, .22);
  will-change: transform, width;
  transition: transform .55s cubic-bezier(.22, 1, .36, 1), width .55s cubic-bezier(.22, 1, .36, 1) !important;
}
.stTabs [data-baseweb="tab-border"] { display: none !important; }
/* the panel you switch to pours in like a waterfall: each block drops from above, one after another (see _FALL) */
@keyframes pa-fall {
  0%   { opacity: 0; transform: translateY(-34px) scaleY(.94); filter: blur(5px); }
  55%  { opacity: 1; transform: translateY(6px) scaleY(1.01); filter: blur(0); }
  78%  { transform: translateY(-2px); }
  100% { opacity: 1; transform: none; filter: none; }
}
@keyframes pa-fall-lite { 0% { opacity: 0; transform: translateY(-14px); } 100% { opacity: 1; transform: none; } }
.stTabs [data-baseweb="tab-panel"] { padding-top: .25rem; }
.stTabs [data-testid="stMarkdownContainer"] { line-height: 1.6; }
.stTabs [data-testid="stMarkdownContainer"] ul,
.stTabs [data-testid="stMarkdownContainer"] ol { padding-left: 1.55rem; margin: .35rem 0 .65rem; }
.stTabs [data-testid="stMarkdownContainer"] li { padding-left: .25rem; margin: .2rem 0; }
.stTabs [data-testid="stMarkdownContainer"] p { margin-bottom: .35rem; }
.stTabs [data-testid="stMarkdownContainer"] p:last-child { margin-bottom: 0; }
.stTabs [data-testid="stMarkdownContainer"] h4,
.stTabs [data-testid="stMarkdownContainer"] h5 { margin: 0 0 .35rem 0 !important; padding: 0 !important; line-height: 1.25; }
[data-testid="stCaptionContainer"] p { margin-bottom: 0 !important; }
/* Short caption + hover tooltip = a small oval info chip instead of a sentence of grey text */
[data-testid="stCaptionContainer"]:has([data-testid="stTooltipIcon"]) {
  display: inline-flex; align-items: center; gap: .35rem; width: auto; max-width: 100%;
  padding: .16rem .7rem; margin: .1rem 0 .45rem; border-radius: 999px;
  background: var(--pa-soft); border: 1px solid var(--pa-pill-border);
}
[data-testid="stCaptionContainer"]:has([data-testid="stTooltipIcon"]) p { font-size: .78rem; font-weight: 600; color: var(--pa-muted); }
@media (prefers-reduced-motion: reduce) {
  .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab"], .stTabs [data-baseweb="tab"] p { transition: none !important; }
  .stTabs [data-baseweb="tab-panel"]:not([hidden]) { animation: none !important; }
}

/* ---------- Horizontal radios become rounded segmented pills (same look as the tabs) ---------- */
[data-testid="stRadio"] [role="radiogroup"] {
  display: inline-flex; flex-wrap: wrap; gap: .15rem; padding: .28rem;
  background: var(--pa-glass); border: 1px solid var(--pa-glass-border); border-radius: 999px;
}
[data-testid="stRadio"] label[data-baseweb="radio"] {
  margin: 0; padding: .38rem 1rem; border-radius: 999px; cursor: pointer;
  transition: background .28s ease, color .28s ease, box-shadow .28s ease;
}
[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child { display: none; }
[data-testid="stRadio"] label[data-baseweb="radio"] p { font-weight: 600; font-size: .86rem; }
[data-testid="stRadio"] label[data-baseweb="radio"]:hover { background: var(--pa-soft); }
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
  background: var(--pa-button-bg); box-shadow: 0 6px 14px rgba(23,48,74,.25);
}
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p { color: var(--pa-button-ink) !important; }

/* ================= Alignment polish (front page + workspace) ================= */
[data-testid="stRadio"] { margin-bottom: 0 !important; }

/* one control height and one corner radius for every input */
.stSelectbox [data-baseweb="select"] > div, .stTextInput input, .stNumberInput input, .stTextArea textarea,
[data-testid="stFileUploaderDropzone"] { border-radius: 14px !important; }
.stSelectbox [data-baseweb="select"] > div, .stTextInput input { min-height: 2.5rem; }
.stButton > button, .stDownloadButton > button { height: 2.5rem; }

/* metrics inside a card are plain stats, not boxes inside a box */
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMetric"] {
  background: transparent !important; border: 0 !important; box-shadow: none !important;
  -webkit-backdrop-filter: none; backdrop-filter: none; padding: .15rem 0 !important; transform: none !important;
}
[data-testid="stMetric"] { padding: .9rem 1.1rem; text-align: left; border-radius: 18px; }
[data-testid="stMetricLabel"] { color: var(--pa-muted); font-weight: 600; font-size: .8rem; }
[data-testid="stMetricValue"] { font-family: 'Fraunces', Georgia, 'Noto Serif', 'DejaVu Serif', serif; font-weight: 600; }

/* even card padding and spacing rhythm */
[data-testid="stVerticalBlock"] { gap: .8rem; }
[data-testid="stVerticalBlockBorderWrapper"] { padding: 1.15rem 1.35rem !important; }
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] { padding: .95rem 1.1rem !important; }
.pa-kpis { gap: 1.15rem; margin: 0 0 1.25rem 0; }
.pa-band { margin-bottom: 1.25rem; padding: 1.25rem 1.6rem; display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
.pa-band .pa-pills { margin: 0; justify-content: flex-end; }
.pa-section { margin-top: 2.25rem; }
.pa-section:first-of-type { margin-top: 2rem; }
.pa-steps, .pa-features { align-items: stretch; }
.pa-step h4, .pa-feature h4 { min-height: 1.4em; }
.pa-feature, .pa-step { height: 100%; }
.pa-footer { margin-top: 2rem; }
.st-key-hero-xl { margin-bottom: 0; }
.pa-xl .pa-eyebrow { display: inline-block; }
[data-testid="stHeading"] h3, [data-testid="stHeading"] h2 { margin: 0; padding: 0; }
/* Insights-only layout polish */
.st-key-insights-page { max-width: 1120px; margin: 0 auto; }
.st-key-insights-page > [data-testid="stVerticalBlock"] { gap: 1.1rem; }
.st-key-insights-page [data-testid="stHorizontalBlock"] { align-items: stretch; }
.st-key-insights-page [data-testid="stMetric"] {
  height: 100%; min-height: 112px; padding: 1rem 1.15rem;
  background: var(--pa-glass-strong); border: 1px solid var(--pa-glass-border);
  box-shadow: var(--pa-shadow); border-radius: 18px;
}
.st-key-insights-page [data-testid="stMetricLabel"] { letter-spacing: .025em; }
.st-key-insights-page .st-key-insights-keywords,
.st-key-insights-page [data-testid="stVerticalBlockBorderWrapper"] { height: 100%; }
.st-key-insights-page [data-testid="stProgress"] { margin: .65rem 0 .35rem; }
.st-key-insights-page [data-testid="stCode"] { border-radius: 14px; }
.st-key-insights-page [data-testid="stDownloadButton"],
.st-key-insights-page [data-testid="stDownloadButton"] button { width: 100%; }
.st-key-summary-controls, .st-key-summary-content { margin-bottom: 1rem; }
.st-key-summary-controls [data-testid="stRadio"] { margin: .2rem 0 .35rem; }
.st-key-summary-content [data-testid="stHorizontalBlock"] { align-items: center; }
.st-key-summary-content [data-testid="stCode"] { border-radius: 14px; }
/* Sections: calmer spacing for extracted metadata and long passages */
.st-key-sections-page { max-width: 1180px; margin: 0 auto; }
.st-key-sections-page > [data-testid="stVerticalBlock"] { gap: 1.15rem; }
.st-key-sections-page [data-testid="stMarkdownContainer"] { line-height: 1.5; letter-spacing: -.006em; }
.st-key-sections-page [data-testid="stMarkdownContainer"] p { margin: .28rem 0 .65rem; }
.st-key-sections-page [data-testid="stMarkdownContainer"] li { line-height: 1.52; margin: 0 0 .62rem; }
.st-key-sections-page .st-key-sections-quality,
.st-key-sections-page .st-key-sections-key-info,
.st-key-sections-page .st-key-sections-findings { height: 100%; }
.st-key-sections-page .st-key-sections-key-info [data-testid="stVerticalBlockBorderWrapper"],
.st-key-sections-page .st-key-sections-findings [data-testid="stVerticalBlockBorderWrapper"] { height: 100%; }
.st-key-sections-page .st-key-sections-findings [data-testid="stMarkdownContainer"] ul { padding-left: 1.25rem; }
.st-key-sections-page [class*="st-key-section-summary-"] [data-testid="stMarkdownContainer"] { line-height: 1.58; }
.st-key-sections-page [data-testid="stHorizontalBlock"] { align-items: stretch; }
/* More even reading rhythm inside the research workspace */
.stTabs [data-baseweb="tab-panel"] [data-testid="stMarkdownContainer"] p,
.stTabs [data-baseweb="tab-panel"] [data-testid="stMarkdownContainer"] li {
  line-height: 1.58; letter-spacing: -.008em;
}
.stTabs [data-baseweb="tab-panel"] [data-testid="stHeading"] h1,
.stTabs [data-baseweb="tab-panel"] [data-testid="stHeading"] h2,
.stTabs [data-baseweb="tab-panel"] [data-testid="stHeading"] h3,
.stTabs [data-baseweb="tab-panel"] [data-testid="stHeading"] h4 {
  line-height: 1.24; letter-spacing: -.026em; margin-bottom: .35rem;
}
.stTabs [data-baseweb="tab-panel"] [data-testid="stCaptionContainer"] p {
  line-height: 1.45; letter-spacing: -.004em;
}
.st-key-comparison-paper-download [data-testid="stDownloadButton"] { width: 100%; margin: 0; }
.st-key-comparison-paper-download [data-testid="stDownloadButton"] button { height: 2.7rem; font-size: .95rem; }
@media (max-width: 760px) {
  .st-key-insights-page { max-width: none; }
  .st-key-insights-page [data-testid="stMetric"] { min-height: 96px; }
}
@media (max-width: 1000px) {
  .block-container { padding: 1rem 1rem 2.5rem 1rem; }
  .pa-band .pa-pills { justify-content: flex-start; }
}

/* ================= Responsive & cross-browser layer =================
   Phones (iOS Safari, Android Chrome/Firefox/Samsung), tablets, laptops and wide monitors on Windows, macOS, Linux/Ubuntu.
   Breakpoints: 1000px tablet-landscape, 900px tablet, 640px phone, 400px small phone. */
html { -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
body { -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; text-rendering: optimizeLegibility; overflow-x: hidden; }
* { -webkit-tap-highlight-color: transparent; }
button, [role="tab"], [role="button"], label, select, summary { touch-action: manipulation; }
:focus-visible { outline: 2px solid var(--pa-accent); outline-offset: 2px; }
[data-testid="stColumn"] { min-width: 0; }
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"], [data-testid="stMetricValue"], .pa-kpi, .pa-feature { overflow-wrap: break-word; }
[data-testid="stMarkdownContainer"] table { display: block; max-width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }
[data-testid="stDataFrame"], [data-testid="stImage"] img, .js-plotly-plot, .plotly, .plot-container { max-width: 100% !important; }
[data-testid="stFileUploaderDropzone"] { flex-wrap: wrap; gap: .6rem; }

/* wide monitors: use the room, but keep lines readable */
@media (min-width: 1800px) { .block-container { max-width: 1560px; } }

/* iOS Safari ignores fixed backgrounds and repaints them badly; keep the mesh but let it scroll */
@media (max-width: 1000px), (hover: none) {
  html, body, .stApp, [data-testid="stApp"], [data-testid="stAppViewContainer"] { background-attachment: scroll !important; }
}

/* browsers without backdrop-filter get solid cards instead of unreadable see-through ones */
@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stMetric"], [data-testid="stExpander"],
  .pa-feature, .pa-kpi, .pa-band, .pa-hero, .stTabs [data-baseweb="tab-list"],
  :is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) { background: var(--pa-glass-strong) !important; }
}

/* tablet: rows with three or more columns wrap two-up instead of squeezing */
@media (max-width: 900px) {
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) { flex-wrap: wrap !important; row-gap: .75rem; }
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) > [data-testid="stColumn"] {
    flex: 1 1 calc(50% - 1rem) !important; min-width: min(100%, 260px) !important; width: auto !important;
  }
  .pa-hero h1, .pa-xl h1 { font-size: clamp(1.8rem, 6.5vw, 2.4rem) !important; }
}

/* phone: everything stacks, comfortable side padding that respects notches and rounded corners */
@media (max-width: 640px) {
  .block-container {
    padding: .6rem max(.85rem, env(safe-area-inset-right)) calc(2rem + env(safe-area-inset-bottom)) max(.85rem, env(safe-area-inset-left)) !important;
  }
  [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; row-gap: .6rem; }
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { flex: 1 1 100% !important; min-width: 100% !important; width: 100% !important; }
  .pa-kpis { grid-template-columns: 1fr 1fr; gap: .7rem; }
  .pa-kpi-num { font-size: 1.8rem; }
  .pa-hero h1, .pa-xl h1 { font-size: clamp(1.55rem, 8vw, 2rem) !important; }
  .st-key-hero-xl, .pa-hero, .pa-band { padding: 1.1rem !important; border-radius: 1.25rem; }
  .pa-band h2 { font-size: 1.25rem; }
  .pa-privacy-list span, .pa-pills span { font-size: .78rem; padding: .4rem .8rem; }
  .stTabs [data-baseweb="tab-list"] {
    margin: .3rem .25rem 1.1rem; max-width: calc(100% - .5rem);
    -webkit-overflow-scrolling: touch; scroll-snap-type: x proximity;
  }
  .stTabs [data-baseweb="tab"] { padding: 0 .95rem; height: 2.6rem; font-size: .85rem; scroll-snap-align: center; }
  .modebar { display: none !important; }
  /* frosted blur is expensive on phones: swap it for a solid card */
  [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stMetric"], [data-testid="stExpander"],
  .pa-feature, .pa-kpi, .pa-band, .pa-hero, .stTabs [data-baseweb="tab-list"],
  :is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) {
    -webkit-backdrop-filter: none !important; backdrop-filter: none !important; background: var(--pa-glass-strong) !important;
  }
}
@media (max-width: 400px) {
  .pa-kpis { grid-template-columns: 1fr; }
  .stTabs [data-baseweb="tab"] { padding: 0 .8rem; font-size: .8rem; }
}

/* touch screens: 44px targets, and 16px inputs so iOS does not zoom in when you tap a field */
@media (pointer: coarse) {
  .stButton > button, .stDownloadButton > button, [data-testid^="stBaseButton"], .stTabs [data-baseweb="tab"],
  :is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) button { min-height: 44px !important; }
  .stSelectbox [data-baseweb="select"] > div, .stTextInput input, .stTextArea textarea, .stNumberInput input { min-height: 44px; }
  input, textarea, select { font-size: 16px !important; }
  [data-testid="stRadio"] label[data-baseweb="radio"] { min-height: 40px; }
}

/* landscape phones: less vertical padding */
@media (max-height: 480px) and (orientation: landscape) { .block-container { padding-top: .4rem !important; } }
/* ================= Readable & roomy layer (v5) =================
   Goals: no small or pale text anywhere, generous spacing in every column, softer dashboard cards (reference video). */
html { font-size: 17px; }
body, [data-testid="stApp"] { color: var(--pa-hero-ink); }
p, li, [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li { font-size: 1rem; line-height: 1.65; }

/* captions, helper text and labels: full-strength colour, never below 15px */
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, [data-testid="stCaptionContainer"] span,
.stTabs [data-baseweb="tab-panel"] [data-testid="stCaptionContainer"] p {
  font-size: .94rem !important; line-height: 1.55 !important; color: var(--pa-muted) !important; opacity: 1 !important;
}
[data-testid="stCaptionContainer"]:has([data-testid="stTooltipIcon"]) p { font-size: .9rem !important; font-weight: 700; color: var(--pa-hero-ink) !important; }
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label, .stRadio label p {
  font-size: .98rem !important; font-weight: 600 !important; color: var(--pa-hero-ink) !important; opacity: 1 !important;
}
input::placeholder, textarea::placeholder { color: var(--pa-muted) !important; opacity: 1 !important; font-size: .98rem; }
.stTextInput input, .stTextArea textarea, .stNumberInput input, .stSelectbox [data-baseweb="select"] * { font-size: 1rem; color: var(--pa-hero-ink); }
[data-testid="stFileUploaderDropzoneInstructions"] span, [data-testid="stFileUploaderDropzoneInstructions"] small,
[data-testid="stFileUploaderDropzone"] small, [data-testid="stFileUploaderFile"] span { font-size: .98rem !important; color: var(--pa-muted) !important; opacity: 1 !important; }
[data-testid="stAlert"] p, [data-testid="stAlert"] { font-size: 1rem; }
[data-testid="stExpander"] summary p { font-size: 1rem; font-weight: 600; }
[data-testid="stChatMessage"] p { font-size: 1rem; }
[data-testid="stCode"] code, [data-testid="stCode"] pre { font-size: .95rem !important; }
/* badges (chips) */
[data-testid="stMarkdownContainer"] span[class*="adge"], [data-testid="stMarkdownContainer"] [data-testid="stBadge"] { font-size: .9rem !important; font-weight: 600; }

/* metrics */
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p { font-size: .86rem !important; font-weight: 700 !important; color: var(--pa-muted) !important; letter-spacing: .03em; }
[data-testid="stMetricValue"] { font-size: 2rem !important; }
[data-testid="stMetricDelta"] { font-size: .92rem !important; }

/* our own pieces: raise every small size */
.pa-eyebrow { font-size: .8rem; padding: .28rem .85rem; }
.pa-pill { font-size: .88rem; padding: .32rem .85rem; }
.pa-top-pill { font-size: .9rem; height: 2.3rem; }
.pa-band p, .pa-hero p { font-size: 1.02rem; opacity: 1; }
.pa-band h2 { font-size: 1.7rem; }
.pa-card p { font-size: 1rem; opacity: 1; }
.pa-kicker { font-size: .86rem; }
.pa-step p, .pa-feature p { font-size: 1rem; }
.pa-trust span { font-size: .95rem; opacity: 1; }
.pa-xl p { font-size: 1.12rem; opacity: 1; }
.pa-privacy p { font-size: 1.02rem; opacity: 1; }
.pa-privacy-list span { font-size: .95rem; }
.pa-footer { font-size: .92rem; }
.pa-kpi-tag { font-size: .82rem; padding: .22rem .7rem; }
.pa-kpi-label { font-size: 1rem; color: var(--pa-muted); font-weight: 600; }
.pa-kpi.hot .pa-kpi-label { color: #fff; }
.pa-kpi-num { font-size: 2.5rem; }

/* buttons, tabs, segmented radios */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button, [data-testid="stPopover"] button {
  font-size: .95rem; height: 2.7rem; min-height: 2.7rem; padding: 0 1.1rem;
}
.stButton > button:not([kind="primary"]), [data-testid="stPopover"] > button { border: 1.5px solid var(--pa-pill-border); color: var(--pa-hero-ink); }
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) button { height: 2.7rem !important; min-height: 2.7rem !important; font-size: .95rem !important; }
.stTabs [data-baseweb="tab-list"] { padding: .38rem; margin: .5rem .4rem 1.6rem; }
.stTabs [data-baseweb="tab"] { height: 2.8rem; padding: 0 1.5rem; font-size: 1rem; color: var(--pa-muted); }
.stTabs [data-baseweb="tab"] p { font-size: 1rem; }
[data-testid="stRadio"] label[data-baseweb="radio"] { padding: .45rem 1.1rem; }
[data-testid="stRadio"] label[data-baseweb="radio"] p { font-size: .96rem; }
.stSelectbox [data-baseweb="select"] > div, .stTextInput input { min-height: 2.8rem; }

/* roomy spacing: every column and card */
.block-container { padding-top: 1.25rem; padding-bottom: 4rem; }
[data-testid="stVerticalBlock"] { gap: 1.15rem; }
[data-testid="stHorizontalBlock"] { gap: 1.5rem; }
[data-testid="stVerticalBlockBorderWrapper"] { padding: 1.5rem 1.65rem !important; border-radius: 26px !important; }
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] { padding: 1.2rem 1.3rem !important; border-radius: 20px !important; }
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"] { gap: .9rem; }
[data-testid="stMarkdownContainer"] h5, .stTabs [data-testid="stMarkdownContainer"] h5 { font-size: 1.2rem; margin-bottom: .5rem !important; }
.stTabs [data-testid="stMarkdownContainer"] li { margin: .35rem 0; }
.stTabs [data-testid="stMarkdownContainer"] p { margin-bottom: .6rem; }
.pa-kpis { gap: 1.4rem; margin-bottom: 1.6rem; }
.pa-kpi { padding: 1.4rem 1.5rem 1.45rem; border-radius: 26px; }
.pa-band { padding: 1.5rem 1.9rem; margin-bottom: 1.5rem; border-radius: 26px; }
:is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) { padding: .85rem 1.4rem !important; margin-bottom: 1.5rem !important; border-radius: 999px !important; }
.st-key-sections-page > [data-testid="stVerticalBlock"], .st-key-insights-page > [data-testid="stVerticalBlock"] { gap: 1.4rem; }
.st-key-summary-controls, .st-key-summary-content { margin-bottom: 1.25rem; }
.stTabs [data-baseweb="tab-panel"] { padding-top: .5rem; }
.pa-features { gap: 1.5rem; }
.pa-step { padding: 1.7rem 1.9rem; }

/* badges (chips) set their size inline, so !important is needed */
.stMarkdownBadge { font-size: .92rem !important; font-weight: 600 !important; padding: .22rem .7rem !important; border-radius: 10px !important; line-height: 1.5; }

/* tabs in newer Streamlit (react-aria DOM): same pill bar as above, the active tab is filled */
[role="tablist"] {
  display: inline-flex; max-width: 100%; gap: .2rem; padding: .4rem; margin: .5rem .4rem 1.6rem; border-bottom: 0 !important;
  background: var(--pa-glass); border: 1px solid var(--pa-glass-border); border-radius: 999px; overflow-x: auto; scrollbar-width: none;
  box-shadow: 0 0 0 4px var(--pa-soft), 0 0 0 5px var(--pa-pill-border), var(--pa-shadow);
}
[role="tablist"]::-webkit-scrollbar { display: none; }
[role="tab"] {
  height: 2.8rem; padding: 0 1.5rem; border: 0 !important; border-radius: 999px !important; background: transparent;
  color: var(--pa-muted); font-weight: 600; white-space: nowrap; transition: background .25s ease, color .25s ease;
}
[role="tab"] p { font-size: 1rem !important; margin: 0 !important; color: inherit !important; font-weight: 600; }
[role="tab"]:hover { background: var(--pa-soft); color: var(--pa-hero-ink); }
[role="tab"][aria-selected="true"] { color: var(--pa-button-ink) !important; background: transparent !important; }
[role="tab"][aria-selected="true"] p { color: var(--pa-button-ink) !important; }
.react-aria-SelectionIndicator { display: none !important; }

/* columns stay in one row on desktop (a wider gap must not push the last column onto a new line) */
@media (min-width: 901px) { [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; } }
/* cards grow with their content (the old equal-height rules clipped text once the type got bigger) */
.st-key-sections-page, .st-key-insights-page { max-width: none; }
.st-key-sections-page .st-key-sections-quality, .st-key-sections-page .st-key-sections-key-info, .st-key-sections-page .st-key-sections-findings,
.st-key-sections-page [data-testid="stVerticalBlockBorderWrapper"], .st-key-insights-page [data-testid="stVerticalBlockBorderWrapper"] {
  height: auto !important; overflow: visible !important;
}
.st-key-insights-page [data-testid="stMetric"] { min-height: 120px; }

iframe[title="st.iframe"], iframe[title*="components"] { margin-top: .5rem; }
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMarkdownContainer"] strong { font-weight: 700; }
.st-key-summary-content [data-testid="stVerticalBlock"], [class*="st-key-brief_"] [data-testid="stVerticalBlock"] { gap: 1.1rem; }

/* ===== Water-flow tab switch =====
   One liquid pill glides under the active tab with a springy overshoot, and squishes on every switch.
   Tabs share the width equally so the pill can be positioned from the tab's number alone (no JavaScript). */
[role="tablist"] {
  --n: 6; --i: 0; display: grid !important; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 0 !important;
  position: relative; isolation: isolate; width: 100%; overflow: hidden; padding: .4rem;
}
[role="tablist"]:not(:has([role="tab"]:nth-child(6))) { --n: 5; }
[role="tablist"]:has([role="tab"]:nth-child(7)) { --n: 7; }
[role="tablist"] [role="tab"] { position: relative; z-index: 1; justify-content: center; padding: 0 .6rem; background: transparent !important; }
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display: none !important; }
[role="tablist"]::before {
  content: ""; position: absolute; z-index: 0; top: .4rem; bottom: .4rem; border-radius: 999px; pointer-events: none;
  left: calc(.4rem + var(--i) * (100% - .8rem) / var(--n)); width: calc((100% - .8rem) / var(--n));
  background: linear-gradient(135deg, var(--pa-hot-from), var(--pa-hot-to));
  box-shadow: 0 10px 22px rgba(23,48,74,.30), inset 0 1px 0 rgba(255,255,255,.28);
  transition: left .65s cubic-bezier(.34, 1.5, .5, 1), width .65s cubic-bezier(.34, 1.5, .5, 1);
}
[role="tablist"]:has([role="tab"]:nth-child(1)[aria-selected="true"]) { --i: 0; }
[role="tablist"]:has([role="tab"]:nth-child(2)[aria-selected="true"]) { --i: 1; }
[role="tablist"]:has([role="tab"]:nth-child(3)[aria-selected="true"]) { --i: 2; }
[role="tablist"]:has([role="tab"]:nth-child(4)[aria-selected="true"]) { --i: 3; }
[role="tablist"]:has([role="tab"]:nth-child(5)[aria-selected="true"]) { --i: 4; }
[role="tablist"]:has([role="tab"]:nth-child(6)[aria-selected="true"]) { --i: 5; }
[role="tablist"]:has([role="tab"]:nth-child(7)[aria-selected="true"]) { --i: 6; }
/* a different animation name per tab restarts the squish every time the active tab changes */
[role="tablist"]:has([role="tab"]:nth-child(1)[aria-selected="true"])::before { animation: pa-squish-a .75s ease-out; }
[role="tablist"]:has([role="tab"]:nth-child(2)[aria-selected="true"])::before { animation: pa-squish-b .75s ease-out; }
[role="tablist"]:has([role="tab"]:nth-child(3)[aria-selected="true"])::before { animation: pa-squish-a .75s ease-out; }
[role="tablist"]:has([role="tab"]:nth-child(4)[aria-selected="true"])::before { animation: pa-squish-b .75s ease-out; }
[role="tablist"]:has([role="tab"]:nth-child(5)[aria-selected="true"])::before { animation: pa-squish-a .75s ease-out; }
[role="tablist"]:has([role="tab"]:nth-child(6)[aria-selected="true"])::before { animation: pa-squish-b .75s ease-out; }
[role="tablist"]:has([role="tab"]:nth-child(7)[aria-selected="true"])::before { animation: pa-squish-a .75s ease-out; }
@keyframes pa-squish-a { 0% { transform: scale(1.22, .82); } 35% { transform: scale(.93, 1.1); } 65% { transform: scale(1.04, .97); } 100% { transform: scale(1); } }
@keyframes pa-squish-b { 0% { transform: scale(1.22, .82); } 35% { transform: scale(.93, 1.1); } 65% { transform: scale(1.04, .97); } 100% { transform: scale(1); } }
/* the page content below flows in like a wave */
[role="tabpanel"] { animation: pa-flow-in .6s cubic-bezier(.22, 1, .36, 1); }
@keyframes pa-flow-in { from { opacity: 0; transform: translateY(18px) scale(.995); filter: blur(3px); } to { opacity: 1; transform: none; filter: none; } }
@media (prefers-reduced-motion: reduce) {
  [role="tablist"]::before { animation: none !important; transition: none; }
  [role="tabpanel"] { animation: none; }
}

/* empty state: shown in tabs that need one paper while "All papers" is selected */
.pa-empty { text-align: center; padding: 1.2rem 1rem .4rem; }
.pa-empty-ico { width: 72px; height: 72px; margin: 0 auto 1.1rem; border-radius: 24px; display: flex; align-items: center; justify-content: center;
  font-size: 2.1rem; background: linear-gradient(135deg, var(--pa-hot-from), var(--pa-hot-to)); box-shadow: 0 12px 24px rgba(23,48,74,.25); }
.pa-empty h3 { margin: 0 0 .6rem; font-size: 1.75rem; padding: 0; color: var(--pa-hero-ink); }
.pa-empty p { margin: 0 auto 1.4rem; max-width: 640px; font-size: 1.08rem; color: var(--pa-muted); line-height: 1.6; }
.pa-empty-label { display: inline-block; margin: .2rem 0 .3rem; padding: .35rem 1rem; border-radius: 999px; font-size: .9rem; font-weight: 700;
  letter-spacing: .06em; text-transform: uppercase; background: var(--pa-soft); border: 1px solid var(--pa-pill-border); color: var(--pa-hero-ink); }
[class*="st-key-pick-"] .stButton > button { height: 3.1rem; font-size: 1rem; font-weight: 600; justify-content: flex-start; padding: 0 1.3rem; }
[class*="st-key-pick-"] [data-testid="stCaptionContainer"] { text-align: center; }

/* feedback row */
[class*="st-key-feedback-"] {
  background: var(--pa-soft); border: 1px solid var(--pa-pill-border); border-radius: 20px; padding: .8rem 1.15rem; margin-top: .9rem;
}
[class*="st-key-feedback-"] [data-testid="stHorizontalBlock"] { gap: .8rem; }
[class*="st-key-feedback-"] [data-testid="stMarkdownContainer"] p { margin: 0; font-size: 1rem; color: var(--pa-hero-ink); }
[class*="st-key-feedback-"] .stButton > button { height: 2.7rem; font-size: .95rem; }
[class*="st-key-feedback-"] .stButton > button[kind="secondary"] { background: var(--pa-surface); }

/* charts card */
.st-key-visual-analytics .js-plotly-plot, .st-key-visual-analytics .plotly { border-radius: 18px; }
.st-key-visual-analytics [data-testid="stPlotlyChart"] { background: var(--pa-surface); border-radius: 20px; padding: .6rem; border: 1px solid var(--pa-border); }
iframe[title="st.iframe"], iframe[title*="components"] { border: 0; }

@media (max-width: 640px) {
  html { font-size: 16px; }
  [data-testid="stVerticalBlockBorderWrapper"] { padding: 1.1rem 1.1rem !important; }
  :is(.st-key-topbar, .st-key-topbar-welcome, .st-key-topbar-error) { border-radius: 22px !important; }
}

/* ===== Phones: the tabs sit in two rows of three so every label is readable and nothing overlaps ===== */
@media (max-width: 760px) {
  [role="tablist"] {
    --c: 0; --r: 0; grid-auto-flow: row; grid-template-columns: repeat(3, minmax(0, 1fr)); height: auto !important;
    margin: .5rem .3rem 1.2rem !important; max-width: calc(100% - .6rem); border-radius: 1.6rem;
  }
  [role="tablist"] [role="tab"] { height: 2.8rem; padding: 0 .2rem !important; min-width: 0; }
  [role="tablist"] [role="tab"] p { font-size: .86rem !important; }
  [role="tablist"]::before {
    left: calc(.4rem + var(--c) * (100% - .8rem) / 3); width: calc((100% - .8rem) / 3);
    top: calc(.4rem + var(--r) * (100% - .8rem) / 2); bottom: auto; height: calc((100% - .8rem) / 2);
    transition: left .5s cubic-bezier(.34, 1.4, .5, 1), top .5s cubic-bezier(.34, 1.4, .5, 1);
  }
  [role="tablist"]:has([role="tab"]:nth-child(2)[aria-selected="true"]) { --c: 1; }
  [role="tablist"]:has([role="tab"]:nth-child(3)[aria-selected="true"]) { --c: 2; }
  [role="tablist"]:has([role="tab"]:nth-child(4)[aria-selected="true"]) { --r: 1; }
  [role="tablist"]:has([role="tab"]:nth-child(5)[aria-selected="true"]) { --c: 1; --r: 1; }
  [role="tablist"]:has([role="tab"]:nth-child(6)[aria-selected="true"]) { --c: 2; --r: 1; }
}
@media (max-width: 360px) { [role="tablist"] [role="tab"] p { font-size: .78rem !important; } }
@media (max-width: 760px) and (prefers-reduced-motion: reduce) { [role="tablist"]::before { transition: none; } }

/* Responsive layout refinements: prevent cramped columns and horizontal overflow. */
@media (max-width: 900px) {
  .block-container { padding: 1rem 1.1rem 2.5rem !important; }
  [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: .8rem !important; }
  [data-testid="column"] { min-width: min(100%, 260px) !important; flex: 1 1 260px !important; }
  [data-testid="stDataFrame"], [data-testid="stTable"] { max-width: 100%; overflow-x: auto !important; }
  .pa-hero, .pa-band { padding: 1rem 1.1rem; }
}
@media (max-width: 640px) {
  .block-container { padding: .65rem .75rem 2rem !important; }
  h1 { font-size: 1.65rem !important; }
  h2 { font-size: 1.4rem !important; }
  h3 { font-size: 1.2rem !important; }
  [data-testid="column"] { min-width: 100% !important; flex: 1 1 100% !important; }
  [role="tablist"] { gap: .2rem; overflow-x: auto !important; flex-wrap: nowrap !important; }
  [role="tab"] { flex: 0 0 auto !important; }
  [role="tablist"] [role="tab"] p { font-size: .82rem !important; }
  .pa-pills { justify-content: flex-start; max-width: 100%; }
  .stButton > button, .stDownloadButton > button { min-height: 2.8rem; white-space: normal; }
  [data-testid="stMetric"] { padding: .65rem .75rem; }
  [data-testid="stPlotlyChart"], [data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"] { max-width: 100%; overflow-x: auto; }
}
@media (max-width: 380px) {
  .block-container { padding-left: .55rem !important; padding-right: .55rem !important; }
  .pa-hero, .pa-band { border-radius: 12px; padding: .85rem; }
  [role="tablist"] [role="tab"] p { font-size: .76rem !important; }
}

"""


def _vars(palette: dict) -> str:
    return "".join(f"--pa-{k.replace('_', '-')}:{v};" for k, v in palette.items())


def _fall_css(blocks: int = 14, step_ms: int = 70) -> str:
    """Waterfall: block n of the opened tab starts n * step_ms later. Generated so the delays stay in one place."""
    base = '.stTabs [data-baseweb="tab-panel"]:not([hidden]) '
    out = []
    for wrapper in ("> [data-testid=\"stVerticalBlock\"]", "> div > [data-testid=\"stVerticalBlock\"]"):
        out.append(f"{base}{wrapper} > * {{ animation: pa-fall .75s cubic-bezier(.22, 1, .36, 1) both; "
                   f"transform-origin: top center; }}")
        out += [f"{base}{wrapper} > *:nth-child({n}) {{ animation-delay: {(n - 1) * step_ms}ms; }}"
                for n in range(2, blocks + 1)]
        out.append(f"{base}{wrapper} > *:nth-child(n+{blocks + 1}) {{ animation-delay: {(blocks - 1) * step_ms}ms; }}")
    out.append("@media (max-width: 640px), (pointer: coarse) { " + " ".join(
        f"{base}{w} > * {{ animation-name: pa-fall-lite; animation-duration: .45s; }}"
        for w in ("> [data-testid=\"stVerticalBlock\"]", "> div > [data-testid=\"stVerticalBlock\"]")) + " }")
    out.append("@media (prefers-reduced-motion: reduce) { " + " ".join(
        f"{base}{w} > * {{ animation: none !important; }}"
        for w in ("> [data-testid=\"stVerticalBlock\"]", "> div > [data-testid=\"stVerticalBlock\"]")) + " }")
    return "\n".join(out)


def build_css(mode=None) -> str:
    """CSS for custom elements. mode: 'light' / 'dark' pins the palette, None follows the system."""
    parts = [f":root{{{_vars(LIGHT)}}}",
             f"@media (prefers-color-scheme: dark){{:root{{{_vars(DARK)}}}}}"]
    if mode in ("light", "dark"):                         # explicit theme wins over the media query
        parts.append(f":root:root{{{_vars(DARK if mode == 'dark' else LIGHT)}}}")
    from ui.logos import active_svg, css_url
    parts.append(f".pa-logo{{background-image:{css_url(active_svg())}}}")
    return "<style>" + "\n".join(parts) + _RULES + "\n" + _fall_css() + "</style>"


def light_only(config_path) -> bool:
    """True when the app's config defines no [theme.dark] section, i.e. the app is always light."""
    try:
        import tomllib
        from pathlib import Path
        theme = tomllib.loads(Path(config_path).read_text(encoding="utf-8")).get("theme", {})
    except Exception:
        return False
    return "dark" not in theme
