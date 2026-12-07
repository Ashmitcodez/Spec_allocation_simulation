import sys
import pathlib
import pytest

# make repo root importable
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from allocation import generate_random_students


def test_generated_gpas_are_on_grid():
    n_students = 10
    gpa_min = 0.0
    gpa_max = 9.0
    seed = 123

    df = generate_random_students(
        n_students=n_students,
        specs=["Software", "Mechanical"],
        n_prefs=2,
        gpa_min=gpa_min,
        gpa_max=gpa_max,
        seed=seed,
        mean=6.0,
        std=1.25,
        sampling_with_replacement=True,
    )

    # Seven grade points averaged across seven courses produce increments of 1/7.
    grid = {round(i / 7, 4) for i in range(64)}

    gpas = list(df["gpa"])
    # all generated GPAs should be members of the grid
    assert all(g in grid for g in gpas)


def test_generated_gpas_use_attainable_values_with_default_minimum():
    df = generate_random_students(
        n_students=100,
        specs=["Software"],
        n_prefs=1,
        gpa_min=0.75,
        gpa_max=9.0,
        seed=456,
        mean=6.0,
        std=10.0,
    )

    attainable_gpas = {round(i / 7, 4) for i in range(64)}
    assert set(df["gpa"]).issubset(attainable_gpas)


def test_seven_grade_examples_map_to_expected_gpas():
    for lower, upper, expected in [
        (8.8571, 8.8572, 8.8571),
        (8.7142, 8.7143, 8.7143),
    ]:
        df = generate_random_students(
            n_students=3,
            specs=["Software"],
            n_prefs=1,
            gpa_min=lower,
            gpa_max=upper,
            seed=123,
        )
        assert set(df["gpa"]) == {expected}


def test_generation_rejects_range_without_attainable_gpas():
    with pytest.raises(ValueError, match="no attainable GPA values"):
        generate_random_students(
            n_students=1,
            specs=["Software"],
            n_prefs=1,
            gpa_min=8.9,
            gpa_max=8.99,
        )
