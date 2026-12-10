import pytest

from custom_components.govee_lan_music.presets import PRESETS
from custom_components.govee_lan_music.protocol import frame, message

KNOWN_FRAMES = {
    ('H6076', 'Loudness · Match'): ['MwUPAGMAAAAAAAAAAAAAAAAAAFo='],
    ('H6076', 'On beat · Fluent'): ['MwUPAmMAAAAAAAAAAAAAAAAAAFg='],
    ('H6076', 'On beat · Flashing bright'): ['MwUPBGMAAAAAAAAAAAAAAAAAAF4='],
    ('H6076', 'On beat · Moving'): ['MwUPBmMAAAAAAAAAAAAAAAAAAFw='],
    ('H6076', 'Rainbow · Loading'): ['MwUPB2MAAAAAAAAAAAAAAAAAAF0='],
    ('H6076', 'Mode 4'): ['MwUPCGMAAAAAAAAAAAAAAAAAAFI='],
    ('H6076', 'Mode 5'): ['owABAkFNB/8AAP9/AP//AAD/ACs=', 'o/8AAP8A//+LAP8AAAAAAAAAANc=', 'MwUPTWMB/wAAAAAAAAAAAAAAAOk='],
    ('H6076', 'Mode 6'): ['owABAkFOB/8AAP9/AP//AAD/ACg=', 'o/8AAP8A//+LAP8AAAAAAAAAANc=', 'MwUPTmMB/wAAAAAAAAAAAAAAAOo='],
    ('H6076', 'Mode 7'): ['owABAkFPB/8AAP9/AP//AAD/ACk=', 'o/8AAP8A//+LAP8AAAAAAAAAANc=', 'MwUPT2MB/wAAAAAAAAAAAAAAAOs='],
    ('H6076', 'Mode 8'): ['owABAkFQB/8AAP9/AP//AAD/ADY=', 'o/8AAP8A//+LAP8AAAAAAAAAANc=', 'MwUPUGMB/wAAAAAAAAAAAAAAAPQ='],
    ('H6076', 'Mode 9'): ['owABAkFRB/8AAP9/AP//AAD/ADc=', 'o/8AAP8A//+LAP8AAAAAAAAAANc=', 'MwUPUWMB/wAAAAAAAAAAAAAAAPU='],
    ('H6076', 'Mode 10'): ['owABAkEyB/8AAP9/AP//AAD/AFQ=', 'o/8AAP8A//+LAP8CAGEAAAAAALQ=', 'MwUPMmMB/wAAAAAAAAAAAAAAAJY='],
    ('H6022', 'On beat · Flashing bright'): ['MwUBAAAAAAAAAAAAAAAAAAAAADc=', 'MwUTA2MAAAAAAAAAAAAAAAAAAEU='],
    ('H6022', 'Ambient · Glow'): ['MwUBAAAAAAAAAAAAAAAAAAAAADc=', 'MwUTBGMAAAAAAAAAAAAAAAAAAEI='],
    ('H6022', 'On beat · Red gradient'): ['MwUBAAAAAAAAAAAAAAAAAAAAADc=', 'MwUTBWMAAAAAAAAAAAAAAAAAAEM='],
    ('H6022', 'Ambient · Lava lamp'): ['MwUBAAAAAAAAAAAAAAAAAAAAADc=', 'MwUTBmMAAAAAAAAAAAAAAAAAAEA='],
}


@pytest.mark.parametrize(("model", "mode"), KNOWN_FRAMES)
def test_presets_match_known_frames(model, mode):
    assert message(PRESETS[model]["modes"][mode], 99).data["command"] == KNOWN_FRAMES[model, mode]


def test_every_preset_frame_fits():
    for preset in PRESETS.values():
        for payloads in preset["modes"].values():
            for payload in payloads:
                frame(payload, 0)


def test_sweep_value_and_clamped_sensitivity():
    assert frame("33 05 13 {m} {s}", 150, 0x0A) == frame("33 05 13 0a 63", 0)


def test_rejects_long_frames():
    with pytest.raises(ValueError):
        frame("00" * 20, 0)
