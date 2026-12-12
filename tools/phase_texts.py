"""Phase display bindings for FL27 worlds. Regulation and lpname data stay intact."""

import re
import string
import unicodedata

from phasecatalog import CATALOG


CATEGORY = 0x3A2
MARKER_ID = 0x4600
MARKER = "ModStudio phase labels v1"
# Stable IDs shared with fl26swiss.c. Regional IDs are appended separately.
DIRECT = {
    0x4601: ("phase.league", None),
    0x4602: ("phase.league", None),
    0x4603: ("playoff.knockout", None),
    0x4604: ("round.qualifying_numbered", 1),
    0x4605: ("round.qualifying_numbered", 2),
    0x4606: ("round.qualifying_numbered", 3),
    0x4607: ("round.numbered", 1),
    0x4608: ("phase.numbered", 1),
    0x4609: ("playoff.play_in", None),
    0x460A: ("round.final", None),
    0x460B: ("phase.initial", None),
    0x460C: ("phase.knockout", None),
    0x460D: ("playoff.qualifying", None),
}
REGIONAL = (
    ("round.of_64", None), ("round.of_32", None), ("round.of_16", None),
    ("round.quarterfinal", None), ("round.semifinal", None), ("round.final", None),
    ("phase.apertura", None), ("phase.clausura", None),
    ("phase.group", None), ("phase.knockout", None),
    ("round.single_match", None), ("round.final_and_repechage", None),
    ("round.second_place", None), ("round.semifinals_and_survival", None),
    ("round.third_place_and_final", None), ("round.zonal_finals", None),
    ("round.district_finals", None), ("phase.season_final", None),
    ("phase.half_final", 1), ("phase.half_final", 2),
    ("round.final_four", None), ("phase.aggregate_table", None),
    ("phase.single_table", None), ("phase.preliminary", None),
    ("round.tiebreak", None), ("round.runnerup_tiebreak", None),
    ("round.derbies", None), ("playoff.generic", None),
    ("group.four_relegation", None), ("group.six_championship", None),
    ("group.six_relegation", None), ("group.six_promotion", None),
)
REGIONAL_IDS = {item: 0x4640 + i for i, item in enumerate(REGIONAL)}
# Finite typed counters used on program-generated round, matchday and group displays.
NUMERIC = {"round.numbered": (0x4660, 16), "round.matchday": (0x4670, 32),
           "round.match_number": (0x4690, 8), "phase.numbered": (0x4698, 8),
           "group.number": (0x46A0, 32)}
LETTER_ID = 0x46C0
ITEMS = (
    "phase.regular_season", "phase.championship", "phase.relegation", "phase.lower",
    "phase.apertura", "phase.clausura", "phase.apertura_playoffs", "phase.clausura_playoffs",
    "phase.apertura_final", "phase.clausura_final", "phase.season_final",
    "playoff.promotion", "playoff.relegation",
)
ITEM_IDS = {key: 0x4700 + i for i, key in enumerate(ITEMS)}
REGIONAL_IDS["group.six_survival", None] = 0x46DA

ROUND_COPY = {
    "32avos de final": "round.of_64", "16 avos de final": "round.of_32",
    "16-avos de final": "round.of_32", "16avos de final": "round.of_32",
    "oitavas de final": "round.of_16", "octavos de final": "round.of_16",
    "quartas de final": "round.quarterfinal", "cuartos de final": "round.quarterfinal",
    "semifinais": "round.semifinal", "semifinales": "round.semifinal", "semifinal": "round.semifinal",
    "final": "round.final", "jogo unico": "round.single_match",
    "final e repescagem": "round.final_and_repechage", "jogo pelo 2º lugar": "round.second_place",
    "semifinais e permanência": "round.semifinals_and_survival", "3º lugar e final": "round.third_place_and_final",
    "finais das zonas": "round.zonal_finals", "finais departamentais": "round.district_finals",
    "final anual": "phase.season_final", "fase preliminar": "phase.preliminary",
    "jogo de desempate": "round.tiebreak", "desempate dos vices": "round.runnerup_tiebreak",
    "clássicos": "round.derbies",
}
GROUP_COPY = {"fase de grupos": "phase.group", "eliminatorias": "phase.knockout",
              "eliminatórias": "phase.knockout", "tabla acumulada": "phase.aggregate_table",
              "tabla única": "phase.single_table"}
MIDSEASON_COPY = {
    "quadrangular do descenso": "group.four_relegation",
    "hexagonal do titulo": "group.six_championship",
    "hexagonal do descenso": "group.six_relegation",
    "hexagonal de acesso": "group.six_promotion",
    "hexagonal de permanencia": "group.six_survival",
}
NATIVE_IDS = {"round.of_32": 0x18, "round.of_16": 0x19, "round.quarterfinal": 0x1B,
              "round.semifinal": 0x1C, "round.final": 0x1D, "phase.knockout": 0x14,
              "phase.group": 0x11, "round.single_match": 0x29, "playoff.generic": 0x10}


def label(key, locale, value=None, *, compact=False, limit=0xFFFE):
    entry = CATALOG[key]
    params = entry["parameters"]
    values = {} if not params else {params[0]: value}
    text = entry["compact_translations" if compact else "translations"][locale]
    if sorted(field for _, field, _, _ in string.Formatter().parse(text) if field is not None) != sorted(values):
        raise ValueError(f"Unexpected phase placeholders: {key}/{locale}")
    if params and (value is None or (params[0] == "n" and (type(value) is not int or value < 1))
                   or (params[0] == "letter" and not re.fullmatch("[A-Z]", str(value)))):
        raise ValueError(f"Invalid phase parameter: {key}/{value}")
    text = text.format(**values)
    if not text or any(unicodedata.category(c) in ("Cc", "Cs") for c in text) or len(text.encode("utf-8")) > limit:
        raise ValueError(f"Invalid phase text or byte length: {key}/{locale}")
    return text


def texts(locale, native):
    entries = {MARKER_ID: MARKER}
    variants = dict(DIRECT)
    variants.update((index, item) for item, index in REGIONAL_IDS.items())
    for key, (start, count) in NUMERIC.items():
        variants.update((start + value - 1, (key, value)) for value in range(1, count + 1))
    variants.update((LETTER_ID + i, ("group.letter", chr(65 + i))) for i in range(26))
    variants.update((index, (key, None)) for key, index in ITEM_IDS.items())
    for index, (key, value) in variants.items():
        copy = label(key, locale, value, compact=index == 0x4602, limit=15 if index == 0x4602 else 0xFFFE)
        game_copy = native.get(NATIVE_IDS.get(key))
        # Preserve equivalent native typography and never import substitutions or controls.
        if game_copy and game_copy.casefold() == copy.casefold():
            copy = game_copy
        entries[index] = copy
    return entries


def _round_index(text):
    if text in ROUND_COPY:
        return REGIONAL_IDS[ROUND_COPY[text], None]
    if text in ("final do 1o semestre", "final do 2o semestre"):
        return REGIONAL_IDS["phase.half_final", int(text[9])]
    for pattern, kind in ((r"rodada (\d+)", "round.numbered"), (r"fecha (\d+)", "round.matchday"),
                          (r"(\d+)º jogo", "round.match_number"), (r"(\d+)ª (?:fase|etapa)", "phase.numbered")):
        match = re.fullmatch(pattern, text)
        if match:
            start, count = NUMERIC[kind]
            value = int(match[1])
            return start + value - 1 if 1 <= value <= count else None
    return None


def _group_index(text):
    if text in GROUP_COPY:
        return REGIONAL_IDS[GROUP_COPY[text], None]
    match = re.fullmatch(r"grupo ([a-z]|[1-9]\d?)", text)
    if match:
        value = match[1]
        if value.isalpha():
            return LETTER_ID + ord(value) - ord("a")
        start, count = NUMERIC["group.number"]
        return start + int(value) - 1 if int(value) <= count else None
    return None


def bind_world(world):
    """Use producer contracts for display roles, then match only reviewed phase copy."""
    rounds, groups, halves, midseason, names, duplicates = set(), set(), set(), set(), {}, set()
    for line in world.splitlines():
        fields = line.split(maxsplit=2)
        if len(fields) != 3:
            continue
        if fields[0] == "lpname" and fields[1].isdecimal():
            key = int(fields[1])
            if key in names:
                duplicates.add(key)
            names[key] = fields[2].strip()
        elif fields[0] == "sline":
            args = fields[2].split()
            if args and args[0].isdecimal():
                if fields[1] == "fl26_swiss_tcup" and len(args) >= 4 and all(v.isdecimal() for v in args[:4]):
                    reg, _, _, count = map(int, args[:4])
                    rounds.update(0xC000 + reg * 8 + i for i in range(min(8, count)))
                elif fields[1] == "fl26_swiss_lhalf":
                    halves.add(0xBF00 + int(args[0]))
                elif fields[1] == "fl26_swiss_gstage":
                    groups.add(0xBE00 + int(args[0]))
                elif fields[1] == "fl26_swiss_mphase":
                    midseason.add(0x8000 | int(args[0]))
        elif fields[0] == "lphase":
            stage = fields[2].split()
            if len(stage) == 2 and stage[0].isdecimal() and stage[1] == "3":
                groups.add(int(stage[0]))
    bindings = []
    for key in sorted(names.keys() - duplicates):
        original = names[key]
        text = original.casefold()
        roles = sum(key in role for role in (rounds, groups, halves, midseason))
        candidate = None
        if roles != 1 or key > 0xFFFF:
            continue
        if key in rounds:
            candidate = _round_index(text)
        elif key in halves and text in ("apertura", "clausura"):
            candidate = REGIONAL_IDS[f"phase.{text}", None]
        elif key in groups:
            candidate = _group_index(text)
        elif key in midseason and text in MIDSEASON_COPY:
            candidate = REGIONAL_IDS[MIDSEASON_COPY[text], None]
        if candidate is not None:
            bindings.append(f"phasebind {key} {candidate} {original}\n")
    return "".join(bindings)


def bind_items(splits, cups):
    """Bind phase-only getters for builder-owned split phases and play-off regulations."""
    bindings = {}
    for split in splits:
        _, regular, groups, *options = split
        keys = ITEMS[4:6] if "carry=0" in options and len(groups) == 1 else ITEMS[:4]
        for reg, key in zip((regular, *groups), keys):
            if reg:
                bindings[reg] = ITEM_IDS[key]
    for cup in cups:
        kind = cup.get("kind")
        code = cup.get("code", "")
        if kind == "promo" and re.fullmatch(r"FL_\d+_[RU]PO", code):
            key = "playoff.relegation" if code.endswith("_RPO") else "playoff.promotion"
            reg = cup.get("ko") or cup.get("reg")
            if reg:
                bindings[reg] = ITEM_IDS[key]
        elif kind == "playoff" and cup.get("phase") in (0, 1):
            part = "apertura" if cup["phase"] == 0 else "clausura"
            if cup.get("reg"):
                bindings[cup["reg"]] = ITEM_IDS[f"phase.{part}_playoffs"]
            if cup.get("final") and cup.get("ko") and cup["ko"] != cup.get("reg"):
                bindings[cup["ko"]] = ITEM_IDS[f"phase.{part}_final"]
        elif kind == "grand_final":
            reg = cup.get("ko") or cup.get("reg")
            if reg:
                bindings[reg] = ITEM_IDS["phase.season_final"]
    if not bindings:
        return ""
    return "sline fl26_swiss_phase_items " + " ".join(f"{reg} {index}" for reg, index in sorted(bindings.items())) + "\n"
