# Govee LAN Music

Control Govee lamps from Home Assistant over your LAN, including **music mode**: local only, no cloud key, no Bluetooth dongle.

It replaces Home Assistant's built-in [Govee lights local](https://www.home-assistant.io/integrations/govee_light_local/) integration. You get the same on/off, brightness, colour, colour temperature and scenes, plus music mode, where the lamp reacts to sound through its own microphone. A guided **Music mode lab** helps you find the codes for lamps nobody has mapped yet, so you don't have to write any scripts.

Built on [govee-local-api](https://github.com/Galorhallen/govee-local-api) by Galorhallen, the same library Govee lights local uses.

Each lamp gets:

| Entity | What it does |
|---|---|
| `light.<lamp>` | On/off, brightness, RGB colour, colour temperature (2000–9000 K) and the lamp's built-in scenes as effects. |
| `select.<lamp>_music_mode` | `Off` plus every saved music mode. Picking a mode turns the lamp on and starts it. `Off` puts back the colour and brightness from before the mode started. |
| `number.<lamp>_music_sensitivity` | Microphone sensitivity, 0–99. Changing it resends the active mode. |

<img src="docs/screenshots/device.png" alt="A lamp's device page with the light, music mode and sensitivity controls" width="800">

## Supported lamps

These lamps come with ready-made modes:

| Model | Lamp | Modes | Source |
|---|---|---|---|
| H6076 | Floor lamp | 12 (`Loudness · Match`, `On beat · Fluent`, `On beat · Flashing bright`, `On beat · Moving`, `Rainbow · Loading`, plus `Mode 4`–`Mode 10`, not named yet) | Captured from the Govee app over Bluetooth, named with Test a code |
| H6022 | Table lamp | 4 (`On beat · Flashing bright`, `On beat · Red gradient`, `Ambient · Glow`, `Ambient · Lava lamp`) | Found by sweeping and testing, because the H6022 encrypts its Bluetooth traffic |

Mode names follow one pattern, `<Style> · <Effect>`: *On beat* modes pulse with the beat, *Ambient* modes move slowly with the music, *Loudness* follows the volume. Please use the same pattern when you share a model.

Any other Govee lamp with LAN Control can be added as well. You build its modes in the [Music mode lab](#the-music-mode-lab). If you map a new model, please [share it](#contributing-a-model).

## Before you start

1. **Set the lamp up in the Govee app** and connect it to Wi-Fi. Once that's done it can move to an isolated network with no internet access.
2. **Turn on LAN Control.** In the Govee app, open the lamp → settings (gear icon) → **LAN Control** → on. Without this the lamp ignores everything sent to it.
3. **Find the lamp's IP address** on your router or with `nmap`, and give it a fixed address with a DHCP reservation.
4. **Remove Govee lights local** if you use it. Both integrations need UDP port 4002, so this one won't start while Govee lights local is loaded.
5. Home Assistant sends to the lamp on **UDP 4003** and the lamp replies on **UDP 4002**. This is automatic on a flat home network. With VLANs, allow both.

Step by step, including firewall rules and how to find the IP address: [docs/lan-setup.md](docs/lan-setup.md).

## Install

**HACS** (recommended):

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mikefdy&repository=ha-govee-lan-music&category=integration)

Or, in HACS, go to ⋮ → **Custom repositories**, add `https://github.com/mikefdy/ha-govee-lan-music` as an **Integration**, install **Govee LAN Music** and restart Home Assistant.

**Manual:** copy `custom_components/govee_lan_music` into your `/config/custom_components/` folder and restart.

Requires Home Assistant 2026.10 or newer. Home Assistant installs the one dependency, [govee-local-api](https://pypi.org/project/govee-local-api/), for you.

## Set up a lamp

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=govee_lan_music)

1. **Settings → Devices & services → Add integration → Govee LAN Music.**

   <img src="docs/screenshots/add-integration.png" alt="Govee LAN Music in the add integration list" width="500">

2. Fill in:
   - **Name**: for example `Floor Lamp`. Entity IDs come from this name (`light.floor_lamp`, `select.floor_lamp_music_mode`).
   - **IP address**: the lamp's reserved address.
   - **Model**: pick `H6076 Floor Lamp` or `H6022 Table Lamp` to get their modes, or type your model number, for example `H6008`.

   <img src="docs/screenshots/setup-model.png" alt="The setup form with the model list open" width="500">

3. **Did the lamp blink?** Home Assistant turns the lamp off and back on to show it can reach it.
   - *Yes, add the lamp*: you're done.
   - *Blink again*: if you weren't looking.
   - *No, change the address*: go back and check the IP address and LAN Control.

   If the lamp doesn't answer, you get *The lamp didn't answer*: check LAN Control and the address. *Port 4002 is already in use* means Govee lights local (or something else) still holds the port.

   <img src="docs/screenshots/setup-port-in-use.png" alt="The port 4002 in use error on the setup form" width="500">
4. With a preset model, open the new **Music mode** entity, play some music and pick a mode. With any other model, continue in the lab below.

Last, Home Assistant asks for the device name and area:

<img src="docs/screenshots/setup-name-area.png" alt="Naming the device and picking an area" width="500">

Add each lamp as its own entry. They all show up under the integration:

<img src="docs/screenshots/integration.png" alt="The Govee LAN Music integration page with one lamp" width="800">

The IP address can be changed later through ⋮ → **Reconfigure** on the integration entry.

## The Music mode lab

Open it with **Settings → Devices & services → Govee LAN Music**, then the gear icon next to the lamp you want to change. Each lamp has its own gear and its own modes. Changes are kept in memory until you choose **Save and close**. Then the lamp reloads and the new modes show up in its Music mode list.

<img src="docs/screenshots/lab.png" alt="The Music mode lab menu, opened from the gear icon next to a lamp" width="800">

### Test a code

Use this to try values one at a time, or to send a code you already have, for example from a capture (see [Finding codes](#finding-codes-for-a-new-lamp)) or from someone else.

1. **Test a code.** The frames are filled in with the music command family for your model, one frame per line, as hex bytes:
   ```
   33 05 01 00
   33 05 13 {m} {s}
   ```
   - Pick a **Value** from the dropdown, `00`–`ff`. It goes wherever `{m}` appears. No need to know the order: start anywhere.
   - `{s}` is replaced by the sensitivity, `00`–`63` (0–99).
   - Each frame is up to 19 bytes. The integration pads it and adds the checksum byte.
   - To send a fixed code, paste it without `{m}`. Some modes need several frames. The H6076's colour modes use three: two `a3` colour frames, then the `33 05 0f` mode frame.
2. Play some music and press **Submit**. The lamp turns on and gets the frames.
3. **Did it work?** Choose *Save this mode* and give it a name. *Try the next value or change the frames* takes you back with the next value already picked, so pressing Submit again steps through them. *Back to the menu without saving* discards them.

### Discover modes

Sweeping is how the H6022's modes were found. It needs no capture at all, so start here for a new lamp.

1. **Discover modes.** The frames are filled in with the music command family for your model, with `{m}` where the mode number goes. For example, the H6022:
   ```
   33 05 01 00
   33 05 13 {m} {s}
   ```
   For models without a preset, the default is the H6076 family, `33 05 0f {m} {s}`. That's a sensible first try, but no guarantee.
2. Set **Start** and **End** in hex. The default `00`–`10` covers the usual mode numbers. You can go up to `ff`.
3. Play music near the lamp and press **Submit**. Each step sends one value:
   - The lamp does something you like: type a name such as `Rainbow pulse` and choose **Next value**.
   - Nothing happens, or it's not worth keeping: leave the name empty and choose **Next value**.
   - Not sure: **Send this value again**.
   - **Stop and go back to the menu** ends the sweep early. Named values are kept.

   <img src="docs/screenshots/discover-step.png" alt="One sweep step with the frames that were sent and a name field" width="500">
4. **Save and close.**

Example: on the H6022, `03` is a bright flash on the beat, `04` an ambient glow, `05` a red gradient flashing on the beat and `06` a lava lamp. `02` flashes red but wasn't kept. The Govee app shows 8 modes, so the others likely need different values or setup frames. Sweep further and share what you find.

### Remove modes

Lists every mode with its frames and lets you tick the ones to delete. This also shows exactly what each mode sends.

## Using it

### Dashboard

A tile per lamp with brightness, colour temperature, scenes, music mode and sensitivity: [docs/dashboard.md](docs/dashboard.md).

### Automations

They're normal light, select and number entities, so any automation can use them:

```yaml
action: select.select_option
target:
  entity_id: select.floor_lamp_music_mode
data:
  option: Mode 8
```

Worked examples you can build in the automation editor, including music mode while a speaker plays: [docs/automations.md](docs/automations.md).

### Blueprint: music mode when music is loud

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fmikefdy%2Fha-govee-lan-music%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fgovee_lan_music%2Fmusic_when_loud.yaml)

When a media player is **playing above a volume** (default 50%), the lamp switches to the mode you choose. Optionally, it goes back to `Off` once the music has stopped for a minute. Create one automation per lamp, so each lamp can have its own mode.

## Finding codes for a new lamp

Try [Discover modes](#discover-modes) first. If the lamp doesn't respond to any family you sweep, capture what the Govee app sends over Bluetooth, then replay it with [Test a code](#test-a-code). The full walkthrough, for iPhone and Android, is in [docs/finding-codes.md](docs/finding-codes.md).

## How it works

Govee's LAN API takes JSON over UDP port 4003. Besides plain commands (`turn`, `colorwc`, `brightness`) it has `ptReal`, which passes raw Bluetooth frames through Wi-Fi to the lamp. Music mode only exists as such a frame:

```json
{"msg": {"cmd": "ptReal", "data": {"command": ["MwUPBGMAAAAAAAAAAAAAAAAAAF4="]}}}
```

Each command is 20 bytes, base64 encoded: 19 payload bytes (zero padded) plus an XOR of all 19 as the checksum. The example above is `33 05 0f 04 63`, the H6076's `On beat · Flashing bright` at full sensitivity.

| Bytes | Meaning |
|---|---|
| `33` | Command |
| `05` | Mode (also used for scenes, colour and others) |
| `0f` / `13` | Music mode, H6076 / H6022 |
| `04` | Which music mode |
| `63` | Sensitivity (99) |

Lamps reply and report their state on UDP 4002. The integration listens there through [govee-local-api](https://github.com/Galorhallen/govee-local-api), which also builds the plain commands. That's why it can't run next to Govee lights local.

## Limitations

- **Assumed music mode.** Lamps report on/off, brightness and colour, but not their music mode, so the select shows the last mode Home Assistant sent. If you change modes in the Govee app, Home Assistant won't know.
- **`Off` ends music mode**, it doesn't turn the lamp off. It puts back the previous colour and brightness, or warm white at 2000 K if there's nothing to go back to. Turn the lamp off with its light entity.
- **Replaces Govee lights local.** The two can't run at the same time.
- **Mode names are yours.** Presets are copied into a lamp when you add it, so later preset changes don't touch lamps you already set up. Remove a mode and re-add it under a new name to rename it.
- **Some lamps encrypt Bluetooth.** The H6022 does, so its codes can't be read from a capture. Sweeping is the only option there.

## Contributing a model

Mapped a lamp? Open a pull request that adds it to [`presets.py`](custom_components/govee_lan_music/presets.py): the model number, a label, the sweep family and the modes. The **Remove modes** screen in the lab shows the frames for each mode, ready to copy. Mention how you found them (capture or sweep) and your firmware version, and add your model to [Supported lamps](#supported-lamps).

## Development

```bash
python3.14 -m venv .venv && . .venv/bin/activate
pip install pytest-homeassistant-custom-component
pytest
```

The scene names in `translations/en.json` are generated from govee-local-api's scene list with `python -m scripts.effects`. Rerun it after bumping the library.

The tests cover the frame encoding (checked against the frames that drive the author's lamps), the setup and lab flows, the entities and the blueprint.

## Credits

- [govee-local-api](https://github.com/Galorhallen/govee-local-api) by Galorhallen (Apache-2.0) handles discovery, state and the LAN commands. This integration adds music mode and the lab on top.
- Home Assistant's [Govee lights local](https://www.home-assistant.io/integrations/govee_light_local/) integration, which this one is modelled on.

## License

MIT. govee-local-api is installed as a dependency under its own Apache-2.0 license.

## Disclaimer

This is an independent community project. It is not affiliated with, endorsed by, or supported by Govee. "Govee" and the lamp model names are trademarks of their respective owners and are used here only to describe which devices the integration works with.

The music-mode codes were worked out for interoperability, by observing and testing the author's own lamps. They may stop working with a firmware update.

The software is provided as is, without warranty of any kind. See [LICENSE](LICENSE).
