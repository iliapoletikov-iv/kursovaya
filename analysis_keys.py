"""Данные для упражнений и оценка навыков печати."""

import random

RU = ["ёйцукенгшщзхъ", "фывапролджэ", "ячсмитьбю."]
EN = ["1234567890-=", "qwertyuiop[]" + chr(92), "asdfghjkl;'", "zxcvbnm,./"]
SHIFT = dict(zip('!@#$%^&*()_+{}|:"<>?', "1234567890-=[]" + chr(92) + ";',./"))
LEVELS = ["Лёгкая", "Средняя", "Сложная"]
TASKS = {
    "Python": [
        "print(name)",
        "x = 42",
        "data = []",
        "n = len(items)",
        "for i in range(10): print(i)",
        "if x > 0: print(x)",
        "items.append(value)",
        "squares = [i ** 2 for i in range(12)]",
        "def add(a, b): return a + b",
        'print(", ".join(sorted(names)))',
        "result = sum(x for x in data if x % 2 == 0)",
    ],
    "C++": [
        "int x = 0;",
        "return 0;",
        "i++;",
        "bool ok = true;",
        "std::cout << x;",
        "if (x > 0) { x--; }",
        "int a[] = {1, 2, 3};",
        "for (int i = 0; i < n; ++i) { sum += a[i]; }",
        "int max(int x, int y) { return x > y ? x : y; }",
        "std::vector<int> data(10, 0);",
    ],
    "Java": [
        "int n = 5;",
        "return sum;",
        "double x = 2.5;",
        "String s = name;",
        "System.out.println(n);",
        "int[] a = new int[10];",
        "list.add(value);",
        "for (int x : numbers) { total += x; }",
        'System.out.println("Hello, " + name);',
        "public int square(int x) { return x * x; }",
    ],
    "Символы": [
        "() [] {}",
        "<> == !=",
        "+ - * /",
        "&& || !",
        "a[i] = b[j];",
        "x >= 0 && y <= 9",
        "a += (b * c);",
        "if ((a != b) && (x <= y)) { i++; }",
        "x = (a > b) ? a : b;",
        "data[key] = arr[i + 1];",
    ],
    "Термины": [
        "input",
        "output",
        "array",
        "string",
        "loop",
        "class",
        "queue",
        "key",
        "database index",
        "source code",
        "binary tree",
        "network address",
        "object oriented programming",
        "application programming interface",
        "version control system",
    ],
    "Команды": [
        "dir",
        "cd ..",
        "help",
        "ver",
        "where python",
        "python --version",
        "git status",
        "python -m pip --version",
        "git log --oneline",
        "python -m pip list",
    ],
}


def code_task(topic, level, focus):
    # Делим примеры по длине на три группы сложности.
    examples = sorted(TASKS[topic], key=len)
    start = len(examples) * level // 3
    end = len(examples) * (level + 1) // 3
    best = []
    maximum = -1
    for text in examples[start:end]:
        matches = 0
        for letter in focus:
            if letter in text.lower():
                matches += 1
        if matches > maximum:
            maximum = matches
            best = [text]
        elif matches == maximum:
            best.append(text)
    return random.choice(best)


def key_name(symbol):
    if symbol == " ":
        return "Пробел"
    if symbol in SHIFT:
        return "Shift + " + SHIFT[symbol]
    if symbol.isupper():
        return "Shift + " + symbol
    return symbol.upper()


def record_delay(times, previous, now, expected, wrong, retry):
    # Не смешиваем обычный набор с исправлением ошибки.
    if previous is None or wrong or retry or not expected.islower():
        return
    milliseconds = round((now - previous) * 1000)
    if milliseconds < 40 or milliseconds > 3000:
        return
    if expected not in times:
        times[expected] = [0, 0]
    times[expected][0] += 1  # Количество замеров
    times[expected][1] += milliseconds  # Суммарное время


def calculate_score(attempts, errors, ratio):
    # Четыре условные попытки уменьшают влияние первой ошибки.
    error_part = errors / (attempts + 4)
    if ratio <= 1.3:
        return error_part
    # Ограничиваем влияние очень долгих задержек.
    if ratio > 3:
        ratio = 3
    time_part = 0.25 * (ratio - 1.3)
    return error_part + time_part


def profile(rows, english=False):
    # Первый проход. Находим среднее время для выбранной раскладки.
    alphabet = "".join(RU)
    if english:
        alphabet = "".join(EN)
    selected = []
    samples = 0
    total_time = 0
    for row in rows:
        letter, attempts, errors, count, milliseconds = row
        if letter.isalpha() and letter in alphabet:
            selected.append(row)
            samples += count
            total_time += milliseconds

    average = 0
    if samples >= 10:
        average = total_time / samples

    # Второй проход. Сравниваем каждую букву с общим средним.
    result = {}
    for letter, attempts, errors, count, milliseconds in selected:
        delay = 0
        ratio = 0
        if count > 0:
            delay = milliseconds / count
        if count >= 3 and average > 0:
            ratio = delay / average
        result[letter] = {
            "attempts": attempts,
            "errors": errors,
            "count": count,
            "delay": delay,
            "ratio": ratio,
            "score": calculate_score(attempts, errors, ratio),
        }
    return result


def score_of(item):
    letter, info = item
    return info["score"]


def priority(data):
    # Сначала берём буквы с наибольшим приоритетом.
    chosen = []
    for letter, info in sorted(data.items(), key=score_of, reverse=True):
        if info["score"] > 0:
            chosen.append(letter)
        if len(chosen) == 3:
            break
    return chosen


def advice(data):
    lines = []
    most_errors = 0
    longest = 0
    for letter, info in sorted(data.items(), key=score_of, reverse=True):
        rate = info["errors"] / (info["attempts"] + 4)
        if rate > most_errors:
            most_errors = rate
            difficult = letter
        if info["ratio"] > longest:
            longest = info["ratio"]
            slow = letter
    if most_errors > 0:
        errors = data[difficult]["errors"]
        attempts = data[difficult]["attempts"]
        lines.append(f"Повтори «{difficult.upper()}» — {errors} ош. за {attempts} попыток.")
    if longest > 1.3:
        delay = data[slow]["delay"]
        lines.append(
            f"Ввод «{slow.upper()}» занимает {delay:.0f} мс — в {longest:.1f} раза дольше среднего."
        )
    if longest == 0:
        lines.append("Для оценки темпа нужны 10 интервалов и 3 замера одной буквы.")
    if not lines:
        lines.append("Нет заметных задержек и ошибок. Попробуй более длинный текст.")
    return "\n".join(lines)


def next_level(level, streak, accuracy):
    if accuracy < 90:
        return max(0, level - 1), 0
    if accuracy >= 97:
        streak += 1
    else:
        streak = 0
    if streak >= 2:
        return min(2, level + 1), 0
    return level, streak
