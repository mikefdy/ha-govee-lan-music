# Putting a lamp on your dashboard

The examples use a lamp named **Floor Lamp**, so its entities are:

| Entity | What it is |
|---|---|
| `light.floor_lamp` | The lamp: on/off, brightness, colour, colour temperature, scenes |
| `select.floor_lamp_music_mode` | Music mode: `Off` or a saved mode |
| `number.floor_lamp_music_sensitivity` | Microphone sensitivity, 0–99 |

Replace `floor_lamp` with your lamp's name in lower case, with spaces as underscores.

## In the dashboard editor

1. Open your dashboard → ✏️ (top right) → **+ Add card** → **Tile**.
2. **Entity:** `Floor Lamp`.
3. **Features** → **+ Add feature** → **Light brightness**, then again for **Light color temperature** and **Light effect**, which puts the scene list on the tile.
4. **Save.**
5. Add a second **Tile** for **Floor Lamp Music mode** with the **Select options** feature, and a third for **Floor Lamp Music sensitivity** with **Numeric input** set to the slider style.

Tap the lamp tile's icon to toggle it. Tap the tile itself for the full dialog with the colour wheel.

## As YAML

Or paste a whole lamp card: ✏️ → **+ Add card** → **Manual**:

```yaml
type: grid
columns: 1
square: false
cards:
  - type: tile
    entity: light.floor_lamp
    features:
      - type: light-brightness
      - type: light-color-temp
      - type: light-effect
    features_position: bottom
  - type: tile
    entity: select.floor_lamp_music_mode
    features:
      - type: select-options
    features_position: bottom
  - type: tile
    entity: number.floor_lamp_music_sensitivity
    features:
      - type: numeric-input
        style: slider
    features_position: bottom
```

## Tips

- **One music card for all lamps:** put several `select.*_music_mode` tiles in a horizontal stack to switch them side by side.
- The music mode tile shows the last mode Home Assistant sent. Lamps don't report their music mode, so it won't notice a change made in the Govee app.
