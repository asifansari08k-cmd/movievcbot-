# Zubi UI Assembler — bot.py bina kisi change ke yahi APP_HTML import karega

from ui_styles import CSS_CODE
from ui_markup import BODY_HTML
from ui_core import JS_CORE
from ui_games import JS_GAMES

APP_HTML = (
    '<!DOCTYPE html>\n'
    '<html lang="en">\n'
    '<head>\n'
    '  <meta charset="UTF-8" />\n'
    '  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />\n'
    '  <title>Zubi - Cozy Movie Night &amp; Multiplayer Games</title>\n'
    '  <link rel="preconnect" href="https://fonts.googleapis.com" />\n'
    '  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />\n'
    '  <link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet" />\n'
    '  <style>\n'
    + CSS_CODE +
    '\n  </style>\n'
    '</head>\n'
    '<body>\n'
    + BODY_HTML +
    '\n  <script>\n'
    + JS_CORE +
    '\n'
    + JS_GAMES +
    '\n  </script>\n'
    '</body>\n'
    '</html>\n'
)