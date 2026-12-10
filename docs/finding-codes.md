# Finding codes for a new lamp

Lamps without internet access are controlled by the Govee app over Bluetooth. The app writes the same 20-byte frames that `ptReal` accepts over LAN, so recording them gives you codes to replay in the [Music mode lab](../README.md#test-a-code).

Try [Discover modes](../README.md#discover-modes) first. It's quicker and needs no capture.

## 1. Capture

### iPhone + Mac

1. On the iPhone, install the **Bluetooth for iOS/iPadOS** logging profile from [developer.apple.com/bug-reporting/profiles-and-logs](https://developer.apple.com/bug-reporting/profiles-and-logs/), then restart the phone.
2. On the Mac, install **Additional Tools for Xcode** (Apple developer downloads) and open **PacketLogger**.
3. Connect the iPhone by cable. In PacketLogger, choose **File → New iOS Trace**.
4. On the iPhone, **turn Wi-Fi off**. This makes the app use Bluetooth instead of the cloud.
5. In the Govee app, open the lamp → **Music**, and tap through every mode, one at a time, in order. Pause a few seconds between taps so they're easy to tell apart. Change the sensitivity slider once as well.
6. Save the trace (`.pklg`).

### Android

Untested by the author:

1. **Settings → Developer options → Enable Bluetooth HCI snoop log**, then turn Bluetooth off and on.
2. Turn Wi-Fi off, then tap through the music modes in the Govee app as above.
3. Get the log with `adb bugreport` (it's `btsnoop_hci.log` inside the zip) and open it in Wireshark.

## 2. Read the capture

Look for **ATT Write Command** packets (opcode `0x52`) to the lamp. In Wireshark the filter is `btatt.opcode == 0x52`. Each value is 20 bytes. Ignore the last byte, the checksum, which the integration recalculates.

Music frames start with `33 05`. Here is what the H6076 sent for its first modes:

```
33 05 0f 04 63 00 00 ... 00 5e   ← On beat · Flashing bright
33 05 0f 02 63 00 00 ... 00 58   ← Mode 2
```

- `0f` is the H6076's music command, `04` / `02` the mode, `63` the sensitivity (99). The sensitivity byte is the one that changes when you move the slider. Replace it with `{s}`.
- Trailing zeros are optional.
- Some modes send a few `a3` frames first (colour setup), then the `33 05` frame. Keep all of them, in order, one per line.

So the H6076's On beat · Flashing bright goes into **Test a code** as:

```
33 05 0f 04 {s}
```

## 3. If the values look random

If no writes start with `33 05` or `a3`, the lamp probably encrypts its Bluetooth traffic. The H6022 does this after a handshake on handle `0x25`. A capture won't help, so use **Discover modes**. The LAN path isn't encrypted, so a sweep still works.
