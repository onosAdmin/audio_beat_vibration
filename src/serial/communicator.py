import serial


class SerialCommunicator:
    def __init__(self, port="/dev/ttyUSB0", baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.serial = None

    def connect(self):
        self.serial = serial.Serial(port=self.port, baudrate=self.baudrate, timeout=0.1)

    def send(self, value):
        if self.serial and self.serial.is_open:
            self.serial.write(bytes([value]))

    def close(self):
        if self.serial and self.serial.is_open:
            self.serial.close()
