from lucid_bridge.core import TEMPLATES, get_template

EXPECTED_IDS = {"clash", "last_light", "protocol", "among_the_stars", "wander", "mythos"}


def test_all_six_lucid_templates_registered():
    assert set(TEMPLATES) == EXPECTED_IDS


def test_every_template_has_scaffoldable_spec():
    for template_id in EXPECTED_IDS:
        spec = get_template(template_id)
        assert spec["display_name"]
        assert spec["game_mode_kind"]
        assert spec["pawn_base"] == "Character"
        assert any(name == "IA_Move" for name, _, _ in spec["intents"])
        assert isinstance(spec["todo"], list)


def test_clash_is_fully_scaffolded_others_carry_todos():
    assert get_template("clash")["fully_scaffolded"] is True
    assert get_template("clash")["todo"] == []
    for template_id in EXPECTED_IDS - {"clash"}:
        spec = get_template(template_id)
        assert spec["fully_scaffolded"] is False
        assert len(spec["todo"]) > 0


def test_unknown_template_gets_generic_spec():
    spec = get_template("battle_chess")
    assert spec["display_name"] == "LUCID GAME"
    assert spec["todo"]


def test_specs_are_copies():
    get_template("clash")["intents"].append(("IA_Hack", "H", "x"))
    assert all(name != "IA_Hack" for name, _, _ in get_template("clash")["intents"])
