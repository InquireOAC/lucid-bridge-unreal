"""Registry of the six Lucid Play game templates → Unreal scaffold specs.

Mirrors the template ids in the Lucid Engine platform exactly
(clash / last_light / protocol / among_the_stars / wander / mythos).
The scaffold spec is deliberately template-BASED — assets, CDO defaults,
DataTables, Enhanced Input, placed actors — never generated Blueprint graphs
(brief §6 rule). ``fully_scaffolded`` marks templates whose v1 scaffold is
complete; the rest get the base scaffold + structured TODO report lines.
"""

from __future__ import annotations

# Input intents: (action name, default key, description)
_COMMON_MOVE = [
    ("IA_Move", "WASD", "2D movement axis"),
    ("IA_Jump", "SpaceBar", "Jump"),
]

TEMPLATES: dict = {
    "clash": {
        "display_name": "CLASH",
        "genre": "Fighter",
        "game_mode_kind": "rounds",
        "pawn_base": "Character",
        "game_mode_base": "GameModeBase",
        "fully_scaffolded": True,
        "intents": _COMMON_MOVE + [
            ("IA_Attack", "J", "Light attack"),
            ("IA_Block", "K", "Hold to block"),
        ],
        "rules_defaults": {"roundsToWin": 2, "roundTimer": 99},
        "todo": [],
    },
    "last_light": {
        "display_name": "LAST LIGHT",
        "genre": "Battle Royale",
        "game_mode_kind": "last-alive",
        "pawn_base": "Character",
        "game_mode_base": "GameModeBase",
        "fully_scaffolded": False,
        "intents": _COMMON_MOVE + [("IA_Attack", "J", "Melee attack")],
        "rules_defaults": {"players": 12, "zonePhases": 5, "loot": True},
        "todo": [
            "Wire the shrinking-zone actor to a timeline or GameState timer",
            "Hook loot spawner markers to pickup actors",
            "Implement last-alive win condition in the GameMode",
        ],
    },
    "protocol": {
        "display_name": "PROTOCOL",
        "genre": "Tasks + Betrayal",
        "game_mode_kind": "tasks-vs-impostor",
        "pawn_base": "Character",
        "game_mode_base": "GameModeBase",
        "fully_scaffolded": False,
        "intents": _COMMON_MOVE + [("IA_Interact", "E", "Use task station")],
        "rules_defaults": {"saboteurs": 1, "tasksPerCrew": 5, "voteTimer": 45},
        "todo": [
            "Bind task-station markers to interaction components",
            "Implement sabotage alarm + repair timer in GameState",
            "Implement meeting/vote UI flow",
        ],
    },
    "among_the_stars": {
        "display_name": "AMONG THE STARS",
        "genre": "Impostor",
        "game_mode_kind": "tasks-vs-impostor",
        "pawn_base": "Character",
        "game_mode_base": "GameModeBase",
        "fully_scaffolded": False,
        "intents": _COMMON_MOVE + [
            ("IA_Interact", "E", "Use task station"),
            ("IA_Report", "R", "Report a body"),
        ],
        "rules_defaults": {"impostors": 1, "tasksPerCrew": 5, "killCooldown": 30, "voteTimer": 45},
        "todo": [
            "Implement impostor kill cooldown + body actors",
            "Implement meeting/vote UI flow",
            "Wire crew task progress to the GameState win condition",
        ],
    },
    "wander": {
        "display_name": "WANDER",
        "genre": "Open World Explorer",
        "game_mode_kind": "exploration",
        "pawn_base": "Character",
        "game_mode_base": "GameModeBase",
        "fully_scaffolded": False,
        "intents": _COMMON_MOVE + [("IA_Interact", "E", "Inspect landmark / pick up lore")],
        "rules_defaults": {},
        "todo": [
            "Wire landmark markers to discovery events + compass UI",
            "Add lore pickup interaction",
        ],
    },
    "mythos": {
        "display_name": "MYTHOS",
        "genre": "Story Campaign",
        "game_mode_kind": "chapters",
        "pawn_base": "Character",
        "game_mode_base": "GameModeBase",
        "fully_scaffolded": False,
        "intents": _COMMON_MOVE + [("IA_Interact", "E", "Advance dialogue / story beat")],
        "rules_defaults": {"saves": True},
        "todo": [
            "Wire story-beat markers to a dialogue widget",
            "Implement chapter progression in GameState (save via SaveGame)",
        ],
    },
}

_GENERIC = {
    "display_name": "LUCID GAME",
    "genre": "Game",
    "game_mode_kind": "objectives",
    "pawn_base": "Character",
    "game_mode_base": "GameModeBase",
    "fully_scaffolded": False,
    "intents": list(_COMMON_MOVE),
    "rules_defaults": {},
    "todo": ["Unknown template — generic scaffold created; wire gameplay manually"],
}


def get_template(template_id) -> dict:
    """Scaffold spec for a template id (unknown ids get the generic spec).
    Deep-copied so callers can't mutate the registry."""
    import copy

    spec = TEMPLATES.get(template_id, _GENERIC)
    return copy.deepcopy(spec)
