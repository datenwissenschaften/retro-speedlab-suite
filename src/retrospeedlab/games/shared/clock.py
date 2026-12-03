FRAMES_PER_SECOND = 60
SECONDS_PER_MINUTE = 60
HUNDREDTHS = 100


def stopwatch(frames: int) -> str:
    seconds, rest = divmod(frames, FRAMES_PER_SECOND)
    minutes, seconds = divmod(seconds, SECONDS_PER_MINUTE)
    return f"{minutes}:{seconds:02d}.{rest * HUNDREDTHS // FRAMES_PER_SECOND:02d}"
