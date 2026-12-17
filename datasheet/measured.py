"""Turn the measured CSV files into the datasheet's measured charts.

Usage: python3 datasheet/measured.py <dir with rates.csv and latency.csv> <output .tex>

rates.csv: direction (receive or send), channel, frame (std8, ext8, fd64), bitrate, dbitrate, peer, dut_fps,
peer_fps, lost. latency.csv: channel, bitrate, samples, median_us, p99_us, max_us. Both start with the setup in
`# key: value` lines. A chart is left out when its file is missing; with neither, the output is empty.
"""

import csv
import re
import sys
from pathlib import Path

STYLES = ["black, mark=*", "brandgold, mark=square*", "black!45, mark=triangle*"]  # CAN 0, 1, 2
AXIS = """xmode=log, ymode=log, width=0.9\\linewidth, height=7.6cm,
        xmin=1e4, xmax=1e7, xtick={1e4,1e5,1e6,1e7}, xticklabels={10 k,100 k,1 M,10 M},
        grid=both, grid style={rulegray!50}, major grid style={rulegray},
        legend cell align=left, legend style={font=\\small}, tick label style={font=\\small},"""


def read(path: Path) -> tuple[dict, list[dict]]:
    lines = path.read_text().splitlines()
    setup = dict(line[2:].split(": ", 1) for line in lines if line.startswith("# "))
    return setup, list(csv.DictReader(line for line in lines if not line.startswith("#")))


def peer_names(setup: dict) -> dict[int, str]:
    """{0: "PCAN-USB FD (peak_usb)", ...} from "CAN 0 PCAN-USB FD (peak_usb), CAN 1 ..."."""
    return {int(m[1]): m[2] for m in re.finditer(r"CAN (\d) (.*?)(?=, CAN \d |$)", setup["peers"])}


def tex(text: str) -> str:
    for a, b in (("\\", "\\textbackslash{}"), ("_", "\\_"), ("&", "\\&"), ("%", "\\%"), ("#", "\\#"), ("$", "\\$")):
        text = text.replace(a, b)
    return text


def number(n: int) -> str:
    return f"{n:,}".replace(",", "\\,")


def plot(style: str, points: list[tuple[int, int]], legend: str) -> str:
    coords = " ".join(f"({x},{y})" for x, y in points)
    return f"      \\addplot[thick, {style}] coordinates {{{coords}}};\n      \\addlegendentry{{{legend}}}\n"


def setup_line(setup: dict) -> str:
    version, _, sha = setup["firmware"].partition(", image sha256 ")
    return (f"{{\\small\\textbf{{Setup.}} Measured {tex(setup['date'])} on a {tex(setup['host'])}. "
            f"Firmware {tex(version)}, image SHA-256 {{\\footnotesize\\nolinkurl{{{sha}}}}}. "
            f"Peers: {tex(setup['peers'])}.\\par}}\n")


def rates_chart(setup: dict, rows: list[dict], direction: str) -> str:
    rows = [r for r in rows if r["direction"] == direction]
    channels = sorted({int(r["channel"]) for r in rows})
    out = ["\\begin{figure}[H]\n  \\centering\n  \\begin{tikzpicture}\n    \\begin{axis}[\n        " + AXIS,
           "\n        ymin=50, ymax=2e4, ytick={100,1000,10000}, yticklabels={100,1\\,000,10\\,000},",
           "\n        xlabel={Bit rate (bit/s); for CAN FD, the data-phase bit rate}, ylabel={Frames per second},",
           "\n        legend pos=south east,\n      ]\n",
           "      \\addplot[domain=1e4:1e6, samples=2, thin, rulegray] {x/\\stdbits};\n"
           "      \\addlegendentry{Bus limit, standard ID, 8 bytes}\n"]
    for ch in channels:
        pts = [(int(r["bitrate"]), int(r["dut_fps"])) for r in rows if int(r["channel"]) == ch and r["frame"] == "std8"]
        out.append(plot(STYLES[ch], pts, f"CAN {ch}, standard ID, 8 bytes"))
    for ch in channels:
        pts = [(int(r["dbitrate"]), int(r["dut_fps"])) for r in rows if int(r["channel"]) == ch and r["frame"] == "fd64"]
        if pts:
            out.append(plot(STYLES[ch] + ", dashed, mark options={solid}", pts,
                            f"CAN {ch}, CAN FD, 64 bytes, 500 kbit/s arbitration"))
    verb = "received" if direction == "receive" else "sent"
    out.append(f"    \\end{{axis}}\n  \\end{{tikzpicture}}\n  \\caption{{Frames per second the CAN-USB {verb}, "
               "measured on Linux.}\n\\end{figure}\n\n")

    at_1m = [r for r in rows if r["frame"] == "std8" and r["bitrate"] == "1000000"]
    lost = sum(int(r["lost"]) for r in rows)
    if direction == "receive":
        text = ("The peer on each channel's bus sends frames back to back; the chart shows how many the CAN-USB "
                "received. At 1 Mbit/s with standard IDs: "
                + ", ".join(f"CAN {r['channel']} {number(int(r['dut_fps']))}" for r in at_1m) + " frames/s. "
                + ("Every frame the peers sent was received. " if lost == 0 else f"{number(lost)} frames sent were not received. "))
        slow = [ch for ch, name in peer_names(setup).items() if ch in channels and "mcp251" in name]
        if slow:
            names = " and ".join(f"CAN {c}" for c in slow)
            best = max(int(r["peer_fps"]) for r in rows if int(r["channel"]) in slow)
            text += (f"On {names} the peer is an MCP2515 controller on SPI, which sends at most about "
                     f"{number(round(best, -2))} frames/s: there the chart shows the peer's limit, not the CAN-USB's. ")
    else:
        text = ("The CAN-USB sends frames back to back to the peer; the chart counts the frames it sent and "
                "had acknowledged on the bus. At 1 Mbit/s with standard IDs: "
                + ", ".join(f"CAN {r['channel']} {number(int(r['dut_fps']))}" for r in at_1m) + " frames/s. ")
    text += ("Frames were sent with cangen (can-utils, no gap) and counted from the Linux link counters over "
             "5 seconds, one channel at a time; each frame carries 8 data bytes (64 for CAN FD) with a counting "
             "payload.\n\n")
    out.append(text)
    out.append(setup_line(setup) + "\n")
    return "".join(out)


def latency_chart(setup: dict, rows: list[dict]) -> str:
    channels = sorted({int(r["channel"]) for r in rows})
    out = ["\\begin{figure}[H]\n  \\centering\n  \\begin{tikzpicture}\n    \\begin{axis}[\n        " + AXIS,
           "\n        xmax=2e6, ymin=100, ymax=3e4, ytick={100,1000,10000}, yticklabels={100,1\\,000,10\\,000},",
           "\n        xlabel={Bit rate (bit/s)}, ylabel={Round trip ($\\mu$s)}, legend pos=north east, legend columns=2,",
           "\n      ]\n"]
    for ch in channels:
        mine = [r for r in rows if int(r["channel"]) == ch]
        out.append(plot(STYLES[ch], [(int(r["bitrate"]), int(r["median_us"])) for r in mine], f"CAN {ch}, median"))
        out.append(plot(STYLES[ch] + ", dashed, mark options={solid}",
                        [(int(r["bitrate"]), int(r["p99_us"])) for r in mine], f"CAN {ch}, 99th percentile"))
    out.append("    \\end{axis}\n  \\end{tikzpicture}\n  \\caption{Round trip from sending a frame to its "
               "confirmation, measured on Linux.}\n\\end{figure}\n\n")
    at_1m = [r for r in rows if r["bitrate"] == "1000000"]
    samples = rows[0]["samples"]
    out.append("The time from writing one standard-ID frame with 8 data bytes to the CAN socket until the "
               "CAN-USB reports it sent and acknowledged (the echo the Linux driver receives), one frame at a time, "
               f"{samples} frames per point. It includes the frame's own time on the bus, which is most of it at "
               "low bit rates. At 1 Mbit/s the median is "
               + ", ".join(f"{number(int(r['median_us']))}~$\\mu$s on CAN {r['channel']}" for r in at_1m) + ".\n\n")
    out.append(setup_line(setup) + "\n")
    return "".join(out)


def main() -> int:
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    parts = []
    if (src / "rates.csv").exists():
        setup, rows = read(src / "rates.csv")
        parts += ["\\subsection{Frames received}\n", rates_chart(setup, rows, "receive"),
                  "\\subsection{Frames sent}\n", rates_chart(setup, rows, "send")]
    if (src / "latency.csv").exists():
        setup, rows = read(src / "latency.csv")
        parts += ["\\subsection{Round trip}\n", latency_chart(setup, rows)]
    dst.write_text("\\section{Measured throughput and round trip}\n" + "".join(parts) if parts else "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
