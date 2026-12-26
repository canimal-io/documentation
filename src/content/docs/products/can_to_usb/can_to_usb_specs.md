---
title: Canimal CAN-USB Datasheet
description: Documentation for Canimal Systems
slug: "products/can_to_usb/can_to_usb_specs"
---
## [Canimal CAN-USB Transceiver](https://canimal.io/products)

## Technical Specifications

[Download the PDF datasheet](/assets/pdf/canimal-can-usb-datasheet.pdf), with the user guide.

## CAN Bus

### Channels

- 3 CAN channels for versatile network configuration.

### Protocol Support

- Full implementation of CAN protocol specification v2.0b, supporting both Standard and Extended frames.

### Data Rates

- **Standard CAN:** Up to 1 Mbit/s
- **CAN FD (CAN 0 connector):** Up to 8 Mbit/s, from firmware 0.1.3.

### Payload Capacity

- **Standard CAN:** Up to 8 bytes
- **CAN FD (CAN 0 connector):** Up to 64 bytes

### Compatibility

- High-speed CAN connection, ISO 11898-2 compliant.

### Connection Interface

- 9-pin D-Sub (male) connector in accordance with CiA® 106 standards.

### Ground Isolation

- Ground isolation available upon request; standard models feature non-isolated ground.

## USB Connectivity

### Connector Type

- USB 2.0 High Speed over a USB-C connector, for data and power.

### Data Transfer Rates

- USB 2.0 High Speed: 480 Mbit/s

### Power Supply

- Powered via USB-C, eliminating the need for an external power source.

### Termination

- Software-selectable termination for flexible network configurations.

### Operating Temperature Range

- 0 °C to 70 °C ambient
- Industrial and extended enclosure options available upon request.

### Timestamp Resolution

- **Resolution:** 1 μs, on one clock for all three channels.
- **Accuracy, received frames:** typically within 1 μs. With all channels busy, within 2 μs at 500 kbit/s and 1 Mbit/s, within 4 μs at 250 kbit/s, within 6 μs at 125 kbit/s, and within 4 μs for CAN FD at 500 kbit/s and 2 Mbit/s.
- **Accuracy, sent frames:** typically within 1 μs, and within 25 μs with all channels busy.
- Measured on channel 0 with firmware 1.2.1. The figures are per timestamp, with a fixed offset and the drift between the two clocks removed. The time between two frames can be off by up to twice as much. Device timestamps need firmware 0.1.4 or newer: over Linux SocketCAN (kernel 6.1 or newer), and with the `canimal` tool over USB on macOS and Windows.

###  Product Dimensions

- **Width:** 140.00 mm (5.51 in)
- **Length:** 104.50 mm (4.11 in)
- **Height:** 36.50 mm (1.44 in)

![Canimal CAN-USB Transceiver](/assets/img/can-usb/can-usb-dimensions.jpg)

### Firmware Updates

- Downloads and the update guide: [CAN-USB firmware](/products/can_to_usb/firmware/).
