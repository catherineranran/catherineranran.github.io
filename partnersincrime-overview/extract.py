"""Field extraction for the partners-in-crime literature map (adapted from bystander-overview/extract.py).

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
SKIP_TYPES = {"erratum", "paratext", "peer-review", "supplementary-materials", "dataset", "software",
              "study-registration", "book-review", "letter", "editorial", "reference-entry", "data-paper",
              "other", "dissertation", "retraction"}
STOP = re.compile(r"\b(dan|terhadap|pengaruh|yang|dengan|untuk|perilaku|pada|siswa|analisis|analisa|de la|del|"
                  r"para|und|der|die|des|les|et|una|el|em|dos|kepada|mahasiswa|sebagai|dalam|van|het|een)\b", re.I)
# off-topic senses of the search words
OFF = (r"peer[- ]review|peer support|peer[- ]led|peer mentor|peer tutor|peer assess|peer feedback|peer[- ]to[- ]peer|"
       r"peer instruction|peer learning|peer education|peer counsel|peer navigat|peer specialist|peer provider|"
       r"\bLie (group|algebra|bracket|theor|superalgebra)|lie detect|deception detect|detecting deception|detecting lies|"
       r"polygraph|liars?\b.*\bdetect|blockchain|wireless|sensor|byzantine|cheating detection|anti-?cheat|video ?game cheat|"
       r"gangren|gang scheduling|bitcoin|consensus protocol|reinforcement learning|neural network|federated|"
       r"\bHIV\b|condom|sexual partner|partner notification|vaccin|obesity|physical activity|diet\b|eating|"
       r"tumou?r|cancer|patients?\b|clinical|nurs|hospital|mice|\brats?\b|monkey|primate|chimpanzee|\bfish\b|\bbirds?\b|"
       r"insect|\bants?\b|bees?\b|zebrafish|plant|bacteria|cell|gene\b|genetic variant|"
       r"political party|elections?\b|voters?|legislat|parliament|central bank|tax evasion|tax compliance|"
       r"supply chain|firm performance|stock|auditor|accounting|earnings management|CEO|board of directors|"
       r"intimate partner violence|domestic violence|dating violence|teen dating|partner abuse|"
       r"marketing|consumer|brand|advertis|tourism|sport team|athlete|pseudomonas|quorum|amoeba|dictyostelium|microb|"
       r"yeast|cuckoo|cowbird|dairy|\bcows?\b|evolutionary game|mating|sperm|\bnests?\b|parasit|renormalization|"
       r"eigenstat|quantum|algebra|polynomial|manifold|disinformation|misinformation|fake news|privacy polic|"
       r"augmented reality filter|workplace|employee|hotel|customer|service friendship|crime fiction|amicus|"
       r"internaliz|suicid|depress|opioid|disabilit|autis|learning disab|tidal|river|delta|discharge|"
       r"plagiarism detection|t-norm|algorithm|gender role|masculin|religio|ballad|novel\b|"
       r"COVID|international institution|organi[sz]ational deviance|positive deviance|schizophren|"
       r"internet addiction|problematic internet|smartphone addiction|gaming disorder")
SUBST = r"smok|cigarette|tobacco|vap|alcohol|drink|binge|cannabis|marijuana|drug use|substance|e-cig|nicotine|opioid"
BAD = (r"antisocial|anti-social|delinquen|crim|offend|deviant|deviance|aggress|violen|dishonest|cheat|lying\b|"
       r"unethical|corrupt|fraud|steal|stole|theft|shoplift|vandal|burglar|robber|risk[- ]?taking|risky|rule[- ]break|"
       r"norm violat|misconduct|plagiar|gang|externali[sz]|conduct (problem|disorder)|problem behavio|litter|disorder|"
       r"weapon|carrying|arrest|justice|bully|unethical|transgress|wrongdoing|bribe|deceptive behav")
PEER = (r"peer|friend|classmate|companion|accomplice|co-?offend|co-?perpetrat|partner|group|gang|network|dyad|pair|team|"
        r"others|social influence|social network|social learning|sociali[sz]|conform|contagion|homophily|norms?\b|together|"
        r"collaborat|joint|crowd|audience|sibling|romantic|imitat|association|unstructured")
DISHON = (r"cheat|dishonest|lying\b|liars?\b|\blie to|\blies to|white lies?|\bwe lie|\bI lie|unethical|corrupt|plagiar|"
          r"academic misconduct|academic integrity|bribe|briber|\bhonest|deceptive behavio|truth[- ]telling|moral hypocrisy")
DSOC = (r"peer|friend|classmate|group|team|dyad|pair|partner|collaborat|collective|joint|together|contagion|norm|conform|"
        r"imitat|social influence|others|observ(ing|ed|ation)|in-?group|out-?group|social network|relationships|bad apple|"
        r"exposure|corrupt|bribe|coordinat|sequential|interdependen|leader|followers|social class|social context|"
        r"social learning|audience|presence|watched")


def relevant(t, a, wtype, lang):
    """Rule-based first pass: is this work about peers, groups or partners and crime, delinquency,
    risk-taking or dishonesty? The hand review (excluded.txt) removes what this lets through."""
    x = t + " . " + a
    if not t or wtype in SKIP_TYPES or lang not in ("en", None):
        return False
    if len(STOP.findall(t)) >= 2 or has(OFF, t) or has(OFF, x[:len(t) + 400]) and not has(BAD, t):
        return False
    if has(SUBST, t) and not has(r"delinquen|antisocial|crim|offend|deviance|deviant|aggress|violen|externali|cheat|dishonest", t):
        return False
    if has(r"bully|cyberbull|victimi[sz]ation", t) and not has(r"peer (influence|selection|pressure|contagion|norm)|"
                                                             r"selection|influence|contagion|network|group norm|"
                                                             r"socializ|homophily", t):
        return False
    if has(r"\bgangs?\b|troublesome youth", t):
        return has(r"facilitat|group|peer|friend|network|cohesive|delinquen|social learning|joining|entry|collective|"
                   r"company|spillover|co-?offend|selection|influence|near-group", t) and not has(
            r"mental|PTSD|suicid|health|depress|trauma|head injur|parenting|maltreat|traffick|asylum|immigration|"
            r"armed group|non-state|cartel|prison|motorcycle|far-right|antifa|fascis|graffiti|dogs|Nicaragua|Timor|"
            r"Indonesia|Caribbean|Brazil|special educational|homeless|acculturation|racist|white supremac|ethnograph", t)
    if has(r"collaborative dishonesty|corrupt collaboration|group dishonesty|joint dishonesty|dishonest collaboration", t):
        return True
    if has(r"co-?offend|accomplice|group offending|group crime|lone offender|solo offend|partners in crime|"
           r"crime partner|co-?perpetrat|multiple[- ]perpetrator|group (rape|sexual (offending|assault))|"
           r"criminal network|criminal collaborat", t):
        return has(r"offend|offence|offense|crim|delinquen|police|arrest|convict|robber|burglar|theft|gang|court|"
                   r"prosecut|justice|corrupt|fraud", x) and not has(
            r"inflamm|protein|\bcells?\b|receptor|disease|tumou?r|neuro|syndrome|kidney|cardio|athero|\bgenes?\b|enzyme|"
            r"amyloid|oxidative|immun|cancer|patholog|bacteri|species|mites|terroris|lone[- ](actor|wolf)|jury|"
            r"witness|informant|cartel|academy|revolution|neoliberal|manifesto|morph", x[:len(t) + 300])
    if has(DISHON, t):
        return has(DSOC, t)
    if has(r"differential association|social learning|definitions favorable", t):
        return has(BAD, x)
    if has(r"peer influence|peer pressure|peer contagion|deviancy training|resistance to peer|susceptibility to peer|"
           r"homophily|selection and socializ|socialization and selection|selection and influence|influence and selection|"
           r"peer effects?|peer presence|presence of peers|peer socializ|friend(s'|ship)? influence|"
           r"routine activities and individual|deviant (peers|friends)|peer group|delinquent", t):
        return has(r"antisocial|delinquen|crim|offend|deviant|deviance|aggress|violen|risk[- ]?taking|risky|cheat|"
                   r"dishonest|unethical|rule[- ]break|misconduct|problem behavio|externali", x)
    if has(r"conform|social norm|descriptive norm|broken windows|disorder", t) and not has(
            r"peer|friend|group|imitat|model|contagion|spread|litter|obedien|others|majority|influence", t):
        return False
    return has(PEER, t) and has(BAD, t)


# ------------------------------------------------------------------- themes
THEMES = [  # id, label, strand  (strand: psy | cheat | crim | bridge)
    ("selinf", "Peer selection & influence: homophily and socialization", "psy"),
    ("conform", "Conformity, social norms & social contagion", "psy"),
    ("risk", "Adolescent risk-taking & the presence of peers", "psy"),
    ("deviancy", "Deviant peer affiliation, deviancy training & peer contagion", "psy"),
    ("relat", "Relationship dynamics: friendship, romance & status", "psy"),
    ("collab", "Collaborative & group dishonesty", "cheat"),
    ("dcontag", "Social influence on dishonesty: norms, observed peers, contagion", "cheat"),
    ("academic", "Academic cheating & peers", "cheat"),
    ("ethics", "Behavioural ethics: dishonesty paradigms & meta-analyses", "cheat"),
    ("vr", "Experiments & VR on situational peer influence", "bridge"),
    ("person", "Self-control, personality & susceptibility to peers", "bridge"),
    ("online", "Online peers & cyber-offending", "bridge"),
    ("theory", "Differential association & social learning", "crim"),
    ("delpeers", "Delinquent peers & peer influence on delinquency", "crim"),
    ("netsel", "Selection vs influence: social-network studies", "crim"),
    ("situ", "Unstructured socializing & situational peer effects", "crim"),
    ("cooff", "Co-offending & group crime", "crim"),
    ("gangs", "Gangs & troublesome youth groups", "crim"),
]
THEME_STRAND = {t[0]: t[2] for t in THEMES}


def theme_for(t, a, venue=""):
    x = t + " . " + a
    if has(r"virtual reality|\bVR\b|immersive|virtual environment|head-mounted|simulated (city|environment|street)", x[:len(t) + 600]) \
            and has(r"peer|friend|group|partner|co-?offend|social", x):
        return "vr"
    if has(r"experiment|virtual|\bVR\b|vignette|simulat|laboratory|lab study", t) and \
            has(r"peer|friend|group|partner|co-?offend|accomplice|crowd", t) and \
            has(r"delinquen|crim|offend|deviance|deviant|antisocial|risk|theft|steal|rule", t):
        return "vr"
    if has(r"\bonline|cyber|social media|internet|digital|facebook|instagram|twitter|tiktok|snapchat|gaming|hacking|hacker", t) \
            and not has(r"academic|exam|plagiar|e-learning|student", t):
        return "online"
    if has(r"self-control|self control|personality|impulsiv|short-term mindset|callous|temperament|psychopath|dark triad|"
           r"honesty-humility|HEXACO|big five|susceptib|resistance to peer|resistant to peer|low self|traits?\b|"
           r"individual differences|executive function|sensation[- ]seeking|genetic|polygenic|gene-environment", t):
        return "person"
    if has(DISHON, t) or has(r"collaborative dishonesty|corrupt collaboration|group dishonesty|joint dishonesty", t):
        if has(r"academic|student|\bexams?\b|examination|plagiar|school|classroom|universit|college|\bcourse|homework", t):
            return "academic"
        if not has(DISHON, t):
            return "collab"
        if has(r"collaborat|joint|group|team|dyad|pair|partner|together|collective|coordinat|sequential|interdependen|"
               r"corrupt|bribe|co-?operat|leader|in-?group|unethical pro-?group", t):
            return "collab"
        return "dcontag"
    if has(r"co-?offend|accomplice|group offending|group crime|lone offender|solo offend|partners in crime|crime partner|"
           r"co-?perpetrat|multiple[- ]perpetrator|group (rape|sexual)|criminal network|criminal collaborat|"
           r"recruit|criminal group|organi[sz]ed crime|burglars?\b.*\b(group|together|partner)|pairs of offenders", t):
        return "cooff"
    if has(r"\bgangs?\b|troublesome youth|street group|youth groups", t):
        return "gangs"
    if has(r"differential association|social learning|definitions favorable|Sutherland|Akers", t):
        return "theory"
    if has(r"deviancy training|peer contagion|iatrogenic|aggregat|group intervention|grouping|deviant peer contagion|"
           r"contagion of (deviance|aggression|antisocial)", t):
        return "deviancy"
    if has(r"unstructured|situational|hanging out|time (spent )?with peers|space-time|routine activit|peer presence|"
           r"presence of peers|in the company|group context|with whom|where|leisure|nightlife|street", t) and \
            has(r"delinquen|crim|offend|deviance|violen|antisocial", t):
        return "situ"
    if has(r"risk[- ]?taking|risky|peer presence|presence of peers|driving|passengers|reward|neural|brain|fMRI|"
           r"decision[- ]making|watched|observed by|audience", t):
        return "risk"
    if has(r"conform|social norm|descriptive norm|injunctive norm|norm violat|social contagion|behavio(u)?ral contagion|"
           r"litter|imitat|obedien|majority|social proof|norm perception|spread|cross-?norm|minority influence", t):
        return "conform"
    if has(r"network|SIENA|stochastic actor|selection|homophily|co-?evolution", t) and \
            has(r"delinquen|crim|offend|deviance|deviant|antisocial|violen|aggress|weapon|externali|theft", t):
        return "netsel"
    if has(r"deviant peer|deviant friend|antisocial peer|antisocial friend|aggressive peer|peer deviance|deviant talk|"
           r"deviant behavio", t) and not has(r"crim|justice|delinquen", venue) and not has(r"delinquen", t):
        return "deviancy"
    if has(r"friendship quality|romantic|dating|popular|status|rejection|rejected|best friend|relationship|sibling|"
           r"marriage|spouse|girlfriend|boyfriend|friendship (stability|dissolution|formation)|close friend|attachment", t):
        return "relat"
    if has(r"delinquen|crim|offend|arrest|justice", t) or has(r"crim|delinquen|justice|deviant behavior|offender", venue):
        return "delpeers"
    if has(r"selection|influence|socializ|homophily|similarity|pressure|susceptib|peer effects?", t):
        return "selinf"
    return "selinf" if has(r"psycholog|child|adolesc|develop|youth|personality|social", venue) else "delpeers"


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
    ("Social network analysis", r"social network analysis|peer nomination|network analysis|SIENA|stochastic actor|friendship networks?|network data"),
    ("Simulation / modelling", r"agent-based|simulation model|computational model"),
    ("Legal / doctrinal analysis", r"criminal law|legal analysis|legislat|doctrin|statut"),
    ("Program evaluation", r"program evaluation|evaluat(e|ed|ion) (of )?(a |the )?(\w+ ){0,3}(program|programme|"
                           r"training|intervention|campaign)"),
    ("Economic game / cheating task", r"die[- ]roll|dice|coin[- ]?(flip|toss)|matrix task|sender-receiver|deception game|"
                                      r"public goods game|prisoner's dilemma|ultimatum|dictator game|cheating game|"
                                      r"reporting task|mind game"),
    ("Space-time budget", r"space-time budget|time diary|experience sampling|ecological momentary"),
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
    ("Economics & management", r"econom|games and economic|organizational behavior|organization science|"
                               r"management|business ethics|decision processes|experimental economics|finance"),
    ("Computing", r"computer|computing|CHI|ACM|IEEE|informatics|cyberpsychology|human factors"),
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
        return "Computing"
    if "Medicine" in f or "Health" in f or "Nursing" in f:
        return "Public health"
    if "Economics" in f or "Business" in f:
        return "Economics & management"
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
                                     headers={"User-Agent": "partnersincrime-overview-update/1.0"})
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
    if theme is None and not relevant(t, a, w.get("type"), w.get("language")):
        return None
    loc = w.get("primary_location") or {}
    src = (loc.get("source") or {})
    venue = src.get("display_name") or ""
    th = theme or theme_for(t, a, venue)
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
