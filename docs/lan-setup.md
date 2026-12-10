# Getting a lamp ready for LAN control

Home Assistant talks to the lamp directly over your network. The Govee cloud and Bluetooth aren't involved. This guide goes through the whole process once, from a lamp still in its box to a lamp Home Assistant can reach.

## 1. Set the lamp up in the Govee app

1. Install the Govee Home app and add the lamp as usual. It connects over Bluetooth and then joins your Wi-Fi.
2. Update the firmware if the app offers it. If you can't find LAN Control in the next section, update the firmware first and check again.
3. Make sure the lamp works from the app before you continue.

The lamp needs internet for this first setup, because the app registers it with your Govee account.

## 2. Turn on LAN Control

In the app, open the lamp → settings (gear icon, top right) → **LAN Control** → on.

- If there's no LAN Control switch, your model doesn't support the Govee LAN API and this integration can't control it.
- LAN Control is per lamp. Turn it on for each one.

## 3. Optional: move the lamp to an isolated network

Once LAN Control is on, the lamp doesn't need the internet any more. You can put it on an IoT network or VLAN without internet access, and Home Assistant keeps controlling it over LAN.

- **Wi-Fi:** in the app, change the lamp's Wi-Fi to the isolated network's SSID while the phone can still reach it. Or set the lamp up on that SSID from the start, with internet allowed temporarily.
- **Firewall rules** between Home Assistant and the lamp, if they're on different networks:

  | From | To | Protocol / port | Why |
  |---|---|---|---|
  | Home Assistant | Lamp | UDP 4003 | Commands |
  | Lamp | Home Assistant | UDP 4002 | Status replies |

  Discovery (multicast to `239.255.255.250:4001`) isn't needed, because the integration connects by IP address.
- **Side effects:** without internet, the Govee app can only control the lamp over Bluetooth when your phone is nearby, and firmware updates stop. Allow internet again temporarily if you want an update.

## 4. Find the lamp's IP address

Use any of these:

**Your router (easiest):** open the router's list of DHCP clients or connected devices. Look for a hostname with the model number in it, or for the device that appeared when you set the lamp up. Hostnames vary by model and router.

**nmap (if you like the command line):** scan the network the lamp is on:

```bash
sudo nmap -sn 192.168.1.0/24
```

Replace `192.168.1.0/24` with your network. When you scan from a machine on the **same** network, nmap shows the MAC vendor, and Govee lamps appear as:

```
Nmap scan report for 192.168.1.40
Host is up (0.012s latency).
MAC Address: D4:AD:FC:xx:xx:xx (Shenzhen Intellirocks Tech.)
```

Shenzhen Intellirocks is the company behind Govee. Across a router or VLAN, nmap can't see MAC addresses, so compare the list before and after plugging the lamp in.

**Govee's own LAN scan:** lamps with LAN Control answer a discovery message with their IP address, model and ID. Run this from a computer on the same network as the lamps:

```python
import json, socket

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("", 4002))
s.settimeout(3)
s.sendto(b'{"msg":{"cmd":"scan","data":{"account_topic":"reserve"}}}', ("239.255.255.250", 4001))
try:
    while True:
        print(json.loads(s.recv(1024))["msg"]["data"])
except socket.timeout:
    pass
```

Each lamp prints a line such as `{'ip': '192.168.1.40', 'device': 'AB:CD:…', 'sku': 'H6076', …}`. No output means no lamp with LAN Control answered on this network. Check the LAN Control switch, and make sure you're not on a different VLAN than the lamp.

## 5. Give the lamp a fixed address

In your router, create a **DHCP reservation** (also called a static lease) for the lamp's MAC address. The integration connects to the IP address you enter. If the address changes later, use ⋮ → **Reconfigure** on the integration entry.

## 6. Add it to Home Assistant

Continue with [Set up a lamp](../README.md#set-up-a-lamp) in the README.
