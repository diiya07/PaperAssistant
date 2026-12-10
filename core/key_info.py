"""Rule-based key information extraction (regex + keyword scoring).

Covers machine-learning papers (datasets, models, accuracy/F1/BLEU...), clinical and social-science papers
(sample size, study type, p-values, hazard/odds ratios, Cronbach's alpha, R2), reviews and theory papers.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional, Tuple

from core.preprocess import split_sentences, unwrap
from core.sections import Sections


@dataclass
class KeyInfo:
    title: Optional[str] = None
    authors: List[str] = field(default_factory=list)
    year: Optional[int] = None
    problem: Optional[str] = None
    datasets: List[str] = field(default_factory=list)
    models: List[str] = field(default_factory=list)
    metrics: List[str] = field(default_factory=list)
    metric_values: List[Tuple[str, str]] = field(default_factory=list)
    findings: List[str] = field(default_factory=list)
    sample: Optional[str] = None
    study_type: Optional[str] = None


# ---------------------------------------------------------------- names, titles
_UP = "A-Z\u00c0-\u00d6\u00d8-\u00de\u0100-\u017d"
_W = r"(?:[^\W\d_]|['\u2019.\-])"
_NAME = re.compile(rf"^[{_UP}]{_W}+(?:\s+[{_UP}]{_W}+){{1,3}}$")
_BAD_TITLE = re.compile(r"(?i)(^untitled|microsoft word|\.docx?$|\.pdf$|^arxiv|^doi|^journal|^proceedings)")
_NOT_TITLE = re.compile(r"(?i)^(arxiv|issn|doi|vol\.|volume|proceedings|journal|published|received|accepted|copyright|"
                        r"preprint|ieee|acm|springer|elsevier|\u00a9|a thesis|thesis|dissertation|submitted|in partial|"
                        r"by$|available online|abstract|resumen|resumo)")
_ORG = re.compile(r"(?i)\b(university|institute|department|school|college|laborator\w*|laboratoire|technology|engineering|"
                  r"science|research|cent(?:er|re)|inc|ltd|abstract|faculty|email|corresponding|division|hospital|"
                  r"academy|ministry|society|association|corporation|company|facultad|universidad|departamento|"
                  r"instituto|escuela|laboratorio|universit[e\u00e9]|facult[e\u00e9]|d[e\u00e9]partement|institut|"
                  r"universit[a\u00e4]t|fakult[a\u00e4]t|universidade|faculdade|lab)\b")
_ORG_STRONG = re.compile(r"(?i)\b(university|institute|department|laborator\w*|laboratoire|faculty|college|hospital|"
                         r"facultad|universidad|departamento|instituto|universit[e\u00e9]|facult[e\u00e9]|"
                         r"d[e\u00e9]partement|institut|universit[a\u00e4]t|fakult[a\u00e4]t|universidade|faculdade)\b")
_ORG_WEAK = re.compile(r"(?i)^(school|centre|center|division|academy|society|association|ministry|lab|research|"
                       r"technology|engineering|science)\b")
_NOT_NAME_WORDS = re.compile(r"(?i)\b(working|paper|no\.|member|student|senior|fellow|ieee|acm|professor|prof\.|dr\.|"
                             r"corresponding|author|editor|email|report|preprint|vol\.|volume|issue|technical|research|"
                             r"journal|review|series|number)\b")
_SEPARATORS = re.compile(r",|\band\b|\by\b|\bet\b|\bund\b|\be\b|&|\u00b7|;")


def _is_affiliation(line: str) -> bool:
    return bool(_ORG_STRONG.search(line) or _ORG_WEAK.match(line))


def _run_on_names(line: str) -> List[str]:
    """'Wei Chen Laura Garcia Omar Haddad' (no separators) -> pairs of capitalised words."""
    words = line.split()
    if (len(words) in (4, 6, 8) and not any(c in line for c in ",;&@") and not any(ch.isdigit() for ch in line)
            and all(w[:1].isupper() for w in words) and not _ORG.search(line)):
        return [" ".join(words[i:i + 2]) for i in range(0, len(words), 2)]
    return []


def _looks_like_authors(line: str) -> bool:
    if _run_on_names(line):
        return True
    parts = [p.strip() for p in _SEPARATORS.split(re.sub(r"[\d*\u2020\u2021]+", "", line)) if p.strip()]
    parts = [p for p in parts if not _NOT_NAME_WORDS.search(p) and p != "IEEE"]
    return bool(parts) and all(_NAME.match(p) for p in parts)


def _title(lines: List[str], meta: Optional[str]) -> Optional[str]:
    if meta and 8 <= len(meta) <= 200 and not _BAD_TITLE.search(meta):
        return meta
    cands = [ln for ln in lines if ln.strip()][:12]
    for i, ln in enumerate(cands):
        n = len(ln.split())
        if 3 <= n <= 25 and not _NOT_TITLE.match(ln) and "@" not in ln and not _is_affiliation(ln):
            parts = [ln]
            for nxt in cands[i + 1: i + 3]:
                if (len(parts) < 3 and not ln.endswith(".") and len(nxt) <= 100 and "," not in nxt
                        and "@" not in nxt and not _looks_like_authors(nxt) and not _ORG.search(nxt)
                        and not _NOT_TITLE.match(nxt) and not any(c.isdigit() for c in nxt)):
                    parts.append(nxt)
                else:
                    break
            return " ".join(parts)[:200]
    return None


def _authors(lines: List[str], title: Optional[str]) -> List[str]:
    out: List[str] = []
    started = title is None
    for ln in [x for x in lines if x.strip()][:14]:
        if not started:
            if title and ln in title:
                started = True
            continue
        if ln.lower().startswith(("abstract", "resumen", "resumo", "resum")):
            break                                              # the abstract ends the title block
        if _ORG.search(ln):
            continue                                           # affiliation line: skip, authors may follow
        cleaned = re.sub(r"[\d*\u2020\u2021\u00b9\u00b2\u00b3\u2217]+", "", ln)
        cleaned = re.sub(r",\s*[a-h]\b", ",", cleaned)          # affiliation letters: "Sana Iqbal,a Pedro..."
        cleaned = re.sub(r"\s[a-h]\s*$", "", cleaned)
        names = _run_on_names(cleaned.strip())
        for part in names or [p.strip() for p in _SEPARATORS.split(cleaned)]:
            if _NAME.match(part) and not _NOT_NAME_WORDS.search(part) and part not in out:
                out.append(part)
    return out[:8]


def _year(front: str) -> Optional[int]:
    limit = date.today().year + 1
    years = [int(y) for y in re.findall(r"\b(19[89]\d|20\d\d)\b", front) if int(y) <= limit]
    return max(years) if years else None


def _top(counter: Counter, n: int = 8) -> List[str]:
    return [k for k, _ in counter.most_common(n)]


# ---------------------------------------------------------------- datasets
KNOWN_DATASETS = re.compile(
    r"(?<![\w-])(MNIST|Fashion-MNIST|CIFAR-?10{1,2}|ImageNet|MS COCO|COCO|Pascal VOC|SQuAD|SuperGLUE|GLUE|"
    r"IMDb|IMDB|WikiText(?:-\d+)?|Penn Treebank|CoNLL-?\d*|MovieLens|KITTI|Cityscapes|LibriSpeech|"
    r"PlantVillage|CelebA|Iris|Titanic|UCI|ChestX-ray14|ISIC|PubMed|XSum|CNN/DailyMail|Gigaword|MultiNews|"
    r"TriviaQA|HotpotQA|Natural Questions|MS MARCO)(?![\w-])")
_ARXIV_DATASET = re.compile(r"\barXiv\s+(?:dataset|corpus|benchmark)", re.I)
_DS_GENERIC = re.compile(r"\b((?:[A-Z][\w\-]*\s){0,3}[A-Z][\w\-]*)\s+(?:dataset|data set|corpus|benchmark)s?\b")
_DS_NAMED = re.compile(r"\b(?:dataset|corpus)\s+(?:called|named|known as)\s+[\"\u201c]?"
                       r"([A-Z][\w\-]+(?:\s[A-Z][\w\-]+){0,2})")
_DS_STOP = {"The", "This", "That", "Our", "Their", "These", "Those", "A", "An", "In", "On", "Of", "For", "We",
            "Training", "Testing", "Test", "Validation", "Proposed", "Public", "Benchmark", "Dataset", "Data",
            "Large", "Small", "Same", "Each", "Both", "Another", "Following", "Used", "Standard", "Existing",
            "Custom", "Collected", "New", "Final", "Original", "Full", "Entire", "Real", "Synthetic",
            "Experimental", "Evaluation", "Using", "With", "And", "Or"}


def _datasets(text: str) -> List[str]:
    found: Counter = Counter()
    seen = set()
    for m in KNOWN_DATASETS.finditer(text):
        found[m.group(1)] += 1
    if _ARXIV_DATASET.search(text):
        found["arXiv"] += len(_ARXIV_DATASET.findall(text))
    for rx in (_DS_GENERIC, _DS_NAMED):
        for m in rx.finditer(text):
            words = [w for w in m.group(1).split() if w not in _DS_STOP]
            if words:
                found[" ".join(words)] += 1
    out: List[str] = []
    for name, _ in found.most_common():
        key = name.lower()
        if key in seen or any(key in s or s in key for s in seen):
            continue
        seen.add(key)
        out.append(name)
    return out[:8]


# ---------------------------------------------------------------- models and methods
_MODEL = re.compile(
    r"(?<![\w-])(BERT|RoBERTa|DistilBERT|GPT-\d(?:\.\d)?|ResNet-?\d*|VGG-?\d*|DenseNet-?\d*|"
    r"EfficientNet(?:-B\d)?|MobileNet(?:V\d)?|Inception(?:-?v\d)?|AlexNet|U-Net|YOLO(?:v?\d+)?|ViT|CNN|RNN|"
    r"BiLSTM|LSTM|GRU|GAN|VAE|MLP|SVM|XGBoost|LightGBM|Random Forest|Decision Tree|Naive Bayes|"
    r"Logistic Regression|Linear Regression|k-NN|KNN|K-Means|Gradient Boosting|Transformer|TextRank|"
    r"TF-IDF|LDA|T5|BART|LLaMA|PCA)(?![\w])")
# (pattern, display name): statistical / classical methods and optimisers, matched case-insensitively
_METHODS = [(re.compile(p, re.I), d) for p, d in [
    (r"\bANOVA\b", "ANOVA"), (r"\bt-?tests?\b", "t-test"), (r"\bchi-?square\b", "Chi-square"),
    (r"\bMann[- ]Whitney\b", "Mann-Whitney"), (r"\bWilcoxon\b", "Wilcoxon"), (r"\bPearson\b", "Pearson correlation"),
    (r"\bSpearman\b", "Spearman correlation"), (r"\bKaplan[- ]Meier\b", "Kaplan-Meier"),
    (r"\bCox (?:proportional hazards? )?(?:regression|model)\b", "Cox regression"),
    (r"\blogistic regression\b", "Logistic Regression"), (r"\blinear regression\b", "Linear Regression"),
    (r"\bregression analysis\b", "Regression analysis"), (r"\bstructural equation model", "SEM"),
    (r"\bthematic analysis\b", "Thematic analysis"), (r"\bgrounded theory\b", "Grounded theory"),
    (r"\bcontent analysis\b", "Content analysis"), (r"\bisolation forest\b", "Isolation Forest"),
    (r"\bautoencoders?\b", "Autoencoder"), (r"\bstochastic gradient descent\b|\bSGD\b", "SGD"),
    (r"\bAdamW?\b", "Adam"), (r"\bRMSprop\b", "RMSprop"),
    (r"\bdifference[- ]in[- ]differences?\b", "Difference-in-differences"),
    (r"\binstrumental variables?\b", "Instrumental variables"), (r"\bregression discontinuity\b", "Regression discontinuity"),
    (r"\bpropensity score\b", "Propensity score matching"), (r"\bfixed effects?\b", "Fixed effects"),
    (r"\brandom effects?\b", "Random effects"), (r"\bOLS\b", "OLS"), (r"\bGMM\b", "GMM"), (r"\bARIMA\b", "ARIMA"),
    (r"\bevent study\b", "Event study"), (r"\bMonte Carlo\b", "Monte Carlo simulation"),
    (r"\bsuccessive convex approximation\b", "Successive convex approximation"),
    (r"\bknowledge distillation\b|\bdistil(?:l|led|lation)\b", "Knowledge distillation"),
]]

# ---------------------------------------------------------------- metrics
_METRIC_NAMES = (r"(?:accuracy|precision|recall|F1(?:[- ]score)?|F-measure|AUC(?:-ROC)?|ROC-AUC|BLEU|"
                 r"ROUGE(?:-[12L])?|METEOR|RMSE|MAE|MSE|mAP|IoU|Dice|specificity|sensitivity|perplexity)")
_METRIC = re.compile(rf"\b({_METRIC_NAMES})\b", re.I)
_METRIC_VALUE = re.compile(
    rf"\b({_METRIC_NAMES})\b[^.\d]{{0,30}}?(\d{{1,3}}(?:\.\d+)?\s?%|0?\.\d+|\d{{1,3}}\.\d+)", re.I)
_UPPER = {"f1", "auc", "bleu", "rmse", "mae", "mse", "iou", "meteor"}


def _norm_metric(name: str) -> str:
    n = re.sub(r"\s+", " ", name.strip().lower())
    if re.fullmatch(r"f1(?:[- ]?score)?|f-?measure", n):
        return "F1"
    if re.fullmatch(r"auc(?:-roc)?|roc-auc", n):
        return "AUC"
    if n.startswith("rouge"):
        return n.upper()
    if n == "map":
        return "mAP"
    return n.upper() if n in _UPPER else n


# statistics common in clinical / social-science / experimental papers: (name, pattern, value formatter)
_STATS = [
    ("p-value", re.compile(r"\bp\s*([<>=\u2264\u2265])\s*(0?\.\d+)", re.I), lambda m: f"{m.group(1)} {m.group(2)}"),
    ("95% CI", re.compile(r"\b9[059]\s?%\s*(?:CI|confidence interval)[:\s]*(-?[\d.]+\s*(?:to|-|\u2013)\s*-?[\d.]+)", re.I),
     lambda m: m.group(1)),
    ("hazard ratio", re.compile(r"\bhazard ratio\b[^.\d]{0,25}?(\d+(?:\.\d+)?)", re.I), lambda m: m.group(1)),
    ("odds ratio", re.compile(r"\bodds ratio\b[^.\d]{0,25}?(\d+(?:\.\d+)?)", re.I), lambda m: m.group(1)),
    ("relative risk", re.compile(r"\b(?:relative|risk) (?:risk|ratio)\b[^.\d]{0,25}?(\d+(?:\.\d+)?)", re.I),
     lambda m: m.group(1)),
    ("Cronbach's alpha", re.compile(r"Cronbach(?:'s|\u2019s)?\s*(?:alpha|\u03b1)\s*(?:=|of|was|is)?\s*(0?\.\d+)", re.I),
     lambda m: m.group(1)),
    ("R2", re.compile(r"\bR2\b[^.\d]{0,12}?(0?\.\d+)"), lambda m: m.group(1)),
    ("correlation r", re.compile(r"\br\s*=\s*(-?0?\.\d+)"), lambda m: m.group(1)),
    ("beta", re.compile(r"[\u03b2\u0392]\s*=\s*(-?0?\.\d+)"), lambda m: m.group(1)),
]

_FINDING_CUE = re.compile(
    r"\b(achiev\w+|outperform\w*|improv\w+|show(?:s|ed|n)?|demonstrat\w+|found|reduc\w+|increas\w+|"
    r"significant\w*|accuracy of|higher|better|superior|associated with|lower|prove[sd]?|"
    r"muestran|mostraron|demuestran|aument\w+|reduj\w+|significativ\w+|montrent|augment\w+|r[e\u00e9]duit|"
    r"significatif\w*|zeigen|steiger\w+|signifikant\w*|erzielt\w*|mostram|aument\w+)\b", re.I)
_HAS_NUMBER = re.compile(r"\d+(?:\.\d+)?\s?%|\b0\.\d{2,}\b|\bp\s*<")
_PROBLEM_STRONG = re.compile(
    r"\b(problem of|challenge of|aims? to|addresses? the (?:problem|challenge|issue)|(?:purpose|aim|objective|goal) of "
    r"(?:this|the present|our) (?:study|paper|work|research|thesis|article|trial))", re.I)
_PROBLEM_I18N = (r"|este (?:estudio|trabajo|art[i\u00ed]culo|documento) (?:\w+\s){0,2}(?:analiza|examina|investiga|presenta|propone|estudia)"
                 r"|cet(?:te)? (?:[e\u00e9]tude|article|recherche|travail) (?:\w+\s){0,2}(?:examine|analyse|[e\u00e9]tudie|pr[e\u00e9]sente|propose)"
                 r"|(?:diese|die vorliegende) (?:studie|arbeit|untersuchung) (?:\w+\s){0,2}(?:untersucht|analysiert|beschreibt|pr[a\u00e4]sentiert)"
                 r"|(?:este|o presente) (?:estudo|trabalho|artigo) (?:\w+\s){0,2}(?:analisa|examina|investiga|apresenta|prop[o\u00f5]e)")
_PROBLEM = re.compile(
    r"\b(we (?:address|tackle|investigate|study|propose|present|introduce|develop|examine|prove)"
    r"|this (?:paper|study|work|research|article|thesis|survey|trial|essay|review) (?:\w+\s){0,2}"
    r"(?:address|tackle|investigate|study|propose|present|introduce|develop|explore|focus|examine|analy[sz]e|"
    r"review|describe|evaluate|assess|argue)" + _PROBLEM_I18N + r")", re.I)

_NOUNS = (r"(?:patients?|participants?|respondents?|employees?|students?|subjects?|samples?|images?|articles?|"
          r"papers?|households?|users?|cases?|adults?|children|women|men|firms?|companies|empresas|trees?|beams?|"
          r"farmers?|teachers?|nurses?|volunteers?|reviews?|documents?|videos?|recordings?|homes?|hospitals?|"
          r"schools?|interviews?|animals?|mice|rats|plants?|adolescents?|teenagers?|workers?|residents?|individuals?|"
          r"persons?|people|estudiantes|pacientes|personas|trabajadores|empleados|adolescentes|alumnos|[e\u00e9]tudiants|"
          r"[e\u00e9]l[e\u00e8]ves|personnes|entreprises|patienten|teilnehmer|studierende|unternehmen|befragte|"
          r"sch[u\u00fc]ler|mitarbeiter|probanden|haushalte|firmen|familias|hogares|ni[n\u00f1]os)")
_SAMPLE = re.compile(rf"\b(\d{{1,3}}(?:,\d{{3}})+|\d{{2,6}})\s+(?:[a-z\-]+\s+){{0,1}}{_NOUNS}\b", re.I)
_NUMWORD = (r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
            r"seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)(?:-\w+)?")
_SAMPLE_WORDS = re.compile(rf"\b({_NUMWORD})\s+(?:[a-z\-]+\s+){{0,1}}{_NOUNS}\b", re.I)
_SAMPLE_OF = re.compile(r"\b(?:sample|survey|study|sampling|befragung|stichprobe|encuesta|muestra|enqu[e\u00ea]te|"
                        r"[e\u00e9]chantillon)\s+(?:of|von|de|a|among|bei|auprès de)\s+(\d[\d,]*)(?:\s+([^\W\d_]+))?", re.I)
_SAMPLE_N = re.compile(r"\b[nN]\s*=\s*(\d[\d,]*)")
_STUDY_TYPES = [(re.compile(p, re.I), label) for p, label in [
    (r"randomi[sz]ed controlled trial|\bRCT\b", "Randomised controlled trial"),
    (r"systematic review|systematic literature review|meta-analysis", "Systematic review / meta-analysis"),
    (r"\b(?:this|the present) (?:survey|review)\b|\bsurvey of\b|\bliterature (?:review|survey)\b|review of the literature",
     "Literature survey / review"),
    (r"\b(?:in|this|our) experiment\b|randomly assigned|control group|waitlist", "Experimental study"),
    (r"cross-sectional|questionnaire|online survey|survey (?:of|among)|we surveyed|encuesta|cuestionario",
     "Survey (questionnaire)"),
    (r"case[- ]control|cohort study|longitudinal study", "Observational study"),
    (r"\bcase (?:study|report|presentation)\b", "Case study / report"),
    (r"semi-structured interview|qualitative study|thematic analysis", "Qualitative study"),
    (r"\btheorem\b|\bwe prove\b|\bproof of\b", "Theoretical / mathematical"),
    (r"\bexperiment(?:s|al)?\b|\bwe (?:dried|measured|tested|trained|evaluated|deployed)\b|\b(?:were|was) "
     r"(?:synthesi[sz]ed|prepared|dried|calcined|irradiated|incubated|measured|tested|collected|treated|dissolved|"
     r"heated|cultured)\b", "Experimental study"),
    (r"\bwe propose\b|\bproposes?\b|proposed (?:method|model|system|approach)|\bthis thesis presents\b",
     "Method / system proposal"),
]]


def _jaccard(a: str, b: str) -> float:
    sa, sb = set(a.lower().split()), set(b.lower().split())
    return len(sa & sb) / max(1, len(sa | sb))


def _sample(text: str) -> Optional[str]:
    for m in _SAMPLE.finditer(text):
        num = int(m.group(1).replace(",", ""))
        if num >= 10 and not 1900 <= num <= 2035:
            return re.sub(r"\s+", " ", m.group(0)).lower()
    m = _SAMPLE_WORDS.search(text)
    if m:
        return re.sub(r"\s+", " ", m.group(0)).lower()
    m = _SAMPLE_OF.search(text)
    if m and int(m.group(1).replace(",", "")) >= 10 and not 1900 <= int(m.group(1).replace(",", "")) <= 2035:
        return f"{m.group(1)} {m.group(2) or ''}".strip()
    m = _SAMPLE_N.search(text)
    return f"n = {m.group(1)}" if m else None


def extract_key_info(text: str, sections: Sections, meta_title: Optional[str] = None) -> KeyInfo:
    info = KeyInfo()
    front = sections.front() if sections.has_structure and sections.front() else text[:1500]
    front_lines = front.split("\n")
    info.title = _title(front_lines, meta_title)
    info.authors = _authors(front_lines, info.title)
    info.year = _year(front[:2500]) or _year(text[:4000])

    def sents(canon: str) -> List[str]:
        body = sections.get(canon)
        return split_sentences(body) if body else []

    # research problem: prefer explicit "problem of / purpose of" phrasing
    pool = [s for c in ("abstract", "introduction") for s in sents(c) if len(s.split()) <= 60]
    info.problem = (next((s for s in pool if _PROBLEM_STRONG.search(s)), None)
                    or next((s for s in pool if _PROBLEM.search(s)), None))

    body_all = "\n".join(b for c, b in sections.prose_items()) if sections.has_structure else text
    core = "\n".join(sections.get(c) for c in
                     ("abstract", "methodology", "results", "discussion", "conclusion")).strip() \
        if sections.has_structure else ""
    scope = core or body_all            # skip related work: methods mentioned there are other people's
    info.datasets = _datasets(scope)

    models: Counter = Counter(m.group(1) for m in _MODEL.finditer(scope))
    for rx, disp in _METHODS:
        n = len(rx.findall(scope))
        if n:
            models[disp] += n
    merged: Counter = Counter()
    first_seen = {}
    for name, n in models.items():                       # merge case variants, keep the first spelling
        key = name.lower()
        first_seen.setdefault(key, name)
        merged[first_seen[key]] += n
    info.models = _top(merged)

    metric_counts = Counter(_norm_metric(m.group(1)) for m in _METRIC.finditer(scope))
    info.metrics = _top(metric_counts)

    focus_canons = ("abstract", "results", "conclusion", "discussion")
    focus = "\n".join(sections.get(c) for c in focus_canons) if sections.has_structure else body_all
    focus = focus or body_all
    pairs: List[Tuple[str, str]] = []
    for m in _METRIC_VALUE.finditer(unwrap(focus)):
        pair = (_norm_metric(m.group(1)), m.group(2).replace(" ", ""))
        if pair not in pairs:
            pairs.append(pair)
    pairs = pairs[:8]
    flat_scope = unwrap(scope)
    for name, rx, fmt in _STATS:
        m = rx.search(flat_scope)
        if m:
            pairs.append((name, fmt(m)))
            if name not in info.metrics:
                info.metrics.append(name)
    info.metric_values = pairs[:12]

    head = unwrap((info.title or "") + " " + "\n".join(sections.get(c) for c in ("abstract", "methodology"))
                  if sections.has_structure else text[:3000])
    info.sample = _sample(head) or _sample(flat_scope[:6000])
    info.study_type = next((label for rx, label in _STUDY_TYPES if rx.search(head)), None)

    # key findings: cue-rich sentences from results / conclusion / abstract
    cands = [s for c in ("abstract", "results", "conclusion") for s in sents(c)] if sections.has_structure \
        else split_sentences(body_all)[:3000]
    scored = []
    for idx, s in enumerate(cands):
        if not 7 <= len(s.split()) <= 60:
            continue
        score = len(_FINDING_CUE.findall(s)) + (1 if _HAS_NUMBER.search(s) else 0)
        if score:
            scored.append((score, idx, s))
    chosen: List[Tuple[int, str]] = []
    for score, idx, s in sorted(scored, key=lambda t: (-t[0], t[1])):
        if all(_jaccard(s, c) < 0.7 for _, c in chosen):
            chosen.append((idx, s))
        if len(chosen) == 5:
            break
    info.findings = [s for _, s in sorted(chosen)]
    return info
