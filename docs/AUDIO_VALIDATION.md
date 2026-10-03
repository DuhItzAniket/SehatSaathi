# Uploaded audio validation

The server accepts at most 4 MiB with a matching WebM, Ogg, MP4 or WAV signature. FFprobe must find exactly one mono/stereo audio stream at a bounded sample rate. FFmpeg then decodes in memory to mono 16 kHz PCM. Actual decoded sample count must represent 0.05–30 seconds; container duration claims are not trusted. Output is wrapped in a fresh WAV, stripping container metadata before any approved upload.

[FFmpeg options](https://ffmpeg.org/ffmpeg.html) and [protocol controls](https://ffmpeg.org/ffmpeg-protocols.html) were checked 4 October 2026. The subprocess permits only pipe input, uses a forced allowed demuxer, discards diagnostics, limits decoder allocation/threads, caps decoded output time and has a process timeout. Raw recordings are never written to temporary files. Missing decoder tools fail closed.

Native tests generate silence locally and decode WAV, WebM/Opus, Ogg/Opus and fragmented MP4/AAC. These tests check format handling, not speech quality. The deployment must keep FFmpeg patched and impose container resource/concurrency limits. Media parsing still uses a complex native dependency; these bounds are not a sandbox guarantee.
