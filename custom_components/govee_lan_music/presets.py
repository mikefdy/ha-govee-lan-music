H6076_COLOURS = "a3 ff 00 00 ff 00 ff ff 8b 00 ff"
H6022_START = "33 05 01 00"
DEFAULT_SWEEP = ["33 05 0f {m} {s}"]


def h6076(mode):
    return [f"33 05 0f {mode} {{s}}"]


def h6076_colour(mode, colours=H6076_COLOURS):
    return [
        f"a3 00 01 02 41 {mode} 07 ff 00 00 ff 7f 00 ff ff 00 00 ff 00",
        colours,
        f"33 05 0f {mode} {{s}} 01 ff",
    ]


def h6022(mode):
    return [H6022_START, f"33 05 13 {mode} {{s}}"]


PRESETS = {
    "H6076": {
        "label": "H6076 Floor Lamp",
        "sweep": DEFAULT_SWEEP,
        "modes": {
            "Loudness · Match": h6076("00"),
            "On beat · Fluent": h6076("02"),
            "On beat · Flashing bright": h6076("04"),
            "On beat · Moving": h6076("06"),
            "Rainbow · Loading": h6076("07"),
            "Mode 4": h6076("08"),
            "Mode 5": h6076_colour("4d"),
            "Mode 6": h6076_colour("4e"),
            "Mode 7": h6076_colour("4f"),
            "Mode 8": h6076_colour("50"),
            "Mode 9": h6076_colour("51"),
            "Mode 10": h6076_colour("32", f"{H6076_COLOURS} 02 00 61"),
        },
    },
    "H6022": {
        "label": "H6022 Table Lamp",
        "sweep": [H6022_START, "33 05 13 {m} {s}"],
        "modes": {
            "On beat · Flashing bright": h6022("03"),
            "Ambient · Glow": h6022("04"),
            "On beat · Red gradient": h6022("05"),
            "Ambient · Lava lamp": h6022("06"),
        },
    },
}
