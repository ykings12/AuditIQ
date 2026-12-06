"""Local duplicate-booking ranker and reproducible synthetic comparison."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from difflib import SequenceMatcher
from functools import cached_property
import csv
import re

import numpy as np

from audit import RegisterRow, match_key

REVIEW_THRESHOLD = 0.70
WINDOW_DAYS = 7


@dataclass(frozen=True)
class Pair:
    left: RegisterRow
    right: RegisterRow

    @cached_property
    def keys(self):
        return tuple(match_key(row.supplier, row.invoice_number) for row in (self.left, self.right))

    @property
    def exact(self):
        return self.keys[0] == self.keys[1]

    @cached_property
    def date_gap(self):
        return abs((date.fromisoformat(self.left.invoice_date) - date.fromisoformat(self.right.invoice_date)).days)

    @property
    def eligible(self):
        return self.keys[0][0] == self.keys[1][0] and self.date_gap <= WINDOW_DAYS

    @cached_property
    def features(self):
        left, right = (re.sub(r"[^a-z0-9]", "", key[1]) for key in self.keys)
        similar = SequenceMatcher(None, left, right, autojunk=False).ratio()
        same_reference = bool(left and left == right)
        differing = [idx for idx, (a, b) in enumerate(zip(left, right)) if a != b]
        transposed = (
            len(left) == len(right) and len(left) >= 5 and len(differing) == 2
            and differing[1] == differing[0] + 1
            and left[differing[0]] == right[differing[1]]
            and left[differing[1]] == right[differing[0]]
        )
        shorter, longer = sorted((left, right), key=len)
        insertion_at = next((idx for idx, (a, b) in enumerate(zip(shorter, longer)) if a != b), len(shorter))
        contains_extra_character = (
            len(shorter) >= 5 and len(longer) == len(shorter) + 1
            and shorter[insertion_at:] == longer[insertion_at + 1:]
        )
        amount_gap = abs(self.left.gross_total - self.right.gross_total)
        near_amount = amount_gap <= max(self.left.gross_total, self.right.gross_total) / 100
        return np.array(
            [similar, same_reference, transposed, contains_extra_character, amount_gap == 0, near_amount,
             self.date_gap == 0, max(0, 1 - self.date_gap / WINDOW_DAYS)],
            dtype=float,
        )

    def evidence(self):
        similar, same_reference, transposed, contained, *_ = self.features
        if same_reference:
            reference = "References agree after dropping punctuation"
        elif transposed:
            reference = "Two adjacent characters are reversed"
        elif contained:
            reference = "One reference has an extra character"
        else:
            reference = f"Reference text similarity: {similar:.0%}"
        gap = abs(self.left.gross_total - self.right.gross_total)
        dates = "same invoice date" if self.date_gap == 0 else f"invoice dates {self.date_gap} day(s) apart"
        return f"{reference}. Amount difference ₹{gap:,.2f}; {dates}."


def sigmoid(value):
    return 1 / (1 + np.exp(-np.clip(value, -35, 35)))


def train_model(training_cases):
    """Fit a small regularised logistic regression using the supplied labels."""
    features = np.array([case.pair.features for case in training_cases])
    labels = np.array([case.duplicate for case in training_cases], dtype=float)
    features = np.column_stack((np.ones(len(labels)), features))
    weights = np.zeros(features.shape[1])
    for _ in range(1600):
        residual = sigmoid(features @ weights) - labels
        penalty = np.r_[0, weights[1:]] * 0.008
        weights -= 0.7 * (features.T @ residual / len(labels) + penalty)
    return weights


def review_score(pair, weights):
    return float(sigmoid(weights[0] + pair.features @ weights[1:]))


def ranked_candidates(register, weights):
    by_supplier = defaultdict(list)
    for row in register:
        by_supplier[match_key(row.supplier, row.invoice_number)[0]].append(row)
    candidates = []
    for rows in by_supplier.values():
        if len(rows) < 2:
            continue
        rows.sort(key=lambda row: row.invoice_date)
        dated_rows = [(date.fromisoformat(row.invoice_date), row) for row in rows]
        start = 0
        for end, (right_date, right) in enumerate(dated_rows):
            while (right_date - dated_rows[start][0]).days > WINDOW_DAYS:
                start += 1
            for index in range(start, end):
                pair = Pair(dated_rows[index][1], right)
                if not pair.exact:
                    score = review_score(pair, weights)
                    if score >= REVIEW_THRESHOLD:
                        candidates.append((pair, score))
    return sorted(candidates, key=lambda item: (-item[1], item[0].left.number, item[0].right.number))


@dataclass(frozen=True)
class DemoCase:
    name: str
    pair: Pair
    duplicate: bool


def read_cases(path):
    with path.open(encoding="utf-8", newline="") as source:
        cases = []
        for values in csv.DictReader(source):
            rows = [
                RegisterRow(number, values[f"supplier_{side}"], values[f"reference_{side}"],
                            values[f"date_{side}"], Decimal(values[f"amount_{side}"]))
                for number, side in enumerate(("left", "right"), start=2)
            ]
            cases.append(DemoCase(values["case"], Pair(*rows), values["duplicate"] == "yes"))
    return cases


def compare_methods(cases, weights):
    for case in cases:
        pair = case.pair
        score = review_score(pair, weights) if pair.eligible and not pair.exact else None
        yield case, pair.exact, pair.exact or (score is not None and score >= REVIEW_THRESHOLD), score
