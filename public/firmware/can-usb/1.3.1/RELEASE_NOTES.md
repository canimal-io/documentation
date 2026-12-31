## CAN-USB firmware 1.3.1 and canimal 1.3.1

### Check scripts that trust "sent"

When a channel goes bus-off, the CAN-USB drops the frames that are waiting. Before this release, `canimal` reported those frames as sent, with exit code 0. A CAN FD frame on a bus with a node that has no CAN FD, a wrong bit rate or a wiring fault could cause this. It affected `canimal send`, `replay`, `test`, `canopen nmt` and the MCP tools that do the same.

Now the command fails with exit code 1 and says that the channel went bus-off. `canimal test` ends with exit code 4, which means no result, not a failed part. **On macOS and Windows this needs both the firmware and `canimal` 1.3.1.** On Linux the new `canimal` is enough.

`canimal replay`, a periodic `canimal send` and `canimal send --file` now also fail when the channel went bus-off at any time while they ran.

`canimal replay`, and a `canimal send` that you stop with Ctrl-C, now also fail with exit code 1 when no other node acknowledged the frames, for example on a bus with no other node. Before, they said "sent". The same applies to `replay` and a background `send` over MCP. For `replay` and a periodic `send`, the error says how many frames were given to the CAN-USB. When nothing acknowledges the frames, `canimal` can take up to 1 second to end after Ctrl-C.

### canimal

- Two captures of the same channel that start in the same second no longer write the same file. The second gets `-2` at the end of its name, the third `-3`. This also applies to captures over MCP. A name given with `--out` is still replaced.
- `canimal serve` on Linux no longer disconnects a client that sends many frames at once.
- A log whose last line is cut off, for example after a power loss, can be read. The incomplete line is left out, and `canimal` says so on the error output, or in `note` over MCP. In a log without `R` or `T` at the end of its lines, as `candump -l` writes it, a line that is cut between two data bytes can't be recognized.
- An error in a text log now says which line it is on.
- `canimal decode --summary`, `diff` and `summarize` need much less memory for large logs: for a log of 222 MB, `decode --summary` went from 4.4 GB to 0.23 GB.
- The log of sent frames, `send.log`, no longer grows without limit. At 50 MB it is renamed to `send.log.1`, which replaces the older one, so about 100 MB is kept. A log that is already larger is renamed at the next send. Copy it first if you want to keep it.
- `canimal canopen nmt` fails when no other node acknowledges the command. Before, it said that the command was sent.
- `canimal uds did`, `dtc` and `scan` refuse `--session`. Before, they accepted it and did not use it.
- The MCP `setup` tool only takes a termination of 0 or 120. Before, on macOS and Windows, it accepted other values, reported them as set, and turned the 120 ohm resistor on.

### Firmware

- The computer is told which frames were dropped when a channel went bus-off. Other `gs_usb` software, such as the Linux driver, is not affected.

### Known issues

- On macOS and Windows, `canimal` 1.3.1 with older firmware still reports dropped frames as sent.
- `canimal serve` and `canimal bridge` do not report frames that were dropped at bus-off.
- After a bus-off, a channel needs a moment before it can send again: about 20 ms at 125 kbit/s on a quiet bus, longer at lower bit rates or on a busy bus. Frames sent in that time are dropped, and the command fails.
- The new `canimal uds` commands were tested with a simulated part, not yet with a real ECU.
- A CAN-USB reports lost frames together with the next frame it receives on that channel. If no frame follows, there is no report.
- On Linux, frames that nobody acknowledged stay in the kernel after the sending program ends, also after Ctrl-C, and go out as soon as another node acknowledges. To drop them, take the interface down and up: `sudo ip link set can0 down`, then `sudo ip link set can0 up` (use the name of your interface).
- The macOS files are not signed by Apple yet, so macOS blocks the first run. Open Terminal and run `xattr -d com.apple.quarantine canimal-macos-arm64` (use the name of your file), then `chmod +x canimal-macos-arm64`. macOS may also ask once to allow the accessory.
- Windows without Zadig needs firmware 1.0.0 or newer. On firmware 0.1.4 or older, WinUSB has to be installed with Zadig, including to update the unit from Windows.
- `canimal setup --bitrate auto` cannot find a bus where the only other node is one sender, because a listening unit does not ACK and that sender's frames never complete.
- On macOS and Windows, `setup` is refused when it would change the bit rate, listen-only or up/down state of a channel that another command has open.
- One-shot mode (no resend after an error) is not supported.
