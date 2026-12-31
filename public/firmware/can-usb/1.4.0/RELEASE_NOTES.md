## CAN-USB firmware 1.4.0 and canimal 1.4.0

### canimal

- `canimal` can be installed and upgraded with Homebrew (`brew install canimal-io/tap/canimal`) and, on Debian, Ubuntu and Raspberry Pi OS, with apt. The steps are on docs.canimal.io.
- `canimal update` without a file finds the latest firmware on docs.canimal.io, shows it next to the version on the CAN-USB, and asks before it installs it. With several units attached, add `--unit` and the name or serial number. `canimal update` with a file works as before and does not ask.
- `canimal` contains the firmware of its own version. When docs.canimal.io cannot be reached, `canimal update` offers that one.
- `canimal update` without a file uses `curl`. macOS and Windows have it. On Linux, install it if it is missing: `sudo apt install curl`.
- `canimal update` without a file is the only command that goes online. It sends the version of `canimal`, and nothing about the CAN-USB.
- `canimal devices` says when the firmware on a CAN-USB is older than the one in `canimal`. `--json` has the newer version as `update_available`.
- `canimal summarize --live --channel 0` shows the IDs on a bus in a table that is redrawn in place: count, period and last data of each ID, with the bytes that change. Ctrl-C ends it and prints the whole table. In a pipe, and with `--json`, it prints the table once at the end.
- `canimal summarize` gives a standard and an extended ID of the same number a row each. Before, they shared one.
- `canimal uds did` and `dtc` can start a session (`--session 03`) and unlock the part (`--key` or `--key-program`) before they read. The same works over MCP, with `session` and `key`.
- `canimal test` can read and compare a value, check for stored faults, write the serial number and start routines over UDS, with the values in the report.
- `canimal uds dtc` fails when the part does not support the status bits of `--mask`. Before, it said "no DTCs".
- A `canimal uds` error about security access no longer shows the key.
- `canimal j1939 request` asks the nodes on a J1939 bus for a PGN, such as the component ID (65259) or the software version (65242), and prints the answers, long ones put together. `--to 0x00` asks one address. The MCP tool is `j1939_request`.
- `canimal j1939 decode --live` and `nodes --live` take `--normal`, for a bench with a single ECU. Over MCP it is `normal`.
- A long J1939 message sent to one address could be decoded with the DBC message of another node, in `j1939 decode` and `nodes` with `--dbc`. It now uses the node that sent it.

### Firmware

- No changes since 1.3.1, except the version number.

### Known issues

- On macOS and Windows, `canimal` with firmware older than 1.3.1 still reports dropped frames as sent.
- `canimal serve` and `canimal bridge` do not report frames that were dropped at bus-off.
- After a bus-off, a channel needs a moment before it can send again: about 20 ms at 125 kbit/s on a quiet bus, longer at lower bit rates or on a busy bus. Frames sent in that time are dropped, and the command fails.
- `canimal uds`, the `uds` steps of `canimal test` and `canimal j1939 request` were tested with simulated parts, not yet with a real ECU.
- A CAN-USB reports lost frames together with the next frame it receives on that channel. If no frame follows, there is no report.
- On Linux, frames that nobody acknowledged stay in the kernel after the sending program ends, also after Ctrl-C, and go out as soon as another node acknowledges. To drop them, take the interface down and up: `sudo ip link set can0 down`, then `sudo ip link set can0 up` (use the name of your interface).
- The macOS files are not signed by Apple yet, so macOS blocks the first run of a downloaded file. `brew install canimal-io/tap/canimal` avoids this. Otherwise, open Terminal and run `xattr -d com.apple.quarantine canimal-macos-arm64` (use the name of your file), then `chmod +x canimal-macos-arm64`. macOS may also ask once to allow the accessory.
- Windows without Zadig needs firmware 1.0.0 or newer. On firmware 0.1.4 or older, WinUSB has to be installed with Zadig, including to update the unit from Windows.
- `canimal setup --bitrate auto` cannot find a bus where the only other node is one sender, because a listening unit does not ACK and that sender's frames never complete.
- On macOS and Windows, `setup` is refused when it would change the bit rate, listen-only or up/down state of a channel that another command has open.
- One-shot mode (no resend after an error) is not supported.
