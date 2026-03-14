import numpy as np
import soundfile as sf
import io
import asyncio

from voice.stt import speech_to_text

# Generate 1s of silence (should result in empty text)
fs = 16000
silence = np.zeros(fs, dtype='float32')
buf = io.BytesIO()
sf.write(buf, silence, fs, format='WAV')
audio_bytes = buf.getvalue()

text = asyncio.run(speech_to_text(audio_bytes))
print('Transcript:', repr(text))
