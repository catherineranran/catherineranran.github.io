"""Field extraction for the Future of Crime literature map (AI-enabled crime, machines as agents of
harm, how people judge harm done by machines, and methods for studying crime before it arises).

Adapted from the futureU-overview map: the generic parts (abstract rebuild,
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
AIW = (r"artificial intelligence|\bA\.?I\.?\b|machine learning|deep learning|neural network|algorithm|robot|"
       r"language models?|\bLLMs?\b|ChatGPT|\bGPT|generative|chatbot|autonomous|automat|machines?\b|\bbots?\b|"
       r"intelligent (agent|system)|artificial agent|deep ?fake|synthetic|computer|smart contract|drone")
CRIMEW = (r"crim|offend|offence|offense|fraud|scam|phish|terror|illegal|illicit|malicious|misuse|abuse|harm|threat|"
          r"attack|extort|exploitation|trafficking|launder|theft|hack|malware|ransomware|deceiv|decept|cybercrime|"
          r"security|police|policing|forensic|victim|violence|weapon|disinformation|misinformation|fake news|"
          r"propaganda|child sexual|CSAM|porn|non-?consensual|image-based|deviance|wrongdoing|collusion|"
          r"impersonat|identity|manipulat|sabotage|jailbreak|dual[- ]use|danger|risk")
OFF = (r"cancer|tumou?r|diagnos|patient|clinical|medical|surg(ery|ical)|radiolog|disease|covid|pandemic|"
       r"\brats?\b|\bmice\b|mouse|agricultur|\bcrops?\b|soil|forest|water|energy|power (grid|system)|smart grid|"
       r"supply chain|tourism|hotel|\bbrand|consumer|customer|marketing|advertis|retail|frontline|service robot|"
       r"service encounter|banking|stock market|stock price|portfolio|credit card|insurance claim|\btax(es|ation)?\b|accounting|auditor|"
       r"education|teaching|students?\b|classroom|learning analytics|plagiarism|academic integrity|essay|"
       r"manufactur|industr(y|ial) 4|logistic|warehouse|\bconstruction|\bmining|\boil\b|traffic (flow|signal|prediction)|"
       r"intrusion detection|anomaly detection|network traffic|\bIoT\b|internet of things|botnet detection|"
       r"spam filter|android malware|malware (detection|classification)|ransomware detection|"
       r"\brecommend(er|ation system)|e-commerce|sentiment|emotion recognition|speech recognition|music|\bart\b|artist|copyright|"
       r"journalism|newsroom|translation|surveillance capitalism|smart city|urban (planning|mobility)|"
       r"swarm|multi-robot|path planning|navigation|manipulator|grasp|exoskeleton|prosthe|wheelchair|"
       r"elderly care|older adults|dementia|autism|child-robot|children with|nursing|caregiv|companion robot|"
       r"sex robot|sexbot|religio|theolog|spiritual|medicine|physician|health ?care|hospital|drug|pharma|"
       r"biodiversity|species|pollinat|ecosystem|shorebird|\bsport|basketball|athlet|firefight|wine|BIM\b|"
       r"\bhand\b|arm control|tactile|dexterous|prosthe|chef|food|slot machine|self-congruence|parasocial|"
       r"social anxiety|loneliness|project manag|\bSMEs?\b|skills|workforce|employee|human resource|"
       r"digestion|bacter|saccad|ergonom|silicon subjected|crystal|epidemic|cardiac|CPR|bystander awareness|"
       r"user awareness|incarcerat|pretrial detention|pre-trial detention|maltreatment|evidence from randomly|"
       r"juvenile|employment|crime rates in|economic crisis|street view|built environment|urban environment")
SKIP_TYPES = {"erratum", "paratext", "peer-review", "supplementary-materials", "dataset", "software",
              "editorial", "letter", "retraction", "other", "grant", "standard", "libguides", "report-component"}
STOP = re.compile(r"\b(dan|terhadap|pengaruh|yang|dengan|untuk|perilaku|pada|siswa|analisis|de la|del|"
                  r"und|der|die|das|des|les|el|los|las|para|com|uma|dos|nas|una|sobre|na|il|della|dei|"
                  r"im|zur|zum|einer|eines|uber|über)\b", re.I)

VR = r"virtual reality|\bVR\b|virtual environment|immersive|virtual burglary|head-mounted"
VRCRIME = (r"crim|offend|offence|aggress|bystander (respon|interven|behavio)|violen|burglar|theft|shoplift|polic|"
           r"deviance|deterr|guardian|forensic|victim|fear of crime|antisocial|delinquen|prison|future self")
DEEPFAKE = r"deep ?fakes?|deep-fakes?|(AI|deep|fake|generat|manipulat)\w*.{0,40}synthetic media|synthetic media.{0,40}(AI|deep|fake|disinform|manipul|harm|crime|law)|face ?swap|voice clon|cloned voice|AI-generated (image|video|voice|face|porn)|synthetic (image|video|face|voice|identit)|nudif|undress"
DFDETECT = r"swapping|reenactment|disruption|adversarial|provenance|processing techniques|approaches|optical flow|lip movement|ensemble|tracking|detect|forensic|dataset|benchmark|network|localization|classifier|recognition|spotting|exposing|fingerprint|artifact|frequency|generaliz|transformer|convolution|frame"
LLM = r"language models?|\bLLMs?\b|ChatGPT|\bGPT|generative AI|generative artificial|AI-generated|chatbot|foundation model"
LLMMIS = (r"phish|fraud|scam|cybercrime|malware|malicious|misuse|jailbreak|hack|social engineering|crime|criminal|"
          r"attack|dual[- ]use|decept|disinformation|misinformation|propaganda|weapon|bioweapon|exploit|offensive|"
          r"threat|harm|abuse|red[- ]team|unsafe|safety (training|alignment)|prompt injection|ransomware|extort|"
          r"impersonat|radicali|extremis|terror|persuasi|manipulat")
SIM = (r"agent-based|agent based|simulat|computational model|generative agents|LLM agents|language model agents|"
       r"multi-agent|synthetic population|digital twin|silicon (sample|subject)|homo silicus|"
       r"(replace|substitute|stand in for) (human|participants)|in silico")
FORESIGHT = (r"horizon scanning|delphi|futures (research|studies|thinking)|foresight|scenario planning|science fiction|"
             r"sci-fi|speculative (design|fiction)|design fiction|futures? workshop|crime harvest|sandpit|"
             r"anticipat\w* (crime|threat|harm)|emerging threats|imagining future crime|pre-crime")
PSYCH = (r"people|perceiv|perception|perceptions|judg|attribut|human-robot|\bHRI\b|participants|public|lay\b|"
         r"humans? (vs|versus|and)|than humans|compared|experiment|survey|observers|users'?|mind|anthropomorph|"
         r"intentional|blame|forgiv|outrage|dehumaniz|empath|moral (norms?|evaluat|condemn|psycholog|patient|status)|"
         r"cognit|social|trust")
LEGAL = (r"criminal|liabil|\blaws?\b|legal|personhood|mens rea|culpab|tort|jurisprud|statut|regulat|rights|"
         r"court|prosecut|sentenc|penal|punish|sanction|doctrine|legislat|juridic|code\b|directive|"
         r"electronic pers|corporate|negligen|accountab")
PSYCHX = (r"people|perceiv|percept|judg|attribut|human-robot|\bHRI\b|participants|public|observers|"
          r"humans? (vs\.?|versus|and)|than humans|compared|experiment|survey|\blay\b|scale|do we|parallel|"
          r"evaluate|desire for|why (machines|AI)|faulted")
PHIL = (r"responsibility gaps?|retribution gap|moral agen|machine ethic|artificial moral|machine moral|moral machines?\b|"
        r"moral patien|moral status|kantian|robot ethic|roboethic|"
        r"meaningful human control|killer robot|autonomous weapon|lethal autonomous|moral responsib|"
        r"responsibility for|who is responsible|many hands|techno-responsibility|holding (robots|machines|AI)")
AGENT = (r"machine behaviou?r|agentic|AI agents?|autonomous agents?|artificial agents?|LLM agents?|language model agents?|"
         r"algorithmic collusion|collud|AI decept|decepti\w+ AI|AI risk|catastrophic risk|existential risk|"
         r"dangerous capabilit|frontier AI|hard AI crime|criminology of machines|AI safety|rogue AI|"
         r"misaligned|alignment faking|scheming|sleeper agent|power-seeking|loss of control")
AGENTHARM = (r"crim|harm|risk|misuse|decept|deceiv|collu|safety|danger|catastroph|malicious|attack|behaviou?r|law|"
             r"liab|responsib|govern|accountab|ethic|moral|sabotage|manipulat|lie|lying|cheat|threat|rogue|control")
AV = (r"autonomous vehicles?|self-driving|driverless|automated vehicles?|autonomous cars?|automated driving|"
      r"robo-?taxi|autonomous driving|automated cars?")
AVHARM = (r"ethic|moral|liab|responsib|blame|\blaws?\b|legal|dilemma|trolley|criminal|culpab|kill|sacrific|tort|"
          r"accident-algorithm|crash algorithm|crash optimi|ethics setting|ethical knob|necessity")
DILEMMA = r"trolley (problem|dilemma|case|paradigm)|trolleyology|moral dilemma|moral machine|sacrific|footbridge|dilemmas? of|social dilemma|moral decisions?|utilitarian"
CYBER = r"cyber ?crime|cyber-crime|cybercriminal|cyber criminal|online crime|internet crime|computer crime|digital crime|virtual criminality|e-crime|high-tech crime|technology[- ](enabled|facilitated) crime"
FUTCRIME = (r"future of crime\b(?! (data|mapping|prevention))|future crimes:|crimes? of the future|crime exponentiation|"
            r"technology and crime|crime and technology|technolog\w* (of|and) crime|crime science and technolog|"
            r"crime harvest|virtual criminality|novelty of .?cybercrime")
PREDPOL = (r"predict|forecast|prediction|predictive|hot ?spot|recidivism|risk assessment|sentencing|bail|pretrial|"
           r"COMPAS|facial recognition|face recognition|crime (detection|analysis|classification|mapping|data)|"
           r"detect|classif|identif|surveillance|CCTV|intrusion|fraud detection|anomaly|investigat|evidence|"
           r"digital forensic|forensic (analysis|investigation|science)|legal (judgment|document|text)|"
           r"judicial decision|court decision|legal research|lawyer|legal profession|legal services")


def raw_class(t, a, wtype, lang, abstract_ok=False):
    """Theme id for a relevant work, or None. Decided on the title;
    abstract_ok lets the abstract supply the topic (used for named works)."""
    if not t or wtype in SKIP_TYPES or lang not in ("en", None):
        return None
    if len(STOP.findall(t)) >= 2:
        return None
    x = t if not abstract_ok else t + " . " + a
    if has(OFF, t):
        return None
    if has(VR, t) and has(VRCRIME, t) and not has(
            r"training|crime scene|forensic|treat|therap|rehabilitat|pedagog|eyewitness|interpret|healing|survivor|STEM|"
            r"nausea|wolfson|investigat|suspect|concealed|line-?up|after-action|intellectual disabilit|CU traits|"
            r"intervention|mock crime|stress inoculation|officers|neural correlates|correctional|treat offenders|"
            r"child sexual offenders|software for|collaborative tool|myth or reality|scoping review of sexual", t):
        return "vr"
    if has(DEEPFAKE, t):
        return "deepfake"
    if has(r"agent-based|agent based|simulat|computational model", t) and has(
            r"crim|offend|burglar|robber|polic|deterr|theft|violen|terror|fraud|guardian|victim", t) and not has(
            r"training|DNA|amnesia|rorschach|eye tracking|knife|reentry|custody|forgetting|lethal force|use[- ]of[- ]force|"
            r"mock crime|Y-STR|gloves|emotions expressed|mental health|criminal proceedings|analysis systems", t):
        return "sim"
    if has(r"generative agents|silicon (samples?|subjects)\b|homo silicus|out of one, many", t) or (
            has(LLM + r"|\bAI\b|LLM-driven|language model", t) and has(
                r"simulat\w* (human|participants|subjects|survey|society|social)|(replace|substitute|stand in for) "
                r"(human|participants)|as (participants|subjects|simulated)|human (samples|behaviou?r|trust)", t)):
        if not has(r"benchmark|penetration|vulnerab|epidemic|conversational QA|question answering", t):
            return "sim"
    if has(FORESIGHT, t) and has(r"crim|polic|security|terror|\bAI\b|artificial intelligence|cyber|robot|killer", t) \
            and not has(r"pathology|healthcare|business|manag|maturity model|strategic decision|resilience|elderly|"
                        r"colonoscop|carcinoma|policy research|bio-based|strategic risk|camera cars|judgment call|"
                        r"data-supported|current practices", t):
        return "foresight"
    if has(AIW, t) and has(r"dishonest|unethical behaviou?r|corrupt good|cheating|lying", t) and not has(
            r"detect|students|academic|exam|essay|plagiar", t):
        return "agents"
    if has(LLM, t) and has(r"criminolog|criminal (behaviou?r|decision)|offender decision", t):
        return "sim"
    if has(LLM, t) and has(LLMMIS, t) and not has(r"detect|detection|defend|defen[cs]e|deobfusc|log analysis|growth hacking|"
                                                 r"reward hacking|software security|tracker|forensic image|ethical hacker|"
                                                 r"malicious url|statistical language model|for fraud|fraud detection", t):
        return "llmmisuse"
    if has(r"jailbreak|prompt injection|adversarial attacks? (on|against) (aligned )?(large )?language|"
           r"red[- ]teaming (large )?language|universal and transferable adversarial", t):
        return "llmmisuse"
    if has(AGENT, t) and has(r"moral|ethic|conscious|abus", t) and not has(r"collu|decept|crim|judg|attribut|percep|"
                                                                       r"perceiv|people|turing test|managerial", t):
        return "gap"
    if has(r"catastrophic risk|existential risk|global catastrophic", t) and not has(r"\bAI\b|artificial|machine|superintellig", t):
        return None
    if has(AGENT, t) and has(r"criminal|liab|personhood|respondeat|\blaws?\b|legal", t) and not has(r"collu", t):
        return "liability"
    if has(AGENT, t) and has(r"attribut|judg|percep|perceiv|people|turing test", t):
        return "blame"
    if has(AGENT, t) and has(r"security|zero-trust|runtime|monitoring|reliab|benchmark|bench\b|eval|index\b|architecture|"
                             r"protocol|interactive|e-business|managerial|behavior trees|shill|living things|"
                             r"self-control to autonomy|cybersecurity|social behavior|homo agenticus|accountability, and", t) \
            and not has(r"sabotage|dangerous capabilit|decepti|collu|catastroph|crim|exploit|attack", t):
        return None
    if has(AGENT, t) and has(AGENTHARM, t) and not has(r"control strateg|formation|consensus|shop floor|social laws|"
                                                        r"privilege control|information-flow|memory|mobile autonomous", t) and not has(r"benchmark|framework for (building|developing)|tool use|"
                                                        r"reasoning|planning|software|web navigation|GUI", t):
        return "agents"
    if has(r"blame|blamed|faulted|culpab|punish|wrongdoing", t) and has(AIW + r"|vehicle|self-driving", t) and \
            has(PSYCH + r"|faulted|blamed|blame", t) and not has(r"criminal law|legal|\blaws?\b|liabil", t):
        return "blame"
    if has(AV, t) and has(AVHARM, t) and not has(r"decision-making (for|of)|traffic law adaptive|control law|"
            r"responsibility-sensitive safety|testing|probit|game-theoretic|blockchain|maritime|cyberattack|"
            r"human-in-the-loop|data protection|privacy|DQN|model-to-decision|evaluation tool|commonsense tests|"
            r"legal decision-making for|cybersecurity breaches|safety and liability of", t):
        return "dilemma" if has(DILEMMA + r"|people|public|preferences|judg|attitud|perceiv", t) else "av"
    if has(DILEMMA, t) and has(AIW + r"|vehicle", t) and not has(r"disclosure|news|CNI model|CAN algorithm|kidney|"
                                                                  r"project success|compassionate|navigating", t):
        return "dilemma"
    if has(r"moral machines?\b", t):
        return "gap"
    if has(r"trolley (problem|dilemma|case)|trolleyology|killing, letting die", t):
        return "dilemma"
    if has(AIW, t):
        if has(r"mind perception|mind attribution|perceiving a mind|uncanny|dehumaniz|moral typecasting|agency attribution|"
               r"attributions? of (mind|agency|intent)|intentional stance|seeing human|mind in the machine|"
               r"intentional agents?|human-like|humanlike", t) or (has(r"anthropomorph", t) and has(r"moral|blame|danger|harm|legal|empathy|violen|dishonest|risk|mind|"
                                                    r"ethic|three-factor|seeing human|intentional", t) and not has(
                   r"design cues|chatbot hype|service|user|appearance|gesture|co-evolution|brain|mirror neuron|"
                   r"interaction quality|psychological distance|closer|robot hand", t)):
            if has(r"gripper|fingertip|job insecurity|social support|storytelling|business types|factory|restaurant|"
                   r"barista|robo-advisor|charitable|endorsers|news|satisfaction|elder|organization and management", t):
                return None
            return "mind"
        if (has(r"blame|blaming|punish|forgiv|outrage|faulted|wrongdoing", t) or (has(
                r"moral(ly)? (respons|accountab|judg|norm|evaluat|condemn|attribut)|responsibility attribution|"
                r"attributions? of (responsib|intent|blame)|accountable for|harm it causes|moral agen|moral patien|"
                r"moral character|moral agents?", t) and has(PSYCHX, t))) and not has(
                r"soccer|reinforcement|predicting criminal|blame machine|human error", t) and not has(r"criminal law|legal|\blaws?\b|liabil|fairness|governance|"
                                                     r"design|transparen|explainab|reinforcement|praise|practitioner|"
                                                     r"social media|authorship|reward", t):
            return "blame"
        if has(PHIL, t) and not has(r"weapons detection|YOLO|ancillary justice|novel\b", t):
            if has(r"judg|attribut|percep|perceiv|people|turing test", t) and not has(r"legal|criminal", t):
                return "blame"
            return "gap"
        if has(r"criminal (liabil|responsib|law)|mens rea|liabil|personhood|legal person|electronic person|culpab|"
               r"punish|penal|legal (status|subject|responsib)|crimes? (by|of|committed by|involving) (AI|artificial|"
               r"robots|machines)|robots? kill|\blaws? of robot|robots? (and|as) (legal|products)|under criminal law", t) \
                and has(r"artificial intelligence|\bAI\b|robot|autonomous|algorithm|machines without|electronic person|"
                        r"intelligent|software|automated|bots?\b", t) \
                and not has(PREDPOL + r"|criminal justice|criminal courts|judicial|criminality|inequality|"
                                      r"pair programmer|abuse liability|trust of|machine learning (reveals|approach)|"
                                      r"rockburst|functional connectivity|crimmigration|platform|outer space|maritime|"
                                      r"oncology|FDA|mushroom|love relation|natural law|recon approach", t):
            return "liability"
        if has(r"machine ethic|robot ethic|roboethic|moral (agent|agency|machine|status|patien|responsib)", t) \
                and not has(r"children|drug|business", t):
            return "gap"
        if has(CRIMEW, t) and has(r"crim|offend|fraud|scam|terror|malicious|misuse|illegal|illicit|extort|traffick|"
                                  r"launder|theft|exploitation|weapon|cybercrime|abuse|victim|harm|threat|deviance|"
                                  r"wrongdoing|deceiv|decept", t):
            if has(PREDPOL + r"|prevent|combat|fight|compliance|against|rates|reduction|reduce|terrain|"
                   r"techniques|learning models|criminology:|algorithmic criminology|precision policing|publications|"
                   r"bias|portrayals|rehabilitation|monitoring", t) and not has(
                       r"malicious|misuse|threat|abuse of|enabled|facilitat|weapon|by (AI|robots)|AI crime|"
                       r"intelligence crime|primer", t):
                return None
            if has(r"detect|detector|deobfusc|log analysis|analysis of|management system|tracking a criminal|crime analysis|"
                   r"scopus|web crawling|platform governance|biometric|rockburst|recon approach|love relation|criminality|"
                   r"criminal justice|criminal proceedings|criminal law|fair trial|algorithmic justice|algorithmic tools|"
                   r"use of algorithms|algorithms in policy|financial crime detection|fraud algorithm|financial fraud|"
                   r"terrorism events|heavy vehicles|cybercriminal markets|surface web|traffic detection|API misuse|"
                   r"publications|implicit data crimes|racial equity|algorithmic risk|human psychology in online", t):
                return None
            if has(r"automation: use|temporary autonomous|fear of crime", t):
                return None
            if has(r"crim|offend|fraud|scam|terror|malicious|misuse|illegal|illicit|extort|traffick|launder|"
                   r"theft|exploitation|weapon|cybercrime|deviance|wrongdoing", t):
                return "aicrime"
    if has(CYBER, t) and not has(PREDPOL + r"|business|enterprise|blockchain|india|indonesia|nigeria|bangladesh|"
                                          r"pakistan|malaysia|countries|analytics|smart|laws\b|cases?\b", t):
        return "cyber"
    if has(FUTCRIME, t):
        return "cyber"
    return None


# ------------------------------------------------------------------- themes
THEMES = [  # id, label, strand  (strand: tool | agent | judge | bridge)
    ("aicrime", "AI-enabled crime & foreseeable threats", "tool"),
    ("llmmisuse", "LLM misuse: phishing, fraud, jailbreaks & malware", "tool"),
    ("deepfake", "Deepfakes, synthetic media & image-based abuse", "tool"),
    ("cyber", "Cybercrime, technology & crime opportunities", "tool"),
    ("liability", "Criminal liability & legal personhood of AI and robots", "agent"),
    ("gap", "Responsibility gaps, machine ethics & moral agency", "agent"),
    ("av", "Autonomous vehicles: liability & harm", "agent"),
    ("agents", "AI agents, machine behaviour & AI risk", "agent"),
    ("blame", "Blame, punishment & responsibility attributed to machines", "judge"),
    ("dilemma", "Moral norms & dilemmas for robots and self-driving cars", "judge"),
    ("mind", "Mind perception, anthropomorphism & intent", "judge"),
    ("foresight", "Futures, horizon scanning & science-fiction methods", "bridge"),
    ("sim", "Simulation, agent-based & LLM-agent models", "bridge"),
    ("vr", "Virtual reality & scenario methods in criminology", "bridge"),
]
THEME_STRAND = {t[0]: t[2] for t in THEMES}
THEME_DESC = {
    "aicrime": "How offenders use AI and how criminology, crime science and AI ethics map the foreseeable threats: AI-enabled crime, malicious use of AI, AI and organised crime, fraud and terrorism.",
    "llmmisuse": "Misuse of large language models and generative AI: phishing and scam generation, malware, social engineering, disinformation, jailbreaks and red-teaming of safety training.",
    "deepfakes": "",
    "deepfake": "Deepfakes and other synthetic media as instruments of fraud, extortion, image-based sexual abuse and disinformation, their legal treatment, and the most-cited detection work.",
    "cyber": "Cybercrime and how new technology changes crime opportunities: routine activity theory, the novelty of cybercrime, crime science and the future of crime.",
    "liability": "Whether and how criminal law can hold AI systems, robots or the people behind them liable: mens rea, legal personhood, corporate and product liability.",
    "gap": "Philosophy and ethics of machines that cause harm: responsibility and retribution gaps, artificial moral agents, machine ethics, autonomous weapons and meaningful human control.",
    "av": "Self-driving cars and other automated vehicles that cause harm: liability, crashes, regulation and responsibility.",
    "agents": "AI systems as agents: machine behaviour, agentic AI, AI deception and collusion, AI risk, and 'hard AI crime' that no human intended.",
    "blame": "How people blame, punish and hold responsible robots, AI agents and algorithms that cause harm, compared with human agents.",
    "dilemma": "Moral norms people apply to machines in dilemmas: the trolley problem, the social dilemma of autonomous vehicles and the Moral Machine experiment.",
    "mind": "How people perceive mind, agency and intent in machines: mind perception, anthropomorphism and the attribution of intentionality.",
    "foresight": "Methods for anticipating crime and harm before they arise: horizon scanning, Delphi studies, expert sandpits, futures studies and the science fiction science method.",
    "sim": "Simulating crime and human behaviour: agent-based models of crime, computational criminology, and large language model agents that stand in for people.",
    "vr": "Virtual reality and scenario methods that let researchers study criminal decisions, aggression, bystanders and guardianship in situations that cannot be staged safely, including the MAXLab VR work.",
}
del THEME_DESC["deepfakes"]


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
    ("Horizon scanning / Delphi", r"horizon scanning|delphi|sandpit|expert workshop|futures workshop"),
    ("Red-teaming / LLM evaluation", r"red[- ]team|jailbreak|benchmark|we (evaluate|test) (gpt|llms?|large language)"),
    ("LLM-agent simulation", r"generative agents|LLM agents|language model agents|LLM-driven agents|simulated (agents|participants)"),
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
    ("Law", r"law review|criminal law|legal studies|jurisprud|law journal|journal of law|law (&|and) (technology|society|"
            r"innovation|ethics|policy|contemporary|economics)|computer law|(?<!crime & )\blaw\b(?! and human behavior)|legal"),
    ("Ethics & philosophy", r"philosoph|ethics|minds and machines|\bAI ?& ?society|AI and society|synthese|"
                            r"journal of applied ethics|ethical theory|moral"),
    ("Human–robot interaction", r"human-robot|\bHRI\b|robot and human interactive|RO-MAN|social robotics|robotics"),
    ("Criminology", r"crim|delinquen|justice|policing|police|deviant|victimology|offender|violence and victims|"
                    r"homicide|forensic|aggressive behavior"),
    ("Clinical psychology & psychiatry", r"psychiatr|clinical psych|abnormal|psychopatholog|behaviou?r research and therapy|"
                                         r"cognitive therapy|depress|anxiety|suicid|affective disorders|mental health|"
                                         r"addict|substance|alcohol|drug and alcohol|cognition and emotion"),
    ("Neuroscience", r"neurosci|neuroimag|neuropsych|neurobiol|brain|cortex|hippocamp"),
    ("Economics & decision science", r"econom|finance|financial|marketing|consumer|decision making|decision processes|"
                                     r"management science|risk and uncertainty|econometrica|quarterly journal|"
                                     r"american economic"),
    ("Computing & security", r"computer|computing|\bCHI\b|ACM|IEEE|USENIX|security|privacy|arxiv|neural information|"
                             r"learning representations|machine learning|artificial intelligence|NeurIPS|ICML|ICLR|ACL|"
                             r"EMNLP|AAAI|cyberpsychology|human factors|digital|virtual reality|presence"),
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
        return "Computing & security"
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
                                     headers={"User-Agent": "futurecrime-overview-update/1.0"})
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
