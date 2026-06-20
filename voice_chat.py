"""
คุยกับ Gemini ด้วยเสียง (พูด -> AI ฟัง -> AI ตอบด้วยเสียง)
วิธีรัน: python voice_chat.py

วิธีใช้:
- โปรแกรมจะพิมพ์ "พูดได้เลย..." แล้วรอฟัง
- พูดประโยคของคุณ พอเงียบ (หยุดพูด) ระบบจะตัดจบเองแล้วประมวลผล
- พูดคำว่า "ออก" หรือ "จบ" เพื่อปิดโปรแกรม
"""

import os
import time
import speech_recognition as sr
from gtts import gTTS
from playsound import playsound
from google import genai

# ⚠️ ใส่ API key ของคุณตรงนี้ (เอามาจาก aistudio.google.com)
API_KEY = "AQ.Ab8RN6K8CWxEu7GEFzWO_kzm_oqA7Ul_I4k9io0ZZXZoChSOqg"

# ตั้งค่า Gemini
client = genai.Client(api_key=API_KEY)
chat = client.chats.create(model="gemini-2.5-flash")

# ตั้งค่าระบบฟังเสียง
recognizer = sr.Recognizer()
mic = sr.Microphone()

TEMP_AUDIO_FILE = "ai_reply.mp3"


def speak(text):
    """แปลงข้อความเป็นเสียงพูดด้วย gTTS (เสียงไทยฟังธรรมชาติกว่า pyttsx3)"""
    print(f"AI: {text}")
    try:
        tts = gTTS(text=text, lang="th")
        tts.save(TEMP_AUDIO_FILE)
        playsound(TEMP_AUDIO_FILE)
    except Exception as e:
        print(f"[เกิดข้อผิดพลาดตอนพูด]: {e}")
    finally:
        # ลบไฟล์เสียงชั่วคราวทิ้ง หลังเล่นจบ
        if os.path.exists(TEMP_AUDIO_FILE):
            try:
                os.remove(TEMP_AUDIO_FILE)
            except PermissionError:
                time.sleep(0.5)
                try:
                    os.remove(TEMP_AUDIO_FILE)
                except Exception:
                    pass


def listen():
    """ฟังเสียงจากไมค์ รอจนพูดจบ (เงียบ) แล้วแปลงเป็นข้อความ"""
    with mic as source:
        print("\n🎤 ปรับเสียงรบกวนรอบข้าง...")
        recognizer.adjust_for_ambient_noise(source, duration=1)
        print("🎤 พูดได้เลย...")
        # phrase_time_limit ป้องกันพูดยาวเกินไป, pause_threshold = เงียบกี่วินาทีถึงถือว่าพูดจบ
        recognizer.pause_threshold = 1.0
        audio = recognizer.listen(source, phrase_time_limit=15)

    print("⏳ กำลังแปลงเสียงเป็นข้อความ...")
    try:
        text = recognizer.recognize_google(audio, language="th-TH")
        print(f"คุณ: {text}")
        return text
    except sr.UnknownValueError:
        print("[ไม่เข้าใจเสียงที่พูด ลองพูดใหม่อีกครั้ง]")
        return None
    except sr.RequestError as e:
        print(f"[เกิดข้อผิดพลาดในการเชื่อมต่อ: {e}]")
        return None


def main():
    print("=" * 50)
    print("  ระบบคุยกับ AI ด้วยเสียง")
    print("  (พูดคำว่า 'ออก' หรือ 'จบ' เพื่อปิดโปรแกรม)")
    print("=" * 50)

    speak("สวัสดีค่ะ พร้อมคุยแล้วค่ะ")

    while True:
        user_text = listen()

        if user_text is None:
            continue

        if any(word in user_text for word in ["ออก", "จบ", "หยุด"]):
            speak("จบการสนทนา บ๊ายบาย")
            break

        try:
            response = chat.send_message(user_text)
            speak(response.text)
        except Exception as e:
            print(f"[เกิดข้อผิดพลาดจาก AI]: {e}")
            speak("ขอโทษค่ะ เกิดข้อผิดพลาด ลองอีกครั้งนะคะ")


if __name__ == "__main__":
    main()