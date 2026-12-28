"""Summarise data/trials.csv: what is growing, what is stopping early, and why."""
import re
from pathlib import Path

import pandas as pd

TABLE = Path("data/trials.csv")
OUT = Path("data/trends")

# Compare trials that started in these two five-year windows.
BEFORE, RECENT = (2017, 2021), (2022, 2026)

STOPPED = ["TERMINATED", "WITHDRAWN"]
ENDED = STOPPED + ["COMPLETED"]
ACTIVE = ["RECRUITING", "NOT_YET_RECRUITING", "ACTIVE_NOT_RECRUITING", "ENROLLING_BY_INVITATION"]

# approach -> words to look for in the title and intervention names (a trial can match several)
APPROACHES = {
    "Anti-amyloid antibody": r"lecanemab|donanemab|aducanumab|gantenerumab|solanezumab|crenezumab|bapineuzumab|trontinemab|remternetug|ban2401|ly3002813|ly3372993|leqembi|kisunla|aduhelm|ponezumab|anti-amyloid|ly2062430|sabirnetug",
    "BACE or secretase inhibitor": r"verubecestat|lanabecestat|atabecestat|elenbecestat|umibecestat|\bbace|secretase|semagacestat|avagacestat|mk-8931|azd3293|e2609|cnp520",
    "Tau-targeting": r"semorinemab|gosuranemab|tilavonemab|zagotenemab|bepranemab|e2814|etalanetug|biib080|posdinemab|jnj-63733657|anti-tau|\bacI-35|lmtm|trx0237|tau (antibody|vaccine|aggregation|antisense)",
    "Alpha-synuclein": r"prasinezumab|cinpanemab|anti-alpha-?synuclein|amlenetug|lu af82422|buntanetap|minzasolmin|ucb0599|emrusolmin|anle138b|synuclein (antibody|vaccine|immunotherapy)|affitope|\bucb-?7853",
    "LRRK2 or GBA drug": r"lrrk2 inhibitor|biib122|dnl151|dnl201|biib094|ambroxol|venglustat|lrrk2 (antisense|aso)|bia 28-6156|gba1 (gene|activator)|\bpr001\b|neu-411",
    "GLP-1 or diabetes drug": r"semaglutide|liraglutide|exenatide|lixisenatide|glp-?1|metformin|insulin|pioglitazone|tirzepatide|empagliflozin|dapagliflozin|nly01|sglt2",
    "Gene therapy or antisense": r"gene therapy|\baav|antisense|tofersen|tominersen|\bsirna\b|\baso\b|biib0(67|78|80|94|105)|ionis|ion363|ulefnersen|jacifusen|amt-130|\bwve-|votoplam|ptc518|ab-1005|prosavin|cere-120|oligonucleotide",
    "Cell therapy": r"stem cell|mesenchymal|stromal cell|\bmsc|dopaminergic (neuron|progenitor)|bemdaneprocel|nurown|regulatory t|\btreg|cell transplant|\bipsc-derived|exosome|autologous.*cells",
    "Deep brain stimulation": r"deep brain stimul|\bdbs\b|subthalamic",
    "Non-invasive brain stimulation": r"transcranial|\btms\b|\brtms\b|\btdcs\b|\btacs\b|theta.?burst|gamma (stimulation|sensory)|photobiomodulation|vagus|magnetic stimulation|electroconvulsive",
    "Focused ultrasound": r"focused ultrasound|\bfus\b|exablate|mrgfus|hifu|low.intensity.*ultrasound|sonicat",
    "Exercise or physiotherapy": r"exercis|physiotherap|physical therap|aerobic|treadmill|danc|tai chi|yoga|resistance training|gait training|balance training|pilates|walking|boxing",
    "Cognitive training or psychosocial": r"cognitive (training|stimulation|rehabilit|behavio)|caregiver|psychotherap|mindful|music|counsel|reminiscence",
    "Digital, VR or wearable": r"virtual reality|\bvr\b|\bapp\b|mobile (app|health)|digital|telehealth|telemedicine|telerehab|wearable|artificial intelligence|exergam|robot|smartphone|video ?game",
    "Diet, supplement or microbiome": r"\bdiet|vitamin|supplement|probiotic|microbio|fecal|omega|coenzyme|curcumin|ketogenic|nicotinamide|\bnad\b|creatine|resveratrol|nutrition|dha\b",
    "Levodopa and dopamine drugs": r"levodopa|carbidopa|l-dopa|pramipexole|ropinirole|rotigotine|apomorphine|rasagiline|safinamide|selegiline|opicapone|entacapone|tavapadon|foscarbidopa|istradefylline|nd0612|dopamine agonist|ipx066|ipx203",
    "Cholinesterase inhibitor or memantine": r"donepezil|rivastigmine|galantamine|memantine|huperzine|aricept|exelon",
    "Agitation, psychosis or sleep drug": r"brexpiprazole|pimavanserin|escitalopram|citalopram|quetiapine|axs-05|avp-?78|dextromethorphan|suvorexant|lemborexant|xanomeline|karxt|cobenfy|aripiprazole|risperidone|olanzapine|masupirdine|melatonin|dronabinol|nabilone|cannabi",
    "PET or other imaging tracer": r"\[?18f\]?|\bf.?18\b|\bpet\b|florbeta|flutemetamol|flortaucipir|av-?1451|mk-6240|tracer|pi-2620|\[?11c\]?|datscan|ioflupane",
}

# words -> reason; the first match wins, so the order matters
REASONS = {
    "COVID-19": r"covid|pandemic|corona|sars-cov",
    "Drug did not work": r"efficacy|futil|lack of (effect|activity|benefit)|ineffective|not effective|not meet (the |its |it's )?(primary|pre|end)|failed to|no (clinical )?benefit|negative (result|outcome)|insufficient (effect|benefit)|benefit.?risk|risk.?benefit|unlikely|no effect",
    "Safety": r"safety|adverse|toxic|side effect|elevated|imbalance of deaths",
    "Could not recruit": r"recruit|enrol|accrual|inclusion|(lack|number|enough|few|no) (of )?(eligible |suitable |study )?(patients|participants|subjects)",
    "Money": r"fund|financ|budget|grant|money|lack of resources|economic",
    "Company or business decision": r"business|sponsor|strateg|company|compan|commercial|portfolio|priorit|corporate|bankrupt|program|development|acqui",
    "Staff or site problem": r"\bpi\b|investigator|staff|left the|moved|institution|personnel|site|retire|student|logistic|equipment|device|suppl|irb|ethic|approv|regulat",
}


def reason(text):
    if pd.isna(text):
        return "Not stated"
    # "not due to safety or efficacy concerns" must not count as a safety or efficacy stop
    clean = re.sub(r"\b(not|no|unrelated|neither|nor|without)\b (\w+ ){0,4}?(due|related|based|because|driven|result|any|safety|to safety|linked|associated)\b[^.;]*", " ", text.lower())
    for name, pattern in REASONS.items():
        if re.search(pattern, clean):
            return name
    return "Other"


def in_window(years, window):
    return years.between(*window)


def compare(group):
    """Counts for the two windows, plus how often ended trials stopped early."""
    started = group[group["status"] != "WITHDRAWN"]
    ended = group[group["status"].isin(ENDED)]
    before = in_window(started["year"], BEFORE).sum()
    recent = in_window(started["year"], RECENT).sum()
    return {
        "started_before": before,
        "started_recent": recent,
        "change_pct": round(100 * (recent / before - 1)) if before else None,
        "active_now": group["status"].isin(ACTIVE).sum(),
        "ended": len(ended),
        "stopped": ended["status"].isin(STOPPED).sum(),
        "stopped_pct": round(100 * ended["status"].isin(STOPPED).mean(), 1) if len(ended) else None,
    }


def load():
    import warnings
    warnings.filterwarnings("ignore", "This pattern is interpreted")
    rows = pd.read_csv(TABLE)
    rows["year"] = pd.to_numeric(rows["start_date"].str[:4])
    rows = rows[rows["study_type"] == "INTERVENTIONAL"]
    text = (rows["title"].fillna("") + " ; " + rows["interventions"].fillna("")).str.lower()
    for name, pattern in APPROACHES.items():
        rows[name] = text.str.contains(pattern.lower(), regex=True)
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = load()
    trials = rows.drop_duplicates("nct_id")  # count each trial once in overall totals

    tables = {
        "by_disease": {d: compare(g) for d, g in rows.groupby("disease")} | {"all": compare(trials)},
        "by_approach": {a: compare(trials[trials[a]]) for a in APPROACHES},
        "by_phase": {p: compare(g) for p, g in trials.groupby("phase")},
        "by_sponsor_type": {s: compare(g) for s, g in trials.groupby("sponsor_class")},
    }
    for name, data in tables.items():
        table = pd.DataFrame(data).T
        table.to_csv(OUT / f"{name}.csv", index_label=name)
        print(f"\n{name}\n{table.to_string()}")

    per_year = rows[rows["status"] != "WITHDRAWN"].groupby(["year", "disease"]).size().unstack(fill_value=0)
    per_year.to_csv(OUT / "started_per_year.csv")

    stopped = trials[trials["status"].isin(STOPPED)].copy()
    stopped["reason"] = stopped["why_stopped"].map(reason)
    stopped.to_csv(OUT / "stopped_trials.csv", index=False)
    print("\nwhy trials stopped\n" + stopped["reason"].value_counts().to_string())


if __name__ == "__main__":
    main()
