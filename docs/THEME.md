# ESOGÜ corporate theme

The Windows desktop application uses PyQt6, Qt Style Sheets and Matplotlib. Start the branch with `baslat.bat`.

## Palette

| Tokens | Colors | Use |
| --- | --- | --- |
| `navy`, `navy_control`, `navy_control_hover`, `navy_line` | `#011588`, `#0E1F9E`, `#1E31B8`, `#2A3CBA` | Banner, instrument surfaces, controls and grid |
| `turquoise`, `turquoise_soft` | `#17CAD3`, `#8FE6EB` | Gauge, trace and banner accents |
| `ground`, `card`, `ink`, `ink_muted` | `#E9EEF9`, `#FFFFFF`, `#0A1252`, `#4A5688` | Canvas, cards and text on light surfaces |
| `on_navy`, `on_navy_muted`, `on_navy_faint` | `#FFFFFF`, `#C6D0FA`, `#A9B8F5` | Primary text, labels and plot ticks on navy |
| `divider`, `pill_hover`, `track` | `#DCE5F7`, `#CBD8F2`, `#C5D3F0` | Row rules, light button hover and switch tracks |
| `success`, `warning`, `danger`, `danger_hover`, `danger_pressed` | `#5BD38D`, `#FFCF80`, `#E5484D`, `#C93542`, `#AC2836` | Status and STOP treatments |

Edit `BRAND` in [theme.py](../src/powerstation/ui/theme.py) to change the palette. The same module defines the Qt styles, the painted switches, the circular mask for [the original faculty logo](../assets/logo.png), the gauge and the Matplotlib styles. [main_window.py](../src/powerstation/ui/main_window.py) places the cards. [widgets.py](../src/powerstation/ui/widgets.py) passes the existing numeric readouts to the gauge, which displays current divided by physical limit and bounds the arc to 0-100%. [charts.py](../src/powerstation/ui/charts.py) applies the styles to the existing plot.

## Fonts

Qt registers the bundled Inter Tight and DM Mono files once per process. It searches the installed package resources first and then [the source checkout's font folder](../assets/fonts), which includes the OFL license texts. Matplotlib reads the DM Mono file directly when available. If a distribution omits these assets, the Qt interface uses the next available font from the Inter, Segoe UI or DejaVu Sans stacks and the Cascadia Mono, Consolas or DejaVu Sans Mono stacks. Matplotlib uses DejaVu Sans Mono for the plot in that case.

## Windows comparisons

| Logical window size | Before | After |
| --- | --- | --- |
| 1440 × 1150 | [Idle](theme-screenshots/before-1440x1150-idle.png) · [Running](theme-screenshots/before-1440x1150-running.png) | [Idle](theme-screenshots/after-1440x1150-idle.png) · [Running](theme-screenshots/after-1440x1150-running.png) |
| 1280 × 900 | [Idle](theme-screenshots/before-1280x900-idle.png) · [Running](theme-screenshots/before-1280x900-running.png) | [Idle](theme-screenshots/after-1280x900-idle.png) · [Running](theme-screenshots/after-1280x900-running.png) |

The [screenshot folder](theme-screenshots) also contains each simulation toggle in action, in row order. Both sets were rendered in native Windows Qt with the same 0.90 device pixel ratio so both requested logical sizes fit the available desktop.

## Fit to window

The theme measures the banner, both card rows, and the surrounding margins at scale `1.0` after Qt loads the fonts. It divides the available client height by that measurement, rounds down in steps of `0.02`, and clamps the result between `0.60` and `1.60`. The cards fill the available width. The outer scrollbar appears as a fallback when the window is too small at the minimum scale.

The constants live in [theme.py](../src/powerstation/ui/theme.py). Set `AUTO_FIT = False` to use scale `1.0` throughout. The other controls are `MIN_UI_SCALE`, `MAX_UI_SCALE`, `SCALE_STEP`, and `FIT_DELAY_MS` (80 ms). Qt handles display DPI separately.

[Windows before and after captures](theme-screenshots/fit) cover five client sizes in simulation mode.

## Final polish

The live chart reserves a scaled 28 px strip for the legend and gives the Y axis 12 percent headroom based on the visible data span. Axis text and compact legends use the 11 px mono floor. The body and button floors are 12 px and 13 px. Readouts share a baseline and use Inter Tight tabular digits, with a monospaced fallback.

The outer gutter uses `PAGE_PADDING` on all four sides. In USB CDC mode the two bottom cards match the widths and center gutter of the top row. Simulation retains three cards. The banner controls use a scaled 44 px height and wrap into two rows when needed. The gauge and readouts are centered as a group, the device commands and event-log footer sit at the bottom of their cards, and the log scrollbar uses a scaled 6 px token.

[Final polish captures](theme-screenshots/polish) show both modes disconnected and running at four client sizes. The USB CDC running views use a simulated transport.
