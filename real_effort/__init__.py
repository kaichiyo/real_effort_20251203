from otree.api import *
import random
import time

doc = """
リアルエフォートタスク（足し算課題）。
2人1組で、片方が固定給、片方が出来高給になります。
"""

class C(BaseConstants):
    NAME_IN_URL = 'real_effort'
    PLAYERS_PER_GROUP = 2  # ★修正：2人グループ
    NUM_ROUNDS = 1
    
    TIMER_MINUTES = 20
    
    FIXED_PAY = cu(800)
    PIECE_RATE = cu(25)
    
    NUM_ADDENDS = 5
    MIN_VAL = 10
    MAX_VAL = 99

class Subsession(BaseSubsession):
    pass

class Group(BaseGroup):
    pass

class Player(BasePlayer):
    treatment = models.StringField()
    num_correct = models.IntegerField(initial=0)
    num_attempted = models.IntegerField(initial=0)
    total_break_seconds = models.FloatField(initial=0.0)
    
    current_solution = models.IntegerField()
    current_problem_str = models.StringField()

# --- Functions ---

def creating_session(subsession):
    # ★修正：グループごとに役割を固定
    for group in subsession.get_groups():
        players = group.get_players()
        
        # プレイヤー1: 固定給
        p1 = players[0]
        p1.treatment = 'fixed'
        generate_new_problem(p1)
        
        # プレイヤー2: 出来高給
        p2 = players[1]
        p2.treatment = 'piece_rate'
        generate_new_problem(p2)

def generate_new_problem(player):
    numbers = [random.randint(C.MIN_VAL, C.MAX_VAL) for _ in range(C.NUM_ADDENDS)]
    player.current_solution = sum(numbers)
    player.current_problem_str = " + ".join(map(str, numbers))

def live_method(player, data):
    if 'answer' in data:
        try:
            user_ans = int(data['answer'])
        except (ValueError, TypeError):
            return {player.id_in_group: {'status': 'error', 'msg': '数字を入力してください'}}

        player.num_attempted += 1
        is_correct = (user_ans == player.current_solution)
        
        if is_correct:
            player.num_correct += 1
        
        generate_new_problem(player)
        
        return {player.id_in_group: {
            'type': 'problem_update',
            'status': 'ok',
            'is_correct': is_correct,
            'new_problem': player.current_problem_str,
            'score': player.num_correct
        }}

    elif 'break_duration' in data:
        duration = float(data['break_duration'])
        player.total_break_seconds += duration
        return

# --- Pages ---

class Introduction(Page):
    def vars_for_template(player: Player):
        is_fixed = (player.treatment == 'fixed')
        return {
            'is_fixed': is_fixed,
            'wage_text': f"20分間で {C.FIXED_PAY} 固定" if is_fixed else f"正解1問につき {C.PIECE_RATE}",
        }

class Task(Page):
    timeout_seconds = C.TIMER_MINUTES * 60
    live_method = live_method

    def vars_for_template(player: Player):
        return {
            'problem': player.current_problem_str,
            'score': player.num_correct
        }

    def before_next_page(player: Player, timeout_happened):
        if player.treatment == 'fixed':
            player.payoff = C.FIXED_PAY
        else:
            player.payoff = player.num_correct * C.PIECE_RATE

class Results(Page):
    def vars_for_template(player: Player):
        return {
            'score': player.num_correct,
            'payoff': player.payoff,
            'break_time': round(player.total_break_seconds, 1)
        }

page_sequence = [Introduction, Task, Results]