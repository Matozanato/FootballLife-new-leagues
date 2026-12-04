"""A numeric spinbox whose draft can be empty or out of range."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractSpinBox


class OptionalSpinBox(QAbstractSpinBox):
    def __init__(self, minimum, maximum):
        super().__init__()
        self.minimum, self.maximum = minimum, maximum
        self.setObjectName("optionalNumber")
        self.setInputMethodHints(Qt.ImhDigitsOnly)
        self.setAlignment(Qt.AlignRight)
        self.lineEdit().textChanged.connect(self.update)

    def setRange(self, minimum, maximum):
        self.minimum, self.maximum = minimum, maximum
        self.update()

    def draft_value(self):
        text = self.lineEdit().text().strip()
        if text.isascii() and text.isdecimal() and len(text) <= max(3, len(str(self.maximum))):
            value = int(text)
            if self.minimum <= value <= self.maximum:
                return value
        return None

    def stepEnabled(self):
        flags = self.StepEnabledFlag
        value = self.draft_value()
        enabled = flags.StepNone
        if value is None or value < self.maximum:
            enabled |= flags.StepUpEnabled
        if value is None or value > self.minimum:
            enabled |= flags.StepDownEnabled
        return enabled

    def stepBy(self, steps):
        value = self.draft_value()
        if value is None:
            value = self.minimum if steps > 0 else self.maximum
        else:
            value = max(self.minimum, min(self.maximum, value + steps))
        self.lineEdit().setText(str(value))
