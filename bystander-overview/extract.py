"""Field extraction for the bystander & guardianship literature map.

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
MED = (r"spinal|artery|cannabinoid|rheumatolog|airway|hypoglyc|eVTOL|prehospital|myocardial|coronary|accessory pathway|base editor|genome|CRISPR|hospital closure|bystander disease|"
       r"chimpanzee|primate|monkey|\bbirds?\b|\bfish\b|\bdogs?\b|animal|\bCPR\b|cardiopulmonary|cardiac arrest|"
       r"resuscitat|defibrillat|radiat|irradiat|tumou?r|cancer|carcinogen|\bcells?\b|naloxone|overdose|opioid|"
       r"first aid|drowning|stroke|bleeding|hemorrhage|tourniquet|seizure|epilep|anaphyla|snakebite|trauma care|"
       r"ambulance|dispatcher|out-of-hospital|OHCA|pesticide|second-?hand smoke|passive smok|tobacco|vaccin|"
       r"antibod|lymph|mice|mouse|ecolog|plant|bacteria|virus|viral|infection|immune|neuron|microglia|stem cell|"
       r"herbivor|stray bullet|innocent bystander|bystander (injur|casualt|death|kill)|traffic|pedestrian|crash|"
       r"collision|wildfire")
LEGAL = (r"marriage|islamic|father|immovable property|judge|guardianship authorit|\bwali\b|legal protection|"
         r"legal guardian|adult guardianship|guardianship (order|law|system|proceeding|of minors|of adults)|"
         r"conservator|incapacit|dementia|guardian ad litem|kinship|orphan|custod|supported decision|"
         r"mental capacity|disabilit|guardianship court|testament|inheritance|elder law|wardship|foster")
HELP = (r"interven|help|defend|bully|harass|assault|violen|emergenc|prosocial|report|rape|sexual|aggress|abuse|"
        r"victim|crime|courage|confront|racis|sexis|prejudice|hate|norm violation|witness|upstand|rescue|safety|"
        r"misconduct|wrongdoing|mistreat|incivility|discriminat|altruis|responsib")
CRIME = (r"crime|criminal|criminolog|fraud|scam|extortion|sextortion|offend|cybercrime|phishing|deception|"
         r"malicious|misuse|identity theft|money laundering|terroris|abuse material|CSAM|non-consensual|"
         r"image-based|harm")
TOOLAI = (r"detect|predict|forecast|classif|neural network|deep learning|convolution|recogni|surveillance system|"
          r"polic(e|ing)|forensic|sentenc|judicial|court decision|risk assessment|recidivism|crime mapping|hotspot|"
          r"intrusion|anomaly|transaction|credit card|insurance|blockchain|accounting|audit|IoT|smart city")
STOP = re.compile(r"\b(dan|terhadap|pengaruh|yang|dengan|untuk|perilaku|pada|siswa|analisis|analisa|de la|del|"
                  r"para|und|der|die|des|les|et|una|el|em|dos|kepada|mahasiswa|sebagai|dalam)\b", re.I)
SKIP_TYPES = {"erratum", "paratext", "peer-review", "supplementary-materials", "dataset", "software",
              "study-registration", "book-review", "letter", "editorial", "reference-entry", "data-paper",
              "other", "dissertation"}


def raw_class(t, a, wtype, lang):
    """First-pass class: B (bystander), B_bully, B_courage, B_ai, G, G_place, G_ce,
    F_aicrime, F_deepfake, F_blame, or None (not relevant)."""
    x = t + " . " + a
    if not t or wtype in SKIP_TYPES or lang not in ("en", None):
        return None
    if len(STOP.findall(t)) >= 2:
        return None
    robot_t = has(r"robot|artificial agent|virtual agent|embodied agent|AI agent|autonomous vehicle|android|chatbot|"
                  r"\bAI\b|artificial intelligence|machine", t)
    if (robot_t and has(r"bystander|intervene|interven|abuse|mistreat|bully|aggress|harass|kick|violence|help", t)
            and has(r"robot|virtual agent|embodied|android|AI agent|artificial agent|autonomous vehicle|virtual human|"
                    r"chatbot|conversational agent", t)
            and not has(MED, x) and not has(r"surg|rehabilit|autism|therap|teleoperat|robot teams|reward|learn|"
                                            r"navigation|visually impaired|police robot|mediator|caregiver|patient|"
                                            r"inclusive meetings", x)):
        return "B_ai"
    if robot_t and has(r"blame|responsib|culpab|punish|liabilit|moral judg|moral agency|wrongdo|accountab", t) \
            and has(r"robot|artificial intelligence|\bAI\b|autonomous|machine|algorithm|artificial agent|self-driving|"
                    r"automat", t) and not has(r"responsible AI|responsible innovation|corporate social|ethics guide|"
                                                r"readability|chatbot responses", t):
        return "F_blame"
    excl_f = (r"prevent|combat|fight|detect|policing|justice system|courts?\b|judg|sentenc|\bbias|forensic|investigat|"
              r"evidence|banking|e-commerce|cybersecurity|management|productivity|framework for|risk terrain|"
              r"pre-trial|incarceration|juvenile|maltreatment|stigmati|census|disorder|infants|children as|"
              r"pre-crime|mapping|proceeding|procedur|teaching|countering|governance|landscape|double-edged")
    keep_f = r"AI-enabled|AI crime|malicious use|criminal use|future crime|deepfake abuse|threat"
    if has(r"deepfake|deep fake|synthetic media|voice clon|AI-generated|generative AI|large language model|LLM|"
           r"\bAI\b|artificial intelligence|chatbot", t) and has(CRIME, t) and not has(TOOLAI, t):
        if has(excl_f, t) and not has(keep_f, t):
            return None
        if has(r"deepfake|deep fake|synthetic media|voice clon|fraud|scam|phishing|sextortion|extortion|"
               r"abuse material|non-consensual|image-based|impersonat", t):
            return "F_deepfake"
        return "F_aicrime"
    if has(r"future crime|future of crime|AI crime|AI-enabled crime|crime exponentiation|artificial intelligence "
           r"crime|science fiction science", x) and not has(TOOLAI, t) and \
            has(r"artificial intelligence|\bAI\b|deepfake|generative|language model|LLM|robot|algorithm|machine|"
                r"autonomous|chatbot|science fiction", t) and not (has(excl_f, t) and not has(keep_f, t)):
        return "F_aicrime"
    if has(MED, x):
        return None
    if has(r"carcinogen|holocaust|nazi|massacre|genocide|eyewitness|lineup|showup|memoir|confessions of|\bLED\b|"
           r"castle|human rights defender", x[:len(t) + 300]) and not has(r"interven|help", t):
        return None
    if has(r"accounting|financial statement|internal control|whistleblow|armed conflict|state bystander|"
           r"international bodies|peacekeeping|entrepreneur|corporate social", t):
        return None
    if has(r"guardian", x) and not has(LEGAL, x) and has(r"crime|criminal|victimi|offend|burglar|theft|robbery|"
                                                          r"routine activit|delinquen|surveillance|deviance|cyber", x):
        if has(r"guardian", t) or (has(r"routine activit|lifestyle|opportunit|victimi", t)
                                   and has(r"capable guardian|guardianship", a)):
            return "G"
        return None
    if has(r"place manag|crime handler|handlers", x) and has(r"crime|disorder", x) and not has(LEGAL, x):
        return "G_place"
    if has(r"collective efficacy|informal social control", t) and has(r"interven|willing|guardian|bystander", x) \
            and not has(r"teacher|school district|mathematics|physical activity|health disparit|stigma", x):
        return "G_ce"
    if has(r"bystander|upstander|by-stander", t) and has(HELP, x):
        return "B"
    if has(r"moral courage|civil courage", x) and has(r"interven|bystander|norm violation|confront|witness", x) \
            and not has(r"nurs|patient|clinical|health ?care|physician|leadership|employee voice|organi[sz]ation|"
                        r"manager|teacher|principal|prosecutor|social work|democra|politic|professional", x):
        return "B_courage"
    if has(r"defend", t) and has(r"bully", t):
        return "B_bully"
    if has(r"bystander", a) and has(r"interven|defend|help", t) and has(HELP, t):
        return "B"
    return None


# ------------------------------------------------------------------- themes
THEMES = [  # id, label, strand  (strand: psy | crim | foc | bridge)
    ("effect", "Bystander effect & decision models", "psy"),
    ("boundary", "Boundary conditions: danger, identity, relationships", "psy"),
    ("realworld", "Real-world evidence: CCTV & field data", "psy"),
    ("sexviol", "Sexual violence & harassment: bystanders and programs", "psy"),
    ("bully", "School bullying: defenders & bystanders", "psy"),
    ("online", "Cyberbullying & online bystanders", "psy"),
    ("courage", "Moral courage & confronting prejudice", "psy"),
    ("contexts", "Other contexts: workplace, family, health, racism", "psy"),
    ("person", "Personality & individual differences", "bridge"),
    ("immersive", "Immersive & VR methods", "bridge"),
    ("embodiedai", "Bystander responses to embodied AI agents", "bridge"),
    ("gtheory", "Routine activities & guardianship theory", "crim"),
    ("gvict", "Routine activities, guardianship & victimization risk", "crim"),
    ("gaction", "Guardianship in action & reactive guardianship", "crim"),
    ("place", "Place managers & handlers", "crim"),
    ("ce", "Collective efficacy & informal social control", "crim"),
    ("aicrime", "AI-enabled crime & the future of crime", "foc"),
    ("deepfake", "Deepfakes & AI-enabled fraud", "foc"),
    ("blame", "Blame & responsibility for harm by AI and robots", "foc"),
]
THEME_STRAND = {t[0]: t[2] for t in THEMES}


def theme_for(c, t, a):
    x = t + " . " + a
    if c == "B_ai":
        return "embodiedai"
    if c.startswith("F_"):
        return {"F_aicrime": "aicrime", "F_deepfake": "deepfake", "F_blame": "blame"}[c]
    if c == "G_place":
        return "place"
    if c == "G_ce":
        return "ce"
    if has(r"virtual reality|\bVR\b|immersive|virtual environment|head-mounted|360", t) or \
            (has(r"virtual reality|immersive virtual", a) and has(r"bystander|guardian|interven", t)):
        return "immersive"
    if c == "G":
        if has(r"place manag|handler", t):
            return "place"
        if has(r"interven|willing|in action|reactive|guardians on|third part|potential guardian|familiar stranger|"
               r"bystander|guardian behavio|observ|natural surveillance|decision|perceiv|personality|who are they|"
               r"why do they|active guardian|capable\?|collective guardianship", t):
            return "gaction"
        if has(r"concept|theoretical|reappraisal|critical review|critique|crime rate trends|human ecology|"
               r"criminal choices|super controllers|everyday life|measuring guardianship|guarding against|"
               r"scope of the routine|bars, blocks|who are the guardians", t) and \
                not has(r"victimi|cyber|online|fraud|identity theft|malware|spam|gambling|fishing|shooting", t):
            return "gtheory"
        return "gvict"
    if has(r"personality|big five|HEXACO|trait|individual differences|dark triad|psychopath|narcissis|"
           r"justice sensitivity|agreeableness|honesty-humility|temperament|disposition", t):
        return "person"
    if has(r"CCTV|surveillance (camera|footage)|video footage|camera footage|naturally.occurring|real-life|"
           r"real-world|naturalistic|field experiment|observational", x[:len(t) + 600]) and \
            has(r"bystander|interven|third.part", t):
        return "realworld"
    if c == "B_courage" or has(r"courage|confront(ing)? (prejudice|racism|sexism|bias)|allyship|norm violation", t):
        return "courage"
    if has(r"cyber|online|social media|internet|digital|twitter|facebook|instagram|hate speech|tiktok|reddit|"
           r"youtube|gaming|electronic", t):
        return "online"
    if c == "B_bully" or has(r"bully|peer victimi|peer aggression|participant role", t):
        return "bully"
    if has(r"sexual|rape|dating|campus|harass|gender-based|violence against women|green dot|bringing in the "
           r"bystander|relationship violence|consent|intimate partner|domestic|catcall|street harass", t):
        return "sexviol"
    if has(r"danger|social identity|group membership|ingroup|in-group|outgroup|relationship|friend|shared identity|"
           r"group size|presence of others|crowd|social category|race of|gender of|third parties", t):
        return "boundary"
    if has(r"bystander effect|diffusion of responsibility|bystander apathy|apathetic|unresponsive|pluralistic "
           r"ignorance|audience inhibition|meta-analy|decision model|emergenc|helping behavio|bystander "
           r"intervention model|implicit bystander|group inhibition|samaritan|responsive bystander|prosocial behavio|"
           r"social impact|helping", t):
        return "effect"
    return "contexts"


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
    ("Criminology", r"crim|delinquen|justice|policing|police|security journal|deviant|victimology|offender|"
                    r"crime science|violence and victims|homicide|forensic"),
    ("Human–robot interaction / computing", r"robot|HRI|human-robot|computer|computing|CHI|ACM|IEEE|"
                                            r"artificial intelligence|AI &|machine|informatics|telematics|"
                                            r"cyberpsychology|human factors"),
    ("Law", r"\blaw\b|legal|jurisprud|juridic"),
    ("Public health", r"health|medicine|medical|epidemiol|prevention science|injury|nursing|pediatric"),
    ("Education", r"school|education|teacher|learning|bullying prevention"),
    ("Sociology", r"sociolog|social forces|social problems|social science"),
    ("Psychology", r"psycholog|personality|social behavior|aggress|interpersonal violence|sex roles|"
                   r"violence against women|child development|adolescence|youth|cognition|emotion|behaviou?r"),
]


def discipline(venue, field):
    for d, p in DISC:
        if has(p, venue or ""):
            return d
    f = field or ""
    if "Psychology" in f:
        return "Psychology"
    if "Computer" in f or "Engineering" in f:
        return "Human–robot interaction / computing"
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
                                     headers={"User-Agent": "bystander-overview-update/1.0"})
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
