import pytest
from advanced_emo import AdvancedEmoRobot


@pytest.fixture
def robot():
    bot = AdvancedEmoRobot(simulate=True, clock=lambda: 0)
    bot.start()
    yield bot
    bot.shutdown()


def send(robot, command):
    robot.post(command)
    robot.step()


def test_interruption(robot):
    assert robot.display.emotion == "bootup3"
    send(robot, "touche")
    assert robot.display.emotion == "happy"
    assert robot.board.image.size == (320, 240)
    send(robot, "vibration")
    assert robot.display.emotion == "dizzy"
    send(robot, "vibration")
    assert robot.display.emotion == "angry"
    robot.shutdown()
    robot.shutdown()
    assert robot.board.closed


def test_stop_preempts_old_commands(robot):
    robot.post("danse")
    robot.post("arrêt")
    robot.step()
    robot.step()
    assert robot.mode == "normal"
    assert robot.display.emotion == "neutral"


def test_game_flow(robot):
    send(robot, "jeu")
    assert robot.mode == "menu"
    send(robot, "gauche droite")
    assert robot.mode == "left_right"
    robot.clock = lambda: 2
    send(robot, robot.games.side)
    assert robot.games.score == 1
    send(robot, "stop")
    send(robot, "perroquet")
    send(robot, "Coucou Eleo")
    assert robot.audio.last_text == "Coucou Eleo"
    send(robot, "arrêt")
    send(robot, "marionnette")
    send(robot, "en colère")
    assert robot.display.emotion == "angry"


def advance_to_deadline(bot):
    now = bot.games.deadline
    bot.clock = lambda: now
    bot.step()


@pytest.mark.parametrize("game,rounds", [("tir", 10), ("gauche droite", 5)])
def test_play_through(robot, game, rounds):
    send(robot, game)
    for i in range(rounds):
        advance_to_deadline(robot)
        if i == 0:
            advance_to_deadline(robot)  # délai expiré
        elif game == "tir":
            x, y, _ = robot.games.target
            robot.post("touche", (x, y))
            robot.step()
        else:
            send(robot, robot.games.side)
        assert robot.games.score == i
        advance_to_deadline(robot)
    assert robot.mode == "normal"
    assert robot.audio.last_text == f"Score final {rounds - 1}/{rounds}"


def test_reaction_game(robot):
    send(robot, "tir")
    send(robot, "touche")
    assert robot.games.phase == "feedback" and robot.games.score == 0
    advance_to_deadline(robot)
    advance_to_deadline(robot)
    robot.post("touche", (0, 0))
    robot.step()
    assert robot.games.phase == "feedback" and robot.games.score == 0
    advance_to_deadline(robot)
    advance_to_deadline(robot)
    send(robot, "touche")
    assert robot.games.score == 1


def test_dance(robot):
    send(robot, "danse")
    send(robot, "clap")
    robot.clock = lambda: 0.1
    robot.step()
    assert robot.board.angles != (90, 90, 90)
    advance_to_deadline(robot)
    assert robot.mode == "normal"
    robot.clock = lambda: 30.3
    robot.step()
    assert robot.board.angles == (90, 90, 90)


def test_physical_stop_during_game(robot):
    send(robot, "danse")
    robot.board.read = lambda: (True, False)
    robot.step()
    robot.clock = lambda: 1.6
    robot.step()
    assert robot.mode == "normal"


def test_idle_animation_interrupted_and_queue_preserved(robot):
    robot.display.emotion = None
    robot.clock = lambda: 12
    robot.step()
    assert robot.display.emotion in ("neutral", "blink2")
    robot.post("touche")
    robot.post("triste")
    robot.step()
    assert robot.display.emotion == "happy"
    robot.step()
    assert robot.display.emotion == "sad"
