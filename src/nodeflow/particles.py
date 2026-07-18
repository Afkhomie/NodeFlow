"""
Lightweight Snow Particle System for NodeFlow.

Optimized for Intel E7500 + GMA 4500: 15-20 particles, 50ms timer (20 FPS),
simple QPainter drawing with coordinate math. Zero physics engine.
"""

from __future__ import annotations

import random
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QPainter, QColor
from PyQt6.QtWidgets import QWidget


class LightweightSnowParticle:
    """A single snow particle: position, velocity, color."""

    def __init__(self, x: float, y: float, width: int, height: int):
        self.x = x
        self.y = y
        self.vx = random.uniform(-0.5, 0.5)  # Horizontal drift
        self.vy = random.uniform(0.3, 0.8)  # Vertical fall
        self.width = width
        self.height = height
        self.radius = random.uniform(1.2, 2.8)
        # Cyan/teal palette for glass-clay theme. Mostly very subtle, rare bright accents.
        rand_val = random.random()
        if rand_val < 0.1:
            self.color = QColor(18, 179, 168, 80)  # Bright cyan accent (#12B3A8)
        elif rand_val < 0.3:
            self.color = QColor(61, 92, 102, 40)  # Dark blue-grey
        else:
            self.color = QColor(232, 244, 248, 25)  # Very faint light mist

    def update(self) -> None:
        """Update particle position."""
        self.x += self.vx
        self.y += self.vy

        # Wrap-around: reset to top when particle falls off screen
        if self.y > self.height:
            self.y = -self.radius
            self.x = random.uniform(0, self.width)

    def draw(self, painter: QPainter) -> None:
        """Draw this particle."""
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(self.color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(int(self.x) - int(self.radius), 
                           int(self.y) - int(self.radius),
                           int(self.radius * 2), 
                           int(self.radius * 2))


class LightweightSnow(QWidget):
    """Lightweight snow particle background widget.

    Draws 20 drifting particles at 20 FPS (50ms timer).
    Cyan/teal palette with dark accents for glass-clay dark mode aesthetic.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet("background: transparent;")
        
        # Enable particles by default (can be toggled)
        self.enable_particles = True
        
        # Particle pool: 20 particles
        self.particles: list[LightweightSnowParticle] = []
        self._init_particles()
        
        # Timer: 50ms = 20 FPS (smooth but lightweight)
        self.timer = QTimer()
        self.timer.timeout.connect(self._update_particles)
        self.timer.start(50)

    def _init_particles(self) -> None:
        """Initialize particle pool."""
        self.particles.clear()
        for _ in range(20):
            x = random.uniform(0, self.width())
            y = random.uniform(-50, self.height())
            self.particles.append(LightweightSnowParticle(x, y, self.width(), self.height()))

    def _update_particles(self) -> None:
        """Update all particles and request repaint."""
        if self.enable_particles:
            for particle in self.particles:
                particle.update()
            self.update()  # Request repaint

    def paintEvent(self, event) -> None:
        """Paint all particles."""
        if not self.enable_particles:
            return

        painter = QPainter(self)
        painter.setOpacity(0.55)
        for particle in self.particles:
            particle.draw(painter)
        painter.end()

    def resizeEvent(self, event) -> None:
        """Handle resize by reinitializing particles."""
        super().resizeEvent(event)
        for particle in self.particles:
            particle.width = self.width()
            particle.height = self.height()

    def stop(self) -> None:
        """Stop the particle system."""
        self.timer.stop()
        self.enable_particles = False
