"""Updates page opened from home: the normal update button plus what is installed."""
from openpilot.selfdrive.ui.mici.layouts.settings.device import UpdateOpenpilotBigButton
from openpilot.selfdrive.ui.mici.layouts.stats import StatsCard, param
from openpilot.system.ui.widgets.scroller import NavScroller


class UpdatesLayout(NavScroller):
  def __init__(self):
    super().__init__()
    self._scroller.add_widgets([
      UpdateOpenpilotBigButton(),
      StatsCard("Installed", [
        ("Version", lambda: param("Version")),
        ("Branch", lambda: param("GitBranch")),
        ("Commit", lambda: param("GitCommit")[:7]),
        ("Updates from", lambda: param("UpdaterTargetBranch")),
        ("Updater", lambda: param("UpdaterState")),
        ("Failed tries", lambda: param("UpdateFailedCount") or "0"),
      ]),
    ])
