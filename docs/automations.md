# Automations

Everything the integration does is available to automations:

| To do this | Use | Example |
|---|---|---|
| Light on, colour, kelvin, brightness | `light.turn_on` | `color_temp_kelvin: 2700`, `brightness_pct: 60`, `rgb_color: [255, 80, 0]` |
| Start a scene | `light.turn_on` with `effect` | `effect: rainbow` (pick from the lamp's Effect list) |
| Start a music mode | `select.select_option` | `option: Mode 8` |
| Leave music mode | `select.select_option` | `option: "Off"` goes back to the colour the lamp had before |
| Change mic sensitivity | `number.set_value` | `value: 60` |

The examples below use a lamp named **Floor Lamp** and a speaker `media_player.living_room`. Swap in your own entities.

## Example: music mode while music plays, normal light after

The lamp goes into music mode when the speaker starts playing, and returns to its normal colour a minute after the music stops.

### Build it in the UI

1. **Settings → Automations & scenes → + Create automation → Create new automation.**
2. **When** → **+ Add trigger** → **Entity** → **State**:
   - Entity: your speaker
   - To: **Playing**
   - Trigger ID (⋮ → *Edit ID*): `playing`
3. **+ Add trigger** → **Entity** → **State** again:
   - Entity: your speaker
   - From: **Playing**
   - For: `00:01:00`
   - Trigger ID: `stopped`
4. **Then do** → **+ Add building block** → **Choose**:
   - **Option 1** → **+ Add condition** → **Other conditions** → **Triggered by** → `playing`. Under *Actions* → **+ Add action** → search **Select: Select option** → target **Floor Lamp Music mode** → option `Mode 8`.
   - **Option 2** → condition **Triggered by** → `stopped`. Action **Select: Select option** → **Floor Lamp Music mode** → option `Off`.
5. **Save**, and name it `Living room · Music mode while playing`.

### Or paste it as YAML

Create a new automation, then ⋮ → **Edit in YAML**, paste this, and switch back to the visual editor to check it:

```yaml
alias: Living room · Music mode while playing
description: Floor Lamp in music mode while the speaker plays, back to normal a minute after it stops.
triggers:
  - trigger: state
    entity_id: media_player.living_room
    to: playing
    id: playing
  - trigger: state
    entity_id: media_player.living_room
    from: playing
    for: "00:01:00"
    id: stopped
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: playing
        sequence:
          - action: select.select_option
            target:
              entity_id: select.floor_lamp_music_mode
            data:
              option: Mode 8
      - conditions:
          - condition: trigger
            id: stopped
        sequence:
          - action: select.select_option
            target:
              entity_id: select.floor_lamp_music_mode
            data:
              option: "Off"
mode: queued
```

Want it only when the music is loud? Import the [music mode when music is loud](../README.md#blueprint-music-mode-when-music-is-loud) blueprint instead. It adds a volume threshold.

## Example: warm evening light

At sunset, the lamp comes on warm and dim:

```yaml
alias: Living room · Warm evening light
triggers:
  - trigger: sun
    event: sunset
actions:
  - action: light.turn_on
    target:
      entity_id: light.floor_lamp
    data:
      color_temp_kelvin: 2700
      brightness_pct: 50
```

In the UI, that's: trigger **Sun** → **Sunset**, action **Light: Turn on** → **Floor Lamp** → tick **Color temperature** (2700 K) and **Brightness** (50 %).

## Example: a scene on a button press

A scene from the lamp's Effect list, started from a dashboard button or a script:

```yaml
action: light.turn_on
target:
  entity_id: light.floor_lamp
data:
  effect: rainbow
```

The scenes come from the lamp's model. The Effect list in the UI shows them as `Rainbow`, `Night light` and so on. In YAML, use the lowercase name with underscores, for example `night_light`. Both preset lamps have `rainbow` and `night_light`.
