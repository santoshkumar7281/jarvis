import speech_recognition as sr
import pyttsx3
import requests
import json
import re
import os
import webbrowser
import getpass
import datetime
import time

# ------------------------------
# OpenRouter API Configuration
# ------------------------------
API_KEY = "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"  # <-- Put your OpenRouter key here
API_URL = "https://openrouter.ai/api/v1/chat/completions"
HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "X-Title": "Jarvis Assistant"
}

# ------------------------------
# Initialize TTS Engine
# ------------------------------
def init_engine():
    engine = pyttsx3.init()
    engine.setProperty('rate', 175)
    engine.setProperty('volume', 1.0)
    voices = engine.getProperty('voices')
    if voices:
        engine.setProperty('voice', voices[0].id)
    return engine

def speak(text):
    engine = init_engine()  # reinitialize each time to fix silent bug
    print(f"🗣️ Jarvis: {text}")
    engine.say(text)
    engine.runAndWait()
    engine.stop()

# ------------------------------
# Listen Function
# ------------------------------
def listen():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("🎤 Listening...")
        r.pause_threshold = 1
        audio = r.listen(source)
    try:
        query = r.recognize_google(audio, language='en-in')
        print(f"👂 You said: {query}")
        return query.lower()
    except:
        speak("Sorry, I didn’t catch that.")
        return ""

# ------------------------------
# Clean AI response
# ------------------------------
def clean_response(text):
    text = re.sub(r'\\n|\n|\r', ' ', text)
    text = re.sub(r'[*_#>\[\]{}|]', '', text)
    text = re.sub(r'\s{2,}', ' ', text)
    return text.strip()

# ------------------------------
# Chat with DeepSeek API
# ------------------------------
def chat_with_ai(prompt):
    try:
        data = {
            "model": "deepseek/deepseek-chat",
            "messages": [
                {"role": "system", "content": "You are Jarvis, an intelligent assistant."},
                {"role": "user", "content": prompt}
            ]
        }
        response = requests.post(API_URL, headers=HEADERS, data=json.dumps(data))
        if response.status_code == 200:
            result = response.json()
            raw_answer = result["choices"][0]["message"]["content"]
            return clean_response(raw_answer)
        else:
            print("❌ API Error:", response.status_code, response.text)
            return "Sorry, I couldn't get a response from the AI."
    except Exception as e:
        print("❌ Exception:", str(e))
        return "There was a problem connecting to the AI."

# ------------------------------
# Windows username
# ------------------------------
USERNAME = getpass.getuser()

# ------------------------------
# System Commands
# ------------------------------
def open_app(app_name):
    if "notepad" in app_name:
        os.system("notepad")
    elif "chrome" in app_name:
        os.system("start chrome")
    else:
        speak("App not found.")

def open_website(site):
    try:
        if "youtube" in site:
            url = "https://www.youtube.com"
        elif "google" in site:
            url = "https://www.google.com"
        else:
            return "Website not recognized."

        # Use os.startfile on Windows for reliable opening
        try:
            os.startfile(url)
            return f"Opened {url}"
        except Exception:
            # fallback to webbrowser
            webbrowser.open(url)
            return f"Opened {url} (fallback)"
    except Exception as e:
        return f"Error opening website: {e}"

def tell_time():
    time_now = datetime.datetime.now().strftime("%I:%M %p")
    speak(f"The time is {time_now}")

# ------------------------------
# Main Program
# ------------------------------
if __name__ == "__main__":
    speak("Hello, I am Jarvis. Say 'Jarvis' to start.")
    while True:
        query = listen()
        if not query:
            continue

        if "exit" in query or "stop" in query or "bye" in query:
            speak("Goodbye!")
            break
        elif "time" in query:
            tell_time()
        elif "open notepad" in query or "open chrome" in query:
            open_app(query)
        elif "open youtube" in query or "open google" in query:
            open_website(query)
        else:
            response = chat_with_ai(query)
            speak(response)
        time.sleep(1)
