## CAN-USB firmware 1.3.0 and canimal 1.3.0

### Check scripts that use canimal expect

Three comparisons in `canimal expect` were wrong in 1.2.1 and older, and could let a bad part pass:

- A number did not match a value that has a name in the DBC file. With 1 named `Fault`, `--signal Fault != 1` passed while the fault was set, and `--signal Fault == 1` failed. Now both the name and the number work.
- Numbers with 10 or more digits passed when the last digits were slightly off, such as 1,000,000,001 for 1,000,000,000. Now they have to be the same.
- A floating point signal that was not a number (NaN) passed `>` and `!=`, for example `--signal Voltage > 4.9`. Now NaN and infinity never match.

A name that the signal does not have is now refused. Before, `!=` with a misspelled name always passed. The same corrections apply to `canimal capture --trigger-signal` and to the MCP tools.

### canimal

- New: `canimal test` runs a test file against a part. Each step sends something, waits, or checks a frame or a signal against its limits. One value inside the limits is enough to pass a step; a second step can check that no value is outside them. It shows the measured value of every step, says `PASS` or `FAIL`, and `--report FILE` writes the result as JSON, with the part's serial number from `--serial`. Use a new file name for each part. The exit code is 0 for a pass, 1 for a failed part, 2 for a mistake in the file, and 4 when the test could not finish, for example because the CAN-USB was unplugged or nothing acknowledged a frame it sent. A part that sends nothing is a failed part (1).
- New: `canimal send --file` sends all the messages of a car or machine from one text file, each at its own period. A line has the same options as `canimal send`, including counters and checksums. The whole file is checked before anything is sent.
- New: `canimal uds` can write a value (`write`), clear stored faults (`clear`), start or stop a routine and read its result (`routine`) and reset the part (`reset`). In the same command it can start a session and unlock the part, with a fixed key or with your own program that calculates it. Each of these requests is sent once and never repeated. The MCP tool has the same, without the key program, and `canimal mcp --read-only` refuses it.
- `canimal expect` takes `--min` and `--max` for a signal.
- `canimal expect --absent` with a signal now also fails when the message is too short or not readable, when the value is NaN or infinity, and when a value with a name in the DBC file is inside the limit. With 255 named `No sensor`, `--signal Temp > 100 --absent` now fails on 255.
- `canimal capture` says at the end when the CAN-USB reported that it lost received frames. `--json` has the number of reports as `overflow_reports`. On macOS and Windows these reports were ignored before. They are now in the log as error frames, as on Linux, `canimal bridge` counts them as lost, and `capture --trigger-error` triggers on them.
- `canimal expect --signal` no longer takes a value that starts with `-` and is not a plain number: write `-0.5`, not `-.5`.

### Firmware

- When CAN 0 starts on a bus with frames back to back, no frames are missing after the first one. Before, two were usually missing, and up to three with CAN FD. CAN 1 and CAN 2 start differently and did not have this fault; it was measured on CAN 1.
- When a channel is stopped and started again on a busy bus, the first frame is no longer an old one from before the stop.
- When the firmware is held up and a received frame is overwritten, the computer is told: Linux counts it as a receive overrun, and `canimal capture` 1.3.0 says so. This was only seen when it was forced in a test.

### Known issues

- The new `canimal uds` commands were tested with a simulated part, not yet with a real ECU.
- A CAN-USB reports lost frames together with the next frame it receives on that channel. If no frame follows, there is no report.
- On Linux, frames that nobody acknowledged stay in the kernel after the sending program ends, also after Ctrl-C, and go out as soon as another node acknowledges. To drop them, take the interface down and up: `sudo ip link set can0 down`, then `sudo ip link set can0 up` (use the name of your interface).
- The macOS files are not signed by Apple yet, so macOS blocks the first run. Open Terminal and run `xattr -d com.apple.quarantine canimal-macos-arm64` (use the name of your file), then `chmod +x canimal-macos-arm64`. macOS may also ask once to allow the accessory.
- Windows without Zadig needs firmware 1.0.0 or newer. On firmware 0.1.4 or older, WinUSB has to be installed with Zadig, including to update the unit from Windows.
- `canimal setup --bitrate auto` cannot find a bus where the only other node is one sender, because a listening unit does not ACK and that sender's frames never complete.
- On macOS and Windows, `setup` is refused when it would change the bit rate, listen-only or up/down state of a channel that another command has open.
- One-shot mode (no resend after an error) is not supported.
