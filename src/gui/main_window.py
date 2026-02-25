import vlc
import pyaudio
import numpy as np
from threading import Thread
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QSlider,
    QLabel,
    QFileDialog,
    QFrame,
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from src.audio.analyzer import AudioAnalyzer
from src.serial.communicator import SerialCommunicator


class MainWindow(QWidget):
    intensity_updated = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Enchanted Drum")
        self.resize(800, 600)

        self.instance = vlc.Instance()
        self.player = self.instance.media_player_new()

        self.audio_analyzer = AudioAnalyzer()
        self.serial_comm = SerialCommunicator("/dev/ttyUSB0")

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

        self.intensity_updated.connect(self.on_intensity_updated)

        # Connect to ESP32
        try:
            self.serial_comm.connect()
        except Exception as e:
            print(f"Warning: Could not connect to ESP32: {e}")

    def open_video(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Video", "", "Video Files (*.mp4 *.flv *.avi *.mkv)"
        )
        if file_path:
            media = self.instance.media_new(file_path)
            self.player.set_media(media)
            self.player.set_xwindow(int(self.video_frame.winId()))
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
            frames_per_buffer=chunk,
        )

        while self.running:
            data = np.frombuffer(
                stream.read(chunk, exception_on_overflow=False), dtype=np.int16
            )
            intensity = self.audio_analyzer.process_buffer(data.astype(float))
            self.intensity_updated.emit(intensity)

            if self.serial_comm.serial:
                self.serial_comm.send(intensity)

        stream.stop_stream()
        stream.close()

    def update_ui(self):
        if self.player.is_playing():
            self.seek_slider.setMaximum(self.player.get_length())
            self.seek_slider.setValue(self.player.get_time())

        if hasattr(self, "current_intensity"):
            self.intensity_label.setText(str(self.current_intensity))
            self.baseline_label.setText(str(int(self.audio_analyzer.baseline)))

    def on_intensity_updated(self, value):
        self.current_intensity = value

    def closeEvent(self, event):
        self.running = False
        self.serial_comm.close()
        if self.pyaudio:
            self.pyaudio.terminate()
        event.accept()

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta > 0:
            new_time = self.player.get_time() + 5000
        else:
            new_time = self.player.get_time() - 5000

        new_time = max(0, min(new_time, self.player.get_length()))
        self.player.set_time(new_time)
        event.accept()
