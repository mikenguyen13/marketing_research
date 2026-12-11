"""Paper-type dictionary for the journal-taste chapter.

Each paper type is a list of regular expressions matched (case-insensitive) against
title + abstract. A paper can carry several types; "multi-method" is derived later
from the number of distinct design families it carries. Patterns were written from
the method vocabulary of each field and then pruned against the hand-coded
validation sample (validation/), so every change here must be followed by a rerun of
03_validate.py.

Design families group types that are alternative ways of producing evidence, so
that a paper using a lab experiment and a field experiment counts as two designs,
while a paper tagged both "quasi-experiment" and "archival" counts as one.
"""
import re

TYPES = {
    # ---- theory without data -------------------------------------------------
    "analytical": [
        r"game[- ]theor", r"\bwe (develop|build|construct|propose|present|analy[sz]e|study) an? (\w+[- ])?(stylized|analytical|theoretical|formal|game[- ]theoretic|principal[- ]agent|signaling|signalling|search|dynamic|competitive|economic|mathematical) model",
        r"\b(stylized|analytical|theoretical|formal) model", r"\bnash equilibri", r"subgame", r"perfect bayesian",
        r"\bequilibri(um|a) (analysis|outcome|strateg|price|in which)", r"\bin equilibrium\b", r"principal[- ]agent",
        r"mechanism design", r"\bwe (characteri[sz]e|derive) (the )?(optimal|equilibrium)", r"\btheorem\b",
        r"\bour model (shows|predicts|implies|suggests)", r"\bthe model (shows|predicts|implies)",
        r"\bwe model\b", r"\bmodel(l)?ing framework\b", r"closed[- ]form", r"\bmathematical model",
        r"\b(construct|constructs|present|presents|develop|develops|build|builds) an? (?!(?:[\w-]+ ){0,3}(?:mediation|conceptual|research|regression|econometric|empirical|statistical|integrative|structural equation|measurement|process|multilevel|theoretical framework))([\w-]+ ){0,3}model\b",
        r"\bequilibrium\b", r"\b(capacity|contest|signaling|bargaining|stackelberg|cournot|bertrand) game", r"\bmonopolist|\bmonopoly firm|\bduopol|\boligopol",
        r"\blife[- ]cycle model|\bnumerical solution of", r"\boptimal (\w+ ){0,2}(contract|capital structure|portfolio|mechanism)", r"\bin our model\b|\bour model (generates|implies|predicts)",
        r"\b(develop|develops|build|builds|construct|constructs|propose|proposes|present|presents) an? (\w+[- ]){0,2}(stylized|analytical|theoretical|formal|game[- ]theoretic|mathematical|economic) model",
    ],
    "optimization": [
        r"\balgorithm", r"\bheuristic", r"integer (linear )?program", r"\bmixed[- ]integer", r"linear program",
        r"dynamic program", r"approximation (ratio|guarantee|scheme|algorithm)", r"polynomial[- ]time", r"np[- ]hard",
        r"branch[- ]and[- ](bound|price|cut)", r"column generation", r"stochastic program", r"robust optimi[sz]",
        r"computational (experiments|results|study) (show|demonstrate|indicate)", r"\bsolution method",
        r"\bmarkov decision process", r"\boptimi[sz]ation (model|problem|approach|framework)", r"\bregret bound", r"\bconvex(ity)? ", r"\boptimal polic(y|ies)\b",
    ],
    "simulation": [
        r"agent[- ]based", r"simulation (model|study|experiment)", r"computational model", r"\bnk model",
        r"monte carlo simulation", r"\bwe simulate\b", r"\bsimulations? (show|reveal|suggest|indicate)",
    ],
    "conceptual": [
        r"\bwe (develop|advance|propose|offer|build|introduce|present) (a |an )?(new |novel |integrative |unifying |general )?(theory|theoretical (framework|model|perspective|account)|conceptual (framework|model)|typology|framework)",
        r"\bwe theori[sz]e\b", r"\bconceptual (framework|model|paper|article|analysis|foundation)", r"\bthis (essay|article|paper) (argues|develops|theorizes|proposes|offers|advances)",
        r"\bwe argue that\b", r"\btheoretical (contribution|implications for theory)", r"\bpropositions?\b", r"\bresearch agenda\b",
        r"\b(this|the) (essay|commentary)\b", r"\bspecial issue\b", r"\bwe (articulate|posit|develop the view|oppose)\b",
        r"\b(this|the present) (article|paper) (develops|argues|proposes|explains|offers|identifies and evaluates|introduces the concept)", r"\b(ontolog|epistemolog|philosophical assumptions)", r"\bresponse to\b",
    ],
    "review": [
        r"meta[- ]analy", r"systematic (literature )?review", r"literature review", r"\breview (of|the) (the )?(literature|research|extant)",
        r"\bwe review\b", r"\bthis review\b", r"\bscoping review", r"bibliometric",
        r"\bsurveys? the (\w+ ){0,2}(literature|evidence|research|body)", r"\bwe survey\b", r"\breview of (relevant |the |recent )?(academic |empirical |extant )?(research|literature|evidence|studies)",
        r"\bcharts the development", r"\banniversary article", r"\b(his|her) (career|contributions)\b",
    ],
    # ---- data-based designs ---------------------------------------------------
    "lab_experiment": [
        r"\b(lab|laboratory|online|controlled|incentivi[sz]ed|scenario[- ]based|vignette) experiments?",
        r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|multiple|several|\d+) (pre-?registered )?(lab |laboratory |online )?experiments\b", r"\bparticipants\b", r"\bbetween[- ]subjects", r"\bwithin[- ]subjects",
        r"\bmturk\b|mechanical turk|\bprolific\b", r"\bexperimental (evidence|studies|results|findings|participants|data)",
        r"\bpre-?registered (experiment|stud)", r"\bmanipulat(e|ed|ing|ion) ",
        r"\bexperimentally\b", r"\bexperimental (game|investigation|study|economics|market|test|paradigm|setting|evidence)", r"\bin (\w+ )?experiments?,",
        r"\b(eeg|electroencephalograph|event-related potential|erps?|fmri|eye[- ]tracking|reaction times?|microsaccades)\b",
        r"\b(volunteers|undergraduates|subjects were|children were asked)\b", r"\b(performed|completed) an? [\w-]+( [\w-]+)? task\b",
    ],
    "field_experiment": [
        r"field experiment", r"randomi[sz]ed (controlled |field )?(trial|experiment|evaluation)", r"\brct\b",
        r"\ba/b test", r"\brandomly (assign|allocat)", r"natural field experiment", r"large[- ]scale (randomized |field )?experiment",
    ],
    "quasi_experiment": [
        r"difference[- ]in[- ]difference", r"\bdid (design|estimat|approach|framework)", r"regression discontinuit",
        r"instrumental variable", r"\b2sls\b|two[- ]stage least squares", r"synthetic control", r"natural experiment",
        r"quasi[- ]experiment", r"exogenous (shock|variation|change|event)", r"plausibly exogenous", r"staggered (adoption|introduction|rollout|implementation)",
        r"\bevent[- ]study design", r"\bidentification strategy", r"\bexploit(s|ing)? (the |a |an )?(\w+ ){0,3}(variation|shock|discontinuit|reform|change|introduction)",
        r"\bcausal (effect|impact|evidence|identification)", r"propensity score", r"matched sample|matching (approach|estimator|design)",
    ],
    "structural": [
        r"structural (model|estimation|econometric|approach|demand)", r"\bestimate (a|an) (dynamic|structural)", r"dynamic discrete choice",
        r"\bcounterfactual (analys|simulation|experiment|polic)", r"\bblp\b", r"random[- ]coefficients? (logit|demand)",
        r"\bdemand (model|system|estimation)", r"\bwe estimate (the|a|an) (model|demand)", r"\bmodel (parameters|primitives) (are )?(estimated|recovered)",
        r"\bmodel[- ]fitting\b", r"\bfit(s|ting)? (the|our|a|this) (\w+ )?model to\b",
    ],
    "archival": [
        r"\bpanel (data|dataset)", r"\b(using|use|uses|analy[sz]e|analy[sz]ing|leverage|leveraging|exploit|exploiting|draw on|drawing on|employ) (a |an |the )?(unique |novel |large |rich |proprietary |comprehensive |new |longitudinal |hand[- ]collected )*(data|dataset|data set|sample|panel)",
        r"\b(sample|panel) of [\d,]+ ", r"\bfirm[- ]level\b", r"\bcompustat|crsp\b|\bsec filings|\b10-k", r"\barchival\b",
        r"\bevent study\b",
        r"\babnormal returns?", r"\bscanner data", r"\bsecondary data", r"\b(customer|transaction|purchase|household|firm|individual|store|user)[- ]level (data|panel|records)", r"\btobin", r"return on assets|\broa\b", r"\bjob (ads|advertisements|postings)",
        r"\b(publicly (listed|traded)|s&p 500|s&p 1500|fortune 500)", r"\bfunding rounds?", r"\bstock (market|returns|price)", r"\bfirm (performance|value)\b",
    ],
    "survey": [
        r"\bsurvey(s|ed)?\b", r"questionnaire", r"\brespondents\b", r"structural equation", r"partial least squares|\bpls[- ]sem",
        r"\bscale development|\bmeasurement (scale|invariance)", r"confirmatory factor", r"\bmulti-?source (data|survey)", r"\bdyadic data", r"\bmultilevel (data|model)",
        r"\b(sample|study|data|survey) (of|from) (more than |over |nearly )?[\d,]+ (employees|managers|individuals|respondents|entrepreneurs|students|workers|executives|ceos|consumers|adults|teachers|nurses|households|owners|founders|informants)",
        r"\bdata (were|was) collected from\b", r"\binformants\b", r"\bself[- ]report", r"\bprobability sample", r"\b(job applicants|field sample)\b",
    ],
    "qualitative": [
        r"qualitative", r"ethnograph", r"\binterviews?\b", r"\bcase stud(y|ies)", r"grounded theory", r"\binductive",
        r"\bfieldwork", r"netnograph", r"\bprocess (study|model) (of|based)", r"\bdiscourse analysis", r"\bnarrative analysis", r"participant observation",
        r"\bhermeneutic", r"\bfsqca|qualitative comparative analysis", r"\bin-depth", r"\barchival and interview",
    ],
    "ml_computational": [
        r"machine[- ]learning", r"deep[- ]learning", r"neural network", r"natural language processing|\bnlp\b", r"text (analysis|mining|analytics|as data)",
        r"topic model", r"large language model|\bllms?\b|\bgpt\b|generative ai|chatgpt", r"computer vision|image (data|analysis|recognition)",
        r"random forest|gradient boost|\bxgboost", r"\bbert\b|transformer model|embeddings?", r"\bsentiment analysis", r"\bcausal (forest|machine learning)|double(/debiased)? machine learning",
    ],
    "design_science": [
        r"design science", r"\b(we )?(design|develop|build|propose) (and (evaluate|test|implement)) (a|an) (novel |new )?(system|artifact|framework|method|approach|tool)",
        r"\bartifact\b",
    ],
    "methods": [
        r"\bwe (propose|develop|introduce) (a|an) (new |novel )?(method|methodology|estimator|approach|procedure|test|model) (for|to|that)",
        r"\bestimator\b", r"\bmonte carlo\b", r"\bbayesian (approach|method|model|estimation|inference)", r"\bmethodological",
        r"\bwe (propose|develop) (a|an) (new |novel )?(measure|metric|index)",
        r"\b(construct|introduce|propose|develop)s? (a|an) (new|novel|accurate|general) (index|measure|metric|approach|procedure|tool|method)", r"\bmethodological (brief|pitfalls)",
        r"\bnonparametric approach", r"\bbias and precision", r"\bcalibrate (these|the) models",
    ],
    "descriptive": [
        r"\bwe document\b", r"\bstylized facts?\b", r"\bdescriptive (evidence|analysis|study|statistics)", r"\bnew (fact|facts|measure|dataset|data set)\b",
        r"\bwe (measure|map|describe|characteri[sz]e) (the|how|trends)", r"\b(we|this paper) (provides?|offers?) (the first|new) (evidence|measure|look|systematic)",
    ],
    "prescriptive": [
        r"decision support", r"decision calculus", r"\bprescri(be|bes|ptive|ption|ptions)\b", r"\bwe optimi[sz]e\b",
        r"\boptimal (marketing|allocation|budget|spend|spending|pricing|price|policy|policies|schedule|assortment|targeting|investment|level)",
        r"\bdynamic optimi[sz]ation", r"\bprofit[- ]maximi[sz]ing (polic|strateg|allocation|price)", r"\bwhat (managers|firms|retailers|platforms) should\b",
        r"\b(managers|firms|retailers|platforms|policymakers) should\b", r"\bpolicy recommendations?\b",
        r"\boptimal (\w+ ){0,2}(policy|policies|strategy|strategies|design|designs|choice|allocation|location|contract|capacity)\b", r"\bhow (a|an|the)? ?\w+ should\b", r"\bshould choose\b",
    ],
    "new_phenomenon": [
        r"\b(emerging|nascent|new|novel|growing|increasingly (popular|common|prevalent|important))\s+(\w+\s+){0,2}(phenomen|practice|role|organizational form|governance structure|business model|market form)",
        r"\b(rise|emergence|proliferation|advent|spread) of (the )?(new )?\w+", r"\bincreasingly popular\b", r"\bgrowing number of (firms|companies|organizations|consumers|platforms)",
        r"\blittle is known about (this|these|the (new|emerging))", r"\bwhat (is|are) (a |an |the )?\w+( \w+)?\? ",
    ],
    "replication": [r"\breplicat(e|es|ed|ion|ions)\b", r"\breproducib", r"\bmany[- ]analysts"],
}

# generic empirical cues: count as archival only when no other design is named
ARCHIVAL_WEAK = re.compile("|".join([
    r"\b(?:we|the authors|they) (find|document|show|discover) (that|evidence)", r"\bempirical (analysis|evidence|results|findings|study|test|examination)",
    r"\bregression", r"\bstatistical model", r"\b(?:we|the authors|they) estimate\b", r"\bdata (from|on) ", r"\bevidence from\b",
    r"\b(positive|negative|significant) (association|relation|relationship|correlation)", r"\b(positively|negatively) (associated|related|correlated)",
]), re.I)
ARCHIVAL_STRONG_EXTRA = re.compile("|".join([
    r"\bpublic (companies|firms)|\blisted (firms|companies)", r"\bbank (branches|holding compan)", r"\b(mutual|hedge) funds?\b",
    r"\banalysts?'? (earnings )?forecasts", r"\bpatent (data|citations)", r"\bcensus\b", r"\bcounties\b|\bmetropolitan areas",
    r"\b\d{1,3}(,\d{3})+ (firms|observations|transactions|loans|deals|patents|households|customers|users|products|stores|posts|reviews|listings)",
    r"\b(eight|nine|ten|\w+) thousand (public )?(companies|firms)", r"\bwe track\b", r"\b(quarterly|annual|monthly|daily|yearly) (data|returns|observations|employment)",
    r"\bfield data\b|\bdata set of\b|\bdataset of\b", r"\blongitudinal (data|study of)", r"\bbanking laws|\bregulation (fd|nms)\b",
]), re.I)

# design families: alternative ways of producing evidence
FAMILY = {
    "analytical": "model", "optimization": "model", "simulation": "model",
    "conceptual": "conceptual", "review": "review",
    "lab_experiment": "lab_experiment", "field_experiment": "field_experiment",
    "quasi_experiment": "observational", "structural": "observational", "archival": "observational",
    "survey": "survey", "qualitative": "qualitative",
}
# types that are features, not designs (do not count toward multi-method)
FEATURES = ["ml_computational", "design_science", "methods", "descriptive", "prescriptive", "new_phenomenon", "replication"]

# JM/JMR/JCR abstracts speak of "the authors", not "we": let every "we" cue match both voices.
WE = r"\b(?:we|the authors|they) "
COMPILED = {k: re.compile("|".join(f"(?:{p.replace(chr(92) + 'bwe ', WE)})" for p in v), re.I)
            for k, v in TYPES.items()}

# writing-style markers
STYLE = {
    "we_first_person": re.compile(r"\bwe\b|\bour\b", re.I),
    "causal_language": re.compile(r"\bcaus(al|e|es|ed|ally)\b|\beffect of\b|\bimpact of\b", re.I),
    "mechanism": re.compile(r"\bmechanism|\bmediat|\bunderlying process|\bprocess evidence", re.I),
    "boundary": re.compile(r"\bmoderat|\bboundary condition|\bheterogene", re.I),
    "managerial": re.compile(r"managerial|\bmanagers\b|\bpractitioner|\bpolicy ?makers|\bpolicy implications", re.I),
    "theory_claim": re.compile(r"\bcontribut(e|es|ion|ions) to (the )?(literature|theory|research)|\bextend(s)? (the )?(literature|theory)", re.I),
    "question_title": re.compile(r"\?"),
    "colon_title": re.compile(r":"),
    "robustness": re.compile(r"\brobust(ness)?\b", re.I),
    "phenomenon_framing": re.compile(r"\b(emerging|nascent|new|novel|growing|increasingly (popular|common|prevalent|important))\s+(\w+\s+){0,2}(phenomen|practice|role|form|trend|organizational form|governance structure)|\b(rise|emergence|proliferation|advent) of\b|\bincreasingly popular\b|\bgrowing number of (firms|companies|organizations|consumers)", re.I),
    "welfare": re.compile(r"\bwelfare\b|\bwell[- ]being\b|\bsociet(y|al)\b|\bsustainab", re.I),
}

NUMWORD = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
           "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15}
N_STUDIES = re.compile(r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|\d{1,2})\s+(?:pre-?registered\s+|lab(?:oratory)?\s+|online\s+|field\s+|controlled\s+|incentivi[sz]ed\s+|additional\s+)*(?:studies|experiments)\b", re.I)
STUDY_K = re.compile(r"\bstud(?:y|ies)\s+(\d{1,2})\b", re.I)


def n_studies(text):
    """Largest stated number of studies/experiments in an abstract (0 if none)."""
    best = 0
    for m in N_STUDIES.finditer(text):
        w = m.group(1).lower()
        v = NUMWORD.get(w) or (int(w) if w.isdigit() else 0)
        if 1 < v <= 20:
            best = max(best, v)
    for m in STUDY_K.finditer(text):
        v = int(m.group(1))
        if 1 <= v <= 20:
            best = max(best, v)
    return best


def classify(title, abstract):
    text = f"{title or ''}. {abstract or ''}"
    tags = {k: bool(rx.search(text)) for k, rx in COMPILED.items()}
    tags["archival"] = tags["archival"] or bool(ARCHIVAL_STRONG_EXTRA.search(text))
    other_design = any(tags[k] for k in ("lab_experiment", "field_experiment", "quasi_experiment", "structural", "survey",
                                         "qualitative", "analytical", "optimization", "simulation", "review", "conceptual"))
    if not tags["archival"] and not other_design and ARCHIVAL_WEAK.search(text):
        tags["archival"] = True
    # multi-study papers that name no archival, survey or qualitative data are experiment packages
    if not tags["lab_experiment"] and n_studies(text) >= 2 and not (
            tags["archival"] or tags["survey"] or tags["qualitative"] or tags["field_experiment"]):
        tags["lab_experiment"] = True
    # "Studies 1-4" alone is a multi-study paper, not necessarily experiments
    if not tags["lab_experiment"] and n_studies(text) >= 2 and re.search(
            r"experiment|participants|manipulat|between[- ]subjects|randomly assigned", text, re.I) and not tags["field_experiment"]:
        tags["lab_experiment"] = True
    # an abstract that names experiments with participants and no field/RCT language is lab;
    # "participants" in a field experiment is not a lab study
    if tags["field_experiment"] and tags["lab_experiment"]:
        lab_only = re.search(r"\b(lab|laboratory|online|mturk|prolific|vignette|scenario)", text, re.I)
        tags["lab_experiment"] = bool(lab_only) or n_studies(text) >= 2
    # "regression" alone in a model or optimization paper is not archival evidence
    if tags["archival"] and (tags["analytical"] or tags["optimization"]) and not re.search(
            r"\bdata\b|\bsample\b|\bempirical", text, re.I):
        tags["archival"] = False
    # "survey" in a review paper usually means a survey of the literature
    if tags["survey"] and tags["review"] and not re.search(r"respondents|questionnaire|surveyed", text, re.I):
        tags["survey"] = False
    fams = {FAMILY[k] for k, v in tags.items() if v and k in FAMILY}
    # a model fitted to the paper's own experimental data is not a separate observational design
    if tags["structural"] and (tags["field_experiment"] or tags["lab_experiment"]) and not (
            tags["archival"] or tags["quasi_experiment"]):
        fams.discard("observational")
    fams = sorted(fams)
    # conceptual only when no data family fires
    data_fams = {"lab_experiment", "field_experiment", "observational", "survey", "qualitative"}
    if "conceptual" in fams and set(fams) & data_fams:
        fams.remove("conceptual")
        tags["conceptual"] = False
    return tags, fams
