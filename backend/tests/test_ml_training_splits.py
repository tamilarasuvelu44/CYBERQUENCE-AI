import pandas as pd
import pytest

from ml.common import grouped_holdout


def test_grouped_holdout_keeps_groups_separate():
    rows = []
    for label in (0, 1):
        for group_number in range(4):
            group = f"class-{label}-group-{group_number}"
            for row_number in range(3):
                rows.append({
                    "text": f"sample {label} {group_number} {row_number}",
                    "label": label,
                    "group": group,
                })

    df = pd.DataFrame(rows)
    train_idx, test_idx, strategy = grouped_holdout(df, "group")

    train_groups = set(df.iloc[train_idx]["group"])
    test_groups = set(df.iloc[test_idx]["group"])

    assert strategy == "GroupShuffleSplit(group)"
    assert train_groups.isdisjoint(test_groups)
    assert set(df.iloc[train_idx]["label"]) == {0, 1}
    assert set(df.iloc[test_idx]["label"]) == {0, 1}


def test_grouped_holdout_refuses_too_few_groups():
    df = pd.DataFrame({
        "text": ["a", "b", "c", "d", "e", "f"],
        "label": [0, 0, 0, 1, 1, 1],
        "group": ["g1", "g1", "g2", "g2", "g3", "g3"],
    })

    with pytest.raises(ValueError, match="At least four independent groups"):
        grouped_holdout(df, "group")


def test_grouped_holdout_refuses_blank_groups():
    df = pd.DataFrame({
        "text": ["a", "b", "c", "d", "e", "f", "g", "h"],
        "label": [0, 0, 0, 0, 1, 1, 1, 1],
        "group": ["g1", "g1", "g2", "g2", "g3", "", "g4", "g4"],
    })

    with pytest.raises(ValueError, match="blank values"):
        grouped_holdout(df, "group")


def test_no_group_column_uses_explicit_stratified_fallback():
    df = pd.DataFrame({
        "text": [f"sample-{i}" for i in range(20)],
        "label": [0] * 10 + [1] * 10,
    })

    train_idx, test_idx, strategy = grouped_holdout(df, "campaign")

    assert strategy == "stratified random split (no grouping column supplied)"
    assert len(train_idx) > 0
    assert len(test_idx) > 0
