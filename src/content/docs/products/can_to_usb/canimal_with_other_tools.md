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

### Live frames

SavvyCAN reads and sends live frames through `canimal serve`, on Linux, macOS and Windows. This needs `canimal` 1.4.1 or later, and is classic CAN only. Set the bit rate and start the server:

```sh
canimal setup --channel 0 --bitrate 500000 --up
canimal setup --channel 1 --bitrate 500000 --up
canimal serve
```

On Linux, run `setup` with `sudo`, or run `sudo canimal install-permissions` once.

In SavvyCAN:

1. Select **Connection**, **Open Connection Window**, then **Add New Device Connection**.
2. Tick **Manual setup** and choose **socketcand (SocketCAN over Ethernet)**. The address list stays empty, because `canimal serve` does not announce itself on the network.
3. Type the address with the brackets, then select **Create New Connection**. This is channel 0:

   ```text
   can0@(can://127.0.0.1:29536)
   ```

For both channels, type `can0,can1@(can://127.0.0.1:29536)`. Without the brackets SavvyCAN cuts off the last digit of the port and shows no frames.

In SavvyCAN's frame sender, write hex data with `0x`, such as `0x05 0x80`. It reads `80` as decimal.

### Windows programs that use candle_api

From firmware 1.4.1, Windows programs that use `candle_api` can open the CAN-USB. The program also needs bit rates for a 40 MHz CAN clock. SavvyCAN and cangaroo do not have them, so use SavvyCAN through `canimal serve`. python-can's `candle` interface also works with older firmware.

## python-can on macOS and Windows

[python-can](https://python-can.readthedocs.io/) reaches the CAN-USB in two ways:

- [Directly](#directly) with the `candle` interface. It can use CAN FD on channel 0. While your program has the unit open, no other program can use it, `canimal` included.
- [Through `canimal serve`](#through-canimal-serve) with the `socketcand` interface. Other `canimal` commands can run at the same time, for example a capture. Classic CAN only.

The examples send one frame on channel 0 and receive it on channel 1, with the two channels wired together at 500 kbit/s and both 120 ohm resistors on. Install python-can on macOS:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install "python-can[candle]"
```

On Windows, in PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install "python-can[candle]"
```

On Windows, `candle` also needs the [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist) for your processor. Without it, `candle` stops with `DLL load failed while importing bindings`. `canimal serve` does not need it.

Save an example as `example.py`. Run it with `python example.py` on macOS and `.venv\Scripts\python example.py` on Windows.

Set the bit rate and turn on the resistors. On a bus that already has two 120 ohm resistors, use `--termination 0`:

```sh
canimal setup --channel 0 --bitrate 500000 --termination 120 --up
canimal setup --channel 1 --bitrate 500000 --termination 120 --up
```

### Directly

```python
import can

with can.Bus(interface="candle", channel=[0, 1], bitrate=500000) as bus:
    bus.send(can.Message(arbitration_id=0x123, data=[1, 2, 3, 4], is_extended_id=False, channel=0))
    while msg := bus.recv(timeout=1):
        print(msg)
```

This prints the sent frame with `Tx` and `Channel: 0`, and the received frame with `Rx` and `Channel: 1`. `channel=[0, 1, 2]` opens all three channels. Your program sets the bit rate, and the resistors stay as `canimal setup` left them.

If a `canimal` command or another program is using the unit, `candle` stops with `Cannot open device` on macOS and `Device not found!` on Windows.

### CAN FD, directly

Channel 0 can send and receive CAN FD. This example uses the unit's internal loopback, so it needs no second CAN FD node. The frame comes back to channel 0 and does not go out on the bus:

```python
import can

with can.Bus(interface="candle", channel=0, fd=True, bitrate=500000, data_bitrate=2000000, loop_back=True) as bus:
    bus.send(can.Message(arbitration_id=0x123, data=bytes(range(64)), is_extended_id=False, is_fd=True, bitrate_switch=True))
    while msg := bus.recv(timeout=1):
        print(msg)
```

This prints the 64-byte frame twice, with `Tx` and with `Rx`. To send on a bus, remove `loop_back=True`. Another CAN FD node with the same bit rates must be there to acknowledge the frame. We ran this example in loopback only, not with a second CAN FD node.

### Through canimal serve

Set the bit rate with `canimal setup`, as above. Then start the server and leave it running:

```sh
canimal serve
```

In another terminal, run this example:

```python
import can

server = {"interface": "socketcand", "host": "127.0.0.1", "port": 29536}
with can.Bus(channel="can0", **server) as can0, can.Bus(channel="can1", **server) as can1:
    can0.send(can.Message(arbitration_id=0x123, data=[1, 2, 3, 4], is_extended_id=False))
    print(can1.recv(timeout=2))
```

This prints the received frame with `Rx` and `Channel: can1`. Limits of `serve`:

- Classic CAN only. python-can refuses to send a CAN FD frame, and CAN FD frames on the bus are not passed on.
- Remote frames are not sent and not passed on.
- python-can cannot set the bit rate. Its `bitrate` is ignored.
- A program does not get back the frames it sent.
- `can.detect_available_configs()` does not find the server.

### The gs_usb interface

python-can also has a `gs_usb` interface. Use `candle` instead: `gs_usb` reaches channel 0 only, and on macOS 6 of 8 opens failed with `usb.core.USBError: [Errno 13] Access denied (insufficient permissions)`. Retrying works. It needs libusb. On Windows, without libusb, it stops with `usb.core.NoBackendError: No backend available`. Receiving frames with `gs_usb` was not tested.

On macOS:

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

### Tested versions

The `candle` and `canimal serve` examples were run as printed, with firmware 1.3.1, `canimal` 1.3.1, python-can 4.7.0, python-can-candle 1.2.4 and candle-api 0.0.12, on:

- macOS 26.6.2 on Apple silicon, with Python 3.14.6.
- Windows 11 on Arm, with Python 3.13.17. Windows on an x64 processor was not tested.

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
