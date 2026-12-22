import datetime
import time

from cereal import log
import pyray as rl
from collections.abc import Callable
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.layouts import HBoxLayout
from openpilot.system.ui.widgets.icon_widget import IconWidget
from openpilot.system.ui.widgets.label import gui_label
from openpilot.selfdrive.ui.mici.layouts.stats import model_name, msg, safe, temp
from openpilot.selfdrive.ui.mici.widgets.card import draw_card, draw_icon, draw_text, ACCENT, INK, MUTED
from openpilot.system.ui.lib.application import gui_app, FontWeight, MousePos
from openpilot.selfdrive.ui.ui_state import ui_state

HEAD_BUTTON_FONT_SIZE = 40
HOME_PADDING = 8
BUTTON_Y, BUTTON_HEIGHT, BUTTON_GAP = 156, 76, 8
INFO_REFRESH_S = 0.5

NetworkType = log.DeviceState.NetworkType

NETWORK_TYPES = {
  NetworkType.none: "Offline",
  NetworkType.wifi: "WiFi",
  NetworkType.cell2G: "2G",
  NetworkType.cell3G: "3G",
  NetworkType.cell4G: "LTE",
  NetworkType.cell5G: "5G",
  NetworkType.ethernet: "Ethernet",
}


class AlertsPill(Widget):
  ICON_OFFSET = 12
  COUNT_OFFSET = 40

  def __init__(self):
    super().__init__()
    self.set_rect(rl.Rectangle(0, 0, 104, 52))

    self._pill_bg_txt = gui_app.texture("icons_mici/alerts_pill.png", 104, 52)
    self._icon_red = gui_app.texture("icons_mici/offroad_alerts/red_warning.png", 36, 36)
    self._icon_orange = gui_app.texture("icons_mici/offroad_alerts/orange_warning.png", 36, 36)
    self._icon_green = gui_app.texture("icons_mici/offroad_alerts/green_wheel.png", 36, 36)
    self._alert_count_callback: Callable[[], int] | None = None
    self._max_severity_callback: Callable[[], int | None] | None = None

  def set_alert_count_callback(self, callback: Callable[[], int] | None,
                               severity_callback: Callable[[], int | None] | None = None):
    self._alert_count_callback = callback
    self._max_severity_callback = severity_callback

  def _render(self, _):
    alert_count = self._alert_count_callback() if self._alert_count_callback else 0
    if alert_count > 0:
      pill_w, pill_h = self._pill_bg_txt.width, self._pill_bg_txt.height
      rl.draw_texture_ex(self._pill_bg_txt, rl.Vector2(self.rect.x, self.rect.y), 0.0, 1.0, rl.WHITE)

      severity = self._max_severity_callback() if self._max_severity_callback else None
      if severity == -1:
        warning_txt = self._icon_green
      elif severity is not None and severity > 0:
        warning_txt = self._icon_red
      else:
        warning_txt = self._icon_orange

      warn_x = self.rect.x + self.ICON_OFFSET
      warn_y = self.rect.y + (pill_h - warning_txt.height) / 2
      rl.draw_texture_ex(warning_txt, rl.Vector2(warn_x, warn_y), 0.0, 1.0, rl.WHITE)

      count_rect = rl.Rectangle(self.rect.x + self.COUNT_OFFSET, self.rect.y, pill_w - self.COUNT_OFFSET, pill_h)
      gui_label(count_rect, str(alert_count), font_size=36,
                alignment=rl.GuiTextAlignment.TEXT_ALIGN_CENTER,
                alignment_vertical=rl.GuiTextAlignmentVertical.TEXT_ALIGN_MIDDLE)


class NetworkIcon(Widget):
  def __init__(self):
    super().__init__()
    self.set_rect(rl.Rectangle(0, 0, 54, 44))  # max size of all icons
    self._net_type = NetworkType.none
    self._net_strength = 0

    self._wifi_slash_txt = gui_app.texture("icons_mici/settings/network/wifi_strength_slash.png", 50, 44)
    self._wifi_none_txt = gui_app.texture("icons_mici/settings/network/wifi_strength_none.png", 50, 37)
    self._wifi_low_txt = gui_app.texture("icons_mici/settings/network/wifi_strength_low.png", 50, 37)
    self._wifi_medium_txt = gui_app.texture("icons_mici/settings/network/wifi_strength_medium.png", 50, 37)
    self._wifi_full_txt = gui_app.texture("icons_mici/settings/network/wifi_strength_full.png", 50, 37)

    self._cell_none_txt = gui_app.texture("icons_mici/settings/network/cell_strength_none.png", 54, 36)
    self._cell_low_txt = gui_app.texture("icons_mici/settings/network/cell_strength_low.png", 54, 36)
    self._cell_medium_txt = gui_app.texture("icons_mici/settings/network/cell_strength_medium.png", 54, 36)
    self._cell_high_txt = gui_app.texture("icons_mici/settings/network/cell_strength_high.png", 54, 36)
    self._cell_full_txt = gui_app.texture("icons_mici/settings/network/cell_strength_full.png", 54, 36)

  def _update_state(self):
    device_state = ui_state.sm['deviceState']
    self._net_type = device_state.networkType
    strength = device_state.networkStrength
    self._net_strength = max(0, min(5, strength.raw + 1)) if strength.raw > 0 else 0

  def _render(self, _):
    if self._net_type == NetworkType.wifi:
      # There is no 1
      draw_net_txt = {0: self._wifi_none_txt,
                      2: self._wifi_low_txt,
                      3: self._wifi_medium_txt,
                      4: self._wifi_full_txt,
                      5: self._wifi_full_txt}.get(self._net_strength, self._wifi_low_txt)
    elif self._net_type in (NetworkType.cell2G, NetworkType.cell3G, NetworkType.cell4G, NetworkType.cell5G):
      draw_net_txt = {0: self._cell_none_txt,
                      2: self._cell_low_txt,
                      3: self._cell_medium_txt,
                      4: self._cell_high_txt,
                      5: self._cell_full_txt}.get(self._net_strength, self._cell_none_txt)
    else:
      draw_net_txt = self._wifi_slash_txt

    draw_x = self._rect.x + (self._rect.width - draw_net_txt.width) / 2
    draw_y = self._rect.y + (self._rect.height - draw_net_txt.height) / 2

    if draw_net_txt == self._wifi_slash_txt:
      # Offset by difference in height between slashless and slash icons to make center align match
      draw_y -= (self._wifi_slash_txt.height - self._wifi_none_txt.height) / 2

    rl.draw_texture_ex(draw_net_txt, rl.Vector2(draw_x, draw_y), 0.0, 1.0, rl.Color(255, 255, 255, int(255 * 0.9)))


class MiciHomeLayout(Widget):
  def __init__(self):
    super().__init__()
    self._on_settings_click: Callable | None = None
    self._on_alerts_click: Callable | None = None
    self._on_stats_click: Callable | None = None
    self._on_updates_click: Callable | None = None
    self._alert_count_callback: Callable[[], int] | None = None

    self._mouse_down_t: None | float = None
    self._did_long_press = False
    self._is_pressed_prev = False

    self._version_text = self._get_version_text()

    self._experimental_icon = IconWidget("icons_mici/experimental_mode.png", (48, 48))
    self._egpu_icon = IconWidget("icons_mici/egpu.png", (50, 37))
    self._egpu_icon_gray = IconWidget("icons_mici/egpu_gray.png", (50, 37))
    self._mic_icon = IconWidget("icons_mici/microphone.png", (32, 46))
    self._body_icon = IconWidget("icons_mici/body.png", (54, 37))

    self._alerts_pill = AlertsPill()

    self._status_bar_layout = HBoxLayout([
      self._experimental_icon,
      self._egpu_icon,
      self._egpu_icon_gray,
      self._body_icon,
      self._mic_icon,
      NetworkIcon(),
    ], spacing=14)

    # label, icon, callback name
    self._buttons = (
      ("Settings", gui_app.texture("icons_mici/settings.png", 40, 40), "_on_settings_click"),
      ("Stats", gui_app.texture("icons_mici/settings/device/info.png", 40, 40), "_on_stats_click"),
      ("Updates", gui_app.texture("icons_mici/settings/device/update.png", 40, 40), "_on_updates_click"),
    )
    self._pressed_button: int | None = None
    self._model_text = ""
    self._live_text = ""
    self._next_info_refresh = 0.0

  def _update_state(self):
    if self.is_pressed and not self._is_pressed_prev:
      self._mouse_down_t = time.monotonic()
    elif not self.is_pressed and self._is_pressed_prev:
      self._mouse_down_t = None
      self._did_long_press = False
    self._is_pressed_prev = self.is_pressed

    if self._mouse_down_t is not None:
      if time.monotonic() - self._mouse_down_t > 0.5:
        # long gating for experimental mode - only allow toggle if longitudinal control is available
        if ui_state.has_longitudinal_control:
          ui_state.experimental_mode = not ui_state.experimental_mode
          ui_state.params.put("ExperimentalMode", ui_state.experimental_mode, block=True)
        self._mouse_down_t = None
        self._did_long_press = True

  def set_callbacks(self, on_settings: Callable | None = None, on_alerts: Callable | None = None,
                    alert_count_callback: Callable[[], int] | None = None,
                    max_severity_callback: Callable[[], int | None] | None = None,
                    on_stats: Callable | None = None, on_updates: Callable | None = None):
    self._on_settings_click = on_settings
    self._on_alerts_click = on_alerts
    self._on_stats_click = on_stats
    self._on_updates_click = on_updates
    self._alert_count_callback = alert_count_callback
    self._alerts_pill.set_alert_count_callback(alert_count_callback, max_severity_callback)

  def _button_rect(self, idx: int) -> rl.Rectangle:
    width = (self.rect.width - 2 * HOME_PADDING - 2 * BUTTON_GAP) / 3
    return rl.Rectangle(self.rect.x + HOME_PADDING + idx * (width + BUTTON_GAP), self.rect.y + BUTTON_Y, width, BUTTON_HEIGHT)

  def _button_at(self, pos: MousePos) -> int | None:
    for i in range(len(self._buttons)):
      if rl.check_collision_point_rec(rl.Vector2(pos.x, pos.y), self._button_rect(i)):
        return i
    return None

  def _handle_mouse_press(self, mouse_pos: MousePos):
    self._pressed_button = self._button_at(mouse_pos)

  def _handle_mouse_release(self, mouse_pos: MousePos):
    pressed, self._pressed_button = self._pressed_button, None
    if not self._did_long_press:
      button = self._button_at(mouse_pos)
      has_alerts = self._alert_count_callback and self._alert_count_callback() > 0
      if button is not None or pressed is not None:
        # sliding on or off a button cancels the tap
        callback = getattr(self, self._buttons[button][2]) if button is not None and button == pressed else None
      elif has_alerts and rl.check_collision_point_rec(rl.Vector2(mouse_pos.x, mouse_pos.y), self._alerts_zone()):
        callback = self._on_alerts_click
      else:
        callback = self._on_settings_click
      if callback:
        callback()
    self._did_long_press = False

  def _alerts_zone(self) -> rl.Rectangle:
    # a bit larger than the pill so it is easy to hit
    r = self._alerts_pill.rect
    return rl.Rectangle(r.x - 16, self.rect.y, self.rect.x + self.rect.width - r.x + 16, r.height + 20)

  def _get_version_text(self) -> tuple[str, str, str, str] | None:
    version = ui_state.params.get("Version")
    branch = ui_state.params.get("GitBranch")
    commit = ui_state.params.get("GitCommit")

    if not all((version, branch, commit)):
      return None

    commit_date_raw = ui_state.params.get("GitCommitDate")
    try:
      # GitCommitDate format from get_commit_date(): '%ct %ci' e.g. "'1708012345 2024-02-15 ...'"
      unix_ts = int(commit_date_raw.strip("'").split()[0])
      date_str = datetime.datetime.fromtimestamp(unix_ts).strftime("%b %d")
    except (ValueError, IndexError, TypeError, AttributeError):
      date_str = ""

    return version, branch, commit[:7], date_str

  @staticmethod
  def _get_live_text() -> str:
    """One line of live device info. Anything not received yet shows as --."""
    return "   ".join((
      safe(lambda: temp(max(msg("deviceState").cpuTempC))),
      "MEM " + safe(lambda: f"{msg('deviceState').memoryUsagePercent}%"),
      "FREE " + safe(lambda: f"{msg('deviceState').freeSpacePercent:.0f}%"),
      safe(lambda: f"{msg('pandaStates')[0].voltage / 1000:.1f}V"),
      safe(lambda: f"{msg('deviceState').powerDrawW:.1f}W"),
    ))

  def _render(self, _):
    now = rl.get_time()
    if now >= self._next_info_refresh:
      self._model_text = safe(model_name)
      self._live_text = self._get_live_text()
      self._next_info_refresh = now + INFO_REFRESH_S

    x, y, width = self.rect.x + 14, self.rect.y, self.rect.width - 28
    draw_text("Hi, Klay!", x, y + 4, 54, INK, FontWeight.AUDIOWIDE)
    draw_text(self._model_text, x, y + 64, 28, ACCENT, FontWeight.SEMI_BOLD, max_width=width)
    if self._version_text is not None:
      version, branch, commit, date = self._version_text
      draw_text("  |  ".join(t for t in (branch, commit, date) if t), x, y + 97, 22, MUTED, max_width=width)
    draw_text(self._live_text, x, y + 124, 22, INK, max_width=width)

    # status icons, top right
    self._experimental_icon.set_visible(ui_state.experimental_mode)
    self._egpu_icon.set_visible(ui_state.usbgpu and ui_state.usbgpu_compiled)
    self._egpu_icon_gray.set_visible(ui_state.usbgpu and not ui_state.usbgpu_compiled)
    self._mic_icon.set_visible(ui_state.recording_audio)
    self._body_icon.set_visible(ui_state.is_body)

    has_alerts = bool(self._alert_count_callback and self._alert_count_callback() > 0)
    right = self.rect.x + self.rect.width - HOME_PADDING
    self._alerts_pill.set_position(right - self._alerts_pill.rect.width, y + 6)
    self._alerts_pill.render()
    if has_alerts:
      right = self._alerts_pill.rect.x - 10

    icons = [w for w in self._status_bar_layout.widgets if w.is_visible]
    icons_width = sum(w.rect.width for w in icons) + 14 * (len(icons) - 1)
    self._status_bar_layout.render(rl.Rectangle(right - icons_width, y + 6, icons_width, 52))

    for i, (label, icon, _) in enumerate(self._buttons):
      r = self._button_rect(i)
      draw_card(r, self.is_pressed and self._pressed_button == i)
      draw_icon(icon, r.x + 12, r.y + (r.height - 32) / 2, 32)
      draw_text(label, r.x + 51, r.y + (r.height - 26) / 2, 26, INK, FontWeight.BOLD, max_width=r.width - 58)
