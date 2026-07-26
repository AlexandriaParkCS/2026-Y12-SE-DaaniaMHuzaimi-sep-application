# utils.py
# Helper functions for the Gym Tracker app.
# Kept separate from app.py so the code stays organised (good OOP practice).

def calculate_level(total_workouts):
    """
    Work out the user's level and XP progress based on how many
    workouts they have logged total.

    Returns a dictionary with:
    -level            : the current level number (1-10)
    -title            : a motivational label for that level
    -xp_current       : workouts done inside the current level
    -xp_needed        : workouts needed to reach the next level
    -xp_percent       : progress bar percentage (0-100)
    -next_title       : label of the next level (empty string at max level)
    """
    #Each entry is (min_workouts_to_reach_this_level, level_number, title)
    LEVELS = [
        (0,   1,   "Rookie"),
        (5,   2,   "Beginner"),
        (15,  3,   "Motivated"),
        (30,  4,   "Consistent"),
        (50,  5,   "Dedicated"),
        (75,  6,   "Athlete"),
        (110, 7,   "Advanced"),
        (150, 8,   "Elite"),
        (200, 9,   "Champion"),
        (260, 10,   "Legand"),
    ]

    #Find which level the user is currently on
    current_level_index = 0 
    for i, (threshold, lvl, title) in enumerate(LEVELS):
        if total_workouts >= threshold:
            current_level_index = i

    level_data      = LEVELS[current_level_index]
    next_title      = next_level_data[1]
    level_end       = next_level_data[2]
    xp_current      = next_level_data[0]    # workouts needed to reach current level

    #Work out progress toward next level
    if current_level_index + 1 < len(LEVELS):
        next_level_data = LEVELS[current_level_index + 1]
        next_title      = next_level_data[2]
        level_end       = next_level_data[0]
        xp_current      = total_workouts - level_start
        xp_needed       =  level_end - level_start
        xp_percent      = int((xp_current / xp_needed) * 100)
    else: 
        # Max level reached
        next_title = ""
        xp_current = total_workouts - level_start
        xp_needed  = xp_current  #already there
        xp_percent = 100

    return {
    "level":        level_num,
    "title":        level_title,
    "xp_current":   xp_current,
    "xp_needed":    xp_needed,
    "xp_percent":   xp_percent,
    "next_title":   next_title,
    }



def get_personal_records(workouts):
    """
    Given a list of WorkoutLog objects, return the best (highest weight)
    entry for each exercise.

    Returns a list of dicts sorted by excersie name, e.g:
        [{"exercise": "Bench Press", "weight_kg": 80.0, "date": "2026-04-10"}, ...]
    """
    bests = {}  #  exercise_name -> best WorkoutLog

    for w in workouts:
        name = w.exercise_name 
        if name not in bests or w.weight_kg > bests[name].weight_kg:
            bests[name] = w
    
    #Convert to a sorted list os plain dicts 
    records = [
        {
            "exercise":  name,
            "weight_kg": entry.weight_kg,
            "date":      entry.date,
            "sets":      entry.sets,
            "reps":      entry.reps,     
        }
        for name, entry in sorted(bests.items())
    ]
    return records 


def get_chart_data(workouts, exercise_name):
    """
    Fora given exercise, return two lists (dates and weights) suitable
    for a Chart.js line chart, sorted oldest-first.
    
    e.g dates   = ["2026-04-01", "2026-04-05", "2026-04-10"]
        weights = [50.0, 55.0, 60.0]
        """
    filtered = [w for w in workouts if w.exercise_name == exercise_name]
    filtered.sort(key=lambda w: w.date) #oldest first

    dates   = [w.date for w in filtered]
    weights = [w.weight_kg for w in filtered]

    return dates, weights
