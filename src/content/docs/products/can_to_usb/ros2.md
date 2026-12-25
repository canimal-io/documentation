---
title: ROS 2
description: Use the CAN-USB with ROS 2 on Linux. CAN and CAN FD frames on topics with ros2_socketcan, and CANopen devices with ros2_canopen.
slug: "products/can_to_usb/ros2"
---
On Linux the CAN-USB is a normal SocketCAN interface, so ROS 2 packages that use SocketCAN work with it. This page covers two:

- [ros2_socketcan](https://github.com/autowarefoundation/ros2_socketcan) passes frames between the bus and ROS 2 topics. It supports CAN and CAN FD.
- [ros2_canopen](https://ros-industrial.github.io/ros2_canopen/manual/rolling/) runs a CANopen master and gives each device ROS 2 services and topics.

The commands and output are from a real run. In the examples `can0` is channel 0 of the CAN-USB. `can3` is a second CAN adapter at the other end of the bus, on the same computer.

## Tested versions

| Item | Version |
| --- | --- |
| ROS 2 | Jazzy, from [RoboStack](https://robostack.github.io/) |
| ros2_socketcan | 1.4.0 |
| ros2_canopen | 0.3.4 |
| Computer | Raspberry Pi 4 |
| OS | Debian 13 (64-bit), Linux 6.18 |

## Install

RoboStack has ROS 2 as conda packages, which install without root. With [micromamba](https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html):

```sh
micromamba create -n ros -c robostack-jazzy -c conda-forge \
  ros-jazzy-ros2cli-common-extensions ros-jazzy-ros2-socketcan=1.4.0 ros-jazzy-canopen=0.3.4 \
  "setuptools<81" cxx-compiler cmake make pkg-config colcon-common-extensions git
micromamba activate ros
```

The last line of packages is only needed for CANopen. `candump` and `cansend` come from can-utils:

```sh
sudo apt install can-utils
```

Commands that keep running, such as `ros2 launch` and `candump`, each need their own terminal. Run `micromamba activate ros` in every new terminal.

## Bring the interface up

Set the bit rate of your bus, here 500 kbit/s, on both adapters:

```sh
sudo ip link set can0 down
sudo ip link set can0 type can bitrate 500000 fd off
sudo ip link set can0 up
sudo ip link set can3 down
sudo ip link set can3 type can bitrate 500000 fd off
sudo ip link set can3 up
```

The bus needs a 120 Ω terminator at each end. The CAN-USB has one that you can [turn on](/products/can_to_usb/can_to_usb_guide/#setting-termination-for-individual-interfaces).

## CAN frames on topics

Start the bridge:

```sh
ros2 launch ros2_socketcan socket_can_bridge.launch.xml interface:=can0
```

It sends what you publish on `/to_can_bus`, and publishes received frames on `/from_can_bus`. Both use `can_msgs/msg/Frame`. On a quiet bus the bridge prints `No CAN frame received` once a second. Add `warn_on_receive_timeout:=false` to turn that off.

**Send.** Start `candump can3` to see the other end of the bus. Then publish one frame. `data` always has 8 bytes, and `dlc` says how many are sent:

```sh
ros2 topic pub --once -w 1 /to_can_bus can_msgs/msg/Frame \
  "{id: 0x123, dlc: 4, data: [0xDE, 0xAD, 0xBE, 0xEF, 0, 0, 0, 0]}"
```

`candump` shows it:

```text
  can3  123   [4]  DE AD BE EF
```

**Receive.** Wait for one frame:

```sh
ros2 topic echo --once /from_can_bus can_msgs/msg/Frame
```

Then send one from the other end with `cansend can3 321#11223344`. The topic shows ID 0x321 as 801, and the data in decimal:

```text
header:
  stamp:
    sec: 1798169101
    nanosec: 475420587
  frame_id: can
id: 801
is_rtr: false
is_extended: false
is_error: false
dlc: 4
data:
- 17
- 34
- 51
- 68
- 0
- 0
- 0
- 0
---
```

## CAN FD frames on topics

CAN FD works on channel 0 (`can0`) only. Stop the bridge and `candump` with Ctrl+C. Set a data bit rate, here 2 Mbit/s, and start the bridge with `enable_can_fd`:

```sh
sudo ip link set can0 down
sudo ip link set can0 type can bitrate 500000 dbitrate 2000000 fd on
sudo ip link set can0 up
sudo ip link set can3 down
sudo ip link set can3 type can bitrate 500000 dbitrate 2000000 fd on
sudo ip link set can3 up
ros2 launch ros2_socketcan socket_can_bridge.launch.xml interface:=can0 enable_can_fd:=true
```

The topic names stay the same, but the type is now `ros2_socketcan_msgs/msg/FdFrame`. It has `len` in place of `dlc`, and `data` has only the bytes of the frame.

**Send.** Start `candump -x can3`, then publish 12 bytes:

```sh
ros2 topic pub --once -w 1 /to_can_bus ros2_socketcan_msgs/msg/FdFrame \
  "{id: 0x123, len: 12, data: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]}"
```

`candump` shows:

```text
  can3  RX - -  123  [12]  01 02 03 04 05 06 07 08 09 0A 0B 0C
```

The first `-` means the frame was sent without bit rate switching (BRS): all of it went at 500 kbit/s. `FdFrame` has no field for BRS.

**Receive.** Start `ros2 topic echo --once /from_can_bus ros2_socketcan_msgs/msg/FdFrame`, then send 12 bytes with BRS from the other end, `cansend can3 321##1112233445566778899AABBCC`. The topic shows:

```text
header:
  stamp:
    sec: 1798169138
    nanosec: 866423835
  frame_id: can
id: 801
is_extended: false
is_error: false
len: 12
data:
- 17
- 34
- 51
- 68
- 85
- 102
- 119
- 136
- 153
- 170
- 187
- 204
---
```

With `enable_can_fd` on, classic CAN frames from the bus arrive on the same topic. The message does not say which kind a frame was.

## CANopen devices

This example uses the simulated device that comes with the ros2_canopen source, as node 2 on `can3`. For a real device, use its node ID and its EDS file, and skip the simulated one.

RoboStack does not have the package with the CANopen master driver, or the simulated device. Build both from source:

```sh
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws
git clone -b 0.3.4 https://github.com/ros-industrial/ros2_canopen.git src/ros2_canopen
colcon build --packages-select canopen_master_driver canopen_fake_slaves --cmake-args -DBUILD_TESTING=OFF
source install/setup.bash
```

From here on, run `source ~/ros2_ws/install/setup.bash` in every new terminal too, after `micromamba activate ros`.

Make a folder for the bus configuration and copy the example EDS file into it:

```sh
mkdir ~/can_bus
cd ~/can_bus
cp ~/ros2_ws/src/ros2_canopen/canopen_tests/config/simple/simple.eds .
```

Add a file `bus.yml` to the folder. `dcf_path` is the full path of the folder:

```yaml
options:
  dcf_path: "/home/you/can_bus"

master:
  node_id: 1
  driver: "ros2_canopen::MasterDriver"
  package: "canopen_master_driver"

my_device:
  node_id: 2
  dcf: "simple.eds"
  driver: "ros2_canopen::ProxyDriver"
  package: "canopen_proxy_driver"
```

Generate the master's configuration, `master.dcf`:

```sh
dcfgen -v -d . -rS bus.yml
```

Stop the CAN FD bridge and `candump` with Ctrl+C, and set both interfaces back to classic CAN with the commands [above](#bring-the-interface-up). Start `candump can3`, and start the simulated device at the other end:

```sh
ros2 launch canopen_fake_slaves basic_slave.launch.py \
  can_interface_name:=can3 node_id:=2 slave_config:=$HOME/can_bus/simple.eds
```

Start the master on the CAN-USB:

```sh
ros2 launch canopen_core canopen.launch.py can_interface_name:=can0 \
  bus_config:=$HOME/can_bus/bus.yml master_config:=$HOME/can_bus/master.dcf
```

Read the vendor ID, object 0x1018 subindex 1:

```sh
ros2 service call /my_device/sdo_read canopen_interfaces/srv/CORead "{index: 0x1018, subindex: 1}"
```

```text
canopen_interfaces.srv.CORead_Response(success=True, data=864)
```

864 is 0x360, the vendor ID in the EDS file. Write 100 to object 0x4000 and read it back:

```sh
ros2 service call /my_device/sdo_write canopen_interfaces/srv/COWrite "{index: 0x4000, subindex: 0, data: 100}"
ros2 service call /my_device/sdo_read canopen_interfaces/srv/CORead "{index: 0x4000, subindex: 0}"
```

```text
canopen_interfaces.srv.COWrite_Response(success=True)
canopen_interfaces.srv.CORead_Response(success=True, data=100)
```

The write and its reply on the bus, from `candump`:

```text
  can3  602   [8]  23 00 40 00 64 00 00 00
  can3  582   [8]  60 00 40 00 00 00 00 00
```
