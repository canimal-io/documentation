---
title: Canimal CAN-USB User Guide
description: Set up the Canimal CAN-USB on Linux, macOS and Windows, set bit rates and termination, send and receive frames, and use python-can.
slug: "products/can_to_usb/can_to_usb_guide"
---
## Introduction

The CAN-USB connects a computer to up to three CAN buses over USB-C. On Linux it uses the kernel's SocketCAN `gs_usb` driver, so no extra driver is needed: each channel appears as a network interface (`can0`, `can1`, `can2`).

This guide covers Linux, macOS and Windows, with classic CAN. macOS and Windows use the [`canimal` tool](/products/can_to_usb/canimal_tool/). For CAN FD, see [CAN FD](#can-fd-can-0-only-firmware-013-and-later).

## Connectors and channels

The three D-Sub connectors are labelled CAN 0, CAN 1 and CAN 2 on the board. Each label matches its Linux interface, its `canimal` channel number, and the TERM LED beside it. This was checked on a CAN-USB by sending frames through each connector and switching termination on one channel at a time.

| Connector | Linux interface | `canimal` channel | python-can channel | TERM LED |
| --- | --- | --- | --- | --- |
| CAN 0 | `can0` | 0 | `"can0"` | at CAN 0 |
| CAN 1 | `can1` | 1 | `"can1"` | at CAN 1 |
| CAN 2 | `can2` | 2 | `"can2"` | at CAN 2 |

The interface names assume the CAN-USB is the only CAN adapter on the computer. With other adapters attached, Linux numbers interfaces in the order the devices appear; see which adapter each interface belongs to with `ls -l /sys/class/net/can*/device`.

Each connector is a 9-pin D-Sub wired to CiA 106:

| Pin | Signal |
| --- | --- |
| 2 | CAN_L |
| 3 | CAN_GND |
| 7 | CAN_H |

## Channel LEDs

From firmware 1.0.0, each channel has three LEDs: TX, RX and TERM.

| State | TX | RX | TERM |
| --- | --- | --- | --- |
| Channel not open | Off | Off | Shows termination |
| Channel open, no traffic | On | Off | Shows termination |
| A frame is sent | Off for 50 ms | | |
| A frame goes to the computer | | On for 50 ms | |
| Error passive | On | Blinks at 2 Hz | |
| Bus-off | Off | On | |
| Identify (`canimal identify`) | Alternates with RX every 100 ms | Alternates with TX every 100 ms | Blinks every 250 ms |

TERM shows whether the 120 Ω terminator is enabled. On a busy bus the TX and RX pulses start at most every 100 ms, so the LEDs flicker instead of staying solid. In error passive, TX pulses still show. Identify stops by itself after 60 seconds, or when the tool stops it. TERM then goes back to showing termination.

## Linux

### Check the adapter is detected

Plug in the CAN-USB, then list it and its CAN interfaces:

```sh
lsusb -d 1d50:606f
ip -brief link show type can
```

`lsusb` shows one line with ID `1d50:606f`, named "Geschwister Schneider CAN adapter" (the generic `gs_usb` name). `ip` lists `can0`, `can1` and `can2`, each `DOWN` until you bring it up.

### Linux kernels that refuse the CAN-USB

If `lsusb` shows the CAN-USB but `ip` lists no CAN interfaces, the kernel's `gs_usb` driver may be too old. Older versions take at most two channels and refuse the CAN-USB, which has three. `sudo dmesg | grep gs_usb` then shows "Driver cannot handle more that 2 CAN interfaces".

| System | Kernel | CAN-USB |
| --- | --- | --- |
| Ubuntu 20.04 | 5.4 and 5.15 | Refused |
| Ubuntu 22.04 | 5.15.0-171 or older | Refused |
| Ubuntu 22.04 | 5.15.0-177 or newer | Works, without CAN FD |
| Ubuntu 22.04 | 6.8 | Works |
| Debian 12 | 6.1 | Works |

On other systems, the driver takes three channels from Linux 5.18, and in the 5.4, 5.10 and 5.15 series from 5.4.302, 5.10.247 and 5.15.197. CAN FD needs Linux 5.18.

Update the kernel if you can. On Ubuntu 22.04, `sudo apt install linux-generic-hwe-22.04` installs the 6.8 kernel. If you cannot, `canimal` 1.4.1 or later works without the driver:

```sh
sudo CANIMAL_BACKEND=usb canimal devices
```

Put `sudo CANIMAL_BACKEND=usb` before every `canimal` command. One command can use the unit at a time. `candump` and other programs that need `can0` do not work this way.

### Install the CAN utilities

`candump` and `cansend` come with `can-utils`:

```sh
sudo apt install can-utils    # Debian, Ubuntu
sudo dnf install can-utils    # Fedora
```

### Install canimal

The [`canimal` tool](/products/can_to_usb/canimal_tool/) sets up the channels, captures, decodes, sends and updates the firmware. On Debian, Ubuntu and Raspberry Pi OS, [install it with apt](/products/can_to_usb/canimal_tool/#install-with-homebrew-or-apt), so `sudo apt update && sudo apt install canimal` upgrades it later. On other systems, download it from the [firmware page](/products/can_to_usb/firmware/).

## Setting bit rates for CAN interfaces

Set the bit rate while the interface is down, then bring it up. For 500 kbit/s on `can0`:

```sh
sudo ip link set can0 down
sudo ip link set can0 type can bitrate 500000
sudo ip link set can0 up
```

The adapter recovers from bus-off by itself; don't set `restart-ms`, which current kernels reject for this driver. Repeat for `can1` and `can2` with the bit rate of each bus. Every node on a bus must use the same bit rate.

Check the state and error counters:

```sh
ip -details -statistics link show can0
```

A healthy channel on a working bus reports `state ERROR-ACTIVE`.

## Setting termination for individual interfaces

### Linux (SocketCAN / gs_usb)

A high-speed CAN bus normally needs exactly two 120 Ω terminators, one at each physical end of the bus, across CAN_H and CAN_L. Enable the adapter's terminator only when it occupies an end that has no other terminator. Leave it disabled at intermediate nodes or when that end already has an external terminator.

**Prerequisites:** Use a Linux SocketCAN interface bound to `gs_usb`, iproute2 with CAN termination support, and firmware that advertises termination control. Replace `can0` below with the intended channel. Stop applications using that channel before taking it down; this interrupts communication. Do not change termination on an active bus.

Check the driver-reported state and supported values first:

```sh
ip -details link show dev can0
```

Look for `termination 0 [ 0, 120 ]` (disabled) or `termination 120 [ 0, 120 ]` (enabled). The bracketed values are the available settings, in ohms. If this field is absent, the values differ, or a command fails, stop and check the interface, kernel/driver, iproute2 and firmware versions before proceeding; do not assume termination changed.

Choose **one** of these settings. Enable termination:

```sh
sudo ip link set dev can0 down
sudo ip link set dev can0 type can termination 120
ip -details link show dev can0
```

Or disable termination:

```sh
sudo ip link set dev can0 down
sudo ip link set dev can0 type can termination 0
ip -details link show dev can0
```

Confirm the readback is `termination 120 [ 0, 120 ]` or `termination 0 [ 0, 120 ]`, respectively. These commands leave the interface down and do not change its bitrate. After checking wiring, termination and the bus bitrate, resume communication with `sudo ip link set dev can0 up` if the channel is already configured for that bus.

The host argument is a resistance in ohms, not `on`/`off` or the firmware's internal ON/OFF enum. In `gs_usb`, `120` enables termination and `0` disables it; `0` does not request a short circuit.

**Verification scope:** This syntax and readback format are source-verified against [Linux 6.12 SocketCAN documentation](https://www.kernel.org/doc/html/v6.12/networking/can.html#switchable-termination-resistors), the [Linux 6.12 gs_usb driver](https://github.com/torvalds/linux/blob/v6.12/drivers/net/can/usb/gs_usb.c), and [iproute2 6.12.0](https://github.com/iproute2/iproute2/blob/v6.12.0/ip/iplink_can.c). Readback reports software state, not a resistance measurement. The commands were run on a CAN-USB on Debian 13 (kernel 6.18, iproute2 6.15): all three channels read back `0` and `120` as shown, the bitrate was unchanged, and any other value (for example `60`) is rejected. These commands are for Linux. On macOS and Windows, set termination with `canimal setup`, as shown in the sections for those systems below.

## Sending and receiving frames

Watch everything received on `can0`:

```sh
candump can0
```

In another terminal, send frames:

```sh
cansend can0 123#DEADBEEF        # standard ID 0x123, 4 data bytes
cansend can0 12345678#1122334455 # extended ID, 5 data bytes
cansend can0 123#R               # remote (RTR) frame
```

Receiving remote frames needs firmware 0.1.2 or later; see [CAN-USB firmware](/products/can_to_usb/firmware/) to check or update.

A frame is only sent successfully when another node on the bus acknowledges it. With nothing else on the bus, nothing acknowledges the frame: the channel becomes error-passive and keeps retrying.

### Test with two channels

To check the adapter without other equipment, connect CAN 0 and CAN 1 to each other (CAN_H to CAN_H, CAN_L to CAN_L, CAN_GND to CAN_GND) and enable termination on both. Bring both up at the same bit rate, then:

```sh
candump can1
```

and in another terminal:

```sh
cansend can0 123#DEADBEEF
```

`candump` prints the frame received on `can1`.

## Using python-can

[python-can](https://python-can.readthedocs.io/) works with the CAN-USB through SocketCAN. Bring the interface up with `ip` first, as above, then:

```sh
python3 -m venv ~/can-venv
. ~/can-venv/bin/activate
pip install python-can
```

On Debian and Ubuntu you can instead install the packaged version with `sudo apt install python3-can`.

```python
import can

with can.Bus(interface="socketcan", channel="can0") as bus:
    bus.send(can.Message(arbitration_id=0x123, data=[0xDE, 0xAD, 0xBE, 0xEF], is_extended_id=False))

    # Print and log received frames until Ctrl+C.
    with open("can0.log", "w") as log:
        try:
            for msg in bus:
                line = f"{msg.timestamp:.6f} {msg.arbitration_id:X} {msg.data.hex()}"
                print(line)
                log.write(line + "\n")
        except KeyboardInterrupt:
            pass
```

## macOS

On macOS the `canimal` tool talks to the CAN-USB over USB. Each channel is named `usb:<serial>:<channel>`, and channel 0, 1 and 2 match the CAN 0, CAN 1 and CAN 2 labels. There is no `ip` or `candump`; use `canimal` for everything below.

### Install

With [Homebrew](https://brew.sh):

```sh
brew install canimal-io/tap/canimal
canimal --version
```

This also installs `dfu-util`, which `canimal update` needs. To upgrade later, run `brew update && brew upgrade canimal`. If you installed `canimal` by hand before, [remove that file first](/products/can_to_usb/canimal_tool/#install-with-homebrew-or-apt).

Without Homebrew, install the file by hand. The Apple silicon file needs macOS 11 or later and the Intel file needs macOS 10.12 or later. The file has everything it needs, except that `canimal update` needs `dfu-util` (`brew install dfu-util`). Download `canimal-macos-arm64` (Apple silicon) or `canimal-macos-x86_64` (Intel) from the [firmware page](/products/can_to_usb/firmware/). The file is not signed by Apple, so macOS blocks the first run. Remove the block and install the file on your `PATH`:

```sh
xattr -d com.apple.quarantine canimal-macos-arm64
sudo mkdir -p /usr/local/bin
sudo install -m 755 canimal-macos-arm64 /usr/local/bin/canimal
canimal --version
```

Use the name of your own file. If `xattr` answers `No such xattr`, the file was not blocked; carry on.

### Check the adapter is detected

Plug in the CAN-USB. The first time, macOS may ask you to allow the accessory; click "Allow". Then:

```sh
canimal devices
```

It lists each unit with its serial number, name and firmware version, and its three channels with their state and bit rate. For example, a unit that is not set up yet:

```text
SERIAL            NAME  FIRMWARE  USB           CH  STATE  BITRATE
500100C5103211D7  -     1.1.0     bus 0 port 1   0  down         -
500100C5103211D7  -     1.1.0     bus 0 port 1   1  down         -
500100C5103211D7  -     1.1.0     bus 0 port 1   2  down         -
```

A channel has no bit rate (`-`) until you set one. The state reads `down` until the channel is set up, then `idle` while no command has the channel open. To tell which unit is which, blink its LED:

```sh
canimal identify
```

### Bit rate and termination

Set the bit rate and termination of each channel with `setup`. For 500 kbit/s with the adapter's 120 Ω terminator on, on channel 0:

```sh
canimal setup --channel 0 --bitrate 500000 --termination 120 --listen-only off --up
```

Do the same for `--channel 1` and `--channel 2` with the bit rate of each bus. Every node on a bus must use the same bit rate. Enable termination only when the adapter is at an end of the bus that has no other terminator; use `--termination 0` otherwise. [Setting termination](#setting-termination-for-individual-interfaces) explains when.

Termination takes effect at once. The bit rate is saved and applied when a command opens the channel. `setup` prints the channel's settings:

```text
UNIT              CH  STATE  BITRATE  TERM  MODE
500100C5103211D7   0  idle   500000    120  normal
```

Check all three channels:

```sh
canimal status
```

`status` shows the same columns for each channel, and its error counts (`TEC` for sending, `REC` for receiving).

### Send and receive

These examples use channel 0 and channel 1 wired to each other, both set to 500 kbit/s. Send a frame on channel 0:

```sh
canimal send --channel 0 --id 0x123 --data DEADBEEF
```

`send` waits until another node acknowledges the frame, then prints it:

```text
sent 1  500100C5103211D7:0  123  DE AD BE EF
```

With no other node acknowledging, it prints this and exits with status 1, and the channel's `TEC` in `canimal status` goes up:

```text
canimal: 500100C5103211D7:0: 123 not acknowledged (no other node ACKed it)
```

Capture 10 seconds from channel 1 to a file, and send the frame again from a second terminal:

```sh
canimal capture --channel 1 --duration 10 --normal --out can1.log
```

It prints how many frames and error frames it wrote, and the file name:

```text
UNIT              CH  FRAMES  ERR FRAMES  DROPPED  LOAD %  TIMEBASE  SECONDS  STOP      FILE
500100C5103211D7   1       1           0        0     0.0  device       10.0  duration  can1.log
```

The file has one line per frame:

```text
(1797958276.638036) usb:500100C5103211D7:1 123#DEADBEEF R
```

`--normal` lets the adapter acknowledge frames from other nodes while it captures; leave it out to capture without acknowledging.

Several `canimal` commands can use one unit at the same time, so you can capture in one terminal and send in another. The first command starts a background `canimal` process that holds the CAN-USB, and every command talks to it. It exits 3 seconds after the last command ends; there is nothing to start or stop. While a command has a channel open, `setup` cannot change that channel's bit rate, listen-only mode or up/down state; termination can still change. Other programs cannot open the CAN-USB while `canimal` holds it.

## Windows

On Windows the `canimal` tool talks to the CAN-USB over USB. Each channel is named `usb:<serial>:<channel>`, and channel 0, 1 and 2 match the CAN 0, CAN 1 and CAN 2 labels. Use `canimal` for everything below, in PowerShell or Command Prompt.

Tested on Windows 11 (Arm, in a virtual machine), canimal 1.1.0, firmware 1.1.0.

### Install

Firmware 1.0.0 and later binds the WinUSB driver by itself, so no driver install is needed. Download `canimal-windows-x86_64.exe` from the [firmware page](/products/can_to_usb/firmware/), rename it `canimal.exe` and put it in a folder on your `PATH`. Then:

```powershell
canimal --version
```

Firmware 0.1.4 and older does not bind WinUSB by itself. Update it to 1.0.0 from Linux or macOS, or install the WinUSB driver with [Zadig](https://zadig.akeo.ie/) twice: for the CAN-USB, and for the update-mode device (1d50:0005) that appears during the update. Without the second step, the update puts the unit in update mode and then cannot find it.

### Check the adapter is detected

Plug in the CAN-USB, then:

```powershell
canimal devices
```

It lists each unit with its serial number, name and firmware version, and its three channels with their state and bit rate. For example, a unit whose channels have a bit rate but are down:

```text
SERIAL            NAME  FIRMWARE  USB            CH  STATE  BITRATE
500100C5103211D7  -     1.1.0     bus 1 port 11   0  down    500000
500100C5103211D7  -     1.1.0     bus 1 port 11   1  down    500000
500100C5103211D7  -     1.1.0     bus 1 port 11   2  down    500000
```

A channel has no bit rate (`-`) until you set one. The state reads `down` until the channel is set up, then `idle` while no command has the channel open. To tell which unit is which, blink its LED:

```powershell
canimal identify
```

### Bit rate and termination

Set the bit rate and termination of each channel with `setup`. For 500 kbit/s with the adapter's 120 Ω terminator on, on channel 0:

```powershell
canimal setup --channel 0 --bitrate 500000 --termination 120 --listen-only off --up
```

Do the same for `--channel 1` and `--channel 2` with the bit rate of each bus. Every node on a bus must use the same bit rate. Enable termination only when the adapter is at an end of the bus that has no other terminator; use `--termination 0` otherwise. [Setting termination](#setting-termination-for-individual-interfaces) explains when.

Termination takes effect at once. The bit rate is saved and applied when a command opens the channel. `setup` prints the channel's settings:

```text
UNIT              CH  STATE  BITRATE  TERM  MODE
500100C5103211D7   0  idle   500000    120  normal
```

Check all three channels:

```powershell
canimal status
```

`status` shows the same columns for each channel, and its error counts (`TEC` for sending, `REC` for receiving).

### Send and receive

These examples use channel 0 and channel 1 wired to each other, both set to 500 kbit/s. Send a frame on channel 0:

```powershell
canimal send --channel 0 --id 0x123 --data DEADBEEF
```

`send` waits until another node acknowledges the frame, then prints it:

```text
sent 1  500100C5103211D7:0  123  DE AD BE EF
```

With no other node acknowledging, it prints this and exits with status 1, and the channel's `TEC` in `canimal status` goes up:

```text
canimal: 500100C5103211D7:0: 123 not acknowledged (no other node ACKed it)
```

Capture 10 seconds from channel 1 to a file, and send the frame again from a second terminal:

```powershell
canimal capture --channel 1 --duration 10 --normal --out can1.log
```

It prints how many frames and error frames it wrote, and the file name:

```text
UNIT              CH  FRAMES  ERR FRAMES  DROPPED  LOAD %  TIMEBASE  SECONDS  STOP      FILE
500100C5103211D7   1       1           0        0     0.0  device       10.0  duration  can1.log
```

The file has one line per frame:

```text
(1797979736.233069) usb:500100C5103211D7:1 123#DEADBEEF R
```

`--normal` lets the adapter acknowledge frames from other nodes while it captures; leave it out to capture without acknowledging.

Several `canimal` commands can use one unit at the same time, so you can capture in one terminal and send in another. The first command starts a background `canimal` process that holds the CAN-USB, and every command talks to it. It exits 3 seconds after the last command ends; there is nothing to start or stop. While a command has a channel open, `setup` cannot change that channel's bit rate, listen-only mode or up/down state; termination can still change. Other programs cannot open the CAN-USB while `canimal` holds it.

### Update the firmware

`canimal.exe` includes `dfu-util`, so there is nothing else to install. Run:

```powershell
canimal update
```

It finds the latest firmware and asks before it installs it. Before tool version 1.4.0, download the firmware image (`.signed.bin`) from the [firmware page](/products/can_to_usb/firmware/) and give the file: `canimal update canimal-can-usb-<version>.signed.bin`.

If the update is interrupted, run the same command again. A unit on firmware 0.1.4 or older needs one update from Linux or macOS first, or the WinUSB driver installed with Zadig, including for the update-mode device (1d50:0005) that appears during the update. See [Install](#install-1) above.

## CAN FD (CAN 0 only, firmware 0.1.3 and later)

CAN FD works on CAN 0 (`can0`) only. CAN 1 and CAN 2 are classic CAN. The data phase can run up to 8 Mbit/s (tested at 1, 2, 5 and 8 Mbit/s on a short bus with two nodes). Every node on the bus must use the same data bit rate. The 8 Mbit/s data rate needs the CAN-USB connected to a USB high-speed (USB 2.0, 480 Mbit/s) port.

Set the arbitration bit rate and the data bit rate with `fd on`, for example 500 kbit/s and 2 Mbit/s:

```sh
sudo ip link set can0 down
sudo ip link set can0 type can bitrate 500000 dbitrate 2000000 fd on
sudo ip link set can0 up
ip -details link show can0
```

The readback lists `<FD>` and a `dbitrate` line:

```text
can <FD> state ERROR-ACTIVE (berr-counter tx 0 rx 0) restart-ms 0
  bitrate 500000 sample-point 0.875
  ...
  dbitrate 2000000 dsample-point 0.750
```

The interface MTU changes from 16 to 72 so it can carry FD frames.

Send an FD frame with `##`. The digit after it is the flags; `1` turns on the bit-rate switch (BRS), so the data phase runs at the data bit rate. A frame carries up to 64 bytes:

```sh
cansend can0 123##1DEADBEEF
```

Receive with `candump can0`. Add `-x` to see the BRS and ESI flags of received frames.

On CAN 1 and CAN 2, `fd on` is refused:

```text
$ sudo ip link set can1 type can bitrate 500000 dbitrate 2000000 fd on
Error: requested control mode fd not supported.
```

With python-can, open the bus with `fd=True` and send FD messages:

```python
import can

with can.Bus(channel="can0", interface="socketcan", fd=True) as bus:
    bus.send(can.Message(
        arbitration_id=0x123,
        data=bytes(range(64)),
        is_extended_id=False,
        is_fd=True,
        bitrate_switch=True,
    ))
```

### CAN FD with canimal

`canimal setup` sets the data bit rate with `--data-bitrate`, which turns CAN FD on for channel 0. `--data-sample-point` sets the sample point of the data phase, as a fraction of the bit (0.75 is 75%). It needs `--data-bitrate`. Without `--data-sample-point`, the data phase uses the default for its rate. This sets 500 kbit/s and 2 Mbit/s with a 75% data sample point, with a unit named `bench`:

```sh
canimal setup --channel bench:0 --bitrate 500000 --data-bitrate 2000000 --data-sample-point 0.75 --termination 120 --listen-only off --up
```

```text
UNIT   CH  LINK       STATE         BITRATE        DATA BITRATE    TERM  MODE
bench   0  chanimal0  error-active  500000 @87.5%  2000000 @75.0%   120  normal
```

The bit rate columns show the rate and the sample point. On channel 1 and channel 2, `--data-bitrate` is refused:

```text
$ canimal setup --channel 1 --bitrate 500000 --data-bitrate 2000000 --up
canimal: bench:1 has no CAN FD; only channel 0 does
```

`--fd` sends an FD frame, up to 64 bytes, with the bit-rate switch, so the data phase runs at the data bit rate. `--no-brs` sends it at the arbitration rate. `--count` and `--period` repeat it:

```sh
canimal send --channel 0 --id 0x456 --fd --data 00112233445566778899AABBCCDDEEFF
canimal send --channel 0 --id 0x456 --fd --no-brs --data 00112233
canimal send --channel 0 --id 0x18FF1234 --fd --count 3 --period 50 --data 0102030405060708090A0B0C
```

```text
sent 1  bench:0  456  00 11 22 33 44 55 66 77 88 99 AA BB CC DD EE FF  FD BRS
sent 1  bench:0  456  00 11 22 33  FD
sent 3  bench:0  18FF1234  01 02 03 04 05 06 07 08 09 0A 0B 0C  FD BRS  every 50 ms
```

A second node, here a PCAN-USB FD set to the same rates, received these as FD frames: the first and third with BRS, the second without. An ID above 0x7FF is a 29-bit ID.

`capture` records FD frames with their flags. In listen-only mode the adapter does not acknowledge frames, so when the only other node is one sender, its frames never complete and the capture is empty. Set the channel to normal mode and capture with `--normal`:

```sh
canimal capture --channel 0 --duration 3 --normal --out fd.log
```

```text
UNIT   CH  FRAMES  ERR FRAMES  DROPPED  LOAD %  TIMEBASE  SECONDS  STOP      FILE
bench   0       4           0        0     0.0  device        3.0  duration  fd.log
```

The candump file shows `##` and the flags digit for FD frames (`1` is BRS) and `#` for a classic frame, like `cansend`. These frames came from the PCAN peer, not from the sends above:

```text
(1797409483.769840) chanimal0 123##1DEADBEEF R
(1797409484.073672) chanimal0 456##100112233445566778899AABBCCDDEEFF R
(1797409484.377477) chanimal0 18FF1234##0AABBCCDD R
(1797409484.680955) chanimal0 123#1122334455667788 R
```

The third frame is FD without BRS (flags digit `0`); the fourth is a classic frame. The last letter is the direction: `R` received, `T` sent.

## Firmware updates

To check the firmware version or update it, see [CAN-USB firmware](/products/can_to_usb/firmware/).
