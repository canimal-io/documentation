---
title: canimal with other tools
description: Use captures and live frames from the CAN-USB in Wireshark, cantools, PlotJuggler, SavvyCAN, python-can, MF4 and other tools.
slug: "products/can_to_usb/canimal_with_other_tools"
---
Other tools already read what `canimal` writes. This page shows how to hand them a capture or a live stream. It uses the [canimal tool](/products/can_to_usb/canimal_tool/) with channel 1 receiving frames from another node on the bus. `--normal` makes the adapter acknowledge frames. Leave it out if channel 1 is in listen-only mode. The commands need a `canimal` that has `capture --wireshark`, `--format pcapng`, `expect` and `decode --udp`. Run `canimal capture --help` to check.

The Python examples need Python 3. Put the tools in a virtual environment, not in the system Python:

```sh
python3 -m venv .venv
. .venv/bin/activate
```

## Wireshark

Wireshark decodes CAN, CAN FD, J1939, ISO-TP and UDS. On macOS and Windows `canimal` finds Wireshark in its default install folder. Elsewhere it must be on your `PATH`.

Show frames live in Wireshark, with no file:

```sh
canimal capture --channel 1 --normal --wireshark
```

This starts Wireshark with the frames as they arrive. Press Ctrl-C to stop `canimal`. Wireshark stays open with what was captured.

Save a capture to open later. Wireshark opens both the candump log and the pcapng file (File, Open):

```sh
canimal capture --channel 1 --normal --duration 10 --out can1.log
canimal capture --channel 1 --normal --duration 10 --format pcapng --out can1.pcapng
```

pcapng is the better choice if you want to share the file. Other tools such as `tshark` take a stream on standard input:

```sh
canimal capture --channel 1 --normal --format pcapng --out - | tshark -i - -l
```

### Decode As

A frame shows as plain CAN until you tell Wireshark what is inside. In Wireshark this is Analyze, Decode As: decode CAN as ISO 15765 (ISO-TP) or J1939, and ISO-TP as UDS.

The setting applies to every CAN frame, not to one ID. Wireshark has no Decode As for a single CAN ID. Use a display filter such as `can.id == 0x7e0` to look at the frames you want.

The same on the command line with `tshark`. A request on ID 0x7E0 shows as "UDS Single Frame, Read Data By Identifier 0xf190":

```sh
tshark -r can1.pcapng -d can.subdissector,iso15765 -d iso15765.subdissector,uds -Y "can.id == 0x7e0"
tshark -r can1.pcapng -d can.subdissector,j1939 -Y "can.id == 0x18fef100"
```

## cantools

[cantools](https://cantools.readthedocs.io/en/latest/) decodes frames with a DBC file and can plot signals. It reads candump lines on standard input, so `canimal` can feed it live:

```sh
pip install "cantools[plot]"
canimal capture --channel 1 --normal --duration 10 --out - | cantools decode --single-line vehicle.dbc
```

Each frame is printed with its decoded signals, for example `Engine(Rpm: 1040.0 rpm, CoolantTemp: -40 degC)`. Frames whose ID is not in the DBC file are reported as unknown.

To plot signals, name them and save the plot to a file:

```sh
canimal capture --channel 1 --normal --duration 10 --out - | cantools plot vehicle.dbc Rpm Pressure --output-file plot.png
```

`canimal decode` decodes a log file or live frames with a DBC file, without Python.

## PlotJuggler, live over UDP

`canimal decode` can send each decoded frame to PlotJuggler as a UDP datagram. Use the same DBC file as above. This sends signals from channel 1 to port 9870 on this computer:

```sh
canimal decode --live --channel 1 --dbc vehicle.dbc --format jsonl --udp 127.0.0.1:9870 --duration 60
```

Each datagram is one JSON object, with the time `t` in seconds and one nested object for each message:

```json
{"t": 1796789433.485610, "Engine": {"Rpm": 1040.0, "CoolantTemp": -40}}
```

In PlotJuggler 4:

1. Open the Marketplace and install two extensions: UDP Server and JSON Parser.
2. Open the Stream tab, choose UDP Server and select **+** (Start streaming).
3. Set the address to `127.0.0.1`, the port to `9870` and the message serialization to `json`, then select OK.
4. Start `canimal decode` with the command above. Drag a signal from the list onto the plot.

PlotJuggler plots each value at the time it arrives. To use the time of the frame instead, turn on "Use embedded timestamp field" and enter `t` as the field name.

A vehicle can have hundreds of signals. To send only the ones you want to plot, add `--signal` and the signal name, once for each signal.

Tested with PlotJuggler 4.2.2 on macOS.

## SavvyCAN

[SavvyCAN](https://github.com/collin80/SavvyCAN) opens candump logs, ASC and BLF files, and graphs signals from a DBC file.

SavvyCAN takes the bus number from the first number in the interface name of a candump line. `canimal` names the interface `usb:<serial>:<channel>`, so the serial number would become the bus number. Rename the interface to `can1`, `can0` and so on first:

```sh
sed 's/usb:[0-9A-Fa-f]*:\([0-9]\) /can\1 /' can1.log > can1-savvy.log
```

Then load `can1-savvy.log` and the DBC file in SavvyCAN and graph the signals. We checked the file format against SavvyCAN's source, not in its window.

## python-can on macOS

[python-can](https://python-can.readthedocs.io/) works with the CAN-USB on macOS through two interfaces. Tested on an Apple silicon Mac with python-can 4.6.1, firmware 0.1.4 and channel 0 wired to channel 1.

| Interface | Works | Channels | Notes |
| --- | --- | --- | --- |
| `candle` (`python-can-candle`) | Yes | 0, 1 and 2 | Send on one channel, receive on another. Opened 10 times in a row without error. Needs no libusb. |
| `gs_usb` | Yes, with a retry | 0 only | About half of the opens fail with `usb.core.USBError: [Errno 13] Access denied (insufficient permissions)`. Retrying works. Needs libusb. |

Use `candle`. Install it, then send on channel 0 and receive on channel 1:

```sh
pip install "python-can[candle]"
```

```python
import time
import can

with can.Bus(interface="candle", channel=[0, 1], bitrate=500000) as bus:
    time.sleep(0.5)
    bus.send(can.Message(arbitration_id=0x123, data=[1, 2, 3, 4], is_extended_id=False, channel=0))
    end = time.time() + 1.5
    while time.time() < end:
        msg = bus.recv(timeout=0.2)
        if msg:
            print(msg)
```

The output has the sent frame with `Tx` and `Channel: 0`, and the received frame with `Rx` and `Channel: 1`. `channel=[0, 1, 2]` opens all three channels. `termination=True` turns on the 120 ohm resistors on the channels you open, and the device keeps the setting. Opening a channel with `fd=True, data_bitrate=2000000` works on channel 0. A CAN FD frame was not sent.

`gs_usb` needs libusb and a retry loop:

```sh
brew install libusb
pip install "python-can[gs-usb]"
```

```python
import time
import can
import usb.core

def open_gs_usb(bitrate=500000, tries=10):
    for _ in range(tries):
        try:
            return can.Bus(interface="gs_usb", channel=0, index=0, bitrate=bitrate)
        except usb.core.USBError:
            time.sleep(1)
    raise RuntimeError("gs_usb: the device did not open")

bus = open_gs_usb()
bus.send(can.Message(arbitration_id=0x123, data=[1, 2, 3, 4], is_extended_id=False))
bus.shutdown()
```

With `gs_usb`, frames sent on channel 0 went onto the bus. They showed up as error frames, because no other node on the bus was acknowledging them. Receiving frames from another node was not tested, because the only other node was channel 1 of the same unit, which `gs_usb` cannot reach.

Only one program can hold the device at a time. While a Python program has it open, `canimal` reports `could not open interface for exclusive access`. Close one before you start the other.

python-can on Windows was not tested.

## MF4 and other formats

**MF4 (ASAM MDF4).** python-can writes MF4 files, which MATLAB, asammdf and CANape read. Convert a candump log with `python -m can.logconvert`:

```sh
pip install "python-can[mf4]"
python -m can.logconvert can1.log can1.mf4
```

The type of each file comes from its extension. Reading the MF4 file back with `can.LogReader("can1.mf4")` returned the same frames, with their IDs, data and times.

**Other database formats.** `canimal` reads DBC files. [canmatrix](https://github.com/ebroecker/canmatrix) converts `.sym`, ARXML and KCD files to and from DBC. This converts a DBC file to the three formats, and the `.sym` file back to DBC:

```sh
pip install canmatrix
canconvert vehicle.dbc vehicle.sym
canconvert vehicle.dbc vehicle.kcd
canconvert vehicle.dbc vehicle.arxml
canconvert vehicle.sym vehicle-from-sym.dbc
```

A decode with the converted DBC file gave the same signal values.

**Linux.** On Linux, `canimal setup` brings a channel up as a SocketCAN interface (`canimal devices` shows its name). Every SocketCAN tool, such as `candump`, `cansend` and python-can's `socketcan` interface, works on it without `canimal`. This was not run for this page.

**ROS 2.** On Linux, ROS 2 uses the same SocketCAN interface. See [ROS 2](/products/can_to_usb/ros2/).

## Start a capture when a frame arrives

`canimal expect` waits for a frame, or for a signal value from a DBC file, and exits with 0 when it sees it and 1 when the time runs out. Chain it with `capture` to start a capture on a trigger:

```sh
canimal expect --channel 1 --id 0x100 --timeout 10 && canimal capture --channel 1 --normal --duration 2 --out trigger.log
```

This waited 2 s for the frame, then captured 2 s. The frame that fired the trigger is not in the capture.
