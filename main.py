"""Главное окно. Начни чтение с main() в конце файла."""

import sys
import time
from html import escape
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QProgressBar,
)
from trainer import Database
from analysis_keys import (
    RU,
    EN,
    SHIFT,
    TASKS,
    LEVELS,
    code_task,
    key_name,
    record_delay,
    priority,
    advice,
    next_level,
)


from widgets import label, button, row, panel, Chart, heat_color, COLORS


class Trainer(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.dark = bool(db.theme())
        self.auto = True
        self.level = db.number("level")
        self.on_map = False
        self.active = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_metrics)
        self.setWindowTitle("Клавиатурный тренажёр")
        self.resize(880, 610)
        self.setMinimumSize(720, 540)
        self.setObjectName("root")
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(26, 18, 26, 20)
        head = row(self.box)
        head.addWidget(label("Такт   /   Клавиатурный тренажёр", "brand"))
        head.addStretch()
        self.toggle = button("", self.switch)
        self.toggle.setFocusPolicy(Qt.NoFocus)
        head.addWidget(self.toggle)
        self.page = None
        self.apply_theme()
        self.menu()

    def switch(self):
        self.dark = not self.dark
        self.db.set_theme(self.dark)
        self.apply_theme()
        if self.on_map:
            self.heat(self.english, self.by_time)
        if self.active:
            self.last_press = None
            self.refresh()
            self.setFocus()

    def apply_theme(self):
        if self.dark:
            bg, card, ink, muted = "#141827", "#20263a", "#f4f6ff", "#b6c0dc"
            edge, hover, accent = "#37405b", "#303b5a", "#a6b1ff"
            self.good, self.bad = "#66dbb3", "#ff878e"
        else:
            bg, card, ink, muted = "#f1f4fb", "#ffffff", "#192442", "#526380"
            edge, hover, accent = "#d8dfef", "#e7ebff", "#4558cb"
            self.good, self.bad = "#087859", "#c8324a"
        self.toggle.setText("Светлая тема" if self.dark else "Тёмная тема")
        self.setStyleSheet(f"""
        QWidget {{color:{ink}; font: 15px "Segoe UI";}}
        #root {{background:{bg};}}
        QFrame#panel, QTableWidget {{background:{card}; border:1px solid {edge}; border-radius:14px;}}
        QLabel#brand {{font-size:17px; font-weight:bold; color:{accent};}}
        QLabel#title {{font-size:27px; font-weight:bold;}}
        QLabel#number {{font-size:22px; font-weight:bold;}}
        QLabel#muted {{color:{muted}; font-size:14px;}}
        QLabel#sample {{font:21px "Consolas";}}
        QPushButton, QLabel#key {{background:{card}; border:1px solid {edge}; border-radius:9px; padding:9px 14px;}}
        QLabel#key {{padding:5px; font-weight:bold;}}
        QPushButton:hover {{background:{hover}; border-color:{accent};}}
        QPushButton#primary, QLabel#next {{background:#4b59d2; color:white; border-radius:9px; padding:10px; font-weight:bold;}}
        QPushButton#primary:hover {{background:#3744ba;}}
        QLabel#next {{padding:6px;}}
        QProgressBar {{background:{edge}; border:0; border-radius:4px;}}
        QProgressBar::chunk {{background:#6879fa; border-radius:4px;}}
        QHeaderView::section {{background:{hover}; color:{ink}; border:0; padding:8px;}}
        QTableWidget {{selection-background-color:#4856bc; selection-color:white;}}
        """)

    def clear(self):
        self.active = False
        self.timer.stop()
        self.on_map = False
        if self.page:
            self.box.removeWidget(self.page)
            self.page.hide()
            self.page.deleteLater()
        self.page = QWidget()
        self.box.addWidget(self.page, 1)
        self.body = QVBoxLayout(self.page)
        self.body.setContentsMargins(0, 10, 0, 0)
        self.body.setSpacing(12)

    def menu(self):
        self.clear()
        history = self.db.history()
        self.body.addStretch()
        self.body.addWidget(label("Тренировка", "title"))
        if history:
            last = history[0]
            text = f"Последний результат     {last[2]} зн/мин     •     Точность {last[3]}%"
        else:
            text = "Для первой тренировки выбери обычный режим."
        self.body.addWidget(label(text, "muted"))
        self.show_levels()
        modes = row(self.body)
        notes = ["Одно предложение", "Два предложения", "Три предложения"]
        self.mode_card(modes, "Обычная", notes[self.level], False)
        note = "Сначала определим сложные буквы"
        if priority(self.db.data()):
            note = "По ошибкам и задержкам"
        self.mode_card(modes, "Адаптивная", note, True)
        extra = row(self.body)
        extra.addWidget(button("Режим программиста", self.topics))
        extra.addWidget(button("Тепловая карта", self.heat))
        links = row(self.body)
        links.addWidget(button("История и прогресс", self.table, argument=False))
        links.addWidget(button("Статистика ошибок", self.table, argument=True))
        links.addWidget(button("Выход", self.close))
        self.body.addStretch()

    def show_levels(self):
        levels = row(self.body)
        levels.addWidget(label("Сложность", "muted"))
        selected = self.level
        if self.auto:
            selected = -1
        for number, name in enumerate(["Авто"] + LEVELS, start=-1):
            style = ""
            if selected == number:
                style = "primary"
            levels.addWidget(button(name, self.choose, style, number), 1)
        if self.auto:
            text = "Сейчас — " + LEVELS[self.level].lower()
            self.body.addWidget(label(text + "   ·   Уровень меняется по точности печати", "muted"))

    def mode_card(self, layout, title, note, adaptive):
        box = panel(layout)
        box.addWidget(label(title, "number"))
        box.addWidget(label(note, "muted"))
        box.addWidget(button("Начать", self.start, "primary", adaptive))

    def choose(self, level):
        self.auto = level == -1
        self.level = self.db.number("level") if self.auto else level
        self.menu()

    def topics(self):
        self.clear()
        self.body.addStretch()
        self.body.addWidget(label("Режим программиста", "title"))
        self.body.addWidget(
            label(
                "Английская раскладка (США)   ·   "
                + LEVELS[self.level]
                + " сложность   ·   Только набор текста",
                "muted",
            )
        )
        for i, topic in enumerate(TASKS):
            if i % 2 == 0:
                line = row(self.body)
            line.addWidget(button(topic, self.start_topic, argument=topic), 1)
        self.body.addWidget(button("В меню", self.menu))
        self.body.addStretch()

    def start_topic(self, topic):
        self.start(False, topic)

    def change_language(self, english):
        self.heat(english, self.by_time)

    def change_measure(self, by_time):
        self.heat(self.english, by_time)

    def heat(self, english=False, by_time=False):
        self.clear()
        self.on_map = True
        self.english, self.by_time = english, by_time
        data = self.db.data(english)
        head = row(self.body)
        head.addWidget(label("Тепловая карта", "title"))
        head.addStretch()
        head.addWidget(button("В меню", self.menu))
        line = row(self.body)
        for flag, text in enumerate(["Русский", "English"]):
            line.addWidget(
                button(text, self.change_language, "primary" if flag == english else "", flag)
            )
        line.addSpacing(15)
        for flag, text in enumerate(["Ошибки", "Задержки"]):
            line.addWidget(
                button(text, self.change_measure, "primary" if flag == by_time else "", flag)
            )
        self.show_legend()
        self.show_map_keys(data)
        self.body.addWidget(label(advice(data), "muted"))
        if english:
            self.body.addWidget(button("Выбрать тему", self.topics, "primary"))
        else:
            self.body.addWidget(button("Персональная тренировка", self.start, "primary", True))

    def show_legend(self):
        legend = row(self.body)
        if self.by_time:
            names = ["до 1,1×", "1,1–1,3×", "выше 1,3×"]
        else:
            names = ["до 5%", "5–15%", "выше 15%"]
        colors = COLORS
        for title, color in zip(names + ["Мало данных"], colors):
            mark = label(title)
            mark.setAlignment(Qt.AlignCenter)
            mark.setStyleSheet(f"background:{color};color:#142139;border-radius:6px;padding:4px")
            legend.addWidget(mark, 1)
        unit = (
            "Время в мс относительно среднего" if self.by_time else "Доля ошибок от числа попыток"
        )
        self.body.addWidget(label(unit + "   ·   Наведи курсор на букву для подробностей", "muted"))

    def show_map_keys(self, data):
        keyboard = RU
        if self.english:
            keyboard = EN[1:]
        for letters in keyboard:
            line = row(self.body)
            line.addStretch()
            for c in letters:
                if not c.isalpha():
                    continue
                key = self.map_key(c, data.get(c, {}))
                line.addWidget(key)
            line.addStretch()

    def map_key(self, letter, info):
        attempts = info.get("attempts", 0)
        errors = info.get("errors", 0)
        count = info.get("count", 0)
        delay = info.get("delay", 0)
        ratio = info.get("ratio", 0)
        color = COLORS[3]
        value = "–"
        if self.by_time:
            if count > 0:
                value = f"{delay:.0f}"
            if ratio > 0:
                color = heat_color(ratio, 1.1, 1.3)
        elif attempts > 0:
            rate = 100 * errors / attempts
            value = f"{rate:.0f}%"
            if attempts >= 3:
                color = heat_color(rate, 5, 15)
        key = label(letter.upper() + "\n" + value)
        key.setAlignment(Qt.AlignCenter)
        key.setFixedSize(40, 45)
        key.setStyleSheet(f"background:{color};color:#142139;border-radius:8px;font-size:13px")
        key.setToolTip(
            f"Попыток {attempts}, ошибок {errors}. Среднее {delay:.0f} мс, замеров {count}."
        )
        return key

    def start(self, adaptive, topic=None):
        self.clear()
        self.adaptive = adaptive
        self.mode = "Адаптивный" if adaptive else "Обычный"
        self.topic = topic
        self.times = {}
        self.last_press = None
        if topic:
            self.mode = topic
            weak = priority(self.db.data(True))
            self.target = code_task(topic, self.level, weak)
            present = []
            for letter in weak:
                if letter in self.target.lower():
                    present.append(letter)
            weak = present
        else:
            self.target, weak = self.db.exercise(adaptive, self.level)
        # pos — число верно введённых символов и индекс следующего символа.
        self.pos = 0
        self.errors = 0
        self.stats = {}
        self.started = None
        self.wrong = False
        self.active = True
        self.show_task(weak)
        self.show_keyboard()
        self.refresh()
        self.setFocus()

    def show_task(self, weak):
        line = row(self.body)
        line.addWidget(label(self.mode + "   ·   " + LEVELS[self.level], "brand"))
        if weak:
            line.addWidget(label("Сложные буквы   " + " · ".join(weak).upper()))
        elif self.adaptive:
            line.addWidget(label("Первый замер", "muted"))
        line.addStretch()
        back = button("В меню без сохранения", self.menu)
        back.setFocusPolicy(Qt.NoFocus)
        line.addWidget(back)
        self.metrics = label("", "brand")
        self.body.addWidget(self.metrics)
        self.update_metrics()
        block = panel(self.body)
        self.sample = label("", "sample")
        self.sample.setWordWrap(True)
        self.sample.setTextFormat(Qt.RichText)
        block.addWidget(self.sample)
        self.progress = QProgressBar()
        self.progress.setRange(0, len(self.target))
        self.progress.setFixedHeight(8)
        self.progress.setTextVisible(False)
        block.addWidget(self.progress)
        self.hint = label("", "muted")
        self.hint.setTextFormat(Qt.PlainText)
        block.addWidget(self.hint)
        self.body.addStretch()

    def show_keyboard(self):
        self.keys = {}
        keyboard = RU
        if self.topic:
            keyboard = EN
        for letters in keyboard + [" "]:
            line = row(self.body)
            line.addStretch()
            for c in letters:
                key = label("Пробел" if c == " " else c.upper(), "key")
                key.setTextFormat(Qt.PlainText)
                key.setAlignment(Qt.AlignCenter)
                key.setFixedSize(268 if c == " " else 40, 35)
                line.addWidget(key)
                self.keys[c] = key
            line.addStretch()

    def update_metrics(self):
        elapsed = 0
        if self.started is not None:
            elapsed = time.monotonic() - self.started
        # До первой полной секунды используем знаменатель 1.
        self.speed = round(60 * self.pos / max(1, elapsed), 1)
        attempts = self.pos + self.errors
        self.accuracy = 100
        if attempts > 0:
            self.accuracy = round(100 * self.pos / attempts, 1)
        seconds = int(elapsed)
        self.metrics.setText(
            f"{seconds//60:02}:{seconds%60:02}       {self.speed} зн/мин       "
            f"Точность {self.accuracy}%       Ошибок {self.errors}       {self.pos} / {len(self.target)}"
        )

    def refresh(self):
        c = self.target[self.pos]
        color = self.bad if self.wrong else "#5261d5"
        current = "␣" if c == " " else escape(c)
        self.sample.setText(
            f'<span style="color:{self.good}">{escape(self.target[:self.pos])}</span>'
            f'<span style="background:{color};color:white">{current}</span>'
            + escape(self.target[self.pos + 1 :])
        )
        self.progress.setValue(self.pos)
        name = key_name(c)
        if self.wrong:
            prefix = "Ошибка. Повтори"
        elif self.topic:
            prefix = "EN (США)   ·   Нажми"
        else:
            prefix = "RU   ·   Нажми"
        self.hint.setText(prefix + "   " + name)
        for char, key in self.keys.items():
            key.setObjectName("next" if char == SHIFT.get(c, c.lower()) else "key")
            key.style().unpolish(key)
            key.style().polish(key)
            key.update()

    def changeEvent(self, event):
        if event.type() == event.Type.ActivationChange:
            self.last_press = None
        super().changeEvent(event)

    def keyPressEvent(self, event):
        text = event.text()
        if not self.active or len(text) != 1 or not text.isprintable():
            return super().keyPressEvent(event)
        if event.isAutoRepeat():
            return
        if self.started is None:
            self.started = time.monotonic()
            self.timer.start(250)
        self.process_symbol(text)
        self.update_metrics()
        if self.pos == len(self.target):
            self.finish()
        else:
            self.refresh()

    def process_symbol(self, text):
        expected = self.target[self.pos]
        now = time.monotonic()
        # self.wrong пока хранит результат предыдущей попытки.
        mistake = text != expected
        record_delay(self.times, self.last_press, now, expected, mistake, self.wrong)
        self.last_press = now
        self.wrong = mistake
        if expected.isalpha():
            letter = expected.lower()
            if letter not in self.stats:
                self.stats[letter] = [0, 0]
            self.stats[letter][0] += 1
            if mistake:
                self.stats[letter][1] += 1

        # При ошибке остаёмся на том же символе.
        if mistake:
            self.errors += 1
        else:
            self.pos += 1

    def repeat(self):
        self.start(self.adaptive, self.topic)

    def finish(self):
        self.clear()
        settings = {}
        if self.auto:
            self.level, streak = next_level(self.level, self.db.number("streak"), self.accuracy)
            settings = {"level": self.level, "streak": streak}
        self.db.save(
            self.mode, self.speed, self.accuracy, self.errors, self.stats, self.times, settings
        )
        self.show_result(settings)

    def show_result(self, settings):
        self.body.addStretch()
        self.body.addWidget(label("Тренировка завершена", "title"))
        line = row(self.body)
        for title, value in [
            ("Знаков в минуту", self.speed),
            ("Точность", f"{self.accuracy}%"),
            ("Ошибки", self.errors),
        ]:
            box = panel(line)
            box.addWidget(label(title, "muted"))
            box.addWidget(label(str(value), "title"))
        data = self.db.data(bool(self.topic))
        summary = panel(self.body)
        summary.addWidget(
            label("По всем тренировкам   ·   " + ("EN" if self.topic else "RU"), "brand")
        )
        summary.addWidget(label(advice(data)))
        if self.auto:
            info = "Авто   ·   Следующая сложность — " + LEVELS[self.level].lower()
            if settings["streak"] and self.level < 2:
                info += "   ·   Ещё один результат от 97% для повышения"
            summary.addWidget(label(info, "muted"))
        controls = row(self.body)
        controls.addWidget(button("В меню", self.menu))
        controls.addWidget(button("Ещё раз", self.repeat))
        controls.addWidget(button("Карта клавиш", self.heat, "primary", bool(self.topic)))
        if not self.topic:
            controls.addWidget(button("Отработать буквы", self.start, argument=True))
        self.body.addStretch()

    def table(self, letters):
        self.clear()
        line = row(self.body)
        line.addWidget(label("Статистика ошибок" if letters else "История и прогресс", "title"))
        line.addStretch()
        line.addWidget(button("В меню", self.menu))
        if letters:
            rows = self.db.letters()
            headers = ["Буква", "Попытки", "Ошибки", "Ошибки, %"]
        else:
            rows = self.db.history()
            headers = ["Дата и время", "Режим", "Зн/мин", "Точность, %", "Ошибки"]
            if rows:
                box = panel(self.body)
                box.addWidget(
                    label(
                        "Скорость, зн/мин   ·   До 20 последних тренировок от старых к новым",
                        "muted",
                    )
                )
                speeds = []
                for record in reversed(rows[:20]):
                    speeds.append(record[2])
                box.addWidget(Chart(speeds))
        if not rows:
            self.body.addWidget(label("Заверши первую тренировку, чтобы увидеть результаты."))
            self.body.addStretch()
            return
        self.show_rows(rows, headers, letters)

    def show_rows(self, rows, headers, letters):
        table = QTableWidget(len(rows), len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.verticalHeader().hide()
        table.setShowGrid(False)
        for i, record in enumerate(rows):
            for j, value in enumerate(record):
                cell = QTableWidgetItem(str(value))
                cell.setTextAlignment(Qt.AlignCenter)
                table.setItem(i, j, cell)
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        if not letters:
            header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.body.addWidget(table)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    database = Database()
    window = Trainer(database)
    window.show()
    app.exec()
    database.conn.close()


if __name__ == "__main__":
    main()
