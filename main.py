from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.button import Button
from kivy.core.audio import SoundLoader
from kivy.core.window import Window
from kivy.config import Config
from kivy.resources import resource_find
import json, os, random
from functools import partial
from datetime import datetime


# ================= WINDOW =================
Window.minimum_width = 360
Window.minimum_height = 600

Config.set('kivy', 'window_icon', 'icon.png')


# ================= ACTIVATION =================
ACTIVATION_FILE = "activation.json"

ACTIVATION_CODES = {
    "1029384756",
    "5647382910",
    "9182736450",
    "6758493021",
    "3847560912"
}


def load_activation():
    if os.path.exists(ACTIVATION_FILE):
        try:
            with open(ACTIVATION_FILE, "r") as f:
                return json.load(f).get("activated", False)
        except:
            return False
    return False


def save_activation(state=True):
    with open(ACTIVATION_FILE, "w") as f:
        json.dump({"activated": state}, f)


# ================= QUESTIONS (SAFE FIX) =================
def load_questions(topic_file):
    base_dir = os.path.dirname(__file__)
    file_path = os.path.join(base_dir, "questions", "math_primary6", topic_file)

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print("QUESTION LOAD ERROR:", e)
        return []


# ================= SAVE SCORE =================
def save_score(name, topic, score, total):
    total = max(total, 1)

    file = "score_history.json"
    data = []

    if os.path.exists(file):
        try:
            with open(file, "r") as f:
                data = json.load(f)
        except:
            data = []

    data.append({
        "name": name,
        "topic": topic,
        "score": score,
        "total": total,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

    with open(file, "w") as f:
        json.dump(data, f, indent=4)


# ================= START =================
class StartScreen(Screen):
    def start_app(self):
        name = self.ids.name_input.text.strip()

        if not name:
            self.ids.info.text = "Enter your name!"
            return

        App.get_running_app().student_name = name
        self.manager.current = "topic"


# ================= TOPIC =================
class TopicScreen(Screen):

    def on_enter(self):
        self.ids.topic_box.clear_widgets()

        topics = {
            "numbers.json": "Numbers",
            "operations.json": "Operations",
            "fractions_decimals.json": "Fractions",
            "percentages.json": "Percentages",
            "measurement.json": "Measurement",
            "geometry.json": "Geometry",
            "data_handling.json": "Data Handling",
            "word_problems.json": "Word Problems"
        }

        for file, name in topics.items():
            btn = Button(text=name, size_hint_y=None, height=70)
            btn.bind(on_press=partial(self.open_topic, file))
            self.ids.topic_box.add_widget(btn)

    def open_topic(self, file, *args):
        lesson = self.manager.get_screen("lesson")

        lesson.reset()
        lesson.topic_file = file

        self.manager.current = "lesson"


# ================= LESSON =================
class LessonScreen(Screen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.questions = []
        self.q_index = 0
        self.score = 0
        self.answered = False
        self.submitted = False

        # SAFE SOUND LOADING
        self.correct_sound = SoundLoader.load(resource_find("correct.wav"))
        self.wrong_sound = SoundLoader.load(resource_find("wrong.wav"))

        if not self.correct_sound:
            self.correct_sound = None
        if not self.wrong_sound:
            self.wrong_sound = None

    def reset(self):
        self.questions = []
        self.q_index = 0
        self.score = 0
        self.answered = False
        self.submitted = False

    def on_enter(self):
        if not getattr(self, "topic_file", None):
            self.topic_file = "numbers.json"

        self.load_questions()

    def load_questions(self):
        self.questions = load_questions(self.topic_file)

        if not self.questions:
            self.ids.question_label.text = "❌ No questions found"
            return

        random.shuffle(self.questions)
        self.q_index = 0
        self.score = 0
        self.show_question()

    def show_question(self):

        if self.q_index >= len(self.questions):
            self.go_end()
            return

        app = App.get_running_app()

        if self.q_index >= 5 and not app.activated:
            self.manager.current = "activation"
            return

        self.answered = False
        q = self.questions[self.q_index]

        self.ids.question_label.text = q.get("question", "")

        options = (q.get("options", []) + ["", "", ""])[:3]

        self.ids.opt1.text = options[0]
        self.ids.opt2.text = options[1]
        self.ids.opt3.text = options[2]

        self.ids.feedback.text = ""
        self.ids.explanation.text = ""

        total = len(self.questions)
        self.ids.progress.max = total
        self.ids.progress.value = self.q_index + 1
        self.ids.progress_label.text = f"{self.q_index+1}/{total}"

        for b in [self.ids.opt1, self.ids.opt2, self.ids.opt3]:
            b.disabled = False

    def check_answer(self, ans):
        if self.answered:
            return

        self.answered = True
        q = self.questions[self.q_index]
        correct = q.get("answer", "")

        for b in [self.ids.opt1, self.ids.opt2, self.ids.opt3]:
            b.disabled = True

        if ans == correct:
            self.score += 1
            self.ids.feedback.text = "✅ Correct"
            if self.correct_sound:
                self.correct_sound.play()
        else:
            self.ids.feedback.text = f"❌ Wrong (Answer: {correct})"
            if self.wrong_sound:
                self.wrong_sound.play()

        self.ids.explanation.text = q.get("explanation", "")

    def next_question(self):
        self.q_index += 1
        self.show_question()

    def submit_test(self):
        if self.submitted:
            return

        self.submitted = True
        app = App.get_running_app()

        save_score(app.student_name, self.topic_file, self.score, len(self.questions))
        self.go_end()

    def go_home(self):
        self.manager.current = "start"

    def go_history(self):
        self.manager.current = "history"

    def go_end(self):
        end = self.manager.get_screen("end")

        end.score = self.score
        end.total = len(self.questions)

        self.manager.current = "end"


# ================= END =================
class EndScreen(Screen):
    def on_enter(self):
        total = getattr(self, "total", 1)
        score = getattr(self, "score", 0)

        percent = (score / total) * 100 if total else 0
        self.ids.result.text = f"📊 Score: {percent:.0f}% ({score}/{total})"


# ================= HISTORY =================
class HistoryScreen(Screen):
    def on_enter(self):
        file = "score_history.json"

        if not os.path.exists(file):
            self.ids.history.text = "No history yet."
            return

        with open(file, "r") as f:
            data = json.load(f)

        text = "📊 TEST HISTORY\n\n"

        for d in reversed(data[-30:]):
            score = d.get("score", 0)
            total = d.get("total", 1)
            percent = int((score / total) * 100)

            text += f"{d['name']} | {d['topic']}\n{score}/{total} ({percent}%)\n\n"

        self.ids.history.text = text


# ================= ACTIVATION =================
class ActivationScreen(Screen):
    def on_enter(self):
        self.ids.info.text = (
            "Need help? Contact our support team.\n\n"
            "We are available to assist you with activation and usage.\n\n"
            "Support: +2347030429845\n\n"
            "Enter your activation code below to unlock access."
        )

    def activate_app(self):
        code = self.ids.code_input.text.strip()
        app = App.get_running_app()

        if code in ACTIVATION_CODES:
            app.activated = True
            save_activation(True)
            self.ids.msg.text = "✅ Activated!"
            self.manager.current = "topic"
        else:
            self.ids.msg.text = "❌ Invalid Code"


# ================= APP =================
class LearningApp(App):
    student_name = ""
    activated = False
    icon = "icon.png"

    def build(self):
        self.activated = load_activation()

        sm = ScreenManager()
        sm.add_widget(StartScreen(name="start"))
        sm.add_widget(TopicScreen(name="topic"))
        sm.add_widget(LessonScreen(name="lesson"))
        sm.add_widget(EndScreen(name="end"))
        sm.add_widget(HistoryScreen(name="history"))
        sm.add_widget(ActivationScreen(name="activation"))

        sm.current = "start"
        return sm


LearningApp().run()