"""Primary PyQt window."""

from __future__ import annotations

import io
import time
from collections import deque

import qrcode
from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QCloseEvent, QFont, QImage, QPixmap, QTransform
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
    QFrame,
    QStackedLayout,
    QTabWidget,
)

from nodeflow.audio_output import AudioPlayback44100
from nodeflow.pairing_util import generate_pairing_code
from nodeflow.phase1_tcp import get_lan_ipv4, Phase1TcpServer
from nodeflow.ui_styles import NodeFlowStyles, NodeFlowTheme
from nodeflow.particles import LightweightSnow
from nodeflow.transmission_metrics import TransmissionMetrics
from nodeflow.virtual_output import VirtualOutputs

PHASE1_TCP_PORT = 9843


class _LogRelay(QObject):
    append = pyqtSignal(str)


class _VideoRelay(QObject):
    """Thread-safe path: stream thread emits JPEG bytes into GUI queue."""

    jpeg_ready = pyqtSignal(bytes)


class _AudioRelay(QObject):
    """Thread-safe path: stream thread emits raw audio into GUI thread."""

    audio_ready = pyqtSignal(bytes, int)  # (raw_payload, channels)


class _ControlRelay(QObject):
    control_ready = pyqtSignal(str, str)  # (msg_type, payload)


class _ClientPairedRelay(QObject):
    paired = pyqtSignal()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("NodeFlow Control Center")
        self.resize(1200, 760)

        self._log_relay = _LogRelay()
        self._log_relay.append.connect(self._append_log)
        self._video_relay = _VideoRelay()
        self._video_relay.jpeg_ready.connect(self._queue_preview_frame)
        self._audio_relay = _AudioRelay()
        self._audio_relay.audio_ready.connect(self._queue_audio_frame)

        self._control_relay = _ControlRelay()
        self._control_relay.control_ready.connect(self._on_control_msg)

        self._paired_relay = _ClientPairedRelay()
        self._paired_relay.paired.connect(self._on_client_paired)

        self._pairing_code = generate_pairing_code()
        self._debug_log = open("nodeflow_debug.log", "a", encoding="utf-8")
        self._backend = Phase1TcpServer(
            PHASE1_TCP_PORT,
            self._pairing_code,
            lambda m: (self._debug_log.write(m + "\n"), self._debug_log.flush(), self._log_relay.append.emit(m)),
            on_client_paired=lambda: self._paired_relay.paired.emit(),
            on_audio_frame=lambda audio: self._audio_relay.audio_ready.emit(audio, 1),
            on_video_frame=lambda jpeg: self._video_relay.jpeg_ready.emit(jpeg),
            on_control=lambda t, p: self._control_relay.control_ready.emit(t, p),
        )

        self._audio_player = AudioPlayback44100(self._append_log, self)
        self._virtual_out: VirtualOutputs | None = None
        # A/V sync: hold frames ~200ms so video presentation matches the
        # audio prebuffer depth (both streams share one ordered TCP connection).
        self._av_delay_s = 0.2
        self._frame_queue: deque[tuple[float, bytes]] = deque(maxlen=120)
        self._last_preview_pixmap: QPixmap | None = None
        self._preview_timer = QTimer(self)
        self._preview_timer.setInterval(33)
        self._preview_timer.timeout.connect(self._flush_preview_frame)

        self._ready_poll = QTimer(self)
        self._ready_poll.setInterval(200)
        self._ready_poll.timeout.connect(self._check_server_ready)

        # Transmission metrics for real-time FPS/bitrate reporting
        self._metrics = TransmissionMetrics(report_interval=5.0)
        self._metrics_report_timer = QTimer(self)
        self._metrics_report_timer.setInterval(5000)  # Every 5 seconds
        self._metrics_report_timer.timeout.connect(self._report_streaming_metrics)

        # Apply lightweight claymorphism stylesheet
        self.setStyleSheet(NodeFlowStyles.get_stylesheet())

        central = QWidget(self)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)

        # Left: Video feed area
        left_col = QVBoxLayout()
        left_col.setContentsMargins(0, 0, 0, 0)
        video_container = QFrame()
        video_container.setObjectName("GlassPanel")
        video_container.setMinimumSize(640, 480)
        video_layout = QStackedLayout(video_container)
        video_layout.setContentsMargins(8, 8, 8, 8)
        video_layout.setStackingMode(QStackedLayout.StackingMode.StackAll)

        # Background snow particles
        self._snow_particles = LightweightSnow()
        self._snow_particles.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        video_layout.addWidget(self._snow_particles)
        self._video_label = QLabel()
        self._video_label.setObjectName("VideoSurface")
        self._video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._video_label.setText("Video preview off")
        self._video_label.setWordWrap(True)

        self._metrics_widget = QWidget()
        self._metrics_widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        metrics_layout = QVBoxLayout(self._metrics_widget)
        metrics_layout.setContentsMargins(12, 12, 12, 12)
        metrics_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self._metrics_label = QLabel("Quality: High | Audio: Unmuted")
        self._metrics_label.setObjectName("MetricChip")
        self._metrics_label.hide()
        metrics_layout.addWidget(self._metrics_label)

        video_layout.addWidget(self._video_label)
        video_layout.addWidget(self._metrics_widget)
        left_col.addWidget(video_container, stretch=1)

        # Right: Control panel
        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        self._tabs = QTabWidget()
        self._tabs.setObjectName("ControlTabs")

        # Main Tab
        main_tab = QWidget()
        main_tab_layout = QVBoxLayout(main_tab)
        main_tab_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel("NodeFlow")
        title.setObjectName("SectionTitle")
        
        subtitle = QLabel("Server")
        subtitle.setObjectName("SubTitle")
        subtitle.setStyleSheet(f"color: {NodeFlowTheme.FG_SECONDARY}; font-size: 11px;")
        
        title_layout = QVBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(0)
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        
        title_container = QWidget()
        title_container.setLayout(title_layout)
        
        self._server_chip = QLabel("Standby")
        self._server_chip.setObjectName("StatusChip")
        self._server_chip.setProperty("state", "idle")
        self._server_chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._server_chip.setMinimumWidth(100)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.addWidget(title_container)
        header_row.addStretch(1)
        header_row.addWidget(self._server_chip)

        # Connection panel
        self._conn_panel = QFrame()
        self._conn_panel.setObjectName("GlassPanel")
        conn_layout = QVBoxLayout(self._conn_panel)
        conn_layout.setSpacing(8)

        conn_title = QLabel("Pairing Code")
        conn_title.setObjectName("SubTitle")
        conn_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._code_label = QLabel(self._pairing_code)
        self._code_label.setObjectName("CodeValue")
        self._code_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._qr_label = QLabel()
        self._qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._qr_label.setFixedSize(180, 180)
        self._qr_label.setStyleSheet(
            "background-color: #FFFFFF; border: 2px solid #12B3A8; border-radius: 10px; padding: 4px;"
        )
        self._generate_qr_code()

        # Connection info is logged to the Log tab, not shown on main panel
        # to keep the UI clean and focused on the QR/pairing code.

        conn_layout.addWidget(conn_title)
        conn_layout.addWidget(self._code_label)
        conn_layout.addWidget(self._qr_label, 0, Qt.AlignmentFlag.AlignCenter)

        self._toggle_btn = QPushButton("Start Server")
        self._toggle_btn.setObjectName("PrimaryButton")
        self._toggle_btn.setProperty("state", "idle")
        self._about_btn = QPushButton("About")
        self._about_btn.setObjectName("GhostButton")

        main_tab_layout.addLayout(header_row)
        main_tab_layout.addSpacing(12)
        main_tab_layout.addWidget(self._conn_panel)
        main_tab_layout.addSpacing(12)
        main_tab_layout.addWidget(self._toggle_btn)
        main_tab_layout.addStretch()
        main_tab_layout.addWidget(self._about_btn)

        # Log Tab (with circular buffer)
        log_tab = QWidget()
        log_tab_layout = QVBoxLayout(log_tab)
        log_tab_layout.setContentsMargins(0, 0, 0, 0)

        self._log = QPlainTextEdit()
        self._log.setObjectName("LogConsole")
        self._log.setReadOnly(True)
        self._log.setPlaceholderText("Activity log...")
        mono = QFont("Consolas")
        mono.setStyleHint(QFont.StyleHint.Monospace)
        self._log.setFont(mono)
        log_tab_layout.addWidget(self._log)

        self._log_line_count = 0
        self._max_log_lines = 300  # Circular buffer limit

        self._tabs.addTab(main_tab, "Main")
        self._tabs.addTab(log_tab, "Log")
        right_col.addWidget(self._tabs)

        main_layout.addLayout(left_col, stretch=2)
        main_layout.addLayout(right_col, stretch=1)

        self.setCentralWidget(central)

        self._toggle_btn.clicked.connect(self._on_toggle_server)
        self._about_btn.clicked.connect(self._on_about)

        self._current_quality = "High"
        self._is_muted = False

    def _set_server_visual_state(self, state: str) -> None:
        """Update UI elements based on server state (idle/starting/running)."""
        if state == "running":
            self._server_chip.setText("Running")
            self._toggle_btn.setText("Stop Server")
            self._toggle_btn.setEnabled(True)
        elif state == "starting":
            self._server_chip.setText("Starting")
            self._toggle_btn.setText("Starting...")
            self._toggle_btn.setEnabled(False)
        else:
            self._server_chip.setText("Standby")
            self._toggle_btn.setText("Start Server")
            self._toggle_btn.setEnabled(True)

        chip_state = "running" if state == "running" else "starting" if state == "starting" else "idle"
        btn_state = "running" if state == "running" else "starting" if state == "starting" else "idle"
        self._server_chip.setProperty("state", chip_state)
        self._toggle_btn.setProperty("state", btn_state)
        self._server_chip.style().unpolish(self._server_chip)
        self._server_chip.style().polish(self._server_chip)
        self._toggle_btn.style().unpolish(self._toggle_btn)
        self._toggle_btn.style().polish(self._toggle_btn)
        
    def _on_client_paired(self) -> None:
        self._append_log("Handshake accepted; QR remains visible for repeat connections.")

    def _queue_audio_frame(self, raw_payload: bytes, channels: int) -> None:
        if not raw_payload or channels <= 0:
            return
        self._audio_player.push_pcm16_mono_bytes(raw_payload)
        if self._virtual_out is not None:
            self._virtual_out.push_pcm(raw_payload)
        # Track audio metrics
        self._metrics.record_audio_chunk(len(raw_payload), jitter_depth_ms=0)
    
    def _report_streaming_metrics(self) -> None:
        """Report streaming health metrics every 5 seconds."""
        snapshot = self._metrics.get_snapshot()
        metrics_line = (
            f"[STREAM] {snapshot.fps:.1f} FPS | "
            f"{snapshot.bitrate_mbps:.2f} Mbps | "
            f"Lag: {snapshot.cpu_lag_ms:.1f}ms | "
            f"Drops: {snapshot.frame_drops} | "
            f"Buffer: {snapshot.buffer_util_pct:.0f}%"
        )
        self._append_log(metrics_line)
        
    def _generate_qr_code(self) -> None:
        ip = get_lan_ipv4()
        code = self._pairing_code
        uri = f"nodeflow://connect?host={ip}&port={PHASE1_TCP_PORT}&code={code}"
        
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=2,
        )
        qr.add_data(uri)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        
        qimg = QImage.fromData(buf.read(), "PNG")
        pixmap = QPixmap.fromImage(qimg).scaled(192, 192, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self._qr_label.setPixmap(pixmap)

    def _update_metrics_overlay(self) -> None:
        audio_str = "Muted" if self._is_muted else "Unmuted"
        self._metrics_label.setText(f"Quality: {self._current_quality} | Audio: {audio_str}")
        self._metrics_label.show()

    def _on_control_msg(self, msg_type: str, payload: str) -> None:
        if msg_type == "QUALITY":
            self._current_quality = payload.strip() or self._current_quality
            self._update_metrics_overlay()
            self._append_log(f"Video quality set to: {self._current_quality}")
        elif msg_type == "AUDIO":
            on = payload.strip().upper() == "START"
            self._is_muted = not on
            self._update_metrics_overlay()
            self._append_log(f"Audio {'unmuted' if on else 'muted'} by client")
        elif msg_type == "VIDEO":
            on = payload.strip().upper() == "START"
            self._append_log(f"Video {'started' if on else 'stopped'} by client")
            if not on:
                self._video_label.clear()
                self._video_label.setText("Video streaming paused by client")
                self._frame_queue.clear()
                self._last_preview_pixmap = None

    def _connection_banner(self) -> str:
        hint = f"{get_lan_ipv4()}:{PHASE1_TCP_PORT}"
        return (
            f"<b>Mobile TCP endpoint:</b> <code>{hint}</code> &nbsp;·&nbsp; "
            f"handshake <code>HELLO &lt;6CHAR_CODE&gt;</code> → <code>OK</code>/<code>REJECT</code> "
            f"(plain TCP on port <code>{PHASE1_TCP_PORT}</code>)"
        )

    def _append_log(self, line: str) -> None:
        """Add a log line and maintain circular buffer (max 300 lines)."""
        try:
            self._debug_log.write(line + "\n")
            self._debug_log.flush()
        except Exception:
            pass
        self._log.appendPlainText(line)
        self._log_line_count += 1

        # Efficiently trim old lines if we exceed the limit
        if self._log_line_count > self._max_log_lines:
            cursor = self._log.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            cursor.movePosition(cursor.MoveOperation.Down, cursor.MoveMode.KeepAnchor)
            cursor.removeSelectedText()
            self._log_line_count -= 1


    def _queue_preview_frame(self, jpeg: bytes) -> None:
        """Queue a video frame and track metrics."""
        self._frame_queue.append((time.monotonic(), jpeg))
        # Record frame for metrics tracking
        frame_size_kb = len(jpeg) / 1024
        self._metrics.record_frame(len(jpeg), processing_time_ms=0)

    def _flush_preview_frame(self) -> None:
        now = time.monotonic()
        data = None
        # Take the newest frame old enough to match the audio delay.
        while self._frame_queue and now - self._frame_queue[0][0] >= self._av_delay_s:
            data = self._frame_queue.popleft()[1]
        if data is None:
            return
        img = QImage.fromData(data, "JPEG")
        if img.isNull():
            return
        # Cache the decoded pixmap so resizeEvent doesn't re-decode JPEG.
        # Phone camera frames arrive landscape; rotate 90° CW for portrait preview.
        self._last_preview_pixmap = QPixmap.fromImage(img).transformed(
            QTransform().rotate(90)
        )
        if self._virtual_out is not None:
            self._virtual_out.push_frame(data)
        self._apply_scaled_preview()

    def _apply_scaled_preview(self) -> None:
        """Scale the cached pixmap to the current label size."""
        pix = self._last_preview_pixmap
        if pix is None or pix.isNull():
            return
        scaled = pix.scaled(
            self._video_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._video_label.setPixmap(scaled)

    def resizeEvent(self, event) -> None:  # noqa: ANN001
        super().resizeEvent(event)
        if self._last_preview_pixmap:
            self._apply_scaled_preview()

    def _on_toggle_server(self) -> None:
        if self._backend.running:
            self._on_stop()
        else:
            self._on_start()

    def _on_start(self) -> None:
        self._conn_panel.show()
        self._append_log(self._connection_banner())
        self._metrics.reset()  # Reset metrics on new session
        self._virtual_out = VirtualOutputs(self._append_log)
        self._backend.start()
        self._set_server_visual_state("starting")
        self._metrics_label.hide()
        self._metrics_report_timer.start()  # Start metrics reporting
        # Poll for server readiness without blocking the GUI thread
        self._ready_poll.start()

    def _check_server_ready(self) -> None:
        """Non-blocking readiness poll: replaces the old blocking wait()."""
        if self._backend.listening:
            self._ready_poll.stop()
            self._append_log("Server ready. Scan QR or enter pairing code.")
            self._preview_timer.start()
            self._metrics_label.show()  # Show metrics once streaming starts
            self._set_server_visual_state("running")
        elif not self._backend.running:
            # Server thread died before binding (port in use, cert error, etc.)
            self._ready_poll.stop()
            self._set_server_visual_state("idle")

    def _on_stop(self) -> None:
        self._ready_poll.stop()
        self._preview_timer.stop()
        self._metrics_report_timer.stop()  # Stop metrics reporting
        self._frame_queue.clear()
        self._last_preview_pixmap = None
        self._audio_player.stop()
        if self._virtual_out is not None:
            self._virtual_out.close()
            self._virtual_out = None
        self._metrics_label.hide()
        self._conn_panel.show()
        self._backend.stop()
        self._video_label.clear()
        self._video_label.setText("Video preview off")
        self._set_server_visual_state("idle")

    def _on_about(self) -> None:
        about_text = (
            "<h3 style='color: #12B3A8; text-align: center; margin: 0;'>NodeFlow</h3>"
            "<p style='text-align: center; color: #E8F4F8; margin-top: 4px;'><b>LAN Streaming Server</b></p>"
            "<hr style='border: 1px solid rgba(18, 179, 168, 0.3); margin: 12px 0;'/>"
            "<p style='margin: 8px 0;'><b>Developed by:</b> Master_Afk</p>"
            "<p style='margin: 8px 0;'><b>Technology:</b></p>"
            "<ul style='margin: 4px 0; padding-left: 20px;'>"
            "  <li>Python + PyQt6</li>"
            "  <li>TCP/IP LAN Streaming</li>"
            "  <li>Glass + Clay UI Design</li>"
            "</ul>"
            "<p style='margin: 8px 0;'><b>Philosophy:</b> Elegant software for all hardware.</p>"
            "<p style='font-size: 11px; color: #8FA3A8; text-align: center; margin-top: 12px;'>"
            "Engineered for high-performance efficiency.<br/>"
            "<a href='https://nischalafk.vercel.app' style='color: #12B3A8; text-decoration: none;'>nischalafk.vercel.app</a>"
            "</p>"
        )
        msg = QMessageBox(self)
        msg.setWindowTitle("About NodeFlow")
        msg.setText(about_text)
        msg.setTextFormat(Qt.TextFormat.RichText)
        msg.setStyleSheet(f"""
            QMessageBox {{
                background-color: {NodeFlowTheme.BG_PRIMARY};
            }}
            QMessageBox QLabel {{
                color: {NodeFlowTheme.FG_PRIMARY};
            }}
            QPushButton {{
                min-width: 80px;
                padding: 6px 12px;
                background-color: {NodeFlowTheme.ACCENT_PRIMARY};
                color: {NodeFlowTheme.BG_PRIMARY};
                border: none;
                border-radius: 6px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {NodeFlowTheme.ACCENT_SECONDARY};
            }}
        """)
        msg.exec()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._snow_particles.stop()
        self._ready_poll.stop()
        self._preview_timer.stop()
        self._audio_player.stop()
        if self._virtual_out is not None:
            self._virtual_out.close()
            self._virtual_out = None
        self._backend.stop()
        super().closeEvent(event)
