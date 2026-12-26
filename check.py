import os, tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import time
from PySide6.QtWidgets import QApplication, QPushButton
from PySide6.QtCore import Qt
from main import Trainer
from trainer import Database
from PySide6.QtGui import QKeyEvent
from PySide6.QtCore import QEvent
from trainer import WORDS

assert set("абвгдеёжзийклмнопрстуфхцчшщъыьэюя") <= set("".join(WORDS))
app = QApplication([])
app.setStyle("Fusion")


def send(c):
    app.sendEvent(w, QKeyEvent(QEvent.KeyPress, 0, Qt.NoModifier, c))


def shot(name):
    app.processEvents()
    assert not w.grab().isNull()


with tempfile.TemporaryDirectory() as tmp:
    path = tmp + "/trainer.db"
    d = Database(path)
    d.conn.execute("drop table settings")
    d.save("Обычный", 123, 90, 3, {"щ": [2, 1], "ъ": [2, 1], "ё": [2, 1]})
    d.conn.close()
    d = Database(path)
    w = Trainer(d)
    w.resize(720, 540)
    w.show()
    shot("menu")
    w.toggle.click()
    w.choose(2)
    w.start(True)
    assert all(c in w.target for c in "щъё")
    send("!")
    send(w.target[0])
    w.toggle.click()
    w.toggle.click()
    assert w.pos == 1 and w.errors == 1
    w.started -= 40
    shot("practice")
    for c in w.target[1:]:
        send(c)
    assert len(d.history()) == 2 and d.history()[0][-1] == 1
    w.table(False)
    shot("history")
    w.table(True)
    w.start(False)
    w.menu()
    assert len(d.history()) == 2
    w.start(False)
    for c in w.target:
        send(c)
    assert d.history()[0][3] == 100
    d.conn.close()
    d = Database(path)
    assert d.theme() and len(d.history()) == 3
    d.conn.close()
    print("OK")

# Проверяем перенос данных, отбор медленной буквы и уровни.
from analysis_keys import TASKS, RU, EN, SHIFT, record_delay, priority, next_level

with tempfile.TemporaryDirectory() as tmp:
    path = tmp + "/trainer.db"
    db = Database(path)
    db.save("Обычный", 150, 100, 0, {"а": [30, 0], "щ": [6, 0]})
    db.conn.execute("DROP TABLE timings")
    db.conn.close()
    db = Database(path)
    assert len(db.history()) == 1 and not priority(db.data())
    times = {}
    for previous, end, wrong, retry in [(None, 1, 0, 0), (0, 5, 0, 0), (0, 1, 1, 0), (0, 1, 0, 1)]:
        record_delay(times, previous, end, "щ", wrong, retry)
    assert not times
    for letter, delay, count in [("а", 0.2, 15), ("щ", 0.85, 4)]:
        for i in range(count):
            record_delay(times, 0, delay, letter, False, False)
    db.save("Обычный", 140, 100, 0, {"а": [15, 0], "щ": [4, 0]}, times)
    assert priority(db.data()) == ["щ"]
    assert all("щ" in word for word in db.exercise(True, 0)[0].split())
    assert next_level(0, 1, 97) == (1, 0)
    assert next_level(2, 0, 89) == (1, 0)
    assert next_level(1, 1, 93) == (1, 0)
    assert next_level(2, 1, 99) == (2, 0)
    w = Trainer(db)
    w.show()
    w.heat(False, True)
    shot("timing")
    w.switch()
    w.heat(True, False)
    shot("errors")
    for topic, tasks in TASKS.items():
        assert all(SHIFT.get(c, c.lower()) in "".join(EN) + " " for s in tasks for c in s)
        for level in range(3):
            w.choose(level)
            w.start(False, topic)
            w.started = time.monotonic() - 20
            for c in w.target:
                send(c)
            assert not w.active and db.history()[0][1] == topic and w.errors == 0
            app.processEvents()
    w.choose(-1)
    for i in range(2):
        w.start(False)
        for c in w.target:
            send(c)
    assert w.level == 1
    w.start(False)
    for i in range(15):
        send("!")
    for c in w.target:
        send(c)
    assert w.level == 0
    db.conn.close()
    print("V3 OK")


# Проверяем привязку кнопок к действиям, а не только отдельные методы.
def click(text, index=0):
    buttons = []
    for item in w.page.findChildren(QPushButton):
        if item.text() == text:
            buttons.append(item)
    buttons[index].click()
    app.processEvents()


db = Database(":memory:")
w = Trainer(db)
w.show()
click("Средняя")
assert w.level == 1
click("Начать")
assert not w.adaptive
click("В меню без сохранения")
click("Начать", 1)
assert w.adaptive
click("В меню без сохранения")
click("Тепловая карта")
click("English")
click("Задержки")
assert w.english and w.by_time
click("Выбрать тему")
click("Python")
assert w.topic == "Python"
click("В меню без сохранения")
click("История и прогресс")
click("В меню")
click("Статистика ошибок")
click("В меню")
db.conn.close()
print("Кнопки работают")
