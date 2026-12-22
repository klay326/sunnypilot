"""
Copyright (c) 2021-, Haibin Wen, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.
"""
from collections.abc import Callable

from openpilot.selfdrive.ui.mici.layouts.settings import settings as OP
from openpilot.selfdrive.ui.mici.layouts.settings.settings import SettingsBigButton
from openpilot.selfdrive.ui.mici.layouts.settings.device import DeviceLayoutMici
from openpilot.selfdrive.ui.mici.layouts.stats import StatsLayout, model_name, param, safe
from openpilot.selfdrive.ui.mici.layouts.updates import UpdatesLayout
from openpilot.selfdrive.ui.mici.widgets.button import BigButton, BigCircleButton
from openpilot.selfdrive.ui.mici.widgets.card import Card, CardColumn
from openpilot.selfdrive.ui.mici.widgets.dialog import BigConfirmationDialog, BigDialog
from openpilot.selfdrive.ui.sunnypilot.mici.layouts.sunnylink import SunnylinkLayoutMici
from openpilot.selfdrive.ui.sunnypilot.mici.layouts.models import ModelsLayoutMici
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.application import gui_app
from openpilot.system.ui.lib.multilang import tr

ICON_SIZE = 70
BIG_ICON_SIZE = 110
NETWORK_NAMES = {"none": "Offline", "wifi": "Wi-Fi", "cell2G": "2G", "cell3G": "3G", "cell4G": "LTE", "cell5G": "5G", "ethernet": "Ethernet"}


class SettingsLayoutSP(OP.SettingsLayout):
  def __init__(self):
    OP.SettingsLayout.__init__(self)

    device_panel = DeviceLayoutMici()
    self._scroller._items[2].set_click_callback(lambda: gui_app.push_widget(device_panel))

    self.icon_offroad_enable = gui_app.texture("../../sunnypilot/selfdrive/assets/icons_mici/always_offroad.png", BIG_ICON_SIZE,
                                               BIG_ICON_SIZE)
    self.icon_offroad_disable = gui_app.texture("../../sunnypilot/selfdrive/assets/icons_mici/disable_offroad.png", BIG_ICON_SIZE,
                                                BIG_ICON_SIZE)
    self.icon_offroad_slider = gui_app.texture("icons_mici/settings/device/lkas.png", BIG_ICON_SIZE, BIG_ICON_SIZE)

    sunnylink_panel = SunnylinkLayoutMici(back_callback=gui_app.pop_widget)
    sunnylink_btn = SettingsBigButton(tr("sunnylink"), "", gui_app.texture("icons_mici/settings/developer/ssh.png", 55, 55))
    sunnylink_btn.set_click_callback(lambda: gui_app.push_widget(sunnylink_panel))

    models_panel = ModelsLayoutMici(back_callback=gui_app.pop_widget)
    models_btn = SettingsBigButton(tr("models"), "", gui_app.texture("../../sunnypilot/selfdrive/assets/offroad/icon_models.png", ICON_SIZE, ICON_SIZE))
    models_btn.set_click_callback(lambda: gui_app.push_widget(models_panel))

    # onroad: enable button sits at the front (left of toggles)
    self._enable_offroad_btn_onroad = BigCircleButton(self.icon_offroad_enable, red=True)
    self._enable_offroad_btn_onroad.set_click_callback(lambda: self._handle_always_offroad(True))
    self._enable_offroad_btn_onroad.set_visible(lambda: ui_state.started and not ui_state.always_offroad)

    # offroad: enable button sits at the end (right of developer)
    self._enable_offroad_btn_offroad = BigCircleButton(self.icon_offroad_enable, red=True)
    self._enable_offroad_btn_offroad.set_click_callback(lambda: self._handle_always_offroad(True))
    self._enable_offroad_btn_offroad.set_visible(lambda: not ui_state.started and not ui_state.always_offroad)

    self._disable_offroad_btn = BigCircleButton(self.icon_offroad_disable, red=False)
    self._disable_offroad_btn.set_click_callback(lambda: self._handle_always_offroad(False))
    self._disable_offroad_btn.set_visible(lambda: ui_state.always_offroad)

    toggles_btn, network_btn, device_btn, self._pair_btn, firehose_btn, developer_btn = self._scroller._items
    stats_panel, updates_panel = StatsLayout(), UpdatesLayout()

    def card(btn: BigButton, title: str, subtitle: Callable[[], str]) -> Card:
      # same icon and same tap action as the stock button
      return Card(title, subtitle, btn._txt_icon, btn._handle_mouse_release)

    cards = [
      card(toggles_btn, "Toggles", lambda: "Driving options"),
      card(models_btn, "Models", lambda: safe(model_name).removeprefix("The ")),
      card(network_btn, "Network", lambda: safe(lambda: NETWORK_NAMES[str(ui_state.sm["deviceState"].networkType)])),
      card(device_btn, "Device", lambda: "Power and info"),
      Card("Stats", lambda: "Live numbers", gui_app.texture("icons_mici/settings/device/info.png", 64, 64), lambda _: gui_app.push_widget(stats_panel)),
      Card("Updates", lambda: safe(lambda: param("GitBranch")), gui_app.texture("icons_mici/settings/device/update.png", 64, 75),
           lambda _: gui_app.push_widget(updates_panel)),
      card(developer_btn, "Developer", lambda: "SSH and debug"),
      card(sunnylink_btn, "sunnylink", lambda: "On" if ui_state.sunnylink_enabled else "Off"),
      card(self._pair_btn, "Pairing", lambda: self._pair_btn.get_text().capitalize()),
      card(firehose_btn, "Firehose", lambda: "Training uploads"),
    ]

    self._scroller._items.clear()
    # front slots (only one ever visible at a time): exit-always-offroad, then enable-onroad
    # end slot: enable-offroad
    self._scroller.add_widgets([
      self._disable_offroad_btn,
      self._enable_offroad_btn_onroad,
      *(CardColumn(cards[i:i + 2]) for i in range(0, len(cards), 2)),
      self._enable_offroad_btn_offroad,
    ])

  def _update_state(self):
    super()._update_state()
    self._pair_btn._update_state()  # not drawn itself, but keeps its paired text current

  def _handle_always_offroad(self, enable: bool):

    def _set_offroad_status(status: bool):
      if not ui_state.engaged:
        ui_state.params.put_bool("OffroadMode", status)
        ui_state.always_offroad = status

    if not enable:
      dlg = BigConfirmationDialog(tr("slide to exit always offroad"), self.icon_offroad_slider, red=False,
                                  confirm_callback=lambda: _set_offroad_status(False))
    else:
      if ui_state.engaged:
        gui_app.push_widget(BigDialog(tr("disengage to enable always offroad"), "", ))
        return

      dlg = BigConfirmationDialog(tr("slide to force offroad"), self.icon_offroad_slider, red=True,
                                  confirm_callback=lambda: _set_offroad_status(True))
    gui_app.push_widget(dlg)
