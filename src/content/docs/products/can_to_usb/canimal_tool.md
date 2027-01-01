---
title: canimal command-line tool and MCP server
description: Use the canimal tool to find the CAN-USB, set bit rates and termination, capture, decode, send, test parts and update firmware, and connect an AI assistant over MCP.
slug: "products/can_to_usb/canimal_tool"
---
## What it is

`canimal` is one file. It needs no install and no Python. It finds the CAN-USB, shows its status, sets bit rate and termination, captures and decodes frames, sends frames, tests parts, and updates the firmware. It also includes an MCP server, so an AI assistant can use the adapter.

It runs on Linux (x86-64 and arm64), macOS (Apple silicon and Intel) and Windows (x64). The Linux files are static, so they run on any distribution.

## Install with Homebrew or apt

If you already put `canimal` in `/usr/local/bin` by hand, remove that file first. Otherwise it keeps running in place of the new one, or Homebrew cannot install over it:

```sh
sudo rm /usr/local/bin/canimal
```

macOS, with [Homebrew](https://brew.sh):

```sh
brew install canimal-io/tap/canimal
```

Debian 12, Ubuntu 20.04, Raspberry Pi OS (64-bit) and later:

```sh
sudo mkdir -p /etc/apt/keyrings
sudo wget -O /etc/apt/keyrings/canimal.asc https://docs.canimal.io/apt/canimal.asc
sudo wget -O /etc/apt/sources.list.d/canimal.sources https://docs.canimal.io/apt/canimal.sources
sudo apt update
sudo apt install canimal
```

Both also install what `canimal update` needs: `dfu-util`, and on Linux `curl`. If you removed a file from `/usr/local/bin`, open a new terminal, and change the path in your MCP settings to the one `command -v canimal` shows.

To upgrade `canimal` later with Homebrew:

```sh
brew update && brew upgrade canimal
```

With apt:

```sh
sudo apt update && sudo apt install canimal
```

This upgrades the tool. The firmware in the CAN-USB changes only when you run `canimal update`.

The kernel of Ubuntu 20.04, and older ones of Ubuntu 22.04, refuse the CAN-USB. See [Linux kernels that refuse the CAN-USB](/products/can_to_usb/can_to_usb_guide/#linux-kernels-that-refuse-the-can-usb).

## Download

Without Homebrew or apt, and on Windows, download the file for your system from the ["canimal command-line tool" section](/products/can_to_usb/firmware/) of the firmware page. The page shows the SHA-256 of each file and the steps for the first run.

| System | File |
| --- | --- |
| Linux x86-64 | `canimal-linux-x86_64` |
| Linux arm64 (Raspberry Pi, Jetson) | `canimal-linux-arm64` |
| macOS, Apple silicon | `canimal-macos-arm64` |
| macOS, Intel | `canimal-macos-x86_64` |
| Windows x64 | `canimal-windows-x86_64.exe` |

Follow the steps there to check the file and make it executable. Then put it on your `PATH` under the name `canimal`. On Linux and macOS:

```sh
sudo mkdir -p /usr/local/bin
sudo install -m 755 canimal-linux-x86_64 /usr/local/bin/canimal
```

Use the name of your own file in place of `canimal-linux-x86_64`. On Windows, rename the file to `canimal.exe` and put it in a folder on your `PATH`. The examples below use the name `canimal`.

## First run

List the attached CAN-USB units, then show the state of each channel:

```sh
canimal devices
canimal status
```

With one unit attached you can leave out the unit's serial number. With several, add the serial number or a name you gave it with `canimal name`.

Set channel 1 to 500 kbit/s with 120 ohm termination, in listen-only mode, and bring it up:

```sh
canimal setup --channel 1 --bitrate 500000 --termination 120 --listen-only on --up
```

Capture 10 seconds from channel 1 to a file:

```sh
canimal capture --channel 1 --duration 10 --out can1.log
```

`capture` needs the channel to be up in listen-only mode, so the adapter does not acknowledge frames on the bus. To capture on a channel in normal mode, add `--normal`. The file format is candump unless you set `--format asc` or `--format blf`.

From version 1.4.1, `canimal` also reads what `candump` prints on the screen, saved to a `.log` or `.txt` file. Record it with times, for example `candump -ta can0 > can0.log`.

Decode the capture with a DBC file, and list the latest and the minimum and maximum value of each signal:

```sh
canimal decode can1.log --dbc vehicle.dbc --summary
```

On Linux, `setup` runs `ip link`, which needs root. Run it with `sudo`, or run `sudo canimal install-permissions` once to allow it without a password.

Every command takes `--help`. Most take `--json`.

To use captures and live frames in Wireshark, cantools, PlotJuggler, SavvyCAN, python-can and others, see [canimal with other tools](/products/can_to_usb/canimal_with_other_tools/).

## Commands

| Command | What it does |
| --- | --- |
| `devices` | List the attached units with their channels, interfaces, state and bit rate. |
| `status` | Show each channel's state, bit rate, termination and error counters. |
| `setup` | Set bit rate, data rate (`--data-bitrate`, CAN FD, channel 0 only) and its sample point (`--data-sample-point`), termination (0 or 120), listen-only, and bring a channel up or down. |
| `name` | Give a unit a name to use instead of its serial number. |
| `identify` | Blink one channel's LED so you can tell which unit it is. `--off` stops a blink started from another terminal (macOS and Windows). |
| `capture` | Capture frames from one or more channels to a candump, ASC, BLF or pcapng file (`--format`). `--wireshark` shows the capture live in Wireshark. `--out -` writes to standard output. With a `--trigger` option it [saves what happened around a fault](#capture-around-a-fault). |
| `summarize` | Per-ID summary of a capture, or [live](#see-what-is-on-the-bus) with `--live`. |
| `decode` | Decode a capture, or live frames (`--live`), with a DBC file. `--format jsonl` or `csv` prints one line per frame or one row per value as frames arrive. `--udp HOST:PORT` sends each JSON line to that address, for PlotJuggler. `--format mcap -o FILE` writes a file for Foxglove from a capture. |
| `diff` | Compare a baseline capture with an action capture: which IDs, bytes and bits differ. |
| `find` | Find the bits of a log that carry a value you know, from a CSV of time and value or from OBD-II answers in the same log. |
| `j1939 decode`, `j1939 nodes` | Decode J1939 PGNs and SPNs, with the active faults (DM1) of each source, and list the claimed addresses and NAMEs. |
| `j1939 request` | [Ask for a PGN](#ask-for-a-pgn), such as the component ID or stored faults. |
| `health` | Watch error frames (warning, passive, bus-off, restart) with times and likely causes. Exits with 1 on a problem. From tool version 1.2.1 it also finds bus errors on a listen-only channel, see [Bus errors in listen-only mode](#bus-errors-in-listen-only-mode). |
| `stats` | Show the device's TX queue depths, dropped RX frames and USB latency. `--clear` zeroes them and `--watch` repeats every second. |
| `send` | Send CAN frames on one channel, by ID and data, or a DBC message by name (`--dbc`, `--message`, `--set`), with a [counter and a checksum](#counter-and-checksum) if the message has them. `--file` sends [all the messages of a car or machine](#all-the-messages-of-a-car-or-machine). |
| `replay` | Send the frames of a capture file on one channel, or part of it (`--from`, `--to`, `--id`). |
| `expect` | [Wait for a frame, data bytes or a DBC signal value](#wait-for-a-frame-or-a-value) on one channel. Exits 0 when seen and 1 on timeout. |
| `test` | Run a test file against a part: steps with limits, `PASS` or `FAIL`, and a report. See [Test a part with canimal](/products/can_to_usb/canimal_test/). |
| `isotp` | Send one ISO-TP request and print the reply. `--scan` lists the ECUs that answer. |
| `uds` | Read an ECU over UDS: `session`, `did` (VIN, software versions or any DID), `dtc`, and `scan` for ECUs. [Change it](#uds-write-clear-faults-run-a-routine-reset) with `write`, `clear`, `routine` and `reset`. |
| `obd` | Read live data, trouble codes and the VIN over OBD-II. |
| `canopen` | Watch a CANopen bus (`monitor`), list nodes, [read and write objects](#canopen-objects), and send NMT commands. |
| `bridge` | Forward frames both ways between two channels, and drop or change the ones you name. |
| `serve` | Serve the channels over TCP as socketcand does, for [python-can on macOS and Windows](/products/can_to_usb/canimal_with_other_tools/#through-canimal-serve) and [SavvyCAN](/products/can_to_usb/canimal_with_other_tools/#live-frames). |
| `update` | Install a firmware image (`.signed.bin`) with `dfu-util`. On Linux it needs `sudo`. On Windows, `canimal.exe` includes `dfu-util`. |
| `mcp` | Run the MCP server. |
| `install-permissions` | Linux only: one-time `sudo` step so `ip link set` on CAN links needs no password. |

To capture several units into one file, give each channel as `UNIT:N`:

```sh
canimal capture --channel truck:1 --channel bench:0 --duration 60
```

`canimal capture --channel 1 --wireshark` starts Wireshark and shows the frames live. It looks for Wireshark on the `PATH` and in its normal install folder on macOS and Windows, so a standard install works without changes. If you stop `canimal` with Ctrl-C, Wireshark stays open with what was captured.

From tool version 1.3.0, `capture` says after its summary when the CAN-USB itself lost received frames:

```text
canimal: truck:1 reported 2 times that it lost received frames
```

One report can stand for several lost frames. The CAN-USB reports a loss with the next frame it receives on that channel, so there is no report if no frame follows. With `--json` the number of reports is `overflow_reports`. Each report is also an error frame in the log, on macOS and Windows as on Linux, and `canimal bridge` counts it in `LOST`.

## See what is on the bus

From tool version 1.4.0, this shows a table with one row for each CAN ID, updated in place:

```sh
canimal summarize --live --channel 1
```

```
truck:1  2253 frames  0 error frames  3 IDs  14.9 s  bus load 2.8%

ID        COUNT  MIN ms  AVG ms  MAX ms  DLC  LAST DATA                DATA
123        1407    1.16   10.00   18.53    4  7E 0F 27 00              00..FF+ 0F 27 00
200         704    9.09   20.00   35.44    2  01 A0                    01 A0
18FEF100    142   28.48   99.31  111.72    8  FF 00 12 FF FF FF FF FF  FF 00 12..14 FF FF FF FF FF
```

- `COUNT` is the number of frames. `MIN`, `AVG` and `MAX ms` are the time between two frames of that ID.
- `LAST DATA` is the newest frame. Bytes that never changed are dim, so the ones that change stand out.
- `DATA` shows the range of each byte: `A0` never changed, `12..14` is the lowest and highest value, and `00..FF+` is a counter.

Press Ctrl-C to stop. `canimal` then prints the whole table, with the IDs that did not fit on the screen. `--top 10` keeps only the 10 most frequent IDs.

The channel must be listen-only. To use a channel that is not, add `--normal`; the CAN-USB then acknowledges frames on the bus.

For a script, set a time and use JSON. The table is printed once, at the end:

```sh
canimal summarize --live --channel 1 --duration 10 --json
```

## Capture around a fault

From tool version 1.2.0, `capture` can wait for a fault and save only what happened around it: by default the 30 seconds before it and the 5 seconds after it.

```sh
canimal capture --channel 1 --dbc vehicle.dbc --trigger-signal Speed '>' 120 --out fault.log
```

Each fault gets its own file, with the local time in the name, such as `fault-20260131-235959.log`. The capture then waits for the next fault, until Ctrl-C, `--duration` or `--max-files`.

| Option | What it does |
| --- | --- |
| `--trigger-id` | Trigger on a frame with this ID. |
| `--trigger-data` | Trigger on these data bytes, written as for `expect --data`. |
| `--trigger-signal` | Trigger on a signal value, compared as for `expect --signal`. Needs `--dbc`. |
| `--trigger-error` | Trigger on an error frame. From tool version 1.3.0 that includes a report of lost frames on macOS and Windows, as on Linux. |
| `--before`, `--after` | Seconds to keep from before and after the trigger. |

- `--trigger-id`, `--trigger-data` and `--trigger-signal` must all match the same frame if you give more than one.
- A signal or data condition that stays true gives one file. The next file needs a frame with that ID that did not match, and `--after` seconds without a match.
- An ID alone, or an error frame, gives the next file only after `--after` seconds without one.
- `--id` only picks which frames are written.
- 30 seconds of a full 1 Mbit/s bus take about 20 MB of memory.

## Finding the bit rate

From tool version 1.0.0, `canimal setup --channel 1 --bitrate auto` finds the bit rate by listening. It tries 1M, 800k, 500k, 250k, 125k, 100k, 50k, 20k and 10k bit/s, up to 1 second each, in listen-only mode, and sets the first rate that receives a valid frame. The channel keeps its listen-only setting, or the one `--listen-only` gives. In listen-only mode the unit sends nothing, so the search does not disturb the bus. The CAN FD data rate is not searched. The MCP `setup` tool takes `bitrate: "auto"`. On Linux it needs the same rights as `setup`. Without them it stops with an error (exit 1), where plain `setup` prints the `sudo ip link` commands to run.

If no rate receives a frame, the old rate is put back and the command exits with 1 and a hint. A listen-only unit does not acknowledge frames, so it can't find a bus where the only other node is a single sender: that node gets no acknowledgement and its frames never complete. A bus with two or more other nodes works.

## Bus errors in listen-only mode

From tool version 1.2.1, `canimal health` counts bus errors on a listen-only channel and names the likely cause, such as a wrong bit rate or a missing ACK. It does not disturb the bus. When there are many, it shows `bus errors` and exits with 1. When there are only a few, a line gives their number and type, and the exit code stays 0. When no frames arrived and there were few or no errors, it shows `no traffic`.

It shows `not counted` when the unit does not report bus errors:

- The firmware is older than 1.1.0.
- On macOS and Windows, another `canimal` command, such as `capture`, opened the channel first.
- On Linux, error reporting is off for the interface. It needs kernel 6.2 or newer. To turn it on:

```sh
sudo ip link set can0 down
sudo ip link set can0 type can berr-reporting on
sudo ip link set can0 up
```

## Sending

`canimal send` and `canimal replay` check the frames before anything goes out. They refuse the whole send when the channel is down or listen-only, when a frame breaks the rules, or when the frame rate is above `--max-rate` (default 10000 frames per second). `--allow-send` limits what may go out, for example `can1:0x100-0x1FF`, `can1:0x123`, `can1` or `0x100-0x1FF`. Repeat it for several. A bare `--allow-send` allows anything. The MCP server applies the same checks. Every frame sent is added to the send log, `~/.local/state/canimal/send.log` (or under `$XDG_STATE_HOME`), as one JSON line with the time, unit, channel, ID, data and caller. A send that repeats until it is stopped gets one line at the start and one at the end, with the count. From tool version 1.3.1, `send.log` is renamed to `send.log.1` at 50 MB, replacing the older one, so about 100 MB of sends is kept.

From tool version 1.3.1, `send` and `replay` exit with 1 when no other node acknowledged the frames, or when the channel went bus-off while they ran. That includes a `send` you stop with Ctrl-C. On macOS and Windows, bus-off detection also needs firmware 1.3.1.

Sending needs the channel in normal mode. The setup above left channel 1 listen-only, so switch it first:

```sh
canimal setup --channel 1 --listen-only off
canimal send --channel 1 --id 0x123 --data 11223344
```

Use `--count` and `--period` (default 100 ms) to send several. CAN FD frames (`--fd`) go out on channel 0 only.

To send a message from a DBC file, give its name and the signal values. The ID, length and FD come from the DBC, and a value outside the DBC's range is refused. A signal you leave out is sent as raw 0 (for a signal with an offset, that is the offset). A value can be a number or a named value:

```sh
canimal send --channel 1 --dbc vehicle.dbc --message Engine --set Rpm=3000 --set Mode=Run
```

### Counter and checksum

Many parts ignore a message when its counter does not count up or its checksum is wrong. From tool version 1.2.0, `send` can fill in both. Name the signals from the DBC file:

```sh
canimal send --channel 1 --dbc vehicle.dbc --message Torque --set Request=12.5 \
  --counter Count --checksum Crc=crc8-j1850 --period 10
```

This sends the message every 10 ms until Ctrl-C. The counter starts at its `--set` value, or 0, and wraps at the signal's length. The checksum is `xor`, `sum`, `crc8-j1850` or `crc8-autosar` (polynomial 0x2F). It covers every byte of the message except its own, and its signal must be 8 bits on a byte boundary. `--data-id HEX` adds the data ID of AUTOSAR E2E Profile 2 to `crc8-autosar`: 1 byte, or the profile's list of 16 bytes with a 4-bit counter. Profile 1 is not supported.

### All the messages of a car or machine

A part on a bench often does nothing until it hears the messages the rest of the car or machine sends. From tool version 1.3.0, you can write those messages in a text file and send them all with one command:

```sh
canimal send --channel 0 --file machine.txt
```

Each message goes out at its own period until Ctrl-C. An example of `machine.txt`:

```text
# What the part hears from the rest of the car
--dbc car.dbc --message EngineData --set Rpm=3000 --set CoolantTemp=90 --counter Cnt --checksum Crc=crc8-j1850 --period 5
--dbc car.dbc --message VehicleSpeed --set Speed=50 --period 10
--dbc car.dbc --message Ignition --set "Key=On" --period 100

# Messages without a DBC file
--id 0x110 --data 1122334455667788 --period 10
--id 0x18FEF100 --data 00FFFFFFFFFFFFFF --period 100
```

At the end it prints one line per message, with the number of frames and the last one:

```text
sent 5995  500100C5103211D7:0  100  7F 0A E0 2E 82 00 00 00  every 5 ms  EngineData
sent 2998  500100C5103211D7:0  200  88 13 00 00  every 10 ms  VehicleSpeed
sent 300  500100C5103211D7:0  300  02 00  every 100 ms  Ignition
sent 2998  500100C5103211D7:0  110  11 22 33 44 55 66 77 88  every 10 ms
sent 300  500100C5103211D7:0  18FEF100  00 FF FF FF FF FF FF FF  every 100 ms
```

- Each line has the options of `canimal send`. `#` starts a comment. Put a value with spaces in double quotes, such as `--set "Mode=Cold start"`.
- The path of a DBC file in a line is relative to the text file.
- `--channel` and `--dbc` on the command line are for the lines that do not give their own. A line can use another channel (`--channel 1`) or another unit (`--channel truck:1`).
- A line with `--count 5` stops after five frames. A line with no `--period` and no `--count` sends one frame.
- `--allow-send`, `--max-rate` and `--json` go on the command line, not in the file. `--max-rate` is for all messages together.
- If the messages need more than the bus can carry, all of them slow down. There is no warning.
- If nobody acknowledges the frames on one channel, the messages on the other channels wait too, for up to about a second. Then the command ends with an error.

The whole file is checked before anything is sent. A mistake is shown with its line, and the exit code is 2:

```text
canimal: machine.txt:4: Key: 'Running' is not a number or one of its named values: Off, Accessory, On, Crank
```

### Replay

Replay a candump, ASC or BLF file on channel 1, at the recorded timing divided by `--speed`:

```sh
canimal replay capture.log --channel 1 --speed 1.0 --loop 1
```

From tool version 1.2.1, a replay at `--speed 1` takes as long as the recording, also when frames are less than a millisecond apart. After a delay of up to 100 ms, late frames go out at once to catch up. After a longer pause, the rest of the file goes out that much later.

`replay` checks the whole file before it sends the first frame. A busy capture needs a higher `--max-rate` or a lower `--speed`. Remote and error frames are left out. To send only part of the file, use `--from` and `--to` (seconds from the file's first frame; `--from` is included, `--to` is not) and `--id` (an ID or a range, repeatable):

```sh
canimal replay capture.log --channel 1 --from 5 --to 10 --id 0x100-0x1FF
```

### OBD-II and ISO-TP

`obd` has three actions: `pids` (live data), `dtc` (stored trouble codes) and `vin`.

```sh
canimal obd pids --channel 1 --allow-send can1:0x7DF --allow-send can1:0x7E0-0x7E7
```

Requests go out on ID 0x7DF, with flow control on 0x7E0 to 0x7E7 for long answers such as the VIN, so `--allow-send` has to cover those IDs. For a vehicle that uses 29-bit IDs, add `--extended`: requests then go out on 0x18DB33F1 and flow control on 0x18DAxxF1, where xx is the address of the ECU, so `--allow-send` has to cover those instead.

`isotp` sends one ISO-TP request and prints the whole reply, for example a UDS read of the VIN from the ECU at 0x7E0, which answers on 0x7E8:

```sh
canimal isotp --channel 1 --tx 0x7E0 --rx 0x7E8 22F190 --allow-send can1:0x7E0
```

IDs above 0x7FF are 29-bit. `--pad` fills every frame to 8 bytes with 0xCC, and `--timeout` sets the seconds to wait for each frame of the reply (default 1). `--scan` sends `10 01` to 0x7E0 to 0x7E7 and to 0x18DAxxF1 for every xx, and lists who answers.

### UDS: write, clear faults, run a routine, reset

From tool version 1.3.0, `canimal uds` can also change a part. This was tested with a simulated part, not yet with a real ECU.

```sh
# Write a serial number, then read it back
canimal uds write --channel 0 --tx 0x7E0 --rx 0x7E8 --did F18C --text SN-000042
canimal uds did --channel 0 --tx 0x7E0 --rx 0x7E8 --did F18C

# Clear all stored faults
canimal uds clear --channel 0 --tx 0x7E0 --rx 0x7E8

# Start a self-test, then read its result
canimal uds routine --channel 0 --tx 0x7E0 --rx 0x7E8 --routine 0203 --action start
canimal uds routine --channel 0 --tx 0x7E0 --rx 0x7E8 --routine 0203 --action result

# Reset the part
canimal uds reset --channel 0 --tx 0x7E0 --rx 0x7E8
```

| Command | Service | Options |
| --- | --- | --- |
| `write` | 2E | `--did`, and the value as `--data` (hex) or `--text`. |
| `clear` | 14 | `--group` (hex, default FFFFFF: all). |
| `routine` | 31 | `--routine` (hex), `--action` `start`, `stop` or `result`, and `--data` (hex) if the routine needs it. |
| `reset` | 11 | `--type` (hex): 01 hard reset (default), 02 key off and on, 03 soft reset. |

If the part refuses, the command shows the code and its name, such as `33 securityAccessDenied`, and exits with 1. Each request is sent once and never repeated. If no answer comes, the part may still have done it.

Many parts accept these commands only in another session or after security access. Give both in the same command, because a part goes back to its default session about 5 seconds after the last request:

```sh
canimal uds write --channel 0 --tx 0x7E0 --rx 0x7E8 --did F18C --text SN-000042 \
  --session 03 --key-program ./key.sh
```

| Option | What it does |
| --- | --- |
| `--session` | Start this session first (hex). |
| `--key` | Unlock the part with this key (hex). |
| `--key-program` | Unlock the part with the key your own program calculates. |
| `--security-level` | The level to unlock (hex, odd, default 01). |

From tool version 1.4.0, `canimal uds did` and `canimal uds dtc` take these options too, for parts that answer some reads only then.

- `canimal` runs your program with the level and the seed in hex, such as `./key.sh 01 11223344`. The program prints the key in hex, within 4 seconds. On Windows it has to be an `.exe` or `.bat` file.
- The send log holds the frames `canimal` sends, so it holds the key. It also holds the command line, with the value of `--key`. The seed comes from the part and is not in it.

### Ask for a PGN

Many J1939 values are sent only when a tool asks for them: the component ID, the software version, stored faults. From tool version 1.4.0, `canimal j1939 request` asks and prints the answers. Long answers are put together. This was tested with a simulated node, not yet with a real ECU.

From every node:

```sh
canimal j1939 request 65259 --channel 0
```

From address 0x00 only:

```sh
canimal j1939 request 65259 --channel 0 --to 0x00
```

```
SRC  MODE     BYTES  DATA                                                                           TEXT
00   RTS/CTS     26  43 41 4E 49 4D 41 4C 2A 43 41 4E 2D 55 53 42 2A 53 4E 2D 30 30 30 30 34 32 2A  CANIMAL*CAN-USB*SN-000042*
```

| PGN | What |
|---|---|
| 65259 | Component ID: make, model, serial number |
| 65242 | Software identification |
| 65260 | VIN |
| 65227 | DM2, stored faults (shown as raw bytes) |

- The channel must be up in normal mode. J1939 usually runs at 250 kbit/s: `canimal setup --channel 0 --bitrate 250000 --listen-only off --up`.
- Add `--dbc your.dbc` to decode the signals of the answer, and `--json` for a script.
- An answer must start within 1.25 s; `--timeout` changes that.
- A node that refuses shows `not supported (NACK)`, `access denied` or `busy, ask again later`.
- The exit code is 0 when a node answered, 1 when none did or all refused, and 2 when the send was refused.
- canimal asks from address 0xF9, the one for a diagnostic tool, and does not claim it. If another tool on the bus uses it, choose another with `--source`.
- Asking for 65228 (DM3) or 65235 (DM11) makes a node clear its faults.
- To limit what may go out: `--allow-send can0:0x18EA00F9 --allow-send can0:0x1CEC00F9` allows a request to address 0x00 and the frames that a long answer needs.

### A single ECU on the bench

`canimal j1939 decode --live` and `nodes --live` listen without acknowledging. If the ECU is the only other node, its frames then never complete and nothing arrives. Set the channel to normal mode and add `--normal`:

```sh
canimal setup --channel 0 --bitrate 250000 --listen-only off --up
canimal j1939 nodes --live --normal --channel 0
```

### Wait for a frame or a value

`expect` waits on one channel for a frame with a given `--id`, `--data` bytes (`11:..:33`, where `..` is any byte; add `|mask` to compare only some bits) or a DBC signal value:

```sh
canimal expect --channel 1 --id 0x123 --timeout 2
canimal expect --channel 1 --dbc vehicle.dbc --signal Speed '>' 10
canimal expect --channel 1 --dbc vehicle.dbc --signal Voltage --min 4.9 --max 5.1
```

`--min` and `--max` need tool version 1.3.0. You can give one or both, and a value equal to a limit matches.

A value with a name in the DBC file goes by its name or its number: `--signal Fault '==' Overheated` or `--signal Fault '==' 1`. A name the signal does not have is refused. A value with a name never matches `--min`, `--max`, `>`, `>=`, `<` or `<=`, and NaN and infinity never match anything. If a script checks parts with `expect`, update the tool. Version 1.2.1 and older could pass a bad part in four ways:

- `'!=' 1` passed while the fault was set, when 1 has a name in the DBC file.
- `'!='` with a misspelled name always passed.
- NaN passed `>` and `!=`.
- A number with 10 or more digits passed when only its last digits were wrong.

`--absent` succeeds when no matching frame arrives in time. With a signal, from tool version 1.3.0, it also fails when the message is too short or not readable, when the value is NaN or infinity, and when the number of a named value is inside the limit. `--send 123#11223344` sends a frame first and reports the time to the reply; that needs the channel in normal mode and is checked like `send`.

### CANopen objects

`canopen read` and `canopen write` read and write an object of a node over SDO. From tool version 1.2.0, the object can be a name from the device's EDS file as well as a number:

```sh
canimal canopen read --channel 1 5 "Error code" --eds drive.eds
canimal canopen read --channel 1 5 0x603F
```

Here 5 is the node ID. A sub-object is `Parent.Child`, and upper and lower case do not matter. A name that is not in the file, or fits several objects, is refused with the closest names and their numbers, and nothing is sent. With `--eds`, unsigned values are shown in decimal and hex, such as `28961 (0x7121)`.

### Period of a periodic send

`--period` sets the time between frames. This sends ID 0x123 every 10 ms, 3000 times:

```sh
canimal send --channel 0 --id 0x123 --data 11223344 --period 10 --count 3000 --max-rate 200
```

The host sets the timing, so the interval varies. We measured the error of each interval against 10 ms over 30 s, channel 0 to channel 1 on one CAN-USB:

| Host | Mean | Median | 99th percentile | Worst |
| --- | --- | --- | --- | --- |
| macOS (device timestamps) | 0.83 ms | 0.56 ms | 3.40 ms | 29.14 ms |
| Linux (candump host time) | 0.013 ms | 0.008 ms | 0.075 ms | 0.399 ms |
| Windows 11 on ARM, in a virtual machine (device timestamps) | 0.95 ms | 0.79 ms | 3.15 ms | 11.24 ms |

The mean period was 10.0245 ms on macOS, 10.0068 ms in the Windows virtual machine and 10.0000 ms on Linux. A native Windows PC was not measured. Do not rely on the period being exact. A test that needs a tight period needs a sender that keeps its own time.

## MCP server

`canimal mcp` runs an MCP server on standard input and output. An AI assistant that supports MCP can then use the adapter. Its 32 tools are `devices`, `name`, `status`, `stats`, `identify`, `health`, `setup`, `send`, `replay`, `obd`, `uds`, `isotp_request`, `canopen_monitor`, `canopen_nodes`, `canopen_sdo_read`, `canopen_sdo_write`, `canopen_nmt`, `expect`, `capture`, `capture_start`, `bridge_start`, `bridge_rules`, `bridge_stats`, `stop`, `frames`, `summarize`, `decode`, `j1939_decode`, `j1939_nodes`, `j1939_request`, `diff` and `find`.

The tools take the same unit and channel as the command line and return the same data as `--json`. `capture` writes every frame to a file in `~/.local/share/canimal/captures` and returns the file's path, the counts and a per-ID summary of up to 50 IDs, not the frames. It needs the channel up in listen-only mode unless `normal` is set (then the adapter acknowledges frames), and runs for at most 60 seconds (default 10).

For a longer capture, `capture_start` starts one in the background and returns a job id and the file's path. `frames` reads rows of the file while it is still being written (by default only when an ID's data changes). `stop` ends the job and returns the capture's result. `send` with `background` repeats a frame every `period_ms` until you call `stop` with its job id. `send` can also send a DBC message by name. It does not take a file, and there is no tool for `canimal test`.

From tool version 1.3.0, `uds` can also `write`, `clear`, run a `routine` and `reset`, with a session and a key. It does not run a key program. `expect` has no `min` and `max`; use `op` with `>=` or `<=`. `capture` returns `overflow_reports`, the number of times the CAN-USB reported lost frames.

`decode` takes a time range (`from` and `to`, in seconds from the first frame). When a recording has more rows than fit in one answer, it keeps the lowest and the highest value of each time step, so a short dip or peak still shows, and says what it left out.

The server can send frames. `--allow-send` limits what it may send, with the same values as `canimal send`. `--read-only` makes it refuse `send`, `obd`, `uds`, `isotp_request`, `j1939_request`, `canopen_sdo_read`, `canopen_sdo_write`, `canopen_nmt`, `replay`, `bridge_start`, and `expect` with `send`. Even then, the `setup` tool can change bit rate, termination and listen-only (on Linux only if the rights are there), and `capture` with `normal` set acknowledges frames on the bus. `--max-rate` sets one frame rate cap (default 10000) for all its sends. Frames sent through the server go to the same send log.

On Linux, the `setup` tool never asks for a password. Without the rights, it returns the `sudo ip link` commands for you to run.

Claude Code: add one of these two servers, the first read-only, the second with sending allowed for IDs 0x100 to 0x1FF on channel 1:

```sh
claude mcp add canimal -- canimal mcp --read-only
claude mcp add canimal-send -- canimal mcp --allow-send can1:0x100-0x1FF --max-rate 1000
```

Claude Desktop: add this under `mcpServers` in `claude_desktop_config.json`, then restart Claude Desktop. For a server that sends no frames, put `"--read-only"` in place of `"--allow-send"` and its value. Claude Desktop does not use your shell's `PATH`, so give the full path to the file, as `command -v canimal` shows it. On Windows, give the full path to `canimal.exe`.

```json
"canimal": { "command": "/usr/local/bin/canimal", "args": ["mcp", "--allow-send", "can1:0x100-0x1FF"] }
```

## macOS and Windows

Commands work as on Linux, with the same serial numbers and channel numbers. Interfaces are named `usb:<serial>:<channel>`. The tool talks to the CAN-USB over USB and needs nothing else installed. The MCP server works the same.

Differences from Linux:

- Several `canimal` commands can use one unit at the same time, for example `capture` in one terminal and `send` in another. The first command starts a background `canimal` process that holds the CAN-USB, and every command talks to it. It exits 3 seconds after the last command ends; there is nothing to start or stop. Other programs cannot open the CAN-USB while `canimal` holds it.
- There is no `ip` command. `setup` talks to the device: termination is set on it at once. Bit rate, data rate and listen-only are saved in `channels.json` (in `~/.config/canimal/`), next to `devices.json`, and applied when a command opens the channel.
- While a command has a channel open, `setup` cannot change that channel's bit rate, data rate, listen-only mode or up/down state. Termination can still change.
- A channel counts as up once it has a bit rate. `--down` marks it down.
- No root rights are needed.
- The state reads `idle` while no command has the channel open (`STOPPED` with `--json`). Frame counters are not available.

The Apple silicon file needs macOS 11 or later and the Intel file needs macOS 10.12 or later. The macOS files are not signed by Apple. The [firmware page](/products/can_to_usb/firmware/) shows the step for the first run. macOS may ask once to allow the accessory.

On Windows, firmware 1.0.0 and later needs no driver install. Firmware 0.1.4 and older needs the WinUSB driver installed with Zadig, for the CAN-USB and for the update-mode device (1d50:0005) that appears during the update. Otherwise update it from Linux or macOS.

## Firmware versions

These need firmware 0.1.4 or later:

- `identify`. On older firmware the tool says so and suggests `canimal update`.
- `stats`. On older firmware it reports that no statistics are available.
- Device-timed captures (shown as `device-timed`). On Linux they also need kernel 6.1 or later. On macOS and Windows, a capture from one unit is device-timed. Otherwise captures are `host-timed`: the time the host read the frame, which varies with USB and scheduling. Captures over several units are always `host-timed`, because the units' clocks are not synchronised.

On Linux, `stats` needs USB access, so run it with `sudo`. `identify` needs root too, unless `sudo canimal install-permissions` has been run and you have logged out and in again.

### Update the firmware

From tool version 1.4.0, `canimal update` finds the latest firmware on docs.canimal.io, shows it next to the version on the CAN-USB, and asks before it installs it:

```
$ canimal update
500100C5103211D7  firmware 1.3.1, latest is 1.4.0
Update now? [y/N] y
```

- With several units attached, add `--unit` and the name or serial number.
- When docs.canimal.io can't be reached, `canimal` says so and offers the firmware of its own version, which it contains.
- It sends nothing about your CAN-USB. `canimal update` without a file is the only command that goes online.
- In a script there is no one to ask, so give the file: `canimal update canimal-can-usb-<version>.signed.bin`. It is installed without a question.
- `canimal devices` says when a CAN-USB has older firmware than `canimal` contains.

`canimal update` works on Linux, macOS and Windows from tool version 1.0.0. On Windows, `canimal.exe` includes `dfu-util`; `canimal --licenses` shows its licenses. On Linux and macOS it needs `dfu-util`, which Homebrew and apt install with `canimal`. On Linux, run it with `sudo`. If an update is interrupted and the unit stays in update mode, run `canimal update` again. Units on firmware 0.1.4 or older need a one-time update from Linux or macOS, or the WinUSB driver installed with Zadig, including for the update-mode device (1d50:0005) that appears during the update, before Windows can update them. The [firmware page](/products/can_to_usb/firmware/) has the download and the manual steps.
