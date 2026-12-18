"""Field extraction for the FutureU literature map (future self, self-regulation, outcomes).

Adapted from bystander-overview/extract.py: the generic parts (abstract rebuild,
type, method, sample, verbatim findings, author names, Crossref year and date) are
copied unchanged; the relevance and theme rules are written for this topic.
Everything is rule-based and works only from OpenAlex metadata and the abstract.
A field that the abstract does not state is set to "n/a". Standard library only.
"""
import re
import unicodedata

NA = "n/a"


def abstract_text(inv):
    """Rebuild an abstract from OpenAlex's abstract_inverted_index."""
    if not inv:
        return ""
    pos = [(i, w) for w, ix in inv.items() for i in ix]
    return " ".join(w for _, w in sorted(pos))


def has(pat, s):
    return re.search(pat, s or "", re.I) is not None


# ---------------------------------------------------------------- relevance
TOPIC = (r"future[- ](self|selves|orient|time|expect|think|outlook|consequence|direct|focus|goals?\b|-?oriented|image|"
         r"vision|plan|aspiration|life|events?|you\b|me\b|thought|imagin|simulat|reward|outcome)|future\W*$|the future\b|"
         r"futureu|self-continuity|possible sel|time perspective|temporal orientation|self-control|self control|"
         r"self-regulat|ego depletion|willpower|gratification|implementation intention|mental contrasting|\bgoals?\b|"
         r"goal-directed|prospecti|foresight|mental time travel|discount|intertemporal|time preference|present bias|"
         r"hopeless|life expectancy|early death|time horizon|age-progress|FutureU|impulsiv|temporal self|"
         r"marshmallow|procrastinat")
OFF = (r"cancer|tumou?r|chemotherap|\bHIV\b|diabet|insulin|stroke|dementia|alzheimer|parkinson|cardiac|cardiovasc|"
       r"surg(ery|ical)|\brats?\b|pigeons?|\bmice\b|mouse|monkeys?|primate|\bbirds?\b|jays|\bapes?\b|chimpanzee|"
       r"robot|vehicle|controller|control system|engineering|mineral|geolog|seismic|archaeolog|\bore\b|"
       r"supply chain|tourism|\bbrand|\bCEO|\bfirms?\b|corporate|stock market|monetary policy|central bank|"
       r"climate|carbon|energy|sustainab|environmental|agricultur|farmer|forest|fisher|water|"
       r"goal attainment scal|rehabilitat|physiotherap|occupational therap|nursing home|palliative|terminally|"
       r"soccer|football|sport|athlet|coach|blood glucose|glyc|obes|weight loss|bariatric|"
       r"COVID|pandemic|vaccin|epidem|sustainable development|millennium development|SDG|"
       r"interest rate|asset pricing|portfolio|tax|inflation|exchange rate|oil|labor market|"
       r"language|linguistic|future tense|translation|music|film|novel|poetry|literature review of the future|"
       r"futures studies|foresight (method|analysis|study)|scenario planning|technology foresight|"
       r"urban|smart.?city|face recognition|facial age|age-invariant|auditor|circular economy|spiritual|badges|gamif|sales rep|low back pain|patient-led|assisted living|independent lifestyle|competitive running|architecture|transport|mobility|computational time|bacteria|green innovation|"
       r"work systems|EFL|\bL2\b|second language|foreign language|language learn|antiquity|book review|storyworld|"
       r"choral|singing|teacher candidates|teacher education|preservice|public sector|fundrais|pharmac|medication|"
       r"organi[sz]ational performance|performance management|productivity|innovation|nanoparticle|polymer|"
       r"possible self-(organi|perpetuat|regulat|reversal|limitation|treatment|understanding)|"
       r"deep[- ]time|long time perspective|continuous-time|point-in-time|over-time|exit time|wider perspective|"
       r"future orientations\b|challenges|state-of-the-art|network pruning|wireless|photovoltaic|hydrogen|"
       r"drug combination|liver|epilep|\bESG\b|board gender|riemannian|prognostic|leadership|supervision|"
       r"HR practices|organi[sz]ational citizenship|job satisfaction|burnout|advertis|consumer|hotel|customers?|"
       r"organic food|service failure|business|strateg|psychological contract|work motivation|older workers|"
       r"occupational|cerebral|cognitive impairment|circadian|chronotype|clocks|teach|classroom|English|"
       r"\breading\b|learners?\b|schistosom|lamellae|resorcinol|psoria|shore crab|poleward|loess|"
       r"self-controlled|nanomotor|chatbot that|self-care 2030|nursing students|head injur|legal cynicism|"
       r"catalys|crystal|quantum|galax|astronom|lactic|enzyme|protein|gene expression|genetic algorithm")
SKIP_TYPES = {"erratum", "paratext", "peer-review", "supplementary-materials", "dataset", "software",
              "editorial", "letter", "retraction", "other", "grant", "standard", "libguides", "report-component"}
STOP = re.compile(r"\b(dan|terhadap|pengaruh|yang|dengan|untuk|perilaku|pada|siswa|analisis|de la|del|"
                  r"und|der|die|das|des|les|el|los|las|para|com|uma|dos|nas|una|sobre|na)\b", re.I)

CRIME = r"bully|victimi|piracy|sexting|cyber|crim|delinquen|offend|antisocial|deviance|deviant|recidiv|violen|\bgangs?\b|arrest|incarcerat|prison|inmate|cheat|dishonest|unethical|aggress|illegal|theft|shoplift"
MH = r"depress|anxi|suicid|hopeless|mental health|psychopath|dysphor|rumination|worry|\bmood|PTSD|bipolar|schizo|psychiatr|emotional disorder|self-harm|distress"
WB = (r"well-being|wellbeing|life satisfaction|happiness|health|exercise|physical activity|saving|retirement|"
      r"financial|money|eating|diet|smoking|alcohol|drinking|substance|drug use|procrastinat|academic|school|"
      r"career|education|achievement|students' |grades|life outcomes|success|work engagement|employ")
PERSON = r"personality|big five|five-factor|conscientious|HEXACO|\bgrit\b|temperament|honesty-humility|neuroticism"
VR = r"virtual reality|\bVR\b|avatar|immersive|virtual environment"
DIGITAL = (r"smartphone|mobile|\bapps?\b|app-based|mhealth|digital|ecological momentary|experience sampling|"
           r"ambulatory|text messag|online intervention|internet-based|web-based|gamif|wearable")
FS = (r"future[- ]sel(f|ves)(?![- ]?(organi|adapt|manag|power|suffic|sustain|relian|treat|trigger|heal|harm|proof|"
      r"cover|efficac|develop|regulat|driv|assess|care|report|employ|direct|aware|confiden|limit))|self-continuity|self continuity|temporal self|future-oriented self|FutureU|age-progress|letters? to (the|your|one's) future|personal identity")
INTERV = r"intervention|\bapps?\b|smartphone|training|manipulat|induc|increas|enhanc|letter|age-progress|exercise|imagin|program|trial|reduc|interact|vivid|nudg|priming|prime|exposure|writing"


def raw_class(t, a, wtype, lang, abstract_ok=False):
    """Theme id for a relevant work, or None. Decided mainly on the title;
    abstract_ok lets the abstract supply the topic (used for named classics)."""
    if not t or wtype in SKIP_TYPES or lang not in ("en", None):
        return None
    if len(STOP.findall(t)) >= 2:
        return None
    x = t + " . " + a
    if not has(TOPIC, t) and not (abstract_ok and has(TOPIC, a)):
        return None
    if has(OFF, t):
        return None
    if has(r"prospecti", t) and not has(r"prospection", t):  # "prospective study", "prospective cohort"
        if not has(r"future|goal|self-control|discount", t):
            return None
    if has(r"FutureU", x) or (has(FS, t) and has(INTERV, t)):
        return "vr" if has(VR, t) else "fsint"
    if has(VR, t) and has(r"future|self|goal|self-control|delinquen|crim|offend", t):
        return "vr"
    if has(DIGITAL, t) and has(r"intervention|trial|nudg|training|experience sampling|ecological momentary|"
                               r"digital twin|AI-generated", t) and not has(r"addict|problematic|dependence|disorder", t):
        return "digital"
    if has(CRIME, t):
        if has(r"deterr|decision|discount|time horizon|present.orient|life expectancy|early death|punish|sanction|"
               r"rational choice|time preference|patience|impatien|hyperbolic|myop|temporal", t):
            return "crimdec"
        return "crime"
    if has(MH, t):
        return "mh"
    if has(r"discount|intertemporal|time preference|present bias|hyperbolic", t):
        return "discount"
    if has(PERSON, t):
        return "person"
    if has(FS, t):
        return "wb" if has(WB, t) else "fsc"
    if has(WB, t) and has(r"future|time perspective|self-control|discount|goal|prospect|consideration of", t):
        return "wb"
    if has(r"possible sel|identity-based motivation|feared sel|hoped-for", t):
        return "possible"
    if has(r"future orientation|future-orientation|time perspective|consideration of future|temporal orientation|"
           r"future time|orientation to(ward)? the future|future expectation|life expectancy|early death|"
           r"time horizon|future outlook|optimism about the future", t):
        return "fo"
    if has(r"episodic future|future thinking|prospection|foresight|mental time travel|imagin\w* the future|"
           r"future event|remembering the past|constructive episodic|future-directed|future-oriented thought|"
           r"simulat\w* (of )?(the )?future|thinking about the future", t):
        return "eft"
    if has(r"discount|intertemporal|time preference|present bias|hyperbolic|impatien|delay of reward", t):
        return "discount"
    if has(r"implementation intention|mental contrasting|\bgoals?\b|goal-directed|if-then plan", t):
        if has(r"manag|employee|leader|\bteams?\b|patient|clinician|disease|nurs|hospital|teacher|classroom|"
               r"mathematics|learning|course|sales|customer|negotiat|firm|business|policy|govern|countries|nation", t):
            return None
        return "goals"
    if has(r"self-control|self control|self-regulat|ego depletion|willpower|gratification|impulsiv|marshmallow|"
           r"temptation|procrastinat", t):
        return "sc"
    return None


# ------------------------------------------------------------------- themes
THEMES = [  # id, label, strand  (strand: self | reg | out | bridge)
    ("fsc", "Future self-continuity: concept & measures", "self"),
    ("fsint", "Future-self interventions (incl. FutureU)", "self"),
    ("possible", "Possible selves & identity-based motivation", "self"),
    ("fo", "Future orientation & time perspective", "self"),
    ("sc", "Self-control & self-regulation", "reg"),
    ("goals", "Goal setting, implementation intentions & goal attainment", "reg"),
    ("eft", "Episodic future thinking & prospection", "reg"),
    ("discount", "Delay discounting & intertemporal choice", "reg"),
    ("mh", "Mental health: hopelessness, depression, anxiety", "out"),
    ("wb", "Wellbeing, health, financial & academic outcomes", "out"),
    ("crime", "Delinquency & offending", "out"),
    ("crimdec", "Time horizons in criminal decision making", "out"),
    ("person", "Personality & individual differences", "bridge"),
    ("vr", "Virtual reality & avatars", "bridge"),
    ("digital", "Smartphone interventions & experience sampling", "bridge"),
]
THEME_STRAND = {t[0]: t[2] for t in THEMES}
THEME_DESC = {
    "fsc": "How connected, similar and vivid people feel their future self is (future self-continuity, future self-identification), how it is measured, and its neural basis.",
    "fsint": "Interventions that bring the future self closer: age-progressed images, letters to and from the future self, imagery exercises, AI-generated future selves, and the FutureU smartphone app.",
    "possible": "Hoped-for and feared possible selves and identity-based motivation (Markus & Nurius; Oyserman).",
    "fo": "Future orientation, future time perspective, the Zimbardo time perspective inventory and the consideration of future consequences.",
    "sc": "Trait and state self-control, delay of gratification, the strength model and its replications.",
    "goals": "Goal-setting theory, implementation intentions, mental contrasting and goal attainment.",
    "eft": "Episodic future thinking and prospection: imagining specific future events, and its effects on choice.",
    "discount": "Delay discounting and intertemporal choice: how steeply people devalue later rewards.",
    "mh": "Hopelessness, depression, anxiety and suicidality as they relate to thinking about the future.",
    "wb": "Wellbeing, health behaviour, saving and academic outcomes of future orientation, future self-continuity and self-control.",
    "crime": "Self-control theory of crime, future orientation and possible selves in relation to delinquency and offending.",
    "crimdec": "Time horizons in criminal decision making: discounting, deterrence, anticipated early death, short horizons.",
    "person": "Personality traits, grit and individual differences that relate to self-control and future orientation, including person-situation work on interventions.",
    "vr": "Virtual reality and avatar studies of the future self, including the MAXLab VR studies with offenders.",
    "digital": "Smartphone interventions and experience-sampling studies of self-control and goal pursuit, including FutureU usage studies.",
}


def theme_for(c, t, a):
    return c


# --------------------------------------------------------------- extraction
def paper_type(t, a, wtype):
    x = t + " . " + a
    if has(r"meta-analy|meta analy", x):
        return "meta-analysis"
    if wtype == "review" or has(r"systematic review|scoping review|literature review|narrative review|"
                                r"a review\b|review of (the )?(research|literature|evidence)|^review", t) or \
            has(r"we review|this review|this paper reviews|reviews the literature", a):
        return "review"
    emp = has(r"participants|respondents|\bsample\b|\bN\s*=|\bn\s*=|experiment|survey|questionnaire|interview|"
              r"focus group|data (from|were)|we (found|tested|examined|analy[sz]ed|observed|conducted)|"
              r"results (show|indicate|suggest|revealed)|randomi[sz]ed|footage|incidents|cohort|longitudinal|subjects|"
              r"conditions?\b|helping was|were (more|less) likely", a)
    theo = has(r"\btheor|conceptual|framework|we argue|this (article|essay|chapter|paper) (argues|proposes|"
               r"discusses|outlines|explores)|commentary|critique|legal analysis|doctrin|perspective", x)
    if emp:
        return "empirical"
    if theo or wtype in ("book", "book-chapter"):
        return "theoretical"
    return NA if not a else "theoretical"


METHODS = [
    ("Meta-analysis", r"meta-analy|meta analy"),
    ("Systematic/scoping review", r"systematic review|scoping review|systematic literature"),
    ("RCT", r"randomi[sz]ed controlled|randomi[sz]ed control trial|cluster[- ]randomi[sz]ed|\bRCT\b"),
    ("Experiment", r"experiment|randomly assigned|random assignment|manipulat|between-subjects|within-subjects"),
    ("Virtual reality", r"virtual reality|\bVR\b|immersive virtual|head-mounted"),
    ("CCTV / video observation", r"CCTV|surveillance (camera|footage)|video footage|camera footage|video recordings"),
    ("Field observation", r"field (study|experiment|observation)|naturalistic observ|systematic social observation|"
                          r"observational study|observed in"),
    ("Vignette", r"vignette|scenario"),
    ("Survey", r"survey|questionnaire|self-report"),
    ("Longitudinal", r"longitudinal|waves|panel data|follow-up|prospective"),
    ("Qualitative", r"interview|focus group|qualitative|thematic analysis|ethnograph"),
    ("Content analysis", r"content analysis|tweets|posts|comments on"),
    ("Social network analysis", r"social network analysis|peer nomination|network analysis"),
    ("Simulation / modelling", r"agent-based|simulation model|computational model"),
    ("Legal / doctrinal analysis", r"criminal law|legal analysis|legislat|doctrin|statut"),
    ("Program evaluation", r"program evaluation|evaluat(e|ed|ion) (of )?(a |the )?(\w+ ){0,3}(program|programme|"
                           r"training|intervention|campaign)"),
    ("Human–robot interaction study", r"human-robot interaction|\bHRI\b"),
]


def methods(t, a):
    x = t + " . " + a
    out = [m for m, p in METHODS if has(p, x)]
    return " · ".join(out[:4]) if out else NA


POP = [
    ("college students", r"college|undergraduate|university students|campus|student-athletes|fraternity|sorority"),
    ("adolescents", r"adolescen|high school|middle school|secondary school|teen|youth|grades? [6-9]|grades? 1[0-2]"),
    ("children", r"\bchildren\b|elementary|primary school|kindergarten|preschool|grades? [1-5]\b"),
    ("employees", r"employees|workers|workplace|nurses|staff|coworkers"),
    ("military", r"military|soldiers|army|navy|air force|cadets"),
    ("residents", r"residents|households|neighbou?rhood"),
    ("offenders", r"offenders|burglars|inmates|prisoners|incarcerated"),
    ("online adults", r"MTurk|Mechanical Turk|Prolific|online panel|crowdsourc"),
    ("general population", r"nationally representative|representative sample|general population|adults"),
    ("public incidents (CCTV)", r"CCTV|camera footage|video footage|surveillance footage"),
]
NUM = r"(\d{1,3}(?:[,   ]\d{3})+|\d+)"
UNITS = (r"participants|students|adolescents|adults|respondents|children|undergraduates|youths?|individuals|men|"
         r"women|residents|incidents|episodes|schools|videos|bystanders|employees|subjects|pupils|people|"
         r"households|interactions|conflicts|cases|studies|articles|effect sizes|samples|offenders|burglars|"
         r"teenagers|girls|boys|parents|teachers|nurses|soldiers|cadets|users|posts|tweets|events")


def sample(a):
    if not a:
        return NA
    n = None
    m = re.search(r"\b[Nn]\s*=\s*" + NUM, a)
    if m:
        n = m.group(1)
    m2 = re.search(NUM + r"\s+(?:\w+[- ]){0,3}?(" + UNITS + r")\b", a)
    unit = None
    if m2:
        val = int(re.sub(r"\D", "", m2.group(1)))
        if not (1900 <= val <= 2030) or "," in m2.group(1):
            if n is None:
                n = m2.group(1)
            unit = m2.group(2)
    pop = [p for p, pat in POP if has(pat, a)]
    parts = []
    if n:
        parts.append("N = " + re.sub(r"[   ]", ",", n) + (" " + unit if unit and unit not in
                                                                    ("participants",) else ""))
    if pop:
        parts.append(", ".join(pop[:2]))
    return "; ".join(parts) if parts else NA


RESULT = (r"\b(results?|findings?|found|find|show(s|ed|n)?|indicate[sd]?|suggest(s|ed)?|reveal(s|ed)?|"
          r"demonstrat(e|es|ed)|associated|predict(s|ed)?|increas(e|ed|es)|reduc(e|ed|es)|more likely|less likely|"
          r"conclude|evidence that|support(s|ed)? (the|our)|effect(s)? (of|on)|was related|were related|"
          r"we argue|we propose|this (article|paper|chapter|essay) (argues|proposes))\b")
METHODY = r"\b(we (conducted|recruited|surveyed|used|collected)|participants (were|completed)|data (were|was) " \
          r"collected|this study (aims|aimed|examines|examined|investigates)|the (aim|purpose|goal) of)\b"


def sentences(a):
    s = re.split(r"(?<=[.!?])\s+(?=[A-Z(])", a.strip())
    return [x.strip() for x in s if len(x.strip()) > 25]


def findings(a, maxlen=330):
    """1-2 sentences taken verbatim from the abstract's results/conclusion part."""
    if not a:
        return NA
    ss = sentences(a)
    if not ss:
        return NA
    scored = []
    for i, s in enumerate(ss):
        sc = (2 if has(RESULT, s) else 0) - (2 if has(METHODY, s) else 0) + i / max(len(ss), 1)
        if has(r"^(background|objective|purpose|aims?|method)s?:", s):
            sc -= 3
        scored.append((sc, i, s))
    best = sorted(scored, reverse=True)
    if best[0][0] < 1:
        return NA
    pick = sorted(best[:2], key=lambda z: z[1])
    out = " ".join(s for _, _, s in pick)
    if len(out) > maxlen:
        out = best[0][2]
        if len(out) > maxlen:
            out = out[:maxlen].rsplit(" ", 1)[0] + " …"
    return re.sub(r"^(results?|findings|conclusions?)\s*[:.]\s*", "", out, flags=re.I)


def summary(a, maxlen=420):
    if not a:
        return NA
    ss = sentences(a)
    out = ""
    for s in ss:
        if len(out) + len(s) > maxlen and out:
            break
        out += (" " if out else "") + s
    return out[:maxlen + 80]


DISC = [
    ("Criminology", r"crim|delinquen|justice|policing|police|deviant|victimology|offender|violence and victims|"
                    r"homicide|forensic|aggressive behavior"),
    ("Clinical psychology & psychiatry", r"psychiatr|clinical psych|abnormal|psychopatholog|behaviou?r research and therapy|"
                                         r"cognitive therapy|depress|anxiety|suicid|affective disorders|mental health|"
                                         r"addict|substance|alcohol|drug and alcohol|cognition and emotion"),
    ("Neuroscience", r"neuro|brain|cortex|hippocamp"),
    ("Economics & decision science", r"econom|finance|financial|marketing|consumer|decision making|decision processes|"
                                     r"management science|risk and uncertainty|econometrica|quarterly journal|"
                                     r"american economic"),
    ("Computing & digital health", r"computer|computing|\bCHI\b|ACM|IEEE|internet intervention|JMIR|cyberpsychology|"
                                   r"human factors|digital|virtual reality|presence"),
    ("Law", r"\blaw\b|legal|jurisprud"),
    ("Public health & medicine", r"health|medicine|medical|epidemiol|prevention science|pediatric|lancet|PNAS|"
                                 r"proceedings of the national"),
    ("Education", r"school|education|teacher|learning|academic"),
    ("Sociology", r"sociolog|social forces|social problems|social science"),
    ("Psychology", r"psycholog|personality|social behavior|aggress|child development|adolescence|youth|cognition|"
                   r"emotion|behaviou?r|motivation|self and identity|memory|science"),
]


def discipline(venue, field):
    for d, p in DISC:
        if has(p, venue or ""):
            return d
    f = field or ""
    if "Psychology" in f:
        return "Psychology"
    if "Computer" in f or "Engineering" in f:
        return "Computing & digital health"
    if "Neuroscience" in f:
        return "Neuroscience"
    if "Economics" in f or "Business" in f or "Decision" in f:
        return "Economics & decision science"
    if "Medicine" in f or "Health" in f or "Nursing" in f:
        return "Public health & medicine"
    if "Social Sciences" in f:
        return "Social sciences"
    return f or NA


# ---------- author names ----------
# Family names keep their particles (van Gelder, de Gelder, van der Ploeg, Di Nucci).
# Order of sources: Crossref "family" field (when the DOI has one), then the
# OpenAlex raw author name in "Family, Given" form, then a particle-aware split of
# the OpenAlex display name. Names in all capitals are put in normal case.
PARTICLES = {"van", "von", "der", "den", "de", "del", "della", "delle", "di", "da", "dal", "dos", "das", "do",
             "du", "la", "le", "lo", "ter", "ten", "te", "zu", "vom", "zur", "dei", "degli", "het", "van't", "'t", "op", "in", "y"}


def _plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


def fixcase(s):
    def w(t):
        letters = [c for c in t if c.isalpha()]
        if len(letters) >= 2 and all(c.isupper() for c in letters):
            return "-".join(x[:1].upper() + x[1:].lower() if x else x for x in t.split("-"))
        return t
    return " ".join(w(t) for t in (s or "").split(" ")).replace("i\u0307", "i")


def split_display(n):
    t = n.split()
    if not t:
        return "?"
    i = len(t) - 1
    while i > 1 and _plain(t[i - 1]) in PARTICLES:
        i -= 1
    return " ".join(t[i:])


def norm_display(n):
    """'Carlisle, Riley' -> ('Riley Carlisle', 'Carlisle'); 'Jean-Louis van Gelder' -> (same, None)."""
    n = (n or "").strip()
    if "," in n:
        f, g = [x.strip() for x in n.split(",", 1)]
        if f and g and not re.search(r"ph\.?d|dba|\bmd\b|\bjr", g.lower()):
            return fixcase(g + " " + f), fixcase(f)
        n = f
    return fixcase(n), None


def _respell(fam, dt):
    """Use the display-name spelling (accents, capitals) when it is the same name.
    Hyphens follow the given family name."""
    fam = unicodedata.normalize("NFC", fam)
    D = unicodedata.normalize("NFC", " ".join(dt))
    key = _plain(fam.replace("-", " "))
    n = len(fam)
    for s in range(0, len(D) - n + 1):
        if s and D[s - 1] not in " -":
            continue
        seg = D[s:s + n]
        if _plain(seg.replace("-", " ")) == key and (s + n == len(D) or D[s + n] in " -"):
            return fixcase("".join(fc if fc in " -" else sc for sc, fc in zip(seg, fam)))
    return fam


def _crossref_family(a, disp):
    fam = re.sub(r"\s+", " ", (a.get("family") or "").strip())
    if not fam or "," in fam:
        return None
    g = (a.get("given") or "").split()
    pre = []
    while g and _plain(g[-1]) in PARTICLES and g[-1][:1].islower():
        pre.insert(0, g.pop())
    if pre:
        fam = " ".join(pre) + " " + fam
    dt, ft = disp.split(), fam.split()
    if dt and _plain(ft[0]) not in PARTICLES:
        idx = [k for k, x in enumerate(dt) if _plain(x) == _plain(ft[-1])]
        if idx:
            k = idx[-1] - len(ft) + 1
            pre = []
            while k - 1 > 0 and _plain(dt[k - 1]) in PARTICLES:
                pre.insert(0, dt[k - 1]); k -= 1
            if pre:
                fam = " ".join(pre) + " " + fam
    ft = fam.split()
    while len(ft) > 1 and re.match(r"^[A-Za-z]\.?$", ft[0]):
        ft = ft[1:]
    if len(ft) > 1 and dt and (_plain(dt[0]) in [_plain(x) for x in ft] or any(re.match(r"^[A-Z]\.$", x) for x in ft)):
        return None  # Crossref put given names into the family field
    return " ".join(ft)


def family_name(disp, raw="", crossref=None, i=0):
    """Family name for one author. disp is already normalised (see norm_display)."""
    dt = disp.split()
    for a in ([crossref[i]] if crossref and i < len(crossref) else []) + [a for j, a in enumerate(crossref or []) if j != i]:
        fm = _crossref_family(a, disp)
        if not fm:
            continue
        toks = [_plain(x) for x in fm.replace("-", " ").split()]
        key = " ".join(toks)
        dw = _plain(disp).split()  # display words; hyphenated words stay whole
        tail = any(" ".join(dw[-m:]).replace("-", " ") == key for m in range(1, len(dw) + 1))
        head = any(" ".join(dw[:m]).replace("-", " ") == key for m in range(1, len(dw)))  # family first: "Sun Ping"
        if head and not tail and caps_family(raw) and caps_family(raw) != toks[0]:
            head = False
        if tail or head:
            fm = _respell(fm, dt)
            k = len(fm.split())
            if k > 1 and _plain(fm.split()[0]) not in PARTICLES:
                idx = [s for s in range(len(dt)) if _plain(" ".join(dt[s:s + k]).replace("-", " ")) == _plain(fm.replace("-", " "))]
                if idx and idx[0] > 0 and all(re.match(r"^[A-Z]\.?$", x) for x in dt[:idx[0]]):
                    break  # "D. Lynn Hawkins": Lynn is a given name
            return fixcase(fm)
    return _raw_or_split(disp, raw)


def caps_family(raw):
    """In 'ZHOU Yanyun' or 'Fatih ARSLAN' the all-capitals token is the family name."""
    t = (raw or "").split()
    caps = [x for x in t if len([c for c in x if c.isalpha()]) >= 2 and x.isupper()]
    return _plain(caps[0]) if len(caps) == 1 and len(t) > 1 else ""


def _raw_or_split(disp, raw):
    dt = disp.split()
    if raw and "," in raw:
        rf = raw.split(",")[0].strip()
        rt = [_plain(x) for x in rf.split()]
        if rf and dt and rt[-1] in _plain(disp).replace("-", " ").split() + [_plain(dt[-1])] and len(rt) <= 3 and (len(rt) == 1 or _plain(dt[0]) not in rt):
            return _respell(fixcase(rf), dt)
    return split_display(disp)


def author_fields(authorships, crossref=None):
    """authors (short), authors_full and author_sort from OpenAlex authorships (+ Crossref authors)."""
    disp, fams = [], []
    for i, au in enumerate(authorships or []):
        name = (au.get("author") or {}).get("display_name") or au.get("raw_author_name") or ""
        if not name.strip():
            continue
        d, comma_fam = norm_display(name)
        disp.append(d)
        if len(fams) < 3:
            fams.append(comma_fam or family_name(d, au.get("raw_author_name") or "", crossref, i))
    if not fams:
        return NA, NA, ""
    short = fams[0] if len(disp) == 1 else (fams[0] + " & " + fams[1] if len(disp) == 2 else fams[0] + " et al.")

    def sk(f):
        t = f.split()
        while len(t) > 1 and _plain(t[0]) in PARTICLES:
            t = t[1:]
        return _plain(" ".join(t))
    full = ", ".join(disp[:12]) + (" et al." if len(disp) > 12 else "")
    return short, full, " ".join(sk(f) for f in fams)


def crossref_work(doi):
    """Crossref record for a DOI, or None. Plain anonymous request; no e-mail address is sent."""
    import urllib.request, urllib.parse, json
    try:
        req = urllib.request.Request("https://api.crossref.org/works/" + urllib.parse.quote(doi),
                                     headers={"User-Agent": "futureU-overview-update/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)["message"]
    except Exception:
        return None


def _dp(x):
    try:
        return [int(v) for v in x["date-parts"][0] if v]
    except Exception:
        return []


PREPRINT_PREFIXES = ("10.21428/", "10.31234/", "10.31235/", "10.31219/", "10.17605/", "10.2139/", "10.5281/",
                     "10.21203/", "10.48550/", "10.2196/preprints", "10.20944/", "10.1101/", "10.32942/", "10.35542/")


def is_preprint_doi(doi):
    return (doi or "").lower().startswith(PREPRINT_PREFIXES)


def published_doi(cr):
    """Journal DOI that a preprint record points to (Crossref relation), or None."""
    rel = (cr or {}).get("relation") or {}
    for k in ("is-preprint-of", "is-version-of"):
        for x in rel.get(k, []):
            if x.get("id-type") == "doi" and not is_preprint_doi(x.get("id")):
                return x["id"].lower()
    return None


def _iso(d):
    return "-".join("%02d" % v if i else str(v) for i, v in enumerate(d))


def _today():
    import datetime
    return datetime.date.today().isoformat()


def citation_year(cr, fallback, today=None):
    """Year as cited: the journal issue year (Crossref published-print), else Crossref issued,
    else OpenAlex. OpenAlex often gives the online-first or preprint year instead.
    A date still in the future (an issue announced for next year) is not used."""
    today = today or _today()
    for k in ("published-print", "issued"):
        d = _dp((cr or {}).get(k))
        if d and _iso(d) <= today:
            return d[0]
    return fallback


def first_date(cr, fallback, today=None):
    """Date the published version first appeared (Crossref issued), used for "New this week" order.
    Replaces an OpenAlex date that is older than the published version (a preprint date)."""
    today = today or _today()
    d = _dp((cr or {}).get("issued"))
    if not d or _iso(d) > today:
        return fallback
    iso = _iso(d)
    return iso if not fallback or fallback[:4] < iso[:4] else fallback


def record_from_openalex(w, cls=None, theme=None, cr=None):
    """Turn an OpenAlex work into a papers.json record (without Zotero key / links)."""
    t = w.get("title") or w.get("display_name") or ""
    a = abstract_text(w.get("abstract_inverted_index"))
    if cls is None:
        cls = raw_class(t, a, w.get("type"), w.get("language"))
    if cls is None and theme is None:
        return None
    th = theme or theme_for(cls, t, a)
    loc = w.get("primary_location") or {}
    src = (loc.get("source") or {})
    venue = src.get("display_name") or ""
    topic = (w.get("primary_topic") or (w.get("topics") or [None])[0] or {})
    field = ((topic or {}).get("field") or {}).get("display_name", "")
    doi = (w.get("doi") or "").replace("https://doi.org/", "")
    if cr is None and doi:
        cr = crossref_work(doi)
    preprint_doi = None
    if is_preprint_doi(doi) and published_doi(cr):
        # OpenAlex often files the journal article under its preprint DOI (CrimRxiv, PsyArXiv, SSRN)
        pub = crossref_work(published_doi(cr))
        if pub:
            preprint_doi, doi, cr = doi, published_doi(cr), pub
    short, full, sortkey = author_fields(w.get("authorships"), (cr or {}).get("author"))
    year = citation_year(cr, w.get("publication_year"))
    return {
        "id": w["id"].split("/")[-1],
        "doi": doi or None,
        "url": ("https://doi.org/" + doi) if doi else (loc.get("landing_page_url") or w["id"]),
        "title": t,
        "year": year,
        "date": first_date(cr, w.get("publication_date")),
        "authors": short,
        "authors_full": full,
        "author_sort": sortkey,
        "journal": venue or NA,
        "discipline": discipline(venue, field),
        "type": paper_type(t, a, w.get("type")),
        "method": methods(t, a),
        "sample": sample(a),
        "findings": findings(a),
        "summary": summary(a),
        "theme": th,
        "strand": THEME_STRAND[th],
        "era": "classic" if (year or 0) < 2018 else "recent",
        "cites": w.get("cited_by_count", 0),
        "key": False,
        "zotero": None,
        "refs_oa": [r.split("/")[-1] for r in (w.get("referenced_works") or [])],
        **({"preprint_doi": preprint_doi} if preprint_doi else {}),
    }
