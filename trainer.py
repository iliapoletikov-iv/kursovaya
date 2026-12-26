"""Тексты упражнений и работа с базой SQLite."""

import random
from analysis_keys import profile, priority
import sqlite3
from pathlib import Path

TEXTS = [
    "Зимой снег покрывает дороги и крыши домов.",
    "На улице светит солнце и дует лёгкий ветер.",
    "Каждый день приносит новые знания и опыт.",
    "Быстрая печать требует внимания и практики.",
    "В лесу растут высокие деревья и цветы.",
    "Хорошая книга помогает развивать воображение.",
    "Утром мы вышли на берег широкой реки.",
    "За окном медленно зажигались фонари.",
    "Ёж нашёл под ёлкой тихое место для сна.",
    "Вечером друзья собрались играть в шахматы.",
    "Над городом кружили белые чайки.",
    "В ящике стола лежит запасной ключ.",
    "Мы решили пройти через старый парк.",
    "Поезд плавно подъехал к платформе.",
    "За лесом виднелись огни небольшого села.",
    "Я открыл ноутбук и запустил программу.",
    "Студенты готовят проект к защите.",
    "На площади шумит большой фонтан.",
    "В тетради остался чистый лист бумаги.",
    "Шёл дождь и пахло свежей травой.",
    "Художник выбрал яркие краски для картины.",
    "Ранним утром на озере появился туман.",
    "Старый маяк освещал путь кораблям.",
    "Мяч отскочил от стены и попал в корзину.",
]
WORDS = sorted(set(" ".join(TEXTS).lower().replace(".", "").split() + """
файл фотография форма финиш фонарь эффект эфир экран эхо этаж экскурсия
объём подъезд съёмка объявление разъезд съезд юг юность июль уют юбилей
щука щётка роща площадь защита ящик чай часы луч чайник чертёж
жизнь жёлтый сюжет лыжи мышь рыба сыр язык ёлка самолёт полёт берёза
цифра цветок улица центр цель концерт хлеб холод шахматы журнал
компьютер текст скорость клавиша буква ошибка память клавиатура
""".split()))


class Database:
    def __init__(self, path=Path(__file__).with_name("trainer.db")):
        self.conn = sqlite3.connect(path)
        # Первые две таблицы совпадают с первой версией программы.
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
          id INTEGER PRIMARY KEY, date TEXT DEFAULT CURRENT_TIMESTAMP,
          mode TEXT, speed REAL, accuracy REAL, errors INTEGER);
        CREATE TABLE IF NOT EXISTS letters (
          letter TEXT PRIMARY KEY, attempts INTEGER, errors INTEGER);
        CREATE TABLE IF NOT EXISTS timings (
          letter TEXT PRIMARY KEY, samples INTEGER, total_ms INTEGER);
        CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT);
        """)

    def theme(self):
        row = self.conn.execute("SELECT value FROM settings WHERE name='theme'").fetchone()
        return row and row[0] == "dark"

    def set_theme(self, dark):
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO settings VALUES ('theme',?)", ("dark" if dark else "light",)
            )

    def letters(self):
        return self.conn.execute("""
            SELECT letter, attempts, errors, round(100.0*errors/attempts,1)
            FROM letters ORDER BY 1.0*errors/attempts DESC, errors DESC, letter
        """).fetchall()

    def history(self):
        return self.conn.execute("""
            SELECT datetime(date,'localtime'), mode, speed, accuracy, errors
            FROM sessions ORDER BY id DESC
        """).fetchall()

    def data(self, english=False):
        # LEFT JOIN сохраняет и буквы, для которых ещё нет замеров времени.
        rows = self.conn.execute("""
            SELECT l.letter, l.attempts, l.errors, coalesce(t.samples,0), coalesce(t.total_ms,0)
            FROM letters l LEFT JOIN timings t ON t.letter=l.letter
        """).fetchall()
        return profile(rows, english)

    def number(self, name):
        row = self.conn.execute("SELECT value FROM settings WHERE name=?", (name,)).fetchone()
        if row is None:
            return 0
        return int(row[0])

    def save(self, mode, speed, accuracy, errors, stats, times=None, settings=None):
        # Все четыре таблицы обновляем вместе. При ошибке изменения отменятся.
        with self.conn:
            self.conn.execute(
                """INSERT INTO sessions(mode,speed,accuracy,errors)
                              VALUES (?,?,?,?)""",
                (mode, speed, accuracy, errors),
            )
            for name, value in (settings or {}).items():
                self.conn.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (name, value))
            for letter, values in (times or {}).items():
                self.conn.execute(
                    """
                  INSERT INTO timings VALUES (?,?,?) ON CONFLICT(letter) DO UPDATE SET
                  samples=samples+excluded.samples, total_ms=total_ms+excluded.total_ms
                """,
                    (letter, values[0], values[1]),
                )
            for letter, counts in stats.items():
                self.conn.execute(
                    """
                  INSERT INTO letters VALUES (?,?,?) ON CONFLICT(letter) DO UPDATE SET
                  attempts=attempts+excluded.attempts, errors=errors+excluded.errors
                """,
                    (letter, counts[0], counts[1]),
                )

    def exercise(self, adaptive, level):
        weak = []
        if adaptive:
            weak = priority(self.data())
        if not weak:
            sentences = random.sample(TEXTS, level + 1)
            return " ".join(sentences), weak

        # Остаток от деления позволяет выбирать буквы по кругу.
        lengths = [6, 10, 15]
        result = []
        for index in range(lengths[level]):
            letter = weak[index % len(weak)]
            word = choose_word(letter, result)
            result.append(word)
        random.shuffle(result)
        return " ".join(result), weak


def choose_word(letter, used):
    suitable = []
    new_words = []
    for word in WORDS:
        if letter in word:
            suitable.append(word)
            if word not in used:
                new_words.append(word)
    if new_words:
        return random.choice(new_words)
    if suitable:
        return random.choice(suitable)
    return letter
