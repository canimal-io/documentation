---
title: canimal command-line tool and MCP server
description: Use the canimal tool to find the CAN-USB, set bit rates and termination, capture, decode, send and update firmware, and connect an AI assistant over MCP.
slug: "products/can_to_usb/canimal_tool"
---
## What it is

`canimal` is one file. It needs no install and no Python. It finds the CAN-USB, shows its status, sets bit rate and termination, captures and decodes frames, sends frames, and updates the firmware. It also includes an MCP server, so an AI assistant can use the adapter.

It runs on Linux (x86-64 and arm64), macOS (Apple silicon and Intel) and Windows (x64). The Linux files are static, so they run on any distribution.

## Download

Download the file for your system from the ["canimal command-line tool" section](/products/can_to_usb/firmware/) of the firmware page. The page shows the SHA-256 of each file and the steps for the first run.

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

Decode the capture with a DBC file, and list the latest and the minimum and maximum value of each signal:

```sh
canimal decode can1.log --dbc vehicle.dbc --summary
```

On Linux, `setup` runs `ip link`, which needs root. Run it with `sudo`, or run `sudo canimal install-permissions` once to allow it without a password.

Every command takes `--help`. Most take `--json`.

## Commands

| Command | What it does |
| --- | --- |
| `devices` | List the attached units with their channels, interfaces, state and bit rate. |
| `status` | Show each channel's state, bit rate, termination and error counters. |
| `setup` | Set bit rate, data rate (`--data-bitrate`, CAN FD, channel 0 only), termination (0 or 120), listen-only, and bring a channel up or down. |
| `name` | Give a unit a name to use instead of its serial number. |
| `identify` | Blink one channel's LED so you can tell which unit it is. `--off` stops a blink started from another terminal (macOS and Windows). |
| `capture` | Capture frames from one or more channels to a candump, ASC or BLF file. |
| `summarize` | Per-ID summary of a capture. |
| `decode` | Decode a capture, or live frames, with a DBC file. |
| `diff` | Compare a baseline capture with an action capture: which IDs, bytes and bits differ. |
| `j1939 decode`, `j1939 nodes` | Decode J1939 PGNs and SPNs, and list the claimed addresses and NAMEs. |
| `health` | Watch error frames (warning, passive, bus-off, restart) with times and likely causes. Exits with 1 on a problem. |
| `stats` | Show the device's TX queue depths, dropped RX frames and USB latency. `--clear` zeroes them and `--watch` repeats every second. |
| `send` | Send CAN frames on one channel. |
| `replay` | Send the frames of a capture file on one channel. |
| `obd` | Read live data, trouble codes and the VIN over OBD-II. |
| `update` | Install a firmware image (`.signed.bin`) with `dfu-util`. Linux and macOS only; on Linux it needs `sudo`. |
| `mcp` | Run the MCP server. |
| `install-permissions` | Linux only: one-time `sudo` step so `ip link set` on CAN links needs no password. |

To capture several units into one file, give each channel as `UNIT:N`:

```sh
canimal capture --channel truck:1 --channel bench:0 --duration 60
```

## Sending

`canimal send` and `canimal replay` check the frames before anything goes out. They refuse the whole send when the channel is down or listen-only, when a frame breaks the rules, or when the frame rate is above `--max-rate` (default 10 frames per second). `--allow-send` limits what may go out, for example `can1:0x100-0x1FF`, `can1:0x123`, `can1` or `0x100-0x1FF`. Repeat it for several. A bare `--allow-send` allows anything. The MCP server applies the same checks. Every frame sent is added to the send log, `~/.local/state/canimal/send.log` (or under `$XDG_STATE_HOME`), as one JSON line with the time, unit, channel, ID, data and caller.

Sending needs the channel in normal mode. The setup above left channel 1 listen-only, so switch it first:

```sh
canimal setup --channel 1 --listen-only off
canimal send --channel 1 --id 0x123 --data 11223344
```

Use `--count` and `--period` (default 100 ms) to send several. CAN FD frames (`--fd`) go out on channel 0 only.

Replay a candump, ASC or BLF file on channel 1, at the recorded timing divided by `--speed`:

```sh
canimal replay capture.log --channel 1 --speed 1.0 --loop 1
```

`replay` checks the whole file before it sends the first frame. A busy capture needs a higher `--max-rate` or a lower `--speed`. Remote and error frames are left out.

`obd` has three actions: `pids` (live data), `dtc` (stored trouble codes) and `vin`.

```sh
canimal obd pids --channel 1 --allow-send can1:0x7DF --allow-send can1:0x7E0-0x7E7
```

Requests go out on ID 0x7DF, with flow control on 0x7E0 to 0x7E7 for long answers such as the VIN, so `--allow-send` has to cover those IDs. OBD works with 11-bit CAN only.

## MCP server

`canimal mcp` runs an MCP server on standard input and output. An AI assistant that supports MCP can then use the adapter. Its 16 tools are `devices`, `name`, `status`, `stats`, `identify`, `health`, `setup`, `send`, `replay`, `obd`, `capture`, `summarize`, `decode`, `j1939_decode`, `diff` and `j1939_nodes`.

The tools take the same unit and channel as the command line and return the same data as `--json`. `capture` writes every frame to a file in `~/.local/share/canimal/captures` and returns the file's path, the counts and a per-ID summary of up to 50 IDs, not the frames. It needs the channel up in listen-only mode unless `normal` is set (then the adapter acknowledges frames), and runs for at most 60 seconds (default 10).

The server can send frames. `--allow-send` limits what it may send, with the same values as `canimal send`. `--read-only` makes it refuse `send`, `obd` and `replay`. Even then, the `setup` tool can change bit rate, termination and listen-only (on Linux only if the rights are there), and `capture` with `normal` set acknowledges frames on the bus. `--max-rate` sets the frame rate cap (default 10). Frames sent through the server go to the same send log.

On Linux, the `setup` tool never asks for a password. Without the rights, it returns the `sudo ip link` commands for you to run.

Claude Code: add one of these two servers, the first read-only, the second with sending allowed for IDs 0x100 to 0x1FF on channel 1:

```sh
claude mcp add canimal -- canimal mcp --read-only
claude mcp add canimal-send -- canimal mcp --allow-send can1:0x100-0x1FF --max-rate 10
```

Claude Desktop: add this under `mcpServers` in `claude_desktop_config.json`, then restart Claude Desktop. For a server that sends no frames, put `"--read-only"` in place of `"--allow-send"` and its value. Claude Desktop does not use your shell's `PATH`, so give the full path to the file. On Windows, give the full path to `canimal.exe`.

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
- `state` reads `STOPPED` while no command has the channel open. Frame counters are not available.

The macOS files are not signed by Apple. The [firmware page](/products/can_to_usb/firmware/) shows the step for the first run. macOS may ask once to allow the accessory.

On Windows, firmware 1.0.0 and later needs no driver install. Firmware 0.1.4 and older needs the WinUSB driver installed with Zadig, for the CAN-USB and for the update-mode device (1d50:0005) that appears during the update. Otherwise update it from Linux or macOS.

## Firmware versions

These need firmware 0.1.4 or later:

- `identify`. On older firmware the tool says so and suggests `canimal update`.
- `stats`. On older firmware it reports that no statistics are available.
- Device-timed captures (shown as `device-timed`). On Linux they also need kernel 6.1 or later. Otherwise captures are `host-timed`: the time the host read the frame, which varies with USB and scheduling. Captures over several units are always `host-timed`, because the units' clocks are not synchronised.

On Linux, `stats` needs USB access, so run it with `sudo`. `identify` needs root too, unless `sudo canimal install-permissions` has been run and you have logged out and in again.

`canimal update` is for Linux and macOS. Install `dfu-util` first, and on Linux run it with `sudo`. Windows users should contact support for firmware updates. The [firmware page](/products/can_to_usb/firmware/) has the download and the manual steps.
