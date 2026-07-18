"""
NodeFlow UI Styles: Glass Clay Sharp Design System.

Dark mode glassmorphism + claymorphism for Intel GMA 4500.
Cyan/teal primary (#12B3A8), frosted glass containers via QSS rgba.
No blur effects—all transparency and borders are GPU-safe.
"""

from __future__ import annotations

from PyQt6.QtGui import QColor


class NodeFlowTheme:
    """Design tokens for the "Glass Clay Sharp" dark-mode aesthetic."""

    # Palette: Dark background + Cyan/Teal primary + Soft greys
    BG_PRIMARY = "#0D1B1F"  # Deep dark background (control room vibe)
    BG_SURFACE = "#1A2F36"  # Slightly lighter surface for depth
    BG_PANEL = "rgba(26, 47, 54, 0.6)"  # Frosted glass (semi-transparent dark panel)
    FG_PRIMARY = "#E8F4F8"  # High-contrast light text
    FG_SECONDARY = "#8FA3A8"  # Soft grey for secondary text

    # Accents: Cyan/Teal + Mint palette
    ACCENT_PRIMARY = "#12B3A8"  # Primary cyan/teal (from Stitch)
    ACCENT_SECONDARY = "#0DA89A"  # Darker teal (hover)
    ACCENT_TERTIARY = "#0B8A7E"  # Deep teal (pressed)
    ACCENT_LIGHT = "rgba(18, 179, 168, 0.15)"  # Light cyan for hover backgrounds

    # Status (cyan/mint ecosystem)
    STATUS_ACTIVE = "#12B3A8"  # Running (cyan)
    STATUS_STARTING = "#14C994"  # Starting (mint)
    STATUS_ERROR = "#FF6B6B"  # Error (soft red)

    # Borders & Frosted Glass Effects
    BORDER_GLASS = "1px solid rgba(18, 179, 168, 0.3)"  # Frosted glass border (cyan-tinted)
    BORDER_SUBTLE = "1px solid rgba(232, 244, 248, 0.1)"  # Subtle light border
    SHADOW_LIGHT = "0px 2px 12px rgba(0, 0, 0, 0.3)"  # Soft shadow (CSS-only)
    SHADOW_MEDIUM = "0px 6px 20px rgba(0, 0, 0, 0.4)"  # Medium shadow


class NodeFlowStyles:
    """QSS stylesheet generator for NodeFlow GUI.

    Glass + Clay aesthetic in dark mode with cyan accents.
    Glassmorphism implemented via rgba transparency and borders (no GPU blur).
    CPU-safe on Intel GMA 4500.
    """

    STYLESHEET = f"""
    /* ==================== ROOT WINDOW ==================== */
    QMainWindow, QWidget {{
        background-color: {NodeFlowTheme.BG_PRIMARY};
        color: {NodeFlowTheme.FG_PRIMARY};
        font-family: "Space Grotesk", "System-UI", "-apple-system", sans-serif;
    }}

    /* ==================== TYPOGRAPHY ==================== */
    /* Section titles: Large, bold, cyan */
    QLabel#SectionTitle {{
        font-size: 20px;
        font-weight: bold;
        color: {NodeFlowTheme.ACCENT_PRIMARY};
        padding: 8px 0px;
        font-family: "IBM Plex Sans", "System-UI", sans-serif;
    }}

    QLabel#SubTitle {{
        font-size: 12px;
        color: {NodeFlowTheme.FG_SECONDARY};
        font-weight: 500;
        font-family: "IBM Plex Sans", "System-UI", sans-serif;
    }}

    /* Info text: Soft grey */
    QLabel#InfoText {{
        color: {NodeFlowTheme.FG_SECONDARY};
        font-size: 11px;
        font-family: "Space Grotesk", "System-UI", sans-serif;
    }}

    /* ==================== PANELS & CONTAINERS ==================== */
    /* Frosted glass panels: Semi-transparent dark with cyan-tinted border */
    QFrame#GlassPanel {{
        background-color: {NodeFlowTheme.BG_PANEL};
        border: {NodeFlowTheme.BORDER_GLASS};
        border-radius: 12px;
        padding: 16px;
    }}

    /* Video preview: Surface with subtle border (frosted glass vibe) */
    QLabel#VideoSurface {{
        background-color: {NodeFlowTheme.BG_SURFACE};
        border: {NodeFlowTheme.BORDER_GLASS};
        border-radius: 12px;
        color: {NodeFlowTheme.FG_SECONDARY};
        font-size: 13px;
        padding: 12px;
    }}

    /* Metric/Status chips: Clay-like cyan-accented pills */
    QLabel#MetricChip {{
        background-color: {NodeFlowTheme.ACCENT_LIGHT};
        color: {NodeFlowTheme.ACCENT_PRIMARY};
        padding: 8px 16px;
        border-radius: 12px;
        font-weight: bold;
        font-size: 10px;
        border: 1px solid {NodeFlowTheme.ACCENT_PRIMARY};
    }}

    QLabel#StatusChip {{
        padding: 8px 14px;
        border-radius: 10px;
        font-size: 10px;
        font-weight: bold;
        background-color: {NodeFlowTheme.BG_SURFACE};
        color: {NodeFlowTheme.FG_SECONDARY};
        border: {NodeFlowTheme.BORDER_SUBTLE};
    }}

    QLabel#StatusChip[state="running"] {{
        background-color: {NodeFlowTheme.ACCENT_LIGHT};
        color: {NodeFlowTheme.ACCENT_PRIMARY};
        border: 1px solid {NodeFlowTheme.ACCENT_PRIMARY};
    }}

    QLabel#StatusChip[state="starting"] {{
        background-color: rgba(20, 201, 148, 0.15);
        color: {NodeFlowTheme.STATUS_STARTING};
        border: 1px solid {NodeFlowTheme.STATUS_STARTING};
    }}

    /* ==================== PAIRING CODE (Digital Display Style) ==================== */
    /* Large, bold, cyan code display */
    QLabel#CodeValue {{
        font-size: 56px;
        font-weight: 700;
        color: {NodeFlowTheme.ACCENT_PRIMARY};
        letter-spacing: 2px;
        font-family: "IBM Plex Sans", "System-UI", sans-serif;
        background-color: {NodeFlowTheme.BG_SURFACE} !important;
        background: transparent !important;
        border: {NodeFlowTheme.BORDER_GLASS};
        border-radius: 12px;
        padding: 16px 24px;
        outline: none;
        qproperty-alignment: 'AlignCenter';
    }}

    /* ==================== TABS ==================== */
    QTabWidget#ControlTabs QTabBar::tab {{
        background-color: {NodeFlowTheme.BG_SURFACE};
        color: {NodeFlowTheme.FG_SECONDARY};
        padding: 10px 20px;
        border: {NodeFlowTheme.BORDER_SUBTLE};
        margin-right: 4px;
        border-bottom: none;
        border-top-left-radius: 12px;
        border-top-right-radius: 12px;
        font-size: 11px;
    }}

    QTabWidget#ControlTabs QTabBar::tab:selected {{
        background-color: {NodeFlowTheme.BG_PRIMARY};
        color: {NodeFlowTheme.ACCENT_PRIMARY};
        font-weight: bold;
        border-bottom: 2px solid {NodeFlowTheme.ACCENT_PRIMARY};
    }}

    QTabWidget#ControlTabs::pane {{
        border: {NodeFlowTheme.BORDER_GLASS};
        border-radius: 12px;
        background-color: {NodeFlowTheme.BG_SURFACE};
        top: -1px;
    }}

    /* ==================== BUTTONS: CLAYMORPHISM ==================== */
    /* Primary button: Soft clay appearance with cyan accent */
    QPushButton#PrimaryButton {{
        min-height: 44px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: 600;
        color: {NodeFlowTheme.BG_PRIMARY};
        background-color: {NodeFlowTheme.ACCENT_PRIMARY};
        border: 2px solid {NodeFlowTheme.ACCENT_SECONDARY};
        padding: 10px 20px;
        font-family: "Space Grotesk", "System-UI", sans-serif;
    }}

    /* Hover: Slightly darker, subtle lift effect */
    QPushButton#PrimaryButton:hover {{
        background-color: {NodeFlowTheme.ACCENT_SECONDARY};
        border: 2px solid {NodeFlowTheme.ACCENT_SECONDARY};
    }}

    QPushButton#PrimaryButton:pressed {{
        background-color: {NodeFlowTheme.ACCENT_TERTIARY};
        border: 2px solid {NodeFlowTheme.ACCENT_TERTIARY};
        padding: 11px 20px 9px 20px;
    }}

    QPushButton#PrimaryButton[state="starting"] {{
        background-color: {NodeFlowTheme.STATUS_STARTING};
        color: {NodeFlowTheme.BG_PRIMARY};
        border: 2px solid {NodeFlowTheme.STATUS_STARTING};
    }}

    QPushButton#PrimaryButton[state="running"] {{
        background-color: {NodeFlowTheme.STATUS_ERROR};
        color: {NodeFlowTheme.FG_PRIMARY};
        border: 2px solid {NodeFlowTheme.STATUS_ERROR};
    }}

    QPushButton#PrimaryButton:disabled {{
        background-color: {NodeFlowTheme.BG_SURFACE};
        color: {NodeFlowTheme.FG_SECONDARY};
        border: 2px solid rgba(18, 179, 168, 0.2);
    }}

    /* Secondary button: Ghost style with cyan hover */
    QPushButton#GhostButton {{
        min-height: 36px;
        border-radius: 8px;
        padding: 8px 14px;
        color: {NodeFlowTheme.ACCENT_PRIMARY};
        background-color: transparent;
        border: 1px solid {NodeFlowTheme.BORDER_SUBTLE};
        font-family: "Space Grotesk", "System-UI", sans-serif;
        font-size: 11px;
        font-weight: 500;
    }}

    QPushButton#GhostButton:hover {{
        background-color: {NodeFlowTheme.ACCENT_LIGHT};
        border: 1px solid {NodeFlowTheme.ACCENT_PRIMARY};
    }}

    /* ==================== TEXT EDITING: LOGS & CODE ==================== */
    /* Log console: Dark surface with frosted glass border */
    QPlainTextEdit#LogConsole {{
        background-color: {NodeFlowTheme.BG_SURFACE};
        border: {NodeFlowTheme.BORDER_GLASS};
        border-radius: 8px;
        color: {NodeFlowTheme.FG_PRIMARY};
        padding: 8px;
        font-family: "Courier New", monospace;
        font-size: 10px;
    }}

    /* Code display: Cyan accent with clean styling */
    QLabel#CodeDisplay {{
        background-color: {NodeFlowTheme.BG_SURFACE};
        border: {NodeFlowTheme.BORDER_GLASS};
        border-radius: 6px;
        padding: 8px 12px;
        font-family: "Courier New", monospace;
        color: {NodeFlowTheme.ACCENT_PRIMARY};
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 1px;
    }}
    """

    @classmethod
    def get_stylesheet(cls) -> str:
        """Return the complete QSS stylesheet."""
        return cls.STYLESHEET
