# Enchanted Drum Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Linux desktop app that plays video files, analyzes audio in real-time with rolling baseline normalization, and sends intensity (0-255) to an ESP32 via serial to control a drum vibrator.

**Architecture:** Python + PyQt5 + VLC + PyAudio for PC side, ESP32 receives single-byte UART commands for PWM motor control.

**Tech Stack:** Python 3, PyQt5, python-vlc, PyAudio, pyserial, numpy

---

### Task 1: Create Project Structure and Dependencies

**Files:**
- Create: `requirements.txt`
- Create: `src/__init__.py`
- Create: `src/audio/__init__.py`
- Create: `src/serial/__init__.py`
- Create: `src/gui/__init__.py`

**Step 1: Create requirements.txt**

```txt
PyQt5==5.15.10
python-vlc==1.1.2
PyAudio==0.2.14
pyserial==3.5
numpy==1.26.4
```

**Step 2: Commit**

```bash
git add requirements.txt src/
git commit -m "chore: set up project structure and dependencies"
```

---

### Task 2: Create ESP32 Arduino Sketch

**Files:**
- Create: `esp32/drum_controller/drum_controller.ino`

**Step 1: Write the ESP32 code**

```cpp
#include <HardwareSerial.h>

const int motorPin = 2;  // GPIO2 for motor PWM

void setup() {
  Serial.begin(115200);
  pinMode(motorPin, OUTPUT);
  ledcSetup(0, 1000, 8);  // Channel 0, 1kHz, 8-bit (0-255)
  ledcAttachPin(motorPin, 0);
}

void loop() {
  if (Serial.available()) {
    int intensity = Serial.read();
    if (intensity >= 0 && intensity <= 255) {
      ledcWrite(0, intensity);
    }
  }
  delay(10);
}
```

**Step 2: Commit**

```bash
git add esp32/
git commit -m "feat: add ESP32 drum controller sketch"
```

---

### Task 3: Audio Analyzer with Rolling Baseline

**Files:**
- Create: `src/audio/analyzer.py`
- Create: `tests/audio/test_analyzer.py`

**Step 1: Write the failing test**

```python
# tests/audio/test_analyzer.py
import pytest
import numpy as np
from src.audio.analyzer import AudioAnalyzer

def test_rolling_baseline_calculation():
    analyzer = AudioAnalyzer()
    analyzer.baseline_window = 3
    
    # Signal below threshold should not trigger
    assert analyzer.process_sample(100) == 0
    
    # Signal above threshold should return mapped value
    result = analyzer.process_sample(200)
    assert 0 <= result <= 255
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/audio/test_analyzer.py -v
```

Expected: FAIL (module not found)

**Step 3: Write minimal implementation**

```python
# src/audio/analyzer.py
import numpy as np

class AudioAnalyzer:
    def __init__(self):
        self.baseline_window = 100
        self.threshold = 10
        self.gain = 1.0
        self.baseline = 0
        self.sample_count = 0
        self.baseline_history = []
    
    def process_sample(self, amplitude):
        self.sample_count += 1
        
        # Update rolling baseline
        self.baseline_history.append(amplitude)
        if len(self.baseline_history) > self.baseline_window:
            self.baseline_history.pop(0)
        
        if self.sample_count >= self.baseline_window:
            self.baseline = sum(self.baseline_history) / len(self.baseline_history)
        
        # Calculate delta from baseline
        delta = amplitude - self.baseline
        
        # Apply threshold
        if delta < self.threshold:
            return 0
        
        # Apply gain and map to 0-255
        intensity = int(delta * self.gain)
        return min(255, max(0, intensity))
    
    def process_buffer(self, buffer):
        """Process a numpy audio buffer and return intensity array"""
        rms = np.sqrt(np.mean(buffer**2))
        return self.process_sample(rms)
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/audio/test_analyzer.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add src/audio/analyzer.py tests/audio/test_analyzer.py
git commit -m "feat: add audio analyzer with rolling baseline"
```

---

### Task 4: Serial Communication Module

**Files:**
- Create: `src/serial/communicator.py`
- Create: `tests/serial/test_communicator.py`

**Step 1: Write the failing test**

```python
# tests/serial/test_communicator.py
import pytest
from unittest.mock import Mock, patch
from src.serial.communicator import SerialCommunicator

def test_send_intensity():
    with patch('serial.Serial') as mock_serial:
        mock_serial.return_value = Mock()
        comm = SerialCommunicator('/dev/ttyUSB0')
        comm.connect()
        comm.send(128)
        mock_serial.return_value.write.assert_called_once()
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/serial/test_communicator.py -v
```

Expected: FAIL

**Step 3: Write minimal implementation**

```python
# src/serial/communicator.py
import serial
import time

class SerialCommunicator:
    def __init__(self, port='/dev/ttyUSB0', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.serial = None
    
    def connect(self):
        self.serial = serial.Serial(
            port=self.port,
            baudrate=self.baudrate,
            timeout=0.1
        )
    
    def send(self, value):
        if self.serial and self.serial.is_open:
            self.serial.write(bytes([value]))
    
    def close(self):
        if self.serial and self.serial.is_open:
            self.serial.close()
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/serial/test_communicator.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add src/serial/communicator.py tests/serial/test_communicator.py
git commit -m "feat: add serial communicator for ESP32"
```

---

### Task 5: Main Application with Video and Audio Integration

**Files:**
- Create: `src/main.py`
- Create: `src/gui/main_window.py`

**Step 1: Write the main application**

```python
# src/main.py
import sys
from PyQt5.QtWidgets import QApplication
from src.gui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
```

**Step 2: Write the main window with video player**

```python
# src/gui/main_window.py
import os
import vlc
import pyaudio
import numpy as np
from threading import Thread
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QSlider, QLabel, QFileDialog, QFrame
)
from PyQt5.QtCore import Qt, QTimer
from src.audio.analyzer import AudioAnalyzer
from src.serial.communicator import SerialCommunicator

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Enchanted Drum")
        self.resize(800, 600)
        
        self.instance = vlc.Instance()
        self.player = self.instance.media_player_new()
        
        self.audio_analyzer = AudioAnalyzer()
        self.serial_comm = SerialCommunicator('/dev/ttyUSB0')
        
        self.pyaudio = pyaudio.PyAudio()
        self.audio_stream = None
        self.audio_thread = None
        self.running = False
        
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Video frame
        self.video_frame = QFrame()
        layout.addWidget(self.video_frame, 1)
        
        # Controls
        controls = QHBoxLayout()
        
        self.play_btn = QPushButton("Play")
        self.play_btn.clicked.connect(self.toggle_play)
        controls.addWidget(self.play_btn)
        
        self.open_btn = QPushButton("Open Video")
        self.open_btn.clicked.connect(self.open_video)
        controls.addWidget(self.open_btn)
        
        controls.addWidget(QLabel("Volume:"))
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setMaximum(100)
        self.volume_slider.setValue(50)
        self.volume_slider.valueChanged.connect(self.set_volume)
        controls.addWidget(self.volume_slider)
        
        layout.addLayout(controls)
        
        # Seek slider
        self.seek_slider = QSlider(Qt.Horizontal)
        self.seek_slider.sliderMoved.connect(self.seek)
        layout.addWidget(self.seek_slider)
        
        # Intensity meter
        meter_layout = QHBoxLayout()
        meter_layout.addWidget(QLabel("Intensity:"))
        self.intensity_label = QLabel("0")
        meter_layout.addWidget(self.intensity_label)
        
        meter_layout.addWidget(QLabel("Baseline:"))
        self.baseline_label = QLabel("0")
        meter_layout.addWidget(self.baseline_label)
        
        layout.addLayout(meter_layout)
        
        # Settings sliders
        settings = QHBoxLayout()
        settings.addWidget(QLabel("Threshold:"))
        self.threshold_slider = QSlider(Qt.Horizontal)
        self.threshold_slider.setMaximum(100)
        self.threshold_slider.setValue(10)
        self.threshold_slider.valueChanged.connect(self.set_threshold)
        settings.addWidget(self.threshold_slider)
        
        settings.addWidget(QLabel("Gain:"))
        self.gain_slider = QSlider(Qt.Horizontal)
        self.gain_slider.setMaximum(500)
        self.gain_slider.setValue(100)
        self.gain_slider.valueChanged.connect(self.set_gain)
        settings.addWidget(self.gain_slider)
        
        layout.addLayout(settings)
        
        self.setLayout(layout)
        
        # Timer for UI updates
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_ui)
        self.timer.start(50)
        
        # Connect to ESP32
        try:
            self.serial_comm.connect()
        except:
            print("Warning: Could not connect to ESP32")
    
    def open_video(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Video", "",
            "Video Files (*.mp4 *.flv *.avi *.mkv)"
        )
        if file_path:
            media = self.instance.media_new(file_path)
            self.player.set_media(media)
            self.player.set_hwnd(int(self.video_frame.winId()))
            self.start_audio_capture()
    
    def toggle_play(self):
        if self.player.is_playing():
            self.player.pause()
            self.play_btn.setText("Play")
        else:
            self.player.play()
            self.play_btn.setText("Pause")
    
    def set_volume(self, value):
        self.player.audio_set_volume(value)
    
    def seek(self, position):
        self.player.set_time(position)
    
    def set_threshold(self, value):
        self.audio_analyzer.threshold = value
    
    def set_gain(self, value):
        self.audio_analyzer.gain = value / 100.0
    
    def start_audio_capture(self):
        self.running = True
        self.audio_thread = Thread(target=self.audio_capture_loop)
        self.audio_thread.daemon = True
        self.audio_thread.start()
    
    def audio_capture_loop(self):
        chunk = 1024
        stream = self.pyaudio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=44100,
            input=True,
            frames_per_buffer=chunk
        )
        
        while self.running:
            data = np.frombuffer(
                stream.read(chunk, exception_on_overflow=False),
                dtype=np.int16
            )
            intensity = self.audio_analyzer.process_buffer(data.astype(float))
            self.current_intensity = intensity
            
            if self.serial_comm.serial:
                self.serial_comm.send(intensity)
        
        stream.stop_stream()
        stream.close()
    
    def update_ui(self):
        if self.player.is_playing():
            self.seek_slider.setMaximum(self.player.get_length())
            self.seek_slider.setValue(self.player.get_time())
        
        if hasattr(self, 'current_intensity'):
            self.intensity_label.setText(str(self.current_intensity))
            self.baseline_label.setText(str(int(self.audio_analyzer.baseline)))
    
    def closeEvent(self, event):
        self.running = False
        self.serial_comm.close()
        if self.pyaudio:
            self.pyaudio.terminate()
        event.accept()
```

**Step 3: Commit**

```bash
git add src/main.py src/gui/main_window.py
git commit -m "feat: add main application with video and audio integration"
```

---

### Task 6: Add Mouse Wheel Seeking

**Files:**
- Modify: `src/gui/main_window.py`

**Step 1: Add wheel event handler**

In `main_window.py`, add after `init_ui` method:

```python
    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta > 0:
            # Seek forward 5 seconds
            new_time = self.player.get_time() + 5000
        else:
            # Seek backward 5 seconds
            new_time = self.player.get_time() - 5000
        
        new_time = max(0, min(new_time, self.player.get_length()))
        self.player.set_time(new_time)
```

**Step 2: Commit**

```bash
git add src/gui/main_window.py
git commit -m "feat: add mouse wheel seeking"
```

---

### Task 7: Integration Testing

**Step 1: Run all tests**

```bash
pytest -v
```

**Step 2: Test manually**

```bash
cd src
python main.py
```

- Open an MP4 or FLV video
- Verify video plays with audio
- Check intensity meter responds to sound
- Verify mouse wheel seeking works
- Test ESP32 connection (if hardware available)

**Step 3: Commit**

```bash
git add .
git commit -m "test: integration testing complete"
```

---

## Plan Complete

Implementation plan saved to `docs/plans/2026-02-25-enchanted-drum-implementation.md`

**Two execution options:**

1. **Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

2. **Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

Which approach?
