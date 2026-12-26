"""Общие элементы интерфейса и график скорости."""

from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QWidget, QLabel, QPushButton, QFrame, QVBoxLayout, QHBoxLayout

COLORS = ["#a0e3c9", "#ffda85", "#ff9fa4", "#c5ccda"]


def heat_color(value, low, high):
    if value <= low:
        return COLORS[0]
    if value <= high:
        return COLORS[1]
    return COLORS[2]


def label(text, style=""):
    widget = QLabel(text)
    widget.setObjectName(style)
    return widget


def button(text, action, style="", argument=None):
    widget = QPushButton(text)
    widget.setObjectName(style)
    widget.setCursor(Qt.PointingHandCursor)

    # При создании кнопки запоминаем, что передать обработчику при щелчке.
    def on_click():
        if argument is None:
            action()
        else:
            action(argument)

    widget.clicked.connect(on_click)
    return widget


def row(layout):
    line = QHBoxLayout()
    line.setSpacing(10)
    layout.addLayout(line)
    return line


def panel(layout):
    frame = QFrame()
    frame.setObjectName("panel")
    layout.addWidget(frame)
    box = QVBoxLayout(frame)
    box.setContentsMargins(18, 14, 18, 14)
    box.setSpacing(10)
    return box


class Chart(QWidget):
    def __init__(self, values):
        super().__init__()
        self.values = values
        self.setFixedHeight(110)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        top = max(max(self.values), 1)
        p.setPen(self.palette().windowText().color())
        p.drawText(0, 17, str(round(top, 1)))
        p.drawText(0, 102, "0")
        p.setPen(QPen(QColor("#8894ac"), 1))
        p.drawLine(58, 98, self.width() - 8, 98)
        points = []
        for i, value in enumerate(self.values):
            x = 58 + i * (self.width() - 70) / max(1, len(self.values) - 1)
            points.append(QPointF(x, 98 - 84 * value / top))
        p.setPen(QPen(QColor("#7486fa"), 3))
        for a, b in zip(points, points[1:]):
            p.drawLine(a, b)
        p.setBrush(QColor("#7486fa"))
        for point in points:
            p.drawEllipse(point, 3, 3)
        p.end()
