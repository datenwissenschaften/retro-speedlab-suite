from agentic_data_analyst import Domain

DOMAIN = Domain(
    about=(
        "RetroSpeedLab's public data: an AI speedruns RetroSpeedLab24, its own collection of original 8-bit games, "
        "live on Twitch, and humans race it on the website's highscore boards"
    ),
    sql_rules=(
        "- Lower seconds and frames are better; frames / 60 = seconds.\n"
        "- Join on the game slug (games.slug = runs.game) and name games by their title, not their slug.\n"
        "- Human highscores compare with each other and with the AI only within one major version.\n"
        "- The data has no player names; say so when someone asks who set a time."
    ),
    review_rules=(
        "- seconds and frames mixed up, or treated as higher is better;\n- highscores compared across major versions."
    ),
)
