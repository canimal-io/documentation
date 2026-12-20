## CAN-USB firmware 1.1.0 and canimal 1.1.0

### canimal output

Every command now prints a table or one line instead of free text. `--json` is unchanged, and so are exit codes.

- Colour shows only on a terminal. `NO_COLOR` turns it off. `--color auto|always|never` (before the command) overrides both.
- Channels are written `UNIT:N` (unit, then channel) everywhere.
- An error is one line, `canimal: ...`, then a `try:` line with the command to run where there is one.
- `canimal diff` on the same two captures, before and after (some rows left out):

  1.0.0:

  ```
  only in A  300  n=1
  only in B  400  n=1
  changed    123  n=5/3  byte 3: 10-10 -> 10-11 bits 24
  ```

  1.1.0:

  ```
  --- base.log    17 frames  6 IDs
  +++ action.log  12 frames  6 IDs

     ID   COUNT   BYTE       BIT  BASELINE  ACTION
  -  300  1 -> 0
  +  400  0 -> 1
  ~  123  5 -> 3     3        24  10        11 10
  ```

### canimal commands

- `canimal find --log drive.log --reference speed.csv` finds the bits that carry a value you know, from a CSV of time,value or from an OBD-II PID's answers in the same log (`--reference obd:0x0D`). It lists the best bit ranges with their scale and offset and the DBC `SG_` line for each, and finds how late the reference is (up to 10 s by default, `--max-lag`). The MCP server has it as the `find` tool.
- Every command that takes a channel accepts `--channel N` or `--channel UNIT:N`. With more than one unit attached, name the unit this way.
- `--allow-send` can name a unit: `--allow-send UNIT:N:IDs`.
- `canimal uds` reads an ECU over UDS (ISO 14229), read-only: `session`, `did` (VIN and software versions, or any DID), `dtc` and `scan` for ECUs by request ID range. Each is also an MCP tool (`uds`).
- `canimal bridge --from 1 --to 2 --drop 0x123 --set 0x200:byte2=0x00` forwards frames both ways between two channels (of one unit or two), drops or changes the frames you name and prints each one it drops or changes. It sends on both channels, so `--allow-send` limits it. The MCP server has it as `bridge_start`, `bridge_rules`, `bridge_stats` and `stop`.
- `canimal setup --sample-point`, `--data-sample-point` and `--loopback`.
- `canimal capture` shows a DROPPED column, and `--json` has `dropped_frames`, on every system. On Linux the count is new: it is the frames the kernel dropped because the capture read too slowly.
- `canimal decode --dbc car.dbc --format mcap -o out.mcap drive.log` writes an MCAP file that opens in Foxglove, with one topic per DBC message and a plot per signal.
- `canimal canopen`: watch NMT, heartbeat, EMCY and PDOs (an EDS file names the PDO objects), list nodes, read and write objects over SDO, send NMT commands. MCP tools `canopen_*`.
- `canimal identify --off` also ends an identify that is still blinking.
- `canimal send` on Windows is about four times faster: about 6,400 frames/s on a 1 Mbit/s bus, up from about 1,600.
- `canimal serve` serves the channels over TCP as socketcand does, so python-can's `socketcand` interface, and the tools built on it, work on macOS and Windows. Classic CAN only; `canimal serve --help` has the limits.

### Firmware

- Faster TX with three channels: about 8,100 frames/s per channel at 1 Mbit/s with 8-byte frames, up from about 6,200.
- A unit no longer hangs on USB after a channel is stopped while it is bus-off.
- Bus errors are reported as protocol error frames when bus error reporting is on (`ip link set can0 type can berr-reporting on`), so `candump -e` shows them.
- Frames echoed from before a channel was reset are dropped, so they cannot reach the next session.
- The LEDs now sweep from CAN 0 to CAN 2 at start-up, as one light that fades from one LED to the next (1.4 s).

### Known issues

- The macOS files are not signed by Apple yet, so macOS blocks the first run. Open Terminal and run `xattr -d com.apple.quarantine canimal-macos-arm64` (use the name of your file), then `chmod +x canimal-macos-arm64`. macOS may also ask once to allow the accessory.
- Windows without Zadig needs firmware 1.0.0 or newer. On firmware 0.1.4 or older, WinUSB has to be installed with Zadig, including to update the unit from Windows.
- `canimal setup --bitrate auto` cannot find a bus where the only other node is one sender, because a listening unit does not ACK and that sender's frames never complete.
- On macOS and Windows, `setup` is refused when it would change the bit rate, listen-only or up/down state of a channel that another command has open.
- One-shot mode (no resend after an error) is not supported.
