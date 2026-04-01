import pyttsx3
engine = pyttsx3.init()
voices = engine.getProperty("voices")
for i, v in enumerate(voices):
    print(f"[{i}] {v.name} — {v.id}")
    engine.setProperty("voice", v.id)
    engine.say(f"Hello. I am voice number {i}.")
    engine.runAndWait()
