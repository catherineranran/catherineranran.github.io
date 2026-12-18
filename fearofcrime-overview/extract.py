"""Field extraction for the fear-of-crime literature map (ranranli.net/fearofcrime-overview/).

Everything here is rule-based and works only from OpenAlex metadata and the
abstract. A field that the abstract does not state is set to "n/a"; nothing is
inferred beyond the text. Standard library only.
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
# A paper is in scope when it studies fear of crime, worry about crime, perceived
# risk of victimisation, or perceived (personal) safety from crime and violence.
FEAR = (r"fear of (crime|victimi[sz]ation|violen|rape|sexual|assault|crime and|being (attacked|victimi|assaulted|robbed)|"
        r"cyber|online victimi|terror|walking)|fear(ful)? (about|of) crime|crime fear|feared crime|worry about (crime|victimi|being)|"
        r"crime[- ]worr|crime[- ]related (fear|worry|anxiety)|crime anxiety|anxiety about crime|concern about crime|"
        r"perceived (risk of (crime|victimi)|victimi[sz]ation risk|crime risk|crime)|perceptions? of (crime|insecurity|"
        r"(personal |public |neighbou?rhood )?safety)|"
        r"risk perception of (crime|victimi)|"
        r"perceived (personal |neighbou?rhood |public |urban )?safety|feel(ing|ings)? (of )?(un)?safe(ty)?|"
        r"safety perception|perceptions? of safety|sense of (in)?security|sense of safety|(in)?security feelings?|"
        r"feelings? of (in)?security|(un)?safe at night|walking alone|fear in public space|geograph(y|ies) of fear|"
        r"landscapes? of fear|gendered fear|women'?s fear|insecurity")
CRIMEX = (r"crime|criminal|victimi|violen|offend|disorder|incivilit|police|policing|neighbou?rhood|night|street|"
          r"public space|urban|park|harass|assault|rape|robbery|burglar|theft|attack|walk|transit|transport|"
          r"security|stranger|danger|delinquen|cyber|terror")
OFFX = (r"traffic|road safety|crash|collision|cycling|cyclist|bicycl|autonomous vehicle|self-driving|driving|"
        r"patient safety|food safety|drug safety|medication|surg|clinical|hospital|nurs|vaccin|covid|pandemic|"
        r"falls? risk|fall prevention|earthquake|flood|disaster|climate|fire safety|occupational|workplace safety|"
        r"psychological safety|job insecurity|food insecurity|financial insecurity|housing insecurity|energy|"
        r"water insecurity|ontological|cybersecurity|information security|network security|nuclear|airport|"
        r"aviation|children's independent mobility|bullying|school safety|dating app|chatbot|robot")
SKIP_TYPES = {"erratum", "paratext", "peer-review", "supplementary-materials", "dataset", "software",
              "study-registration", "book-review", "letter", "editorial", "reference-entry", "data-paper",
              "other", "dissertation", "retraction"}
STOP = re.compile(r"\b(dan|terhadap|pengaruh|yang|dengan|untuk|perilaku|pada|siswa|analisis|analisa|de la|del|"
                  r"para|und|der|die|des|les|et|una|el|em|dos|kepada|mahasiswa|sebagai|dalam|miedo|delito|"
                  r"inseguridad|medo|crimen|percepción|kriminalitätsfurcht|sicherheit)\b", re.I)


def raw_class(t, a, wtype, lang):
    """'F' when the work is about fear of crime / perceived safety, else None."""
    x = t + " . " + a
    if not t or wtype in SKIP_TYPES or lang not in ("en", None):
        return None
    if len(STOP.findall(t)) >= 2:
        return None
    if has(r"school|classroom|bully|emergency department|physician|alcohol|drug use|astronomy|brothel|"
           r"intimate partner|domestic violence|mass trauma|work groups|PTSD|post-traumatic", t) and \
            not has(r"fear of crime|crime|victimi[sz]ation risk|fear of victimi", t):
        return None
    fear_t = has(FEAR, t)
    strong_t = has(r"fear of crime|crime fear|fear of victimi|worry about crime|crime[- ]worr|fear of (rape|sexual|"
                   r"violen|cyber|terror)|fear in public|geograph(y|ies) of fear|fear (and|of) (disorder|incivil)", t)
    if strong_t:
        return "F"
    if has(r"\bfears?\b|afraid|worr(y|ies)|unsafe|anxious|anxiet", t) and has(r"crime|victimi", t):
        return "F"
    if has(r"geograph(y|ies) of (\w+['’]?s? )?fear|right amount of panic|crime, fear", t):
        return "F"
    if fear_t and has(CRIMEX, x) and not has(OFFX, t):
        if has(r"insecurity|security", t) and not has(r"crime|victimi|violen|police|polic|safety|fear|neighbou?rhood|"
                                                      r"urban|street|public", t):
            return None
        return "F"
    # abstract-only matches: the fear term must be central (twice in the abstract, or once plus a crime term in the title)
    hits = len(re.findall(FEAR, a, re.I))
    if hits and has(r"crime|victimi|safety|fear|disorder|incivilit|polic", t) and not has(OFFX, t) and \
            (hits >= 2 or has(r"crime|victimi|disorder|incivilit", t)):
        return "F"
    return None


# ------------------------------------------------------------------- themes
THEMES = [  # id, label, strand  (strand: crim | env | tech)
    ("concept", "Concept & measurement of fear of crime", "crim"),
    ("victim", "Victimisation & the fear–risk paradox", "crim"),
    ("vuln", "Vulnerability: gender, age & social position", "crim"),
    ("disorder", "Disorder, incivilities & neighbourhoods", "crim"),
    ("police", "Policing, trust & legitimacy", "crim"),
    ("media", "Media, politics & public punitiveness", "crim"),
    ("urban", "Built environment, lighting & green space", "env"),
    ("geo", "Places, mobility & the geography of fear", "env"),
    ("risk", "Risk perception, emotion & well-being", "env"),
    ("vr", "Virtual reality & immersive environments", "tech"),
    ("imagery", "Experiments, images & street-view ratings", "tech"),
    ("esm", "Experience sampling & mobile methods", "tech"),
    ("online", "Digital & online fear: cybercrime, social media", "tech"),
]
THEME_STRAND = {t[0]: t[2] for t in THEMES}


def theme_for(c, t, a):
    x = t + " . " + a
    if has(r"virtual reality|\bVR\b|immersive|virtual environment|head-mounted|360.degree|360° video|virtual (street|neighbou?rhood|city)|"
           r"simulat(ed|ion) (environment|street)", t) or \
            (has(r"virtual reality|immersive virtual|head-mounted display|\bVR\b", a) and has(r"fear|safe|secur", t)):
        return "vr"
    if has(r"experience sampling|ecological momentary|\bEMA\b|\bESM\b|smartphone|mobile (phone|app|method)|"
           r"real[- ]time|in situ|in-situ|GPS|wearable|physiolog|skin conductance|heart rate|walking interview|"
           r"go-along|momentary|daily life|everyday life", t) or \
            has(r"experience sampling|ecological momentary assessment", a):
        return "esm"
    if has(r"cyber|online|internet|social media|digital|twitter|facebook|identity theft|computer|virtual space|"
           r"fraud|scam|hacking|\bICT\b", t):
        return "online"
    if has(r"street view|street-view|streetscape image|photograph|images?\b|visual|eye[- ]track|deep learning|"
           r"machine learning|computer vision|crowdsourc|place pulse|vignette|experiment|scenario", t):
        return "imagery"
    if has(r"lighting|light|darkness|\bdark\b|green|vegetation|trees|park|landscape|built environment|environmental "
           r"design|CPTED|design|architect|prospect|refuge|legibility|graffiti|housing estate|campus|parking|"
           r"underpass|walkab|street (design|features)|physical environment|urban form|planning|CCTV|surveillance "
           r"camera|video surveillance|lights", t):
        return "urban"
    if has(r"public transport|transit|bus|metro|subway|railway|train|station|mobility|travel|commut|walking|"
           r"geograph|spatial|space|place|hot ?spots?|mapping|map\b|GIS|city|cities|urban|downtown|night-?time|"
           r"tourism|tourist|avoidance|constrained behavio|route", t):
        return "geo"
    if has(r"police|policing|legitima|procedural justice|trust in|confidence in|community policing|patrol|"
           r"stop and search|stop-and-frisk|criminal justice", t):
        return "police"
    if has(r"media|news|television|\bTV\b|newspaper|cultivation|politic|punitiv|populis|elect|immigra|"
           r"terroris|moral panic|crime drama|reality TV|attitudes toward punishment|death penalty", t):
        return "media"
    if has(r"disorder|incivilit|broken windows|neighbou?rhood|community|collective efficacy|social cohesion|"
           r"social capital|ethnic|racial|diversity|heterogen|deprivation|segregat|gentrif|residential|"
           r"local|social disorganization", t):
        return "disorder"
    if has(r"gender|women|woman|female|male|men\b|masculin|feminis|girls|sexual|rape|harass|age\b|aging|ageing|"
           r"older|elderly|seniors|youth|adolescen|young people|students|LGBT|sexual minorit|disab|vulnerab|"
           r"immigrant|race|black|latino|minorit|social class|income|homeless", t):
        return "vuln"
    if has(r"victimi|paradox|experience of crime|prior victim|indirect victim|vicarious", t):
        return "victim"
    if has(r"anxiety|emotion|anger|affect|well-?being|mental health|health|depress|psycholog|personality|trait|"
           r"risk perception|perceived risk|cognit|appraisal|stress|happiness|life satisfaction|sleep|"
           r"physical activity|obesity|loneliness", t):
        return "risk"
    if has(r"measur|concept|definition|operationali|scale|survey|question|validit|reliab|frequency|intensity|"
           r"functional|dysfunctional|theor|review|meta-analy|explaining|model|construct|what is|rethinking|"
           r"critique|dimension", t):
        return "concept"
    if has(r"victimi", x):
        return "victim"
    return "concept"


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
    ("Virtual reality", r"virtual reality|\bVR\b|immersive virtual|head-mounted|virtual environment"),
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
    ("Experience sampling / EMA", r"experience sampling|ecological momentary|\bEMA\b|\bESM\b"),
    ("Image / street-view ratings", r"street view|street-view|photograph|images rated|streetscape|computer vision|deep learning"),
    ("GIS / spatial analysis", r"\bGIS\b|geographic information|spatial analysis|geocod|multilevel spatial|hot ?spot"),
    ("Physiological measures", r"skin conductance|heart rate|electrodermal|eye[- ]track|physiolog"),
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
    ("Criminology", r"crim|delinquen|justice|policing|police|security journal|deviant|victimology|offender|"
                    r"crime science|violence and victims|homicide|forensic|safety journal|crime prevention"),
    ("Environmental psychology", r"environmental psychology|environment and behavior|environment & behavior"),
    ("Geography & urban studies", r"geograph|urban|cities|city|landscape|planning|built environment|transport|"
                                  r"environment and planning|habitat|housing|area|space|place|tourism|leisure"),
    ("Computing & technology", r"computer|computing|CHI|ACM|IEEE|informatics|telematics|cyberpsychology|"
                               r"virtual reality|human factors|machine|sensors|ISPRS|remote sensing"),
    ("Public health", r"health|medicine|medical|epidemiol|prevention science|injury|nursing|pediatric|gerontolog|aging"),
    ("Law", r"\blaw\b|legal|jurisprud|juridic"),
    ("Sociology", r"sociolog|social forces|social problems|social science|gender|women|feminis"),
    ("Psychology", r"psycholog|personality|social behavior|aggress|interpersonal violence|sex roles|"
                   r"violence against women|child development|adolescence|youth|cognition|emotion|behaviou?r|risk analysis"),
    ("Media & communication", r"communication|media|journalism"),
]


def discipline(venue, field):
    for d, p in DISC:
        if has(p, venue or ""):
            return d
    f = field or ""
    if "Psychology" in f:
        return "Psychology"
    if "Computer" in f or "Engineering" in f:
        return "Computing & technology"
    if "Medicine" in f or "Health" in f or "Nursing" in f:
        return "Public health"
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
                                     headers={"User-Agent": "fearofcrime-overview-update/1.0"})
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
