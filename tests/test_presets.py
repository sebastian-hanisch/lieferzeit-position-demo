"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Namen gegen die tatsächlichen Werte, Permalink."""

import lzp_constants as C
import lzp_evaluation as ev
import lzp_presets as P
import lzp_scenario as S


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_valid_cells_of_the_stored_series():
    for name, preset in C.PRESETS.items():
        assert preset["mode"] in C.MODES and preset["p"] in C.P_VALUES and C.L_MIN <= preset["L"] <= C.L_MAX, name
        assert S.lost_cell(preset["p"], preset["L"])["g_dp"] > 0
        assert S.backorder_cell(preset["p"], preset["L"])["pos"]["g"] > 0


def test_default_preset_equals_the_default_settings():
    first = next(iter(C.PRESETS))
    pr = C.PRESETS[first]
    assert ev.Settings(mode=pr["mode"], L=pr["L"], p=pr["p"], eps_exp=pr["eps"], seed=pr["seed"]) == ev.Settings()


def test_presets_are_pairwise_different():
    assert len({tuple(sorted(p.items())) for p in C.PRESETS.values()}) == len(C.PRESETS)


def test_preset_names_match_their_values():
    """Die Namen nennen Modell, Lieferzeit und p; sie müssen zu den Werten passen (Playbook §11 Punkt 5)."""
    import re
    for name, preset in C.PRESETS.items():
        m = re.search(r"L = (\d)", name)
        if m:
            assert int(m.group(1)) == preset["L"], name
        m = re.search(r"p = (\d+)", name)
        if m:
            assert int(m.group(1)) == preset["p"], name
        if name.startswith("Rückstand"):
            assert preset["mode"] == C.MODE_BACKORDER
        elif name.startswith(("Verloren", "Zipkin", "Handbeispiel")):
            assert preset["mode"] == C.MODE_LOST
    hand = C.PRESETS["Handbeispiel (drei Perioden)"]
    assert (hand["mode"], hand["L"], hand["p"]) == (C.MODE_LOST, 2, 4)      # Lieferzeit 2 und p = 4 wie im Handbeispiel


def test_setting_specs_cover_every_preset_key_and_have_valid_bounds():
    assert set(P.PRESET_KEYS.values()) <= set(P.SETTING_SPECS)
    for key, spec in P.SETTING_SPECS.items():
        assert spec.lo is not None and spec.hi is not None
        if spec.options is not None:
            assert spec.default in spec.options and spec.lo == spec.options[0] and spec.hi == spec.options[-1], key
        else:
            assert spec.lo <= spec.default <= spec.hi, key


def test_regler_options_match_the_constants():
    assert P.SETTING_SPECS["p_select"].options == C.P_VALUES
    assert P.SETTING_SPECS["eps_select"].options == C.EPS_EXPONENTS
    assert P.SETTING_SPECS["mode_radio"].options == C.MODES


def test_every_cell_of_every_regler_combination_exists():
    for p in C.P_VALUES:
        for L in range(C.L_MIN, C.L_MAX + 1):
            for e in C.EPS_EXPONENTS:
                assert ev.lost_row(p, L, e)["groups"] > 0
            assert ev.backorder_row(p, L)["g_pos"] > 0
