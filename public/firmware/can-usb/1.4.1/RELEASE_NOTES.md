## CAN-USB firmware 1.4.1 and canimal 1.4.1

### canimal

- `canimal` reads logs saved from what `candump` prints on the screen, such as `candump -ta can0 > can0.log`, in every command that takes a log. Before, it only read `candump -l` and `candump -L` logs. The options `-tz`, `-td`, `-tA`, `-x`, `-a`, `-e`, `-c` and `-8` work too. A log without times is refused with the command that records them.
- A `.txt` file is read as a candump log.
- The error for a file that is not a log `canimal` reads now names the formats it does read.
- `canimal serve` accepts all frames that SavvyCAN sends. Before, it refused every frame with a 29-bit ID, and from SavvyCAN V220 also frames with a data byte of 80 or higher (hex).
- On Linux before 6.2, such as Debian 12, `canimal` finds all three channels. Before, `canimal devices` showed each one as channel 0, and `--channel 1` and `--channel 2` failed.
- Some older Linux kernels refuse the CAN-USB, because their driver takes at most two channels: Ubuntu 20.04, and Ubuntu 22.04 with an older 5.15 kernel. `canimal` now says so. Before, it said that no CAN-USB was attached. Update the kernel, or run `canimal` without the driver, one command at a time: `sudo CANIMAL_BACKEND=usb canimal devices`.
- On Linux before 5.18, the error for a CAN FD data rate names the kernel. Before, it blamed the USB port.
- On Linux, `canimal capture` on a channel that is down says so, and suggests the command that brings it up. Before, it said "not listen-only", and the suggested command left the channel down.
- On macOS and Windows, CAN 0 opens on a USB port without high speed when a CAN FD data rate was set before. Before, every command that opens CAN 0 failed there.
- `canimal identify --seconds` blinks for longer than 60 s. Before, the LED stopped after 60 s and the command kept waiting.

### Firmware

- The CAN-USB has one USB OUT endpoint, at `0x02`. Before, it had a second one, and Windows programs that use `candle_api` could not open it. A program also needs bit rates for a 40 MHz CAN clock: SavvyCAN and cangaroo do not have them yet, so on Windows use SavvyCAN with `canimal serve`.

### Known issues

- A `candump -td` log of a few frames in which every gap is longer than the one before is read as if the times were from the start.
- On macOS and Windows, `canimal` with firmware older than 1.3.1 still reports dropped frames as sent.
- `canimal serve` and `canimal bridge` do not report frames that were dropped at bus-off.
- After a bus-off, a channel needs a moment before it can send again: about 20 ms at 125 kbit/s on a quiet bus, longer at lower bit rates or on a busy bus. Frames sent in that time are dropped, and the command fails.
- `canimal uds`, the `uds` steps of `canimal test` and `canimal j1939 request` were tested with simulated parts, also with independent UDS and J1939 software, not yet with a real ECU.
- A CAN-USB reports lost frames together with the next frame it receives on that channel. If no frame follows, there is no report.
- On Linux, frames that nobody acknowledged stay in the kernel after the sending program ends, also after Ctrl-C, and go out as soon as another node acknowledges. To drop them, take the interface down and up: `sudo ip link set can0 down`, then `sudo ip link set can0 up` (use the name of your interface).
- The macOS files are not signed by Apple yet, so macOS blocks the first run of a downloaded file. `brew install canimal-io/tap/canimal` avoids this. Otherwise, open Terminal and run `xattr -d com.apple.quarantine canimal-macos-arm64` (use the name of your file), then `chmod +x canimal-macos-arm64`. macOS may also ask once to allow the accessory.
- Windows without Zadig needs firmware 1.0.0 or newer. On firmware 0.1.4 or older, WinUSB has to be installed with Zadig, including to update the unit from Windows.
- `canimal setup --bitrate auto` cannot find a bus where the only other node is one sender, because a listening unit does not ACK and that sender's frames never complete.
- On macOS and Windows, `setup` is refused when it would change the bit rate, listen-only or up/down state of a channel that another command has open.
- One-shot mode (no resend after an error) is not supported.
