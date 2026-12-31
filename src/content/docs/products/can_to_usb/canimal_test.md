---
title: Test a part with canimal
description: Write a test file with steps and limits, run it against a part with canimal test, and keep a report for each serial number.
slug: "products/can_to_usb/canimal_test"
---
## What it does

`canimal test` runs a test file against a part, for example at the end of a production line. It shows the measured value and the limits of every step, says `PASS` or `FAIL`, and with `--report` writes a report for each part. It needs tool version 1.3.0 or later. The [canimal tool](/products/can_to_usb/canimal_tool/) page has the download and the other commands.

The channel has to be up. Use normal mode if the test sends anything, or if the CAN-USB is the only other node on the bus:

```sh
canimal setup --channel 0 --bitrate 500000 --termination 120 --listen-only off --up
```

## The test file

A test file has one step per line. This one, `part.txt`, tests a sensor board that wakes up on a CAN message:

```text
# End-of-line test of the sensor board. Run it with:
#   canimal test part.txt --channel 0 --dbc part.dbc --serial SN-000042 --report SN-000042.json

Wake: send --message Wake --set On=1 --period 100          # goes on until the test ends
"Supply voltage": expect --signal Voltage --min 4.9 --max 5.1 --timeout 2
"Not too low": expect --signal Voltage < 4.9 --absent --timeout 1
"Not too high": expect --signal Voltage > 5.1 --absent --timeout 1
"No fault": expect --signal Fault == OK --timeout 2
"No fault later": expect --signal Fault != OK --absent --timeout 0.5
Ready: expect --signal Ready == 1 --timeout 2
"Reply to a request": expect --id 0x201 --data 11:..:33 --send 101#01 --timeout 1
"No fault frame": expect --id 0x7FF --absent --timeout 1
```

It uses this DBC file, `part.dbc`:

```text
VERSION ""

BU_: Tester Part

BO_ 256 Wake: 1 Tester
 SG_ On : 0|1@1+ (1,0) [0|1] "" Part

BO_ 512 Status: 3 Part
 SG_ Voltage : 0|16@1+ (0.01,0) [0|30] "V" Tester
 SG_ Ready : 16|1@1+ (1,0) [0|1] "" Tester
 SG_ Fault : 17|2@1+ (1,0) [0|3] "" Tester

VAL_ 512 Fault 0 "OK" 1 "Overheated" ;
```

| Step | What it does |
| --- | --- |
| `send` | Send a frame or a DBC message, with the options of [`canimal send`](/products/can_to_usb/canimal_tool/#sending). With `--period` and no `--count` it goes on until the test ends, or until a later step like it sends the same ID. |
| `expect` | Wait for a frame or a signal value, with the options of [`canimal expect`](/products/can_to_usb/canimal_tool/#wait-for-a-frame-or-a-value). `--min` and `--max` are the limits of a signal. A value equal to a limit passes. |
| `uds` | Send one diagnostic request and check the answer, from tool version 1.4.0. See [Check a part over UDS](#check-a-part-over-uds). |
| `wait 500` | Wait 500 ms. |

- The name in front of a step ends with a colon. Put it in double quotes when it has spaces.
- `#` starts a comment. `==` and `>` need no quotes in the file.
- `--channel` and `--dbc` on the command line are for the steps that do not give their own. The path of a DBC file given in a step is relative to the test file.

## Check a part over UDS

From tool version 1.4.0, a `uds` step sends one diagnostic request and checks the answer. This file reads the software version, checks that no confirmed faults are stored, writes the serial number and reads it back:

```text
Software: uds did --tx 0x7E0 --rx 0x7E8 --did F195 --expect-text SW-1.2
Faults: uds dtc --tx 0x7E0 --rx 0x7E8 --mask 08
"Write serial": uds write --tx 0x7E0 --rx 0x7E8 --did F18C --text {serial} --session 03 --key-program ./key.sh
"Read serial": uds did --tx 0x7E0 --rx 0x7E8 --did F18C --expect-text {serial}
```

`{serial}` is the text given with `--serial`. The report has the value that each step read. This was tested with a simulated part, not yet with a real ECU.

- The steps are `did` (one `--did`), `dtc`, `write`, `clear`, `routine` and `reset`, with the options of [`canimal uds`](/products/can_to_usb/canimal_tool/#uds-write-clear-faults-run-a-routine-reset).
- `--expect-text` compares text, without the padding at its end. `--expect-data` compares bytes in hex, also the result of a `routine`, and the report then shows the bytes.
- `dtc` passes when the part reports no fault for `--mask`. Use `08` for confirmed faults. With the default `FF`, many parts report every fault they know. If the part supports none of the status bits in the mask, the step fails.
- `--tx` is the physical request ID of the part, not `0x7DF`. The flow control for a long answer goes out on it too.
- A part drops its session and locks again about 5 seconds after the last request. Give `--session` and the key on every step that needs them.
- A wrong value, a negative response or no answer is a failed part (exit code 1). Bus-off, a request that no node acknowledges, lost frames or a key program that fails is no result (exit code 4).

Starting the session again can stop a running routine. For a routine that takes longer, keep the session with a tester present in the background, and give no `--session` on the step that reads the result:

```text
send --id 0x7DF --data 023E80 --period 2000
uds routine --tx 0x7E0 --rx 0x7E8 --routine 0203 --action start --session 03
wait 10000
uds routine --tx 0x7E0 --rx 0x7E8 --routine 0203 --action result --expect-data 00
```

The tester present goes on until the test ends.

## Run it

A good part:

```text
$ canimal test part.txt --channel 0 --dbc part.dbc --serial SN-000042 --report SN-000042.json
#  STEP                VALUE         LIMITS          RESULT  TIME
1  Wake                sent 37                       pass    1.9 ms
2  Supply voltage      5.02 V        4.9 to 5.1      pass    12.7 ms
3  Not too low         5.02 V        absent: < 4.9   pass    1028.8 ms
4  Not too high        5.02 V        absent: > 5.1   pass    1046.9 ms
5  No fault            OK            == OK           pass    0.0 ms
6  No fault later      OK            absent: != OK   pass    545.0 ms
7  Ready               1             == 1            pass    0.0 ms
8  Reply to a request  201 11 22 33  0x201 11:..:33  pass    22.7 ms
9  No fault frame      no frame      absent: 0x7FF   pass    1026.5 ms
PASS  SN-000042  9 passed, 0 failed
```

A part whose voltage is too high. Two steps fail, and the other steps still run:

```text
$ canimal test part.txt --channel 0 --dbc part.dbc --serial SN-000043 --report SN-000043.json
#  STEP                VALUE         LIMITS          RESULT  TIME
1  Wake                sent 47                       pass    1.5 ms
2  Supply voltage      5.63 V        4.9 to 5.1      FAIL    2029.2 ms
3  Not too low         5.63 V        absent: < 4.9   pass    1012.6 ms
4  Not too high        5.63 V        absent: > 5.1   FAIL    0.0 ms
5  No fault            OK            == OK           pass    0.0 ms
6  No fault later      OK            absent: != OK   pass    543.0 ms
7  Ready               1             == 1            pass    0.0 ms
8  Reply to a request  201 11 22 33  0x201 11:..:33  pass    26.8 ms
9  No fault frame      no frame      absent: 0x7FF   pass    1029.4 ms
FAIL  SN-000043  7 passed, 2 failed
```

A step that fails shows the last value received, or `no frame`.

## Exit codes

| Exit code | Result | Meaning |
| --- | --- | --- |
| 0 | `PASS` | All steps passed. |
| 1 | `FAIL` | A step failed. |
| 2 | | A mistake in the test file or the options, a channel that is down, or a send on a listen-only channel. Nothing was sent. |
| 4 | `ERROR` | The test could not finish. |
| 130 | `ERROR` | Stopped with Ctrl-C. |

`ERROR` is no result for the part. Check the setup and test the part again. Exit code 4 means one of these:

- The CAN-USB is not attached or was unplugged, the unit or channel does not exist, or several units are attached and none is named.
- The channel went bus-off or down.
- No node acknowledged a frame the test sent.
- Received frames were lost.
- The report could not be written at the end.

A part that sends nothing is a failed part: its steps show `no frame` and the exit code is 1. A CAN cable that is not connected looks the same when the test only listens. When the test sends, and no other node is there to acknowledge the frame, the result is `ERROR`.

## Rules to know

**One good frame is enough.** `expect --signal Voltage --min 4.9 --max 5.1` passes on the first frame inside the limits, also when the next one is 9 V. To check that a value stays inside, add two `--absent` steps, as in the example.

**Check for a fault with two steps.** `Fault == OK` fails when no frame comes, but passes on the first `OK`. `Fault != OK --absent` after it fails on any other value, also one without a name. An `--absent` step alone passes when the part never sends the message, so a test with only `--absent` steps passes a dead part.

**Where a step starts to look.** `expect` looks at everything received since the last `send` started or the last `wait` ended, and passes on the first match. Put a `wait` in front when the part needs time to settle.

**Steps for the same signal go through its frames in order.** `Lamp == 1`, `Lamp == 0`, `Lamp == 1` passes only when the lamp blinks. Write `--id` in all of these steps or in none: steps with it and steps without it are counted apart. An `--absent` step is different: it looks at all the frames again, also those before the last step. To check that a part becomes ready and stays ready, put `wait 0` before the last step:

```text
expect --signal Ready == 0
expect --signal Ready == 1
wait 0
expect --signal Ready == 0 --absent --timeout 1
```

Without `wait 0`, the last step finds the zeros from before the 1 and fails.

**Named values.** `Fault == Overheated` and `Fault == 1` are the same check. A name the DBC file does not have is refused. Without `--absent`, a value with a name never passes `--min`, `--max`, `>`, `>=`, `<` or `<=`: a part that sends `No sensor` for its temperature does not pass `--min 20`.

**One message per signal.** If several messages in the DBC file have the signal, add `--id`, or the file is refused.

**An ID matches both kinds.** `--id 0x123` without a signal also matches a 29-bit frame with ID 0x123, also with `--data`. Without `--data` it matches a remote frame too.

**`--absent` with a signal** also fails on a message that is too short or not readable, on NaN or infinity, and on a named value whose number is inside the limit.

## The report

`--report FILE` writes the result as JSON. `--json` prints the same instead of the table. This is the report of the bad part, with one of its nine steps:

```json
{
  "file": "part.txt",
  "serial": "SN-000043",
  "start_time": "2026-12-27T17:07:43-06:00",
  "canimal_version": "1.3.0",
  "units": [
    { "serial": "500100C5103211D7", "firmware": "1.2.1" }
  ],
  "steps": [
    {
      "number": 2,
      "line": 5,
      "name": "Supply voltage",
      "step": "expect --signal Voltage --min 4.9 --max 5.1 --timeout 2",
      "signal": "Voltage",
      "value": 5.63,
      "note": null,
      "unit": "V",
      "min": 4.9,
      "max": 5.1,
      "limits": "4.9 to 5.1",
      "frame": { "id": 512, "extended": false, "data": "330201" },
      "sent": null,
      "passed": false,
      "elapsed_ms": 2029.2
    }
  ],
  "passed": 7,
  "failed": 2,
  "not_run": 0,
  "result": "FAIL",
  "error": null
}
```

| Field | What it holds |
| --- | --- |
| `result` | `PASS`, `FAIL` or `ERROR`. |
| `error` | What ended the test, or the mistake in the file. |
| `serial` | The part's serial number, from `--serial`. The one under `units` is the CAN-USB's. |
| `passed`, `failed`, `not_run` | The number of steps. In a step, `passed` is true or false. |
| `value` | The value that passed, or the last one received. A named value is its name. NaN and infinity are the text `"nan"`, `"inf"` or `"-inf"`. |
| `note` | Why a value cannot pass, when the limits do not show it. |
| `frame` | The frame with that value, with its ID in decimal. For a `send`, the first frame sent. |
| `sent` | How many frames the step sent. |

- Use a new file name for each part. An existing report is replaced when the test starts, and says `ERROR` until there is a result.
- After exit code 2, do not read the report. It says `ERROR` with the mistake, but after a wrong option, or when `canimal` may not write the file, the old report is still there.
