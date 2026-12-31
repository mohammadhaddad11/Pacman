# Assignment acceptance checklist

Source: local Pacman.pdf, version 1.0.0, chapters 3–10.

| Requirement | Acceptance |
| --- | --- |
| Usage and config | One JSON configuration argument, whole-line hash comments, unknown keys ignored, field defaults and diagnostics |
| Maze | Install the assigned A-Maze-ing wheel unchanged, pass perfect=False, validate masks, borders and connectivity, use fixed seed then random seeds |
| Rules | Ten levels minimum, center spawn, four corner enemies and super gums, gold for gums and edible foes, retained score and lives |
| Game flow | Main menu, instructions, top ten, HUD, pause and resume, win and loss, score entry |
| Review | Configurable keyboard activation, ten shortcuts, HUD feedback and permanent highscore exclusion after use |
| Engineering | Python 3.10+, type hints and docstrings, Flake8 and exact mypy flags, dependency isolation, MiniLibX API audit |
| Delivery | English README, source and root packaging script, complete private/unlisted free platform build |
| Management | Timeline, responsibilities, risks, decisions and acceptance evidence |

Publishing requires explicit authorization. The original maze-chase design uses new layouts, characters and artwork while following the specified game rules.
