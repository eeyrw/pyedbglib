"""Implements Avr32 Protocol, a sub-protocol in the JTAGICE3 family of protocols."""

from logging import getLogger
from .jtagice3protocol import Jtagice3Protocol
from ..util import binary


class Avr32Protocol(Jtagice3Protocol):
    """Implements AVR32 protocol functionality on the JTAGICE3 protocol family"""

    CMD_AVR32_QUERY = 0x00
    CMD_AVR32_SET = 0x01
    CMD_AVR32_GET = 0x02
    CMD_AVR32_ACTIVATE_PHYSICAL = 0x03
    CMD_AVR32_DEACTIVATE_PHYSICAL = 0x04
    CMD_AVR32_GET_ID = 0x10
    CMD_AVR32_ERASE = 0x11
    CMD_AVR32_HALT = 0x12
    CMD_AVR32_RESET = 0x13
    CMD_AVR32_STEP = 0x14
    CMD_AVR32_READ = 0x15
    CMD_AVR32_WRITE = 0x16
    CMD_AVR32_TAP = 0x17
    CMD_AVR32_IS_PROTECTED = 0x18
    CMD_AVR32_ERASE_SECTION = 0x19

    RSP_AVR32_OK = 0x80
    RSP_AVR32_LIST = 0x81
    RSP_AVR32_ID = 0x82
    RSP_AVR32_PC = 0x83
    RSP_AVR32_DATA = 0x84
    RSP_AVR32_DATA_PROBED = 0x85
    RSP_AVR32_FAILED = 0xA0

    AVR32_QUERY_COMMANDS = 0x00
    AVR32_QUERY_FAMILIES = 0x01
    AVR32_QUERY_FUNCTIONS = 0x02
    AVR32_QUERY_INTERFACES = 0x03
    AVR32_QUERY_DEVICE = 0x04
    AVR32_QUERY_CONFIGURATION = 0x05
    AVR32_QUERY_READ_MEMTYPES = 0x06
    AVR32_QUERY_WRITE_MEMTYPES = 0x07
    AVR32_QUERY_COMMAND_VERSIONS = 0x08

    AVR32_CONTEXT_USB = 0x03
    AVR32_CONTEXT_SESSION = 0x04
    AVR32_CONTEXT_PHYSICAL = 0x80
    AVR32_CONTEXT_DEVICE = 0x82

    AVR32_SESSION_RUN_LED = 0x00

    AVR32_USB_MAX_READ = 0x00
    AVR32_USB_MAX_WRITE = 0x01

    AVR32_PHYSICAL_PHYSICAL = 0x00
    AVR32_PHYSICAL_JTAG_CLOCK = 0x01
    AVR32_PHYSICAL_AWIRE_MAX_BAUD = 0x02
    AVR32_PHYSICAL_DAISY = 0x03
    AVR32_PHYSICAL_AWIRE_BAUD = 0x04
    AVR32_PHYSICAL_AWIRE_VERSION = 0x05
    AVR32_PHYSICAL_EXTERNAL_RESET = 0x0C

    AVR32_FLASH_CTRL_BASE = 0x02  # Flash controller base address
    AVR32_FLASH_PAGEBYTES = 0x06  # Number of bytes in one flash page
    AVR32_RESET_DOMAINS = 0x0A  # Number of reset domains
    AVR32_FLASH_PAGES = 0x0B  # Number of pages in the flash block
    AVR32_AWIRE_BASE = 0x10  # Base address for aWire module

    AVR32_MEMTYPE_SAB = 0x80
    AVR32_MEMTYPE_NEXUS = 0x81
    AVR32_MEMTYPE_MEMORY_SERVICE = 0x82
    AVR32_MEMTYPE_BLOCK = 0x83
    AVR32_MEMTYPE_BYTE = 0x84
    AVR32_MEMTYPE_HALF_WORD = 0x85
    AVR32_MEMTYPE_INTERNAL_FLASH = 0x90
    AVR32_MEMTYPE_SYSREG = 0x91
    AVR32_MEMTYPE_REGFILE = 0x92
    AVR32_MEMTYPE_USER_PAGE = 0x93
    AVR32_MEMTYPE_FUSES = 0x94

    AVR32_PHY_INTF_NONE = 0x00
    AVR32_PHY_INTF_JTAG = 0x04
    AVR32_PHY_INTF_AWIRE = 0x07

    AVR32_TAP_IR = 0x00
    AVR32_TAP_DR = 0x01

    # SAB address spaces.  The address space is encoded in the upper byte of a
    # 40-bit SAB address, while the lower 32 bits hold the address/offset within
    # that space.
    AVR32_ADDRESS_SPACE_DEBUG = 0x01
    AVR32_ADDRESS_SPACE_BASE = 0x05

    AVR32_FAILURE_OK = 0x00

    # AVR32GENERIC failure codes, from EDBG-based Tools Protocols
    # DS50002630A section 6.4 (Avr32GenericFailureCodes).
    AVR32_ERRORS = {
        0x01: 'NACK received from target',
        0x02: 'Incorrect packet length',
        0x03: 'Receive function timeout',
        0x04: 'Receive did not sync',
        0x05: 'Incorrect packet length',
        0x06: 'Transmit buffer overflow',
        0x07: 'Invalid memtype',
        0x08: 'Write error',
        0x09: 'Write busy',
        0x0A: 'Short packet received',
        0x0B: 'Erase command timeout',
        0x0C: 'Flash controller busy (FLASHREADY timeout)',
        0x0D: 'Illegal state',
        0x0E: 'Feature not supported',
        0x0F: 'Programming error (PROGE)',
        0x10: 'Lock error (LOCKE)',
        0x11: 'Single stepping timeout',
        0x12: 'Read busy',
        0x13: 'Read error',
        0x14: 'aWire hardware init error',
        0x15: 'No response from aWire',
        0x16: 'No target power',
        0x17: 'Command not implemented',
        0x18: 'Unsupported hardware',
        0x19: 'JTAG master init error',
        0x1A: 'No device found',
        0x1B: 'JTAG master error',
        0x1D: 'Invalid size',
        0x1E: 'Invalid address',
        0x1F: 'aWire set baud error',
        0x20: 'Invalid data',
        0x21: 'Invalid physical mode',
        0x22: 'Invalid clock speed',
        0x23: 'aWire error response',
        0x24: 'aWire RX overflow',
        0x25: 'aWire CRC error',
        0x26: 'aWire TUNE error',
        0x29: 'JTAG master was busy',
        0x2A: 'JTAG master timeout',
        0x2B: 'Bad parameter value',
        0x2C: 'Erase error',
        0x2D: 'Insufficient configuration',
        0x2E: 'Invalid emulator mode',
        0x2F: 'CPU wait timeout',
        0x30: 'CPU not in debug mode',
        0x31: 'CPU debug mode timeout',
        0x32: 'Unexpected aWire read/write status',
        0x33: 'Data transmit timeout',
        0xFE: 'Internal response error',
        0xFF: 'Unknown failure',
    }

    def __init__(self, transport):
        self.logger = getLogger(__name__)
        super(Avr32Protocol, self).__init__(transport, Jtagice3Protocol.HANDLER_AVR32_GENERIC)

    def error_as_string(self, code):
        """Map AVR32GENERIC failure codes to descriptive text."""
        return self.AVR32_ERRORS.get(code, super(Avr32Protocol, self).error_as_string(code))

    @staticmethod
    def _pack_sab(address):
        """
        Packs an address into SAB format

        :param address: address in
        :return: SAB address
        """
        return binary.pack_le32(address & 0xFFFFFFFF) + bytearray([(address >> 32)])

    @staticmethod
    def sab_address(address_space, address):
        """
        Build a SAB address from an address space and a 32-bit offset

        :param address_space: SAB address space (AVR32_ADDRESS_SPACE_*)
        :param address: 32-bit address/offset within the address space
        :return: 40-bit SAB address
        """
        return (address_space << 32) | (address & 0xFFFFFFFF)

    # Query helpers
    def read_memtypes(self):
        """Return the list of memory types supported for read"""
        return self.query(self.AVR32_QUERY_READ_MEMTYPES)

    def write_memtypes(self):
        """Return the list of memory types supported for write"""
        return self.query(self.AVR32_QUERY_WRITE_MEMTYPES)

    def supported_commands(self):
        """Return the list of supported command IDs"""
        return self.query(self.AVR32_QUERY_COMMANDS)

    def command_versions(self):
        """Return the command versions for the supported commands"""
        return self.query(self.AVR32_QUERY_COMMAND_VERSIONS)

    # Physical / connection commands
    def activate_physical(self, use_reset=False):
        """
        Activates the physical interface

        :param use_reset: reset
        """
        self.logger.debug("Activate physical")
        device_id = self.check_response(self.jtagice3_command_response(
            bytearray([self.CMD_AVR32_ACTIVATE_PHYSICAL, self.CMD_VERSION0, int(use_reset)])), self.RSP_AVR32_DATA)
        self.logger.debug("ID=%02X%02X%02X%02X", device_id[3], device_id[2], device_id[1], device_id[0])
        return device_id

    def deactivate_physical(self):
        """Deactivates the physical interface"""
        self.logger.debug("Deactivate physical")
        return self.check_response(
            self.jtagice3_command_response(bytearray([self.CMD_AVR32_DEACTIVATE_PHYSICAL, self.CMD_VERSION0])))

    def get_id(self):
        """
        Reads the device ID

        :return: device ID
        """
        self.logger.debug("%s::get ID", self.__class__.__name__)
        return self.check_response(
            self.jtagice3_command_response(bytearray([self.CMD_AVR32_GET_ID, self.CMD_VERSION0])))

    def erase(self):
        """
        Chip erase
        """
        self.logger.debug("Erase")
        return self.check_response(self.jtagice3_command_response(bytearray([self.CMD_AVR32_ERASE, self.CMD_VERSION0])))

    def erase_section(self, unlock, memtype, start_address, pages):
        """
        Erase a contiguous flash section

        :param unlock: True to unlock flash regions before erasing
        :param memtype: memory type (section) to erase
        :param start_address: start address of the section
        :param pages: number of pages to erase
        """
        self.logger.debug("Erase section")
        return self.check_response(self.jtagice3_command_response(
            bytearray([self.CMD_AVR32_ERASE_SECTION, self.CMD_VERSION0, int(bool(unlock)), memtype]) +
            binary.pack_le32(start_address) + binary.pack_le16(pages)))

    def halt(self, value):
        """
        Apply a Halt request to the device
        """
        self.logger.debug("Halt")
        return self.check_response(
            self.jtagice3_command_response(bytearray([self.CMD_AVR32_HALT, self.CMD_VERSION0, value & 0xFF])))

    def reset(self, value):
        """
        Apply a Reset request to the device
        """
        self.logger.debug("Reset")
        return self.check_response(
            self.jtagice3_command_response(bytearray([self.CMD_AVR32_RESET, self.CMD_VERSION0, value & 0xFF])))

    def is_protected(self):
        """
        Checks if the device is protected

        :return: boolean True if protected, False if not
        """
        self.logger.debug("IsProtected?")
        protected = self.check_response(
            self.jtagice3_command_response(bytearray([self.CMD_AVR32_IS_PROTECTED, self.CMD_VERSION0])))
        return True if protected[0] > 0 else False

    def step(self):
        """
        Single steps the device

        :return: new PC value
        """
        self.logger.debug("Step")
        program_counter = binary.unpack_le32(
            self.check_response(self.jtagice3_command_response(bytearray([self.CMD_AVR32_STEP, self.CMD_VERSION0])),
                                self.RSP_AVR32_PC))
        msg = "PC read as 0x{:08X}".format(program_counter)
        self.logger.debug(msg)
        return program_counter

    def memory_read(self, memtype, address, num_bytes):
        """
        Read memory form the target

        :param memtype: memory type (section)
        :param address: start address
        :param num_bytes: number of bytes
        :return: memory read
        """
        self.logger.debug("Reading memory...")
        # The AVR32 READ command is version 1 (see
        # AVR32_QUERY_COMMAND_VERSIONS); version 0 does not return the
        # requested data reliably.
        return self.check_response(self.jtagice3_command_response(
            bytearray([self.CMD_AVR32_READ, self.CMD_VERSION1, memtype]) + self._pack_sab(address) +
            binary.pack_le32(num_bytes)))

    def memory_write(self, memtype, address, data):
        """
        Write memory to target

        :param memtype: memory type / region to access
        :param address: start address
        :param data: data to write
        """
        data = bytearray(data)
        return self.check_response(self.jtagice3_command_response(
            bytearray([self.CMD_AVR32_WRITE, self.CMD_VERSION0, memtype]) + self._pack_sab(address) + binary.pack_le32(
                len(data)) + data))

    def jtag_ir(self, bits, data):
        """
        Raw JTAG IR operation

        :param bits: number of bits to shift
        :param data: data to shift
        """
        return self.check_response(self.jtagice3_command_response(
            bytearray([self.CMD_AVR32_TAP, self.CMD_VERSION0, self.AVR32_TAP_IR, bits, data & 0xFF])))

    def jtag_dr(self, bits, data):
        """
        Raw JTAG DR operation

        :param bits: number of bits to shift
        :param data: data to shift
        :return: data shifted out
        """
        return self.check_response(self.jtagice3_command_response(
            bytearray([self.CMD_AVR32_TAP, self.CMD_VERSION0, self.AVR32_TAP_DR, bits, data & 0xFF])))
