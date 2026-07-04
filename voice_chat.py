"""
voice_chat.py
คุยกับ Gemini ด้วยเสียง + เปลี่ยนหน้า AI อัตโนมัติ

วิธีรัน:
  1. เปิด terminal แรก: python face_display.py   (หน้าต่างหน้า AI)
  2. เปิด terminal สอง: python voice_chat.py     (ระบบเสียง)

พูดคำว่า "ออก" หรือ "จบ" เพื่อปิดโปรแกรม
"""

import os
import sys
import time
import requests
import speech_recognition as sr
from gtts import gTTS
from playsound import playsound
from google import genai
from config import GEMINI_API_KEY

sys.stdout.reconfigure(encoding="utf-8")

FACE_URL = "http://localhost:5000/emotion"

def set_face(emotion: str):
    """ส่งคำสั่งอารมณ์ไปที่ face_display.py ผ่าน HTTP"""
    try:
        requests.post(FACE_URL, json={"emotion": emotion}, timeout=0.5)
    except Exception:
        pass

client = genai.Client(api_key=GEMINI_API_KEY)
chat   = client.chats.create(model="gemini-2.5-flash")

recognizer = sr.Recognizer()
mic        = sr.Microphone()
TEMP_AUDIO = "ai_reply.mp3"


def speak(text):
    """แปลงข้อความเป็นเสียงพูด + เปลี่ยนหน้าเป็น talking ระหว่างพูด"""
    print(f"AI: {text}")
    set_face("talking")
    try:
        tts = gTTS(text=text, lang="th")
        tts.save(TEMP_AUDIO)
        playsound(TEMP_AUDIO)
    except Exception as e:
        print(f"[เกิดข้อผิดพลาดตอนพูด]: {e}")
    finally:
        if os.path.exists(TEMP_AUDIO):
            try:
                os.remove(TEMP_AUDIO)
            except Exception:
                pass
    set_face("idle")


def listen():
    """ฟังเสียงจากไมค์ รอจนพูดจบ แล้วแปลงเป็นข้อความ"""
    with mic as source:
        print("\n🎤 ปรับเสียงรบกวน...")
        recognizer.adjust_for_ambient_noise(source, duration=1)
        set_face("listening")
        print("🎤 พูดได้เลย...")
        recognizer.pause_threshold = 1.0
        audio = recognizer.listen(source, phrase_time_limit=15)

    set_face("thinking")
    print("⏳ กำลังแปลงเสียง...")
    try:
        text = recognizer.recognize_google(audio, language="th-TH")
        print(f"คุณ: {text}")
        return text
    except sr.UnknownValueError:
        print("[ไม่เข้าใจเสียง ลองพูดใหม่]")
        set_face("idle")
        return None
    except sr.RequestError as e:
        print(f"[เกิดข้อผิดพลาด: {e}]")
        set_face("idle")
        return None


def main():
    print("=" * 50)
    print("  ระบบคุยกับ AI ด้วยเสียง")
    print("  (ต้องเปิด face_display.py ก่อนในอีก terminal)")
    print("  (พูด 'ออก' หรือ 'จบ' เพื่อปิด)")
    print("=" * 50)

    speak("สวัสดีค่ะ พร้อมคุยแล้วค่ะ")

    while True:
        user_text = listen()

        if user_text is None:
            continue

        if any(word in user_text for word in ["ออก", "จบ", "หยุด"]):
            speak("จบการสนทนา บ๊ายบาย")
            break

        set_face("thinking")
        try:
            response = chat.send_message(user_text)
            speak(response.text)
        except Exception as e:
            print(f"[เกิดข้อผิดพลาดจาก AI]: {e}")
            set_face("idle")
            speak("ขอโทษค่ะ เกิดข้อผิดพลาด ลองอีกครั้งนะคะ")


if __name__ == "__main__":
    main()
