## CAN-USB firmware 1.0.0 and canimal 1.0.0

### canimal, now one program

`canimal` is rewritten in Rust. It is one file with no Python to install. The Python `canimal` is gone: this is the only `canimal`. Download the file for your system and, on Linux and macOS, run `chmod +x` on it. `canimal update` needs `dfu-util` on Linux and macOS (`sudo apt install dfu-util` or `brew install dfu-util`). It has the same commands, options, text and `--json` output, and exit codes as before, plus the new commands and options listed below. The files are on the firmware page next to this release:

- Linux x86-64 and Linux arm64 (for example Raspberry Pi and Jetson; the Raspberry Pi needs a 64-bit OS). They are static, so they run on any distribution.
- macOS, Apple silicon and Intel.
- Windows x64. `dfu-util` is built in, so `canimal update` needs nothing else on Windows.

`canimal --licenses` prints the licenses of the software built into the file: the Rust libraries on every system, plus musl on Linux and dfu-util on Windows.

Commands: `devices`, `status`, `setup`, `send`, `capture`, `replay`, `summarize`, `decode`, `diff`, `health`, `stats`, `identify`, `name`, `update`, `obd`, `isotp`, `expect`, `j1939 decode`, `j1939 nodes`, `install-permissions` and `mcp`.

- `canimal expect` waits for a frame, data bytes (with `..` for any byte, or a `|mask`) or a DBC signal value (`--signal Speed '>' 10`) on one channel. It exits 0 when seen and 1 on timeout. `--absent` succeeds when nothing arrives, and `--send id#data` sends a frame first and reports the time to the reply.
- `canimal capture --format pcapng` writes a Wireshark file. `--wireshark` opens Wireshark and shows the capture live. It finds Wireshark in its normal install folder on macOS and Windows, so it does not need to be on PATH. `--out -` writes to stdout.
- A `canimal capture` ended with Ctrl-C exits 0. Before it exited 130.
- `canimal decode --format jsonl` or `--format csv` prints decoded values as frames arrive, from a file or live with `--live`. `--udp HOST:PORT` sends each JSON line to that address, for PlotJuggler.
- `canimal send` can send a message from a DBC file by name: `--dbc file.dbc --message Engine --set Rpm=3000`. A value outside the DBC's range is refused.
- `canimal send --period <ms>` repeats the frame until Ctrl-C, or `--count` times.
- Changed from 0.1.4: `canimal send` exits 1 and says "frame not acknowledged (no other node on the bus?)" when nothing acknowledges the frame, also with `--count`. Before it exited 0. MCP `send` and `expect --send` report the same. Periodic send and `replay` are unchanged.
- `canimal replay --from`, `--to` and `--id` send only part of a file. Times are seconds from the file's first frame.
- In `canimal replay` and the MCP `frames` tool, a start time is included and an end time is not. ID ranges like `0x100-0x1FF` include both ends.
- `canimal isotp` sends one ISO-TP request and prints the reply, for example `canimal isotp --channel 0 --tx 0x7E0 --rx 0x7E8 22F190`. `--scan` lists the ECUs that answer.
- `canimal j1939 decode` also lists the active faults (DM1) of each source: lamps, SPN and FMI.
- Sending is capped at 10000 frames/s by default, for `send`, `replay`, `isotp` and `mcp`. Change it with `--max-rate`.
- Bus load: `canimal health`, the result of a capture from one channel and `canimal summarize --bitrate N [--data-bitrate N]` show how much of the bus the frames take, with worst-case bit stuffing (the same count as `canbusload`). The MCP `health`, `capture` and `summarize` tools show it too. `health` names a load of 80% or more as a likely cause when a channel has a problem.
- `canimal mcp` runs an MCP server on stdio with 21 tools. It can send frames. `--allow-send can1:0x100-0x1FF` limits sending to those channels and IDs, and `--read-only` refuses `send`, `obd`, `isotp_request`, `replay` and `expect` with `send`. `--max-rate` sets one cap for all its sends.
- Changed from 0.1.4: the MCP server can now send frames without `--allow-send`. Start it with `--read-only` to keep it from sending.
- New MCP tools: `expect`, `isotp_request`, `capture_start` (capture in the background), `stop` and `frames` (read a log, also while it is still being written). `send` with `background` repeats a frame every `period_ms` until `stop`, and it can send a DBC message by name.
- The MCP server now gives the agent a short guide to its tools, and three prompts: find why a bus is sick (`sick_bus`), find what changes when you do something (`what_changes`), and read a vehicle's faults (`read_faults`).
- MCP tools and prompts refuse an argument name they do not know and list the valid ones.
- On macOS and Windows, several commands can now use one unit at the same time, for example `canimal capture` in one terminal and `canimal send` in another. The first command starts a background process that holds the unit. It exits 3 seconds after the last command.
- `canimal capture` on macOS and Windows uses the device's own timestamps for a capture from one adapter, as it does on Linux. A capture from several adapters uses the time the host read each frame.
- `canimal setup --bitrate auto` finds the bit rate of a bus by listening. It tries 1M down to 10k bit/s, up to 1 s each, in listen-only mode, and sets the first rate that receives a valid frame. If none does, it puts the old rate back and exits 1.
- `canimal update` accepts a unit that is already in update mode, so after an interrupted update you run the same command again.
- On Linux, `canimal setup --data-bitrate` alone keeps the channel's current bit rate.

### Windows needs no driver

Windows binds the WinUSB driver by itself, so you no longer need Zadig. This works in run mode and in update mode (the device that shows up while a firmware update is in progress). This is true once a unit runs firmware 1.0.0. Firmware 0.1.4 has no such descriptors, so on Windows, updating a 0.1.4 unit needs the Zadig step once, for the update-mode device (1d50:0005), or update it from Linux or macOS.

### Firmware

- The channel LEDs show the state of the channel. The TX LED is on while the channel is open and goes off for 50 ms when the unit sends a frame. The RX LED lights for 50 ms when a frame goes to the host, at most 10 times a second. In error passive the RX LED blinks twice a second. In bus-off only the RX LED is on. Identify alternates TX and RX, and also blinks the TERM LED.
- Restarting a channel at another bit rate on a busy bus no longer hangs the unit's USB.

### Known issues

- The macOS files are not signed by Apple yet, so macOS blocks the first run. Open Terminal and run `xattr -d com.apple.quarantine canimal-macos-arm64` (use the name of your file), then `chmod +x canimal-macos-arm64`. macOS may also ask once to allow the accessory.
- Windows without Zadig needs firmware 1.0.0. On firmware 0.1.4 or older, WinUSB has to be installed with Zadig, including to update the unit from Windows.
- `canimal setup --bitrate auto` cannot find a bus where the only other node is one sender, because a listening unit does not ACK and that sender's frames never complete.
- On macOS and Windows, `setup` is refused when it would change the bit rate, listen-only or up/down state of a channel that another command has open.
- On macOS and Windows, when three other nodes flood the bus at 1 Mbit/s, about 0.04% to 0.4% of the frames a capture receives are lost. On Linux (SocketCAN) none are lost.
- On Linux, a capture does not report frames that the kernel dropped because the capture read too slowly.
