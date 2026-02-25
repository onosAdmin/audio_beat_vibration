# Enchanted Drum - Real-Time Audio-Synced Vibration System

**Date:** 2026-02-25

## Overview

Linux desktop application that plays video files while analyzing audio in real-time to trigger a drum vibration system via ESP32. The drum vibration responds adaptively to audio intensity with rolling baseline normalization.

## Architecture

### PC Software (Python + PyQt + VLC + PyAudio)

- **Video Player**: VLC backend via python-vlc (supports MP4, FLV, and other formats)
- **Audio Analyzer**: PyAudio for real-time amplitude capture (~23ms buffer at 44100Hz)
- **Serial Communication**: pyserial to ESP32 (115200 baud, single byte 0-255)
- **GUI**: PyQt5 for modern interface

### ESP32 Side

- Receives 0-255 intensity via UART
- Controls motor PWM duty cycle
- Simple protocol: single byte payload

## Audio Processing Pipeline

1. **Capture**: PyAudio reads audio buffer in real-time (~23ms at 44100Hz)
2. **Rolling Baseline**: Maintain running average of last N samples as baseline (AGC-like behavior)
3. **Delta Calculation**: Current amplitude - baseline = signal strength
4. **Threshold**: Ignore values below threshold (noise floor)
5. **Map to 0-255**: Apply gain, clamp to 0-255, send to ESP32

## Serial Protocol

- Baud: 115200
- Format: Single byte (0-255)
- Sent every audio buffer cycle (~23ms)

## GUI Components

- **Video Display**: Main area showing video playback
- **Playback Controls**: Play/Pause button, Volume slider
- **Seek Slider**: Drag to jump to any video position
- **Mouse Wheel**: Scroll up/down to seek forward/backward (±5 seconds)
- **Rolling Baseline Display**: Shows current baseline value
- **Intensity Meter**: Visual feedback showing current 0-255 intensity
- **Settings Sliders**:
  - Threshold: Minimum signal above baseline to trigger
  - Gain: Multiplier for intensity mapping
  - Baseline Window: Number of samples for rolling average

## Configuration

| Parameter | Default | Description |
|-----------|---------|-------------|
| Serial Port | /dev/ttyUSB0 | ESP32 connection |
| Baud Rate | 115200 | UART speed |
| Audio Buffer | 1024 | Samples per buffer |
| Seek Step | 5000 | Mouse wheel ms per scroll |

## Dependencies

- Python 3.x
- PyQt5
- python-vlc
- PyAudio
- pyserial
- numpy (for audio processing)
