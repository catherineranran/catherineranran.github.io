"""Field extraction for the short-term mindsets literature map.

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
# Constructs that make a paper part of this map (a present-focused vs future-focused orientation).
CORE = (r"short[- ]term mindset|short[- ]sighted|shortsighted|future orientation|future[- ]oriented|"
        r"present orientation|present[- ]oriented|present[- ]focus|time perspective|temporal orientation|"
        r"time orientation|temporal focus|consideration of future consequences|future consequences|"
        r"delay discounting|temporal discounting|time discounting|discounting of (delayed|future)|"
        r"delayed reward|intertemporal|present bias|present-biased|hyperbolic discount|quasi-hyperbolic|"
        r"(?<!free-)(?<!free )time preference|impatien|delay of gratification|delay gratification|delayed gratification|"
        r"marshmallow|future self(?!-rated| rated)|future selves|self-continuity|episodic future thinking|"
        r"subjective life expectancy|perceived life expectancy|anticipated early (death|mortality)|"
        r"early death|live fast|myopi|time horizon|planning horizon|future thinking")
BROAD = (r"self-control|self control|impulsiv|life[- ]history|scarcity|poverty|unpredictab|harshness|"
         r"possible selves|discount rate")
# Behavioural-science context needed for the broad constructs.
CONTEXT = (r"crime|criminal|criminolog|delinquen|offend|antisocial|deviance|deviant|violen|aggress|victimi|"
           r"risk[- ]taking|risky|substance|alcohol|drink|smok|drug|cannabis|addict|gambl|obes|eating|"
           r"health|sexual|pregnan|fertility|reproduct|saving|debt|financ|income|wealth|socioeconomic|"
           r"\bSES\b|poverty|poor|scarcity|adversity|harsh|unpredictab|stress|parent|childhood|early life|"
           r"early-life|education|school|academic|delay discounting|temporal discounting|future|present|"
           r"time preference|mortality|life expectancy|decision|cognitive|bandwidth|economic")
OFF = (r"short-term memory|working memory capacity|\bSTM\b(?! ?mindset)|fish|salmon|bird|plant|insect|"
       r"coral|forest|seedling|bacteri|virus|microb|tumou?r|cancer|cell\b|cells\b|rodent|\brats?\b|mice|"
       r"mouse|pigeon|monkey|primate|zebrafish|drosophila|species|ecolog|fisher|agricult|crop|irrigat|"
       r"water scarcity|drought|energy|electric|spectrum|laser|optic|femtosecond|pulse|holograph|"
       r"semiconductor|sensor|wireless|network traffic|supply chain|CEO|corporate|firm\b|firms\b|"
       r"managerial|shareholder|stock|earnings management|monetary policy|central bank|interest rate|"
       r"inflation|tourism|construction|software|algorithm|robot|reinforcement learning|"
       r"climate polic|carbon|sustainab|green|pro-environmental|environmental behavio|conservation|"
       r"occupational|career|employee|entrepreneur|leadership|organizational|teacher identit|"
       r"\bL2\b|language learning|choral|ADHD medication|parkinson|alzheimer|dementia|schizophren|"
       r"bipolar|epilep|brain injur|stroke|lesion|dopamine agonist|gelatin|confection|\bLLMs?\b|language model|"
       r"leader|water ?management|therapeutic efficacy|tolerability|placebo|polymorphism|allele|MAOA|5-HT|"
       r"serotonin|fatty acid|prostaglandin|international students|social dilemma|ethical priorit|\bdogs?\b|"
       r"canine|\bESG\b|board gender|fiscal|product scarcity|purchase intention|probiotic|crypto|leisure|"
       r"sleepers|social discount rate|cost-effectiveness|macroeconomic|portfolio|momentum|riemannian|optimizer|"
       r"stochastic gradient|reinforcement learning|deep learning|machine learning|non-human|animals|"
       r"hazardous waste|saving lives|capital structure|leverage polic|land consolidation|explanations for poverty|"
       r"refugee|postgraduate|ageis|chimpanzee|orangutan|\bcrows?\b|strategy discourse|endogenous growth|"
       r"government spending|project evaluation|environmental policy|discrete-choice experiment|herbal|"
       r"medicinal|pharmacies|night time lights|banks\b|farm households|solar")
STOP = re.compile(r"\b(dan|terhadap|pengaruh|yang|dengan|untuk|perilaku|pada|siswa|analisis|de la|del|"
                  r"para|und|der|die|des|les|et|una|el|em|dos|kepada|mahasiswa|dalam)\b", re.I)
SKIP_TYPES = {"erratum", "paratext", "peer-review", "supplementary-materials", "dataset", "software",
              "study-registration", "book-review", "letter", "editorial", "reference-entry", "data-paper",
              "other", "dissertation", "retraction"}


def raw_class(t, a, wtype, lang):
    """First-pass relevance: "core" (a time-orientation construct in the title), "broad"
    (self-control, impulsivity, life history, scarcity, ... with behavioural context), or None."""
    x = t + " . " + a
    if not t or wtype in SKIP_TYPES or lang not in ("en", None):
        return None
    if len(STOP.findall(t)) >= 2 or has(OFF, t) or has(r"short-term memory|working memory", x):
        return None
    if has(OFF, a[:400]) and not has(r"human|participant|adolescen|adult|child|student|people", a):
        return None
    if has(CORE, t):
        if has(r"time perspective|temporal focus|temporal orientation|time orientation|future orientation|"
               r"myopi|time horizon|planning horizon|future thinking", t) and not has(CONTEXT + r"|well-being|"
               r"wellbeing|personality|zimbardo|ZTPI|self|motivat|goal|identity|adolescen|youth|depress|anxiety|"
               r"suicid|hope|optimis|psycholog|behavio", x):
            return None
        return "core"
    if has(r"future sel(f|ves)", t) and not has(r"continuity|discount|delinquen|offend|crime|saving|retirement|"
                                                 r"health|virtual|intertemporal|impulsiv|self-control|patien|"
                                                 r"risk|substance|smok|alcohol|ethical|delay", t):
        return None
    if has(r"possible sel", t) and not has(r"crime|delinquen|offend|risk|health|substance|alcohol|smok|sexual|"
                                         r"saving|future orientation|discount", t):
        return None
    if has(r"scarcity|poverty|poor\b", t) and not has(r"self-control|self control|impulsiv|life[- ]history|"
                                                     r"unpredictab|harshness", t) and not has(CORE, t):
        # poverty/scarcity alone is not enough: it must be about cognition, choice or time horizons
        if not (has(r"cognit|decision|choice|impulsiv|mindset|bandwidth|attention|brain|stress|discount|patien|"
                    r"future|risk[- ]taking|myopi|short-term|aspiration|psycholog|borrow|saving|gambl|self-regulat", t)
                or has(CORE, a[:800])):
            return None
    if has(BROAD, t) and has(CONTEXT, t) and has(CORE + r"|crime|delinquen|offend|antisocial|risk|health|"
                                                 r"poverty|adversity|unpredictab|harsh|socioeconomic|future|"
                                                 r"discount|decision|cognit", x):
        if has(r"life[- ]history", t) and not has(r"human|people|adolescen|child|adult|women|men|student|"
                                                     r"psycholog|behavio|crime|delinquen", x):
            return None
        return "broad"
    if has(CORE, a[:600]) and has(r"crime|delinquen|offend|antisocial|poverty|scarcity|unpredictab|harsh|"
                                   r"adversity|life history", t):
        return "broad"
    return None


# ------------------------------------------------------------------- themes
THEMES = [  # id, label, strand  (strand: psy | econ | crim | bridge)
    ("tp", "Time perspective & future orientation", "psy"),
    ("selfctrl", "Self-control, impulsivity & delay of gratification", "psy"),
    ("health", "Health & risk behaviour", "psy"),
    ("achieve", "Education, development & well-being", "psy"),
    ("discount", "Delay discounting: measures, mechanisms & individual differences", "econ"),
    ("presbias", "Present bias & models of intertemporal choice", "econ"),
    ("addict", "Discounting, addiction & substance use", "econ"),
    ("scarcity", "Scarcity, poverty & decision-making", "econ"),
    ("finance", "Saving, debt & financial behaviour", "econ"),
    ("stm", "Short-term mindsets", "crim"),
    ("gtc", "Self-control theory & offending", "crim"),
    ("crimtime", "Time horizons, deterrence & criminal decisions", "crim"),
    ("lht", "Life history & evolutionary approaches", "bridge"),
    ("harsh", "Harsh & unpredictable environments, early adversity", "bridge"),
    ("futself", "Future self & interventions", "bridge"),
]
THEME_STRAND = {t[0]: t[2] for t in THEMES}
CRIMEW = r"crime|criminal|criminolog|delinquen|offend|antisocial|deviance|deviant|recidiv|arrest|incarcerat|prison|violen|aggress|victimi|gang|police|deterren|sanction|punish"


def theme_for(c, t, a):
    x = t + " . " + a
    if has(r"short[- ]term mindset", x):
        return "stm"
    if has(r"future self|future selves|self-continuity|possible selves|episodic future thinking|"
           r"interven|training|nudge|manipulat|priming|virtual reality|\bVR\b|age-progress|letter to", t) and \
            has(r"future|discount|present|self-control|impulsiv|time perspective", t):
        return "futself"
    if has(r"life[- ]history|evolution|\badaptive|\badaptation|fast strateg|slow strateg|pace of life|"
           r"live fast|carpe diem", t):
        return "lht"
    if has(r"harsh|unpredictab|adversity|maltreat|childhood (poverty|socioeconomic|stress|trauma|experience)|"
           r"early[- ]life|early experience|mortality cue|mortality risk|life expectancy|early death|"
           r"neighbou?rhood (violence|disadvantage)|exposure to violence", t):
        return "harsh"
    if has(r"general theory of crime|self-control theory|low self-control|gottfredson|hirschi", t) or \
            (has(r"self-control|self control|impulsiv", t) and has(CRIMEW, t)):
        return "gtc"
    if has(CRIMEW, t):
        return "crimtime"
    if has(r"scarcity|poverty|poor\b|low[- ]income|socioeconomic|\bSES\b|cash transfer|bandwidth|"
           r"income shock|payday|(material|economic|socioeconomic|relative) deprivation", t):
        return "scarcity"
    if has(r"addict|substance|alcohol|drink|smok|cigarette|nicotine|cocaine|opioid|heroin|cannabis|"
           r"marijuana|drug|gambl", t) and has(r"discount|delay|intertemporal|impulsiv|time preference|"
                                                 r"present bias", t):
        return "addict"
    if has(r"saving|savings|debt|credit|borrow|financ|retirement|consum|spending|purchas|money|"
           r"procrastinat|commitment device|wealth", t) and not has(r"health", t):
        return "finance"
    if has(r"present bias|present-biased|hyperbolic|quasi-hyperbolic|intertemporal|time preference|"
           r"time-inconsisten|time inconsisten|dynamic inconsisten|self-control problem|discount(ing)? "
           r"function|discount rate|elicit", t) and not has(r"health|obes|smok|alcohol|exercise", t):
        return "presbias"
    if has(r"neural|neuro|brain|cortex|fMRI|striat|prefrontal|dopamin|genetic|heritab", t) and \
            has(r"discount|intertemporal|delay", t):
        return "discount"
    if has(r"delay discounting|temporal discounting|time discounting|discounting|delayed reward|"
           r"delay of reward|monetary choice", t) and not has(r"health|obes|smok|alcohol|exercise|sexual|"
                                                              r"risk", t):
        return "discount"
    if has(r"health|obes|eating|diet|exercise|physical activity|smok|alcohol|drink|substance|drug|"
           r"sexual|condom|HIV|pregnan|driving|risk[- ]taking|risky|sleep|vaccin|screening|medicat|"
           r"weight|BMI|suicid|self-harm|addict|gambl", t):
        return "health"
    if has(r"self-control|self control|impulsiv|delay of gratification|delay gratification|"
           r"delayed gratification|marshmallow|willpower|self-regulat|ego depletion|conscientious", t):
        return "selfctrl"
    if has(r"academic|school|education|student|achievement|learning|well-being|wellbeing|life satisfaction|"
           r"happiness|depress|anxiety|adolescen|development|age differences|aging|ageing|older", t):
        return "achieve"
    if has(r"discount|delay", t):
        return "discount"
    return "tp"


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
    ("Field experiment", r"field experiment|natural experiment|lottery|quasi-experiment"),
    ("Experiment", r"experiment|randomly assigned|random assignment|manipulat|between-subjects|within-subjects"),
    ("Discounting task", r"delay discounting task|monetary choice questionnaire|discounting task|"
                         r"choices between (smaller|immediate)|smaller[- ]sooner|larger[- ]later|indifference point"),
    ("Virtual reality", r"virtual reality|\bVR\b|immersive virtual|head-mounted"),
    ("Cohort / longitudinal", r"longitudinal|cohort|waves|panel data|follow-up|prospective|birth cohort"),
    ("Survey", r"survey|questionnaire|self-report|inventory|scale"),
    ("Register / administrative data", r"register|registry|administrative data|administrative records"),
    ("Neuroimaging", r"fMRI|neuroimaging|\bEEG\b|neural|brain"),
    ("Qualitative", r"interview|focus group|qualitative|thematic analysis|ethnograph"),
    ("Formal model", r"we model|formal model|theoretical model|mathematical model|equilibrium|utility function|"
                     r"agent-based|simulation"),
    ("Program evaluation", r"program evaluation|evaluat(e|ed|ion) (of )?(a |the )?(\w+ ){0,3}(program|programme|"
                           r"training|intervention|campaign)"),
]


def methods(t, a):
    x = t + " . " + a
    out = [m for m, p in METHODS if has(p, x)]
    return " · ".join(out[:4]) if out else NA


POP = [
    ("college students", r"college|undergraduate|university students|campus"),
    ("adolescents", r"adolescen|high school|middle school|secondary school|teen|youth|grades? [6-9]|grades? 1[0-2]"),
    ("children", r"\bchildren\b|elementary|primary school|kindergarten|preschool|toddler"),
    ("offenders", r"offenders|inmates|prisoners|incarcerated|detained|justice-involved|probation"),
    ("low-income households", r"low-income|poor households|farmers|villagers|cash transfer|recipients"),
    ("substance users", r"smokers|drinkers|cocaine|opioid|heroin|alcohol use disorder|substance users|gamblers"),
    ("online adults", r"MTurk|Mechanical Turk|Prolific|online panel|crowdsourc"),
    ("birth cohort", r"birth cohort|dunedin|E-?Risk|z-proso"),
    ("general population", r"nationally representative|representative sample|general population|adults"),
    ("countries", r"\d+ countries|cross-national|cross-country"),
]
NUM = r"(\d{1,3}(?:[,   ]\d{3})+|\d+)"
UNITS = (r"participants|students|adolescents|adults|respondents|children|undergraduates|youths?|individuals|men|"
         r"women|residents|incidents|episodes|schools|videos|bystanders|employees|subjects|pupils|people|"
         r"households|interactions|conflicts|cases|studies|articles|effect sizes|samples|offenders|burglars|"
         r"teenagers|girls|boys|parents|teachers|smokers|users|households|countries|twins|families|events")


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


ABBR = re.compile(r"\b(U\. ?S\.|U\. ?K\.|[A-Z]\.(?= [A-Z]\.)|e\.g\.|i\.e\.|et al\.|vs\.|cf\.|Dr\.|approx\.)")


def sentences(a):
    # protect abbreviations so "U.S. savings" is not split; the text is restored unchanged
    prot = ABBR.sub(lambda m: m.group(0).replace(".", "\u2024"), a.strip())
    s = re.split(r"(?<=[.!?])\s+(?=[A-Z(])", prot)
    return [x.strip().replace("\u2024", ".") for x in s if len(x.strip()) > 25]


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
    ("Criminology", r"crim|delinquen|justice|policing|police|deviant|victimology|offender|violence|homicide|"
                    r"forensic|legal and criminological"),
    ("Economics", r"econom|econometric|finance|financial|quarterly journal|american economic|political economy|"
                  r"\bQJE\b|NBER|labou?r|development economics|game|household|consumer research|marketing|"
                  r"behavioral decision|management science|risk and uncertainty"),
    ("Evolution & behaviour", r"evolution|human nature|behavioral ecology|behavioural ecology|biology letters|"
                              r"proceedings of the royal society|evolutionary"),
    ("Neuroscience", r"neuro|brain|cortex|psychopharmacolog"),
    ("Public health & medicine", r"health|medicine|medical|epidemiol|prevention|addict|alcohol|drug|substance|"
                                 r"nicotine|tobacco|obesity|lancet|BMJ|JAMA|psychiatr"),
    ("Education", r"school|education|learning|teacher"),
    ("Sociology", r"sociolog|social forces|social problems|social science"),
    ("Psychology", r"psycholog|personality|social behavior|aggress|cognition|emotion|behaviou?r|child development|"
                   r"adolescence|youth|developmental|judgment and decision|decision making|science"),
]


def discipline(venue, field):
    for d, p in DISC:
        if has(p, venue or ""):
            return d
    f = field or ""
    if "Psychology" in f:
        return "Psychology"
    if "Economics" in f or "Business" in f:
        return "Economics"
    if "Neuroscience" in f:
        return "Neuroscience"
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
                                     headers={"User-Agent": "stm-overview-update/1.0"})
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
