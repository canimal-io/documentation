## CAN-USB firmware 1.2.1 and canimal 1.2.1

### canimal

- `canimal replay` takes as long as the recording, also when frames are less than a millisecond apart. On macOS a dense recording could take over 20 % longer. After a delay of up to 100 ms, late frames go out at once to catch up; a longer pause is not followed by a burst.
- `canimal send` with `--period` or `--count` catches up in the same way: after a short delay, late frames go out close together. `--max-rate` limits how many go out in any second, for `replay` too.
- On Linux, `replay` and `send` wait up to 1 second when the transmit queue is full, instead of ending at once with an error.
- `canimal health` finds bus errors on a listen-only channel and names the likely cause, such as a wrong bit rate or a missing ACK, without disturbing the bus. When there are many, it shows `bus errors` and exits with 1. When there are only a few, a line gives their number and type, and the exit code stays 0. When no frames arrived and there were few or no errors, it shows `no traffic`.
- `health` still shows `not counted`, as in 1.2.0, when the unit does not report bus errors: with firmware older than 1.1.0; on macOS and Windows when another canimal command, such as `capture`, opened the channel first; and on Linux unless reporting is on for the interface, which needs kernel 6.2 or newer. To turn it on: `sudo ip link set can0 down`, `sudo ip link set can0 type can berr-reporting on`, then `sudo ip link set can0 up`.

### Firmware

- When a channel is stopped and started again on a busy bus, frames received before the stop are no longer delivered as new ones, except for one that is already on its way to the computer. That one can still be the first frame you get after the restart. Before, it was up to 7 frames on Linux, and about 65 after a program was killed.

### Known issues

- On Linux, frames that nobody acknowledged stay in the kernel after the sending program ends, also after Ctrl-C, and go out as soon as another node acknowledges. To drop them, take the interface down and up: `sudo ip link set can0 down`, then `sudo ip link set can0 up` (use the name of your interface).
- The macOS files are not signed by Apple yet, so macOS blocks the first run. Open Terminal and run `xattr -d com.apple.quarantine canimal-macos-arm64` (use the name of your file), then `chmod +x canimal-macos-arm64`. macOS may also ask once to allow the accessory.
- Windows without Zadig needs firmware 1.0.0 or newer. On firmware 0.1.4 or older, WinUSB has to be installed with Zadig, including to update the unit from Windows.
- `canimal setup --bitrate auto` cannot find a bus where the only other node is one sender, because a listening unit does not ACK and that sender's frames never complete.
- On macOS and Windows, `setup` is refused when it would change the bit rate, listen-only or up/down state of a channel that another command has open.
- One-shot mode (no resend after an error) is not supported.
- When a channel starts on a bus with frames back to back, up to two frames right after the first ones can be missing. Earlier firmware does the same.
