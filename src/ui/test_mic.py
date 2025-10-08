import sounddevice as sd
from scipy.io.wavfile import write

# 1. List all audio devices
print("Available audio devices:\n")
print(sd.query_devices())

# 2. Set your recording parameters
duration = 5  # seconds
samplerate = 16000  # 16 kHz

# Optional: specify the input device index if you know it
# device_index = 1  # replace with your mic's index from the list
# audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='int16', device=device_index)

# Record using default input device
print("\nRecording for 5 seconds...")
audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='int16')
sd.wait()
print("Recording complete!")

# Save recording
write("test_audio.wav", samplerate, audio)
print("Saved as test_audio.wav")
