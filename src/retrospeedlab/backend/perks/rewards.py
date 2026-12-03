from ..twitch.rewards import Reward

NAME_WORKER = Reward(
    title="Name a worker",
    cost=1000,
    prompt="For an hour the stream calls one search worker by the name you type: 3 to 12 letters or digits.",
    is_user_input_required=True,
    is_global_cooldown_enabled=True,
    global_cooldown_seconds=900,
)
PICK_GAME = Reward(
    title="Pick the game on stream",
    cost=2000,
    prompt=(
        "For 10 minutes the stream shows the game you type, one of the games searched right now. "
        "The search itself never changes."
    ),
    is_user_input_required=True,
    is_global_cooldown_enabled=False,
    global_cooldown_seconds=0,
)
EMOTE_RAIN = Reward(
    title="Emote rain",
    cost=300,
    prompt="The channel's emotes rain down the stream overlay right away.",
    is_user_input_required=False,
    is_global_cooldown_enabled=True,
    global_cooldown_seconds=60,
)
