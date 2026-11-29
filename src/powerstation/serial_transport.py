import serial
from serial.tools import list_ports


def discover_ports():
    return [(item.device, item.description) for item in sorted(list_ports.comports())]


class SerialTransport:
    def __init__(self, port, serial_factory=serial.Serial):
        if not port:
            raise ValueError("Bir seri port seçin")
        self.port = port
        self.serial_factory = serial_factory
        self.serial = None

    def open(self):
        self.serial = self.serial_factory(
            port=None, baudrate=115200, bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE,
            timeout=0, write_timeout=0.15, xonxoff=False, rtscts=False, dsrdtr=False,
        )
        self.serial.port = self.port
        self.serial.dtr = False
        self.serial.rts = False
        self.serial.open()
        self.serial.reset_input_buffer()
        self.serial.reset_output_buffer()

    def close(self):
        if self.serial is not None:
            connection, self.serial = self.serial, None
            connection.close()

    def write(self, data):
        if self.serial.write(data) != len(data):
            raise serial.SerialTimeoutException("Seri yazma tamamlanamadı")

    def read(self, size, timeout):
        self.serial.timeout = timeout
        return self.serial.read(min(size, self.serial.in_waiting or 1))
