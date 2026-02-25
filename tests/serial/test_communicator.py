import pytest
from unittest.mock import Mock, patch
from src.serial.communicator import SerialCommunicator


def test_send_intensity():
    with patch("serial.Serial") as mock_serial:
        mock_serial.return_value = Mock()
        comm = SerialCommunicator("/dev/ttyUSB0")
        comm.connect()
        comm.send(128)
        mock_serial.return_value.write.assert_called_once()
