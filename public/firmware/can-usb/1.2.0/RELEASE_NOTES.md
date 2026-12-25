## CAN-USB firmware 1.2.0 and canimal 1.2.0

### canimal

- `canimal capture` can wait for a fault and save what happened around it: the 30 seconds before and the 5 seconds after, with a new file for each fault. A fault is a frame (`--trigger-id`, `--trigger-data`), a signal value from a DBC file (`--trigger-signal`) or an error frame (`--trigger-error`). `--before`, `--after` and `--max-files` change the times and the number of files. The MCP `capture` tool has the same options, for up to 60 seconds.
- `canimal send` can count up a signal of a DBC message (`--counter`) and fill in its checksum (`--checksum`) in every frame, for parts that ignore frames without them. The checksums are XOR, sum, CRC-8 SAE J1850 and CRC-8 AUTOSAR, with `--data-id` for AUTOSAR E2E Profile 2. The MCP `send` tool has the same options.
- `canimal canopen read` and `write` take the name of an object from the device's EDS file, for example `canimal canopen read --channel 1 5 "Error code" --eds drive.eds`. Unsigned values are shown in decimal and hex.
- The MCP `decode` tool can read signals between two times of a recording (`from` and `to`). When there are too many rows, it keeps the lowest and highest value of each time step, so short dips and peaks still show up. Rows now have `time` and, when the recording has it, `channel`.
- `canimal health` shows `not counted` instead of `ok` for a channel in listen-only mode, because the unit does not count errors in that mode, and says how to count them.
- On macOS and Windows, frames that nobody acknowledged no longer go out later when the canimal command that sent them is killed. With 1.1.0 up to 11 old frames could still be sent as soon as another node acknowledged. If another canimal command on the same channel also has unacknowledged frames waiting, the old ones stay.
- `kill` (SIGTERM) on macOS and Linux now ends a command as Ctrl-C does: channels are stopped and files are closed. A command that is stuck ends after 2 s, except `canimal update`.
- `canimal replay`, `send --count`, `serve`, `isotp`, `uds`, `obd` and `canopen` keep their timing when the disk is slow. With 1.1.0 a slow write to the send log could delay a frame by up to 0.9 s.
- `canimal decode` and the other commands that read a DBC file round values to the decimals of the signal's scale and offset, for example 0.3 instead of 0.30000000000000004.
- `canimal devices` lists a unit that waits in update mode after an interrupted update, and says what to do. In `--json` that unit has `update_mode: true`, no channels, and `firmware` and `bcd_device` are null. `canimal update` says when the connection to the unit was lost; on Linux it asked for sudo instead.
- On Linux, frames that another program on the same computer sends are now recognised, as on macOS and Windows. `capture` marks them `T`, `bridge` does not forward them, and `expect` no longer matches them. The exception is a program that closes its socket while its frame still waits in a full transmit queue, for example `cansend` next to a program that sends flat out: that frame still counts as received. If a script uses `canimal expect` to wait for a frame that is sent on the same computer, send it from another node.

### Firmware

- Fixed a fault at start-up that could make a unit report a wrong CAN clock, so that no frame was acknowledged. We saw it only in a test build; released units started correctly every time we checked.

### Known issues

- On Linux, frames that nobody acknowledged stay in the kernel after the sending program ends, also after Ctrl-C, and go out as soon as another node acknowledges. To drop them, take the interface down and up: `sudo ip link set can0 down`, then `sudo ip link set can0 up` (use the name of your interface).
- The macOS files are not signed by Apple yet, so macOS blocks the first run. Open Terminal and run `xattr -d com.apple.quarantine canimal-macos-arm64` (use the name of your file), then `chmod +x canimal-macos-arm64`. macOS may also ask once to allow the accessory.
- Windows without Zadig needs firmware 1.0.0 or newer. On firmware 0.1.4 or older, WinUSB has to be installed with Zadig, including to update the unit from Windows.
- `canimal setup --bitrate auto` cannot find a bus where the only other node is one sender, because a listening unit does not ACK and that sender's frames never complete.
- On macOS and Windows, `setup` is refused when it would change the bit rate, listen-only or up/down state of a channel that another command has open.
- One-shot mode (no resend after an error) is not supported.
