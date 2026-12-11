"""HID transport layer based on Cython and Hidapi"""
import sys
import time
try:
    import hid
except ImportError:
    MSG = "This transport class requires cython and hidapi to be installed:\r\n"
    MSG += "> pip install cython\r\n"
    MSG += "> pip install hidapi\r\n"
    raise ImportError(MSG)

from logging import getLogger
from .hidtransportbase import HidTool
from .hidtransportbase import HidTransportBase
from ..pyedbglib_errors import PyedbglibHidError

VID_LIST = [0x03EB]
PRODUCT_SUBSTRING = "CMSIS-DAP"

class CyHidApiTransport(HidTransportBase):
    """Implements all Cython / HIDAPI transport methods"""

    def __init__(self):
        self.logger = getLogger(__name__)
        self.logger.debug("Cython HIDAPI transport")
        super(CyHidApiTransport, self).__init__()
        self.blocking = True
        self.read_timeout_ms = 5000
        self.hid_device = None

    def _linux_udev_rule_check(self, device):
        """
        Checks whether there might be a missing udev rule
        On Linux systems, a udev rule is required to grant access to USB devices.  If the udev rule is missing,
        the effect is that the VID and PID are readable, but other device properties are blank, and ths device is
        not able to be opened.  If this is the case, hint to the user to add a udev rule.

        :param device: device to check
        """
        if sys.platform == "linux":
            if device.serial_number == "" and device.manufacturer_string == "" and device.product_string == "":
                self.logger.error('Device not recognised - check that a udev rule exists for this device:\n'
                                  'SUBSYSTEM=="usb",ATTRS{idVendor}=="%04X",ATTRS{idProduct}=="%04X",MODE="0666"',
                                  device.vendor_id, device.product_id)
                self.logger.error("For more info see: https://pypi.org/project/pyedbglib/")

    def detect_devices(self):
        """
        Detect connected CMSIS-DAP devices, populating an internal list

        :return: number of devices connected
        """""
        self.logger.debug("Detecting Atmel/Microchip CMSIS-DAP compliant devices on USB")
        devices = hid.enumerate()
        for device in devices:
            product_string = device.get('product_string') or ''
            # A JTAGICE3 can re-enumerate with an empty product string after a
            # USB transfer is aborted (for example when a debugger process is
            # killed while a HID read is pending).  The HID path is still
            # usable, so identify it by VID/PID and open by path below.
            if not product_string and sys.platform == 'win32' and \
                    device['vendor_id'] == 0x03EB and device['product_id'] == 0x2140:
                product_string = 'JTAGICE3 CMSIS-DAP'
            if device['vendor_id'] in VID_LIST and PRODUCT_SUBSTRING in product_string:
                # Python 2.7 does not know how to deal with unicode symbols implicitly
                # This code is here to prevent a crash
                try:
                    for key, value in device.items():
                        if isinstance(value, unicode):
                            try:
                                value.encode('ascii')
                            except UnicodeEncodeError:
                                # Replace the string with an ascii string if the encoding fails
                                device[key] = value.encode('ascii', 'replace')
                except NameError:
                    # Python 3 does not have a "unicode" type
                    pass

                log_str = "Detected {:04X}/{:04X}: '{}' ({}) from {}"
                self.logger.debug(log_str.format(device['vendor_id'],
                                                 device['product_id'],
                                                 device['product_string'],
                                                 device['serial_number'],
                                                 device['manufacturer_string']))

                detected_device = HidTool(device['vendor_id'],
                                          device['product_id'],
                                          device['serial_number'],
                                          product_string,
                                          device['manufacturer_string'])
                detected_device.path = device.get('path')
                self._linux_udev_rule_check(detected_device)

                # Default to 64 until proven otherwise
                detected_device.packet_size = 64
                self.devices.append(detected_device)
        return len(self.devices)

    def hid_connect(self, device):
        """
        Make a HID connection to the debugger

        :param device: USB device to connect to
        """
        self.logger.debug(
            "Opening 0x%04X/%04X: '%s' (%s)",
            device.vendor_id, device.product_id, device.product_string, device.serial_number)
        hid_device = hid.device()
        try:
            # Opening by path avoids hid_open(vid, pid, serial) matching.  It
            # also works when the tool re-enumerated with an empty product
            # string after an aborted transfer.
            if getattr(device, 'path', None):
                hid_device.open_path(device.path)
            else:
                hid_device.open(device.vendor_id, device.product_id, device.serial_number)
        except OSError:
            self._linux_udev_rule_check(device)
            raise
        self.hid_device = hid_device

        # Set blocking by HIDAPI or by Python
        if self.blocking:
            hid_device.set_nonblocking(0)
        else:
            hid_device.set_nonblocking(1)

        return device

    def hid_disconnect(self):
        """
        Disconnect from HID
        """
        self.logger.debug("Disconnecting HID")
        self.hid_device.close()

    def hid_info(self):
        """
        Retrieve USB descriptor information
        """
        self.logger.info("Manufacturer: {:s}".format(
            self.hid_device.get_manufacturer_string()))
        self.logger.info("Product: {:s}".format(
            self.hid_device.get_product_string()))
        self.logger.info("Serial Number: {:s}".format(
            self.hid_device.get_serial_number_string()))

    @staticmethod
    def _hid_pad(data, size):
        # Always send a full frame, plus the bonus-byte
        while len(data) < size:
            data.append(0x00)
        # Put in the bonus byte
        return bytearray([0]) + data

    def hid_transfer(self, data_send):
        """
        Sends HID data and receives response

        :param data_send:
        :return: response
        """
        self.hid_write(data_send)
        return self.hid_read()

    def hid_write(self, data_send):
        """
        Sends HID data

        :param data_send: data to send
        :return: number of bytes sent
        """
        # Pad to fill a HID frame
        data_send = self._hid_pad(data_send, self.device.packet_size)

        # Write frame to HID device - actual number of bytes written is returned
        self.logger.debug("HID::write of %d bytes", len(data_send))
        bytes_written = self.hid_device.write(data_send)
        self.logger.debug("HID::write sent %d bytes", bytes_written)

        # Error handling
        if bytes_written < 0:
            # HIDAPI error code (commonly eg: -1)
            raise PyedbglibHidError("Fatal error writing to HID device ({})".format(bytes_written))

        # There are a few valid cases where the number of bytes which are actually sent does not match the number of
        # bytes we request to be sent.  For example high-speed EDBG-based tools can operate on either 64 or 512 byte
        # HID report size, and at time of initial connect, the size in use is not known.
        return bytes_written

    def hid_read(self):
        """
        Reads HID data

        :return: data read
        """
        self.logger.debug("HID::read")
        if self.blocking:
            response = self.hid_device.read(self.device.packet_size, self.read_timeout_ms)
            if not response:
                raise PyedbglibHidError(
                    "Timeout waiting for HID response ({} ms)".format(self.read_timeout_ms))
        else:
            response = []
            deadline = time.time() + (self.read_timeout_ms / 1000.0)
            while not response:
                response = self.hid_device.read(self.device.packet_size, 0)
                if response:
                    break
                if time.time() >= deadline:
                    raise PyedbglibHidError(
                        "Timeout waiting for HID response ({} ms)".format(self.read_timeout_ms))
                time.sleep(0.001)
        self.logger.debug("HID::read read {:d} bytes".format(len(response)))
        return bytearray(response)
