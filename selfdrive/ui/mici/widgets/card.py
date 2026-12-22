"""Red card look for the parked screens (home, menu, stats). Not used on the driving screen, where red means a warning."""
from collections.abc import Callable
from dataclasses import dataclass

import pyray as rl

from openpilot.system.ui.lib.application import gui_app, FontWeight, MousePos
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.widgets import Widget

ACCENT = rl.Color(255, 60, 60, 255)
INK = rl.Color(243, 242, 248, 255)
MUTED = rl.Color(165, 160, 170, 255)
CARD_BG = rl.Color(36, 16, 19, 255)
CARD_BG_PRESSED = rl.Color(78, 24, 30, 255)
CARD_EDGE = rl.Color(98, 32, 37, 255)
RADIUS = 16


def draw_card(rect: rl.Rectangle, pressed: bool = False) -> None:
  roundness = 2 * RADIUS / min(rect.width, rect.height)
  rl.draw_rectangle_rounded(rect, roundness, 10, CARD_BG_PRESSED if pressed else CARD_BG)
  inner = rl.Rectangle(rect.x + 1, rect.y + 1, rect.width - 2, rect.height - 2)
  rl.draw_rectangle_rounded_lines_ex(inner, roundness, 10, 1.5, ACCENT if pressed else CARD_EDGE)


def fit_text(text: str, weight: FontWeight, size: int, max_width: float) -> str:
  """Shorten with an ellipsis so text never runs past max_width."""
  font = gui_app.font(weight)
  if measure_text_cached(font, text, size).x <= max_width:
    return text
  while text and measure_text_cached(font, text + "...", size).x > max_width:
    text = text[:-1]
  return text.rstrip() + "..."


def draw_text(text: str, x: float, y: float, size: int, color: rl.Color, weight: FontWeight = FontWeight.MEDIUM,
              max_width: float | None = None, right: bool = False) -> float:
  """Draw one line with its top at y. Returns its width. right=True ends the text at x."""
  if max_width is not None:
    text = fit_text(text, weight, size, max_width)
  font = gui_app.font(weight)
  width = measure_text_cached(font, text, size).x
  rl.draw_text_ex(font, text, rl.Vector2(round(x - width if right else x), round(y)), size, 0, color)
  return width


def draw_icon(icon: rl.Texture, x: float, y: float, box: float, color: rl.Color = ACCENT) -> None:
  """Fit an icon inside a box x box square, centered."""
  scale = box / max(icon.width, icon.height)
  w, h = icon.width * scale, icon.height * scale
  rl.draw_texture_pro(icon, rl.Rectangle(0, 0, icon.width, icon.height),
                      rl.Rectangle(x + (box - w) / 2, y + (box - h) / 2, w, h), rl.Vector2(0, 0), 0, color)


def draw_chevron(x: float, y: float, color: rl.Color = ACCENT) -> None:
  rl.draw_line_ex(rl.Vector2(x, y - 6), rl.Vector2(x + 6, y), 2.5, color)
  rl.draw_line_ex(rl.Vector2(x + 6, y), rl.Vector2(x, y + 6), 2.5, color)


@dataclass
class Card:
  title: str
  subtitle: Callable[[], str]
  icon: rl.Texture
  on_click: Callable[[MousePos], None]


class CardColumn(Widget):
  """One or two stacked cards that scroll as one item."""
  WIDTH, HEIGHT = 238, 218  # two columns fill the 536 px screen
  CARD_HEIGHT, GAP = 104, 10

  def __init__(self, cards: list[Card]):
    super().__init__()
    assert 1 <= len(cards) <= 2
    self._cards = cards
    self._pressed_idx: int | None = None
    self.set_rect(rl.Rectangle(0, 0, self.WIDTH, self.HEIGHT))

  def card_rect(self, idx: int) -> rl.Rectangle:
    return rl.Rectangle(self._rect.x, self._rect.y + idx * (self.CARD_HEIGHT + self.GAP), self.WIDTH, self.CARD_HEIGHT)

  def _card_at(self, pos: MousePos) -> int | None:
    for i in range(len(self._cards)):
      if rl.check_collision_point_rec(rl.Vector2(pos.x, pos.y), self.card_rect(i)):
        return i
    return None

  def _handle_mouse_press(self, mouse_pos: MousePos) -> None:
    self._pressed_idx = self._card_at(mouse_pos)

  def _handle_mouse_release(self, mouse_pos: MousePos) -> None:
    super()._handle_mouse_release(mouse_pos)
    idx = self._card_at(mouse_pos)
    # sliding from one card to the other cancels the tap
    if idx is not None and idx == self._pressed_idx:
      self._cards[idx].on_click(mouse_pos)
    self._pressed_idx = None

  def _render(self, _):
    for i, card in enumerate(self._cards):
      r = self.card_rect(i)
      draw_card(r, self.is_pressed and self._pressed_idx == i)
      draw_icon(card.icon, r.x + 16, r.y + 15, 34)
      draw_text(card.title, r.x + 62, r.y + 16, 30, INK, FontWeight.BOLD, max_width=r.width - 74)
      draw_text(card.subtitle(), r.x + 18, r.y + 63, 24, MUTED, max_width=r.width - 52)
      draw_chevron(r.x + r.width - 24, r.y + 76)
